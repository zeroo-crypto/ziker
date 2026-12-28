"""
ZIKer — Passwords and permanent redaction (U3)
"""

import json
import time
from pathlib import Path
from typing import Dict, Iterator, List, Tuple

import pymupdf

from backend.app.core.exceptions import ToolExecutionError, VerificationError
from backend.app.core.temp_manager import TempFileManager
from backend.app.engine.base import ToolResult
from backend.app.engine.pdf.lock import one_at_a_time
from backend.app.engine.pdf.verifier import PDFVerifier

LONGEST_PASSWORD = 40  # limit of PyMuPDF
BLACK = (0, 0, 0)
Boxes = Dict[int, List[Tuple[float, float, float, float]]]


def parse_boxes(text: str) -> Boxes:
    """
    '{"1": [[0.1, 0.2, 0.5, 0.3]]}' as boxes per page. The numbers are parts of the page as the reader
    sees it: left, top, right, bottom. So they mean the same on the screen and in the document.
    """
    try:
        boxes = {int(page): [tuple(float(n) for n in box) for box in found] for page, found in json.loads(text).items()}
        valid = all(
            page > 0 and len(box) == 4 and 0 <= box[0] < box[2] <= 1 and 0 <= box[1] < box[3] <= 1
            for page, found in boxes.items() for box in found
        )
    except (ValueError, TypeError, AttributeError):
        valid = False
    if not valid:
        raise ToolExecutionError("The marked areas are invalid.", "AREAS_INVALID")
    boxes = {page: found for page, found in boxes.items() if found}
    if not boxes:
        raise ToolExecutionError("No area was marked.", "AREAS_MISSING")
    return boxes


def on_page(page: pymupdf.Page, box: Tuple[float, float, float, float]) -> pymupdf.Rect:
    """A box in the coordinates PyMuPDF writes with. Those ignore /Rotate, the reader does not (B18)."""
    width, height = page.rect.width, page.rect.height
    seen = pymupdf.Rect(box[0] * width, box[1] * height, box[2] * width, box[3] * height)
    return (seen * page.derotation_matrix).normalize()


def as_seen(page: pymupdf.Page, rect: pymupdf.Rect) -> List[float]:
    """The opposite of on_page."""
    seen = (pymupdf.Rect(rect) * page.rotation_matrix).normalize()
    width, height = page.rect.width, page.rect.height
    return [
        round(max(0.0, min(1.0, value)), 5)
        for value in (seen.x0 / width, seen.y0 / height, seen.x1 / width, seen.y1 / height)
    ]


def check_pages(numbers, total: int) -> None:
    for number in numbers:
        if not 1 <= number <= total:
            raise ToolExecutionError(f"Page {number} out of range [1, {total}].", "PAGE_OUT_OF_RANGE", page=number, total=total)


