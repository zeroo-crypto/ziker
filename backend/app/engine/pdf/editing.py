"""
ZIKer — Cropping, signatures, forms, and repair (U4)
"""

import io
import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pymupdf
from PIL import Image

from backend.app.core.exceptions import ToolExecutionError, VerificationError
from backend.app.core.file_types import IMAGE_FORMATS
from backend.app.core.temp_manager import TempFileManager
from backend.app.engine.base import ToolResult
from backend.app.engine.pdf.lock import one_at_a_time
from backend.app.engine.pdf.protection import as_seen, check_pages, on_page, parse_boxes
from backend.app.engine.pdf.verifier import PDFVerifier

Box = Tuple[float, float, float, float]

READ_ONLY = 1
MULTILINE = pymupdf.PDF_TX_FIELD_IS_MULTILINE
KINDS = {
    pymupdf.PDF_WIDGET_TYPE_TEXT: "text",
    pymupdf.PDF_WIDGET_TYPE_CHECKBOX: "check",
    pymupdf.PDF_WIDGET_TYPE_RADIOBUTTON: "radio",
    pymupdf.PDF_WIDGET_TYPE_COMBOBOX: "choice",
    pymupdf.PDF_WIDGET_TYPE_LISTBOX: "choice",
}


def parse_box(text: str) -> Box:
    """One box, '[0.1, 0.2, 0.5, 0.3]', with the same meaning as in parse_boxes."""
    return parse_boxes(f'{{"1": [{text or "[]"}]}}')[1][0]


def parse_pages(text: str) -> Optional[int]:
    """'all' as None, or one page number."""
    if text == "all":
        return None
    try:
        return int(text)
    except ValueError:
        raise ToolExecutionError(f"Not a page: {text}", "PAGES_NOT_NUMBERS", value=text)


def _choices(widget: pymupdf.Widget) -> List[List[str]]:
    """Every choice as [value in the file, text for the reader]."""
    return [list(map(str, choice)) if isinstance(choice, (list, tuple)) else [str(choice)] * 2 for choice in widget.choice_values or []]


class EditingEngine:
    def __init__(self):
        self.temp_manager = TempFileManager()

    @one_at_a_time
    def crop(self, file_path: Path, output_path: Path, box: Box, only: Optional[int] = None) -> ToolResult:
        """Shows only the part inside the box, on every page or on one. The rest is hidden, not removed."""
        t0 = time.time()
        total = PDFVerifier.require_readable(file_path)
        check_pages([only] if only else [], total)
        with self.temp_manager.atomic_write(output_path) as swap_out:
            sizes = []
            with pymupdf.open(str(file_path)) as doc:
                for page in doc:
                    if only in (None, page.number + 1):
                        old = page.cropbox
                        page.set_cropbox(self._inside(page, on_page(page, box) + (old.x0, old.y0, old.x0, old.y0)))
                    sizes.append((page.rect.width, page.rect.height))
                doc.save(str(swap_out), deflate=True)
            PDFVerifier.verify_page_count(swap_out, total)
            with pymupdf.open(str(swap_out), filetype="pdf") as doc:
                if any(abs(page.rect.width - w) > 1 or abs(page.rect.height - h) > 1 for page, (w, h) in zip(doc, sizes)):
                    raise VerificationError("The pages did not get the chosen size.")
        return self._result("pdf_crop", output_path, t0)

    @one_at_a_time
    def sign(self, file_path: Path, output_path: Path, image_path: Path, box: Box, only: Optional[int] = None) -> ToolResult:
        """Puts a picture of a signature on one page or on all of them. This is not a certified signature."""
        t0 = time.time()
        total = PDFVerifier.require_readable(file_path)
        check_pages([only] if only else [], total)
        try:
            with Image.open(image_path, formats=IMAGE_FORMATS) as image:
                buffer = io.BytesIO()
                image.convert("RGBA").save(buffer, "PNG")
        except (OSError, ValueError, SyntaxError) as error:
            raise ToolExecutionError("The signature is unreadable.", "IMAGE_UNREADABLE", file=image_path.name) from error
        with self.temp_manager.atomic_write(output_path) as swap_out:
            with pymupdf.open(str(file_path)) as doc:
                xref, signed = 0, 0
                for page in doc:
                    if only in (None, page.number + 1):
                        # The picture is stored once, also when it stands on every page.
                        picture = {"xref": xref} if xref else {"stream": buffer.getvalue()}
                        page.wrap_contents()  # a transformation left open by the page must not move the picture
                        xref = page.insert_image(on_page(page, box), rotate=page.rotation, keep_proportion=True, **picture)
                        signed += 1
                doc.save(str(swap_out), deflate=True)
            PDFVerifier.verify_page_count(swap_out, total)
        return self._result("pdf_sign", output_path, t0, signed_pages=signed)

    @one_at_a_time
    def form_fields(self, file_path: Path) -> List[Dict[str, Any]]:
        """The fields a reader can fill in, with their place on the page (see parse_boxes)."""
        PDFVerifier.require_readable(file_path)
        fields = []
        with pymupdf.open(str(file_path)) as doc:
            for page in doc:
                for widget in page.widgets():
                    kind = KINDS.get(widget.field_type)
                    if not kind or widget.rect.is_empty or widget.field_flags & READ_ONLY:
                        continue
                    ticked = kind in ("check", "radio") and widget.field_value not in (None, False, "", "Off")
                    fields.append({
                        "id": str(widget.xref), "page": page.number + 1, "box": as_seen(page, widget.rect), "kind": kind,
                        "name": widget.field_name or "", "label": widget.field_label or widget.field_name or "Kolom",
                        "value": ticked if kind in ("check", "radio") else str(widget.field_value or ""),
                        "choices": _choices(widget), "multiline": bool(kind == "text" and widget.field_flags & MULTILINE),
                        "limit": widget.text_maxlen or 0,
                    })
        return fields

    @one_at_a_time
    def fill_form(self, file_path: Path, output_path: Path, values: str, flatten: bool = False) -> ToolResult:
        """values: '{"id from form_fields": text, or true for a ticked box}'. flatten: the answers become part of the page."""
        t0 = time.time()
        total = PDFVerifier.require_readable(file_path)
        try:
            answers = {int(key): value for key, value in json.loads(values or "{}").items()}
        except (ValueError, TypeError, AttributeError) as error:
            raise ToolExecutionError("The answers are invalid.", "FIELDS_INVALID") from error
        with self.temp_manager.atomic_write(output_path) as swap_out:
            with pymupdf.open(str(file_path)) as doc:
                # A field that is switched off goes first, so it cannot switch off another one of its group.
                order = sorted(answers, key=lambda xref: answers[xref] is not False)
                for wanted in order:
                    self._answer(doc, wanted, answers[wanted])
                catalog = doc.pdf_catalog()
                if doc.xref_get_key(catalog, "AcroForm/XFA")[0] != "null":  # a second copy of the answers, now outdated
                    doc.xref_set_key(catalog, "AcroForm/XFA", "null")
                if flatten:
                    doc.bake(annots=False, widgets=True)
                doc.save(str(swap_out), garbage=1, deflate=True)
            PDFVerifier.verify_page_count(swap_out, total)
            self._verify_answers(swap_out, answers, flatten)
        return self._result("pdf_fill_form", output_path, t0, fields=len(answers))

    @staticmethod
    def _answer(doc: pymupdf.Document, wanted: int, value: Any) -> None:
        for page in doc:
            for widget in page.widgets():
                if widget.xref != wanted:
                    continue
                if widget.field_type in (pymupdf.PDF_WIDGET_TYPE_CHECKBOX, pymupdf.PDF_WIDGET_TYPE_RADIOBUTTON):
                    if widget.field_type == pymupdf.PDF_WIDGET_TYPE_RADIOBUTTON and not value:
                        return  # choosing another one of the group switches it off
                    widget.field_value = widget.on_state() if value else "Off"
                else:
                    widget.field_value = str(value)[:widget.text_maxlen or None]
                widget.update()
                return
        raise ToolExecutionError("An answer belongs to no field.", "FIELDS_INVALID")

    @staticmethod
    def _verify_answers(path: Path, answers: Dict[int, Any], flatten: bool) -> None:
        with pymupdf.open(str(path), filetype="pdf") as doc:
            left = [widget for page in doc for widget in page.widgets()]
            if flatten and left:
                raise VerificationError("The form can still be changed.")
            texts = sorted(str(value) for value in answers.values() if isinstance(value, str) and value)
            if not flatten and len(texts) > len([widget for widget in left if widget.field_value]):
                raise VerificationError("An answer is missing from the form.")

    @one_at_a_time
    def repair(self, file_path: Path, output_path: Path) -> ToolResult:
        """Reads what is left of a damaged PDF and writes it as a new, complete file."""
        t0 = time.time()
        data = file_path.read_bytes()
        doc = self._open_damaged(data)
        if doc is None:
            raise ToolExecutionError(f"Nothing can be recovered from '{file_path.name}'.", "REPAIR_FAILED", file=file_path.name)
        with doc, self.temp_manager.atomic_write(output_path) as swap_out:
            if doc.needs_pass:
                raise ToolExecutionError(f"'{file_path.name}' is locked.", "PDF_LOCKED", file=file_path.name)
            total, damaged = len(doc), bool(doc.is_repaired)
            for options in ({"clean": True}, {}):  # cleaning reads every page, which can fail on a broken one
                try:
                    doc.save(str(swap_out), garbage=3, deflate=True, **options)
                    PDFVerifier.verify_page_count(swap_out, total)
                    break
                except (VerificationError, RuntimeError, ValueError):
                    if not options:
                        raise ToolExecutionError(f"'{file_path.name}' cannot be written again.", "REPAIR_FAILED", file=file_path.name)
        return self._result("pdf_repair", output_path, t0, pages=total, was_damaged=int(damaged))

    @staticmethod
    def _open_damaged(data: bytes) -> Optional[pymupdf.Document]:
        start = data.find(b"%PDF-")
        attempts = [data] if start == 0 else [data[max(start, 0):], b"%PDF-1.7\n" + data]
        # A download that stopped early misses the list of pages at its end. The pages before it can still be used.
        pages = [int(number) for number in re.findall(rb"(\d+)\s+0\s+obj\b(?:(?!endobj).){0,2000}?/Type\s*/Page\b(?!s)", data, re.S)]
        if pages:
            root = max(int(number) for number in re.findall(rb"(\d+)\s+0\s+obj\b", data)) + 1
            kids = " ".join(f"{number} 0 R" for number in dict.fromkeys(pages))
            count = len(dict.fromkeys(pages))
            attempts.append(data[max(start, 0):] + (
                f"\nendstream\nendobj\n{root} 0 obj\n<</Type/Pages/Count {count}/MediaBox[0 0 595 842]/Kids[{kids}]>>\nendobj\n"
                f"{root + 1} 0 obj\n<</Type/Catalog/Pages {root} 0 R>>\nendobj\ntrailer\n<</Root {root + 1} 0 R/Size {root + 2}>>\n%%EOF\n"
            ).encode())
        for attempt in attempts:
            try:
                doc = pymupdf.open(stream=attempt, filetype="pdf")
                if doc.needs_pass or (len(doc) > 0 and doc[0].rect):
                    return doc
            except Exception:  # not readable this way
                continue
        return None

    @staticmethod
    def _inside(page: pymupdf.Page, rect: pymupdf.Rect) -> pymupdf.Rect:
        """Rounding can put the box a hair outside the sheet, which PyMuPDF refuses."""
        media = page.mediabox
        return pymupdf.Rect(max(rect.x0, media.x0), max(rect.y0, 0), min(rect.x1, media.x1), min(rect.y1, media.height))

    @staticmethod
    def _result(tool: str, output_path: Path, started: float, **metrics) -> ToolResult:
        return ToolResult(
            success=True, tool_name=tool, output_path=str(output_path), verification_passed=True,
            metrics={"duration_ms": (time.time() - started) * 1000, **metrics},
        )


editing_engine = EditingEngine()