def _touch(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _core(char: dict) -> Tuple[float, float, float, float]:
    """
    The middle of a letter. The full boxes of letters in neighbouring lines overlap, so with those
    a redaction would also take letters from the line above and below.
    """
    x0, y0, x1, y1 = char["bbox"]
    side, top = (x1 - x0) * .2, (y1 - y0) * .3
    return x0 + side, y0 + top, x1 - side, y1 - top


def _hidden_runs(page: pymupdf.Page, rects: List[pymupdf.Rect]) -> Iterator[Tuple[str, pymupdf.Rect]]:
    """Text that lies in one of the rects, as (text, narrow strip through the middle of its letters)."""
    areas = [tuple(rect) for rect in rects]  # plain numbers: a page has thousands of letters
    for block in page.get_text("rawdict")["blocks"]:
        for line in block.get("lines", []):
            near = [area for area in areas if _touch(area, line["bbox"])]
            if not near:
                continue
            text, strip = "", None
            level = abs(line["dir"][1]) < .01
            for span in line["spans"]:
                for char in span["chars"]:
                    core = _core(char)
                    if any(_touch(core, area) for area in near):
                        if strip is not None and not level:  # slanted text: one strip for each letter
                            yield text, strip
                            text, strip = "", None
                        text += char["c"]
                        strip = pymupdf.Rect(core) if strip is None else strip | core
                    elif strip is not None:
                        yield text, strip
                        text, strip = "", None
            if strip is not None:
                yield text, strip


def _joined(rects: List[pymupdf.Rect]) -> List[pymupdf.Rect]:
    """Overlapping rects as one. PyMuPDF compares a shape only with the first rect that touches it."""
    result: List[pymupdf.Rect] = []
    for rect in rects:
        rect = pymupdf.Rect(rect)
        while True:
            near = [other for other in result if _touch(rect, other)]
            if not near:
                break
            result = [other for other in result if other not in near]
            for other in near:
                rect |= other
        result.append(rect)
    return result


class ProtectionEngine:
    def __init__(self):
        self.temp_manager = TempFileManager()

    @one_at_a_time
    def protect(self, file_path: Path, output_path: Path, password: str) -> ToolResult:
        """Encrypts with AES-256. Opening the result needs the password."""
        t0 = time.time()
        total = PDFVerifier.require_readable(file_path)
        if not password:
            raise ToolExecutionError("No password was given.", "PASSWORD_MISSING")
        if len(password) > LONGEST_PASSWORD:
            raise ToolExecutionError("The password is too long.", "PASSWORD_TOO_LONG", limit=LONGEST_PASSWORD)
        with self.temp_manager.atomic_write(output_path) as swap_out:
            with pymupdf.open(str(file_path)) as doc:
                doc.save(str(swap_out), garbage=3, deflate=True, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw=password, owner_pw=password)
            with pymupdf.open(str(swap_out), filetype="pdf") as doc:
                if not doc.needs_pass or doc.authenticate("") or not doc.authenticate(password) or len(doc) != total:
                    raise VerificationError("The result does not open with exactly this password.")
        return self._result("pdf_protect", output_path, t0)

    @one_at_a_time
    def unlock(self, file_path: Path, output_path: Path, password: str) -> ToolResult:
        """Removes the password. The user has to know it."""
        t0 = time.time()
        try:
            doc = pymupdf.open(str(file_path), filetype="pdf")
        except Exception as error:
            raise ToolExecutionError(f"'{file_path.name}' is unreadable.", "PDF_UNREADABLE", file=file_path.name) from error
        with doc, self.temp_manager.atomic_write(output_path) as swap_out:
            if not doc.needs_pass:
                raise ToolExecutionError(f"'{file_path.name}' has no password.", "NOT_LOCKED", file=file_path.name)
            if not password:
                raise ToolExecutionError("No password was given.", "PASSWORD_MISSING")
            if not doc.authenticate(password):
                raise ToolExecutionError("The password is wrong.", "PASSWORD_WRONG")
            total = len(doc)
            doc.save(str(swap_out), deflate=True, encryption=pymupdf.PDF_ENCRYPT_NONE)
            PDFVerifier.verify_page_count(swap_out, total)
        return self._result("pdf_unlock", output_path, t0)

    @one_at_a_time
    def find_text(self, file_path: Path, text: str) -> Dict[str, List[List[float]]]:
        """Where a text stands, as boxes per page (see parse_boxes)."""
        PDFVerifier.require_readable(file_path)
        found: Dict[str, List[List[float]]] = {}
        if not text.strip():
            raise ToolExecutionError("No text was given.", "TEXT_MISSING")
        with pymupdf.open(str(file_path)) as doc:
            for page in doc:
                boxes = []
                for rect in page.search_for(text.strip()):
                    # The box of a letter reaches into the neighbouring lines.
                    rect.y0, rect.y1 = rect.y0 + rect.height * .1, rect.y1 - rect.height * .06
                    boxes.append(as_seen(page, rect))
                if boxes:
                    found[str(page.number + 1)] = boxes
        return found

    @one_at_a_time
    def redact(self, file_path: Path, output_path: Path, boxes: Boxes) -> ToolResult:
        """
        Removes what lies under the boxes: text, also invisible text of OCR, pixels of images, drawings,
        form fields, and comments. Then it removes the places where the same content can hide.
        """
        t0 = time.time()
        total = PDFVerifier.require_readable(file_path)
        check_pages(boxes, total)
        with self.temp_manager.atomic_write(output_path) as swap_out:
            with pymupdf.open(str(file_path)) as doc:
                removed = set()
                for number, found in boxes.items():
                    page = doc[number - 1]
                    removed |= self._redact_page(page, [on_page(page, box) for box in found])
                self._clean_hidden_places(doc, {text for text in removed if len(text) > 2})
                doc.save(str(swap_out), garbage=4, clean=True, deflate=True)
            self._verify_redaction(swap_out, boxes, total)
        return self._result("pdf_redact", output_path, t0, areas=sum(map(len, boxes.values())))

    @staticmethod
    def _redact_page(page: pymupdf.Page, rects: List[pymupdf.Rect]) -> set:
        # Things that float above the page are not part of its content.
        for widget in list(page.widgets()):
            if any(widget.rect.intersects(rect) for rect in rects):
                page.delete_widget(widget)
        for annot in list(page.annots()):
            if annot.type[0] == pymupdf.PDF_ANNOT_REDACT or any(annot.rect.intersects(rect) for rect in rects):
                page.delete_annot(annot)
        for link in page.get_links():
            if any(link["from"].intersects(rect) for rect in rects):
                page.delete_link(link)

        removed = set()
        for _ in range(3):  # letters can lie on top of each other
            runs = list(_hidden_runs(page, rects))
            if not runs:
                break
            for text, strip in runs:
                removed.add(" ".join(text.split()).casefold())
                page.add_redact_annot(strip, fill=False, cross_out=False)
            page.apply_redactions(
                images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE, text=pymupdf.PDF_REDACT_TEXT_REMOVE
            )

        # Letters can also be drawn as shapes. A shape with curves or many lines goes as a whole when a box
        # touches it; a simple one, such as the border of a table, only when a box covers it.
        covered = {"graphics": pymupdf.PDF_REDACT_LINE_ART_REMOVE_IF_COVERED, "text": pymupdf.PDF_REDACT_TEXT_NONE}
        page_size = abs(page.rect)
        shapes = [
            # The engine counts the room that sharp corners of the outline could take.
            path["rect"] + tuple(side * (11 * (path["width"] or 0) + 1) for side in (-1, -1, 1, 1))
            for path in page.get_drawings()
            if (len(path["items"]) > 6 or any(item[0] == "c" for item in path["items"]))
            and abs(path["rect"]) < page_size / 2 and any(path["rect"].intersects(rect) for rect in rects)
        ]
        for shape in _joined(shapes):
            page.add_redact_annot(shape, fill=False, cross_out=False)
        if shapes:
            page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, **covered)
        for rect in rects:
            page.add_redact_annot(rect, fill=BLACK, cross_out=False)
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_PIXELS, **covered)
        return removed

    @staticmethod
    def _clean_hidden_places(doc: pymupdf.Document, removed: set) -> None:
        """Title and author, attachments, previews, reading order texts, and bookmarks with the same words."""
        doc.scrub(
            attached_files=True, embedded_files=True, metadata=True, xml_metadata=True, thumbnails=True,
            clean_pages=False, hidden_text=False, javascript=False, redactions=False, remove_links=False,
            reset_fields=False, reset_responses=False,
        )
        catalog = doc.pdf_catalog()
        for key in ("StructTreeRoot", "MarkInfo", "PieceInfo", "AcroForm/XFA"):
            if doc.xref_get_key(catalog, key)[0] != "null":
                doc.xref_set_key(catalog, key, "null")
        toc = doc.get_toc(simple=False)
        clean = [
            [level, "■■■" if any(text in " ".join(title.split()).casefold() for text in removed) else title, page, target]
            for level, title, page, target in toc
        ]
        if clean != toc:
            doc.set_toc(clean)

    @staticmethod
    def _verify_redaction(path: Path, boxes: Boxes, total: int) -> None:
        PDFVerifier.verify_page_count(path, total)
        with pymupdf.open(str(path), filetype="pdf") as doc:
            for number, found in boxes.items():
                page = doc[number - 1]
                if any(text.strip() for text, _ in _hidden_runs(page, [on_page(page, box) for box in found])):
                    raise VerificationError(f"Text is left under a redaction on page {number}.")

    @staticmethod
    def _result(tool: str, output_path: Path, started: float, **metrics) -> ToolResult:
        return ToolResult(
            success=True, tool_name=tool, output_path=str(output_path), verification_passed=True,
            metrics={"duration_ms": (time.time() - started) * 1000, **metrics},
        )


protection_engine = ProtectionEngine()
