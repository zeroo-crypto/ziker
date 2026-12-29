"""
ZIKer — Deterministic PyMuPDF Engine Implementation
"""

import base64
import glob
import io
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import pymupdf
from PIL import Image

from backend.app.core.exceptions import ToolExecutionError, VerificationError
from backend.app.core.file_types import IMAGE_FORMATS
from backend.app.core.path_sanitizer import PathSanitizer
from backend.app.core.temp_manager import TempFileManager
from backend.app.engine.base import ActionClass, BaseDocumentTool, ToolResult
from backend.app.engine.pdf.lock import one_at_a_time, pdf_lock
from backend.app.engine.pdf.verifier import PDFVerifier

DEFAULT_NUMBER_FORMAT = "Halaman {page} dari {total}"
DEFAULT_WATERMARK = "RAHASIA"
PAGES_AT_ONCE = 24  # small pictures in one answer, so a 1.000 page document is read piece by piece
PICTURE_SIZE = 240  # longest side in pixels
LARGE_PICTURE = 1500  # for a page that fills the panel


def stamp(page: pymupdf.Page, center: pymupdf.Point, text: str, turn: float = 0, **style) -> None:
    """
    Writes text around a point of the page as the reader sees it. turn: degrees counterclockwise.
    Scanners often store a page on its side and turn it with /Rotate, so the stamp is turned back (B18).
    """
    middle = center * page.derotation_matrix
    half = pymupdf.get_text_length(text, fontsize=style["fontsize"]) / 2
    start = middle + pymupdf.Point(-half, style["fontsize"] * .36)  # half the height of a capital letter
    page.insert_text(start, text, morph=(middle, pymupdf.Matrix(turn + page.rotation)), **style)


class PyMuPDFEngine:
    """
    High-performance deterministic PDF engine powered by PyMuPDF (fitz).
    """

    def __init__(self, temp_manager: Optional[TempFileManager] = None):
        self.temp_manager = temp_manager or TempFileManager()

    @staticmethod
    def _free_stem(folder: Path, stem: str, ending: str) -> str:
        """A name for a set of files in one folder, so that the set replaces nothing and stays together."""
        candidate, number = stem, 2
        while any(folder.glob(f"{glob.escape(candidate + ending)}*")):
            candidate = f"{stem}_{number}"
            number += 1
        return candidate

    @one_at_a_time
    def merge_pdfs(self, file_paths: List[Path], output_path: Path) -> ToolResult:
        """
        Merges multiple PDFs in exact listed order.
        """
        t0 = time.time()
        if not file_paths or len(file_paths) < 2:
            raise ToolExecutionError("At least 2 PDF files are required for merging.", "FILES_TOO_FEW")

        # Pre-flight check
        for p in file_paths:
            PDFVerifier.require_readable(p)

        with self.temp_manager.atomic_write(output_path) as swap_out:
            merged_doc = pymupdf.open()
            for p in file_paths:
                sub_doc = pymupdf.open(str(p))
                merged_doc.insert_pdf(sub_doc)
                sub_doc.close()

            merged_doc.save(str(swap_out), deflate=True)
            merged_doc.close()
            PDFVerifier.verify_merge(file_paths, swap_out)

        duration_ms = (time.time() - t0) * 1000

        return ToolResult(
            success=True,
            tool_name="pdf_merge",
            output_path=str(output_path),
            verification_passed=True,
            metrics={"duration_ms": duration_ms, "input_files": len(file_paths)}
        )

    @one_at_a_time
    def split_pdf(
        self,
        file_path: Path,
        output_dir: Path,
        ranges: Optional[List[Tuple[int, int]]] = None
    ) -> ToolResult:
        """
        Splits a PDF by page ranges or into individual pages if ranges is None.
        Ranges are 1-indexed inclusive tuples: [(1, 3), (4, 5)].
        """
        t0 = time.time()
        total_pages = PDFVerifier.require_readable(file_path)

        output_dir.mkdir(parents=True, exist_ok=True)
        doc = pymupdf.open(str(file_path))
        output_paths: List[str] = []

        try:
            if not ranges:
                # Split every single page
                ranges = [(i + 1, i + 1) for i in range(total_pages)]

            stem = self._free_stem(output_dir, file_path.stem, "_part")
            for idx, (start_page, end_page) in enumerate(ranges, start=1):
                if start_page < 1 or end_page > total_pages or start_page > end_page:
                    raise ToolExecutionError(
                        f"Invalid split range ({start_page}, {end_page}) for {total_pages}-page document.",
                        "RANGE_INVALID", start=start_page, end=end_page, total=total_pages
                    )

                out_file = output_dir / f"{stem}_part{idx}_p{start_page}-{end_page}.pdf"
                with self.temp_manager.atomic_write(out_file) as swap_out:
                    part_doc = pymupdf.open()
                    part_doc.insert_pdf(doc, from_page=start_page - 1, to_page=end_page - 1)
                    part_doc.save(str(swap_out), deflate=True)
                    part_doc.close()
                    PDFVerifier.verify_page_count(swap_out, end_page - start_page + 1)
                output_paths.append(str(out_file))

        finally:
            doc.close()

        duration_ms = (time.time() - t0) * 1000
        return ToolResult(
            success=True,
            tool_name="pdf_split",
            output_paths=output_paths,
            verification_passed=True,
            metrics={"duration_ms": duration_ms, "parts_created": len(output_paths)}
        )

    @one_at_a_time
    def compress_pdf(
        self,
        file_path: Path,
        output_path: Path,
        quality: str = "medium"
    ) -> ToolResult:
        """
        Compresses a PDF using stream optimization, font dedup, and image recompression.
        If compressed size is greater than original, preserves original and alerts.
        """
        t0 = time.time()
        total_pages = PDFVerifier.require_readable(file_path)

        doc = pymupdf.open(str(file_path))
        with self.temp_manager.atomic_write(output_path) as swap_out:
            # PyMuPDF garbage collection levels: 3 is aggressive compact & unused objects removal
            doc.save(
                str(swap_out),
                garbage=3,
                deflate=True,
                deflate_images=True,
                deflate_fonts=True,
                clean=True
            )
            doc.close()
            verified, metrics = PDFVerifier.verify_compress(file_path, swap_out)

            # If compression actually inflated the size, keep the original bytes
            if metrics["bytes_saved"] < 0:
                shutil.copyfile(file_path, swap_out)
                metrics["bytes_saved"] = 0.0
                metrics["compression_ratio"] = 1.0
                metrics["note"] = "Original was already optimal; preserved original."

        duration_ms = (time.time() - t0) * 1000
        return ToolResult(
            success=True,
            tool_name="pdf_compress",
            output_path=str(output_path),
            verification_passed=verified,
            metrics={"duration_ms": duration_ms, **metrics}
        )

    @one_at_a_time
    def rotate_pages(
        self,
        file_path: Path,
        output_path: Path,
        degrees: int = 90,
        pages: Optional[List[int]] = None
    ) -> ToolResult:
        """
        Rotates specified pages (1-indexed) or all pages by 90, 180, or 270 degrees.
        """
        t0 = time.time()
        total_pages = PDFVerifier.require_readable(file_path)

        if degrees not in (90, 180, 270, -90, -180, -270):
            raise ToolExecutionError(f"Invalid rotation angle: {degrees}.", "ANGLE_INVALID", degrees=degrees)

        target_pages = set(pages) if pages else set(range(1, total_pages + 1))

        doc = pymupdf.open(str(file_path))
        for pno in range(total_pages):
            if (pno + 1) in target_pages:
                page = doc[pno]
                page.set_rotation((page.rotation + degrees) % 360)

        with self.temp_manager.atomic_write(output_path) as swap_out:
            doc.save(str(swap_out), deflate=True)
            doc.close()
            PDFVerifier.verify_page_count(swap_out, total_pages)

        duration_ms = (time.time() - t0) * 1000

        return ToolResult(
            success=True,
            tool_name="pdf_rotate",
            output_path=str(output_path),
            verification_passed=True,
            metrics={"duration_ms": duration_ms, "rotated_pages": len(target_pages)}
        )

    @one_at_a_time
    def reorder_pages(
        self,
        file_path: Path,
        output_path: Path,
        new_order: List[int]
    ) -> ToolResult:
        """
        Reorders pages according to 1-indexed list of page numbers.
        """
        t0 = time.time()
        total_pages = PDFVerifier.require_readable(file_path)

        if len(new_order) != total_pages or set(new_order) != set(range(1, total_pages + 1)):
            raise ToolExecutionError(
                f"New page order must be a complete permutation of 1 to {total_pages}.",
                "ORDER_INCOMPLETE", total=total_pages
            )

        doc = pymupdf.open(str(file_path))
        # fitz select takes 0-indexed page list
        zero_indexed_order = [p - 1 for p in new_order]
        doc.select(zero_indexed_order)

        with self.temp_manager.atomic_write(output_path) as swap_out:
            doc.save(str(swap_out), deflate=True)
            doc.close()
            PDFVerifier.verify_page_count(swap_out, total_pages)

        duration_ms = (time.time() - t0) * 1000

        return ToolResult(
            success=True,
            tool_name="pdf_reorder",
            output_path=str(output_path),
            verification_passed=True,
            metrics={"duration_ms": duration_ms}
        )

    @one_at_a_time
    def delete_pages(
        self,
        file_path: Path,
        output_path: Path,
        pages_to_delete: List[int]
    ) -> ToolResult:
        """
        Deletes specified 1-indexed pages from document.
        """
        t0 = time.time()
        total_pages = PDFVerifier.require_readable(file_path)

        del_set = set(pages_to_delete)
        if not del_set:
            raise ToolExecutionError("No pages specified for deletion.", "PAGES_MISSING")

        for p in del_set:
            if p < 1 or p > total_pages:
                raise ToolExecutionError(
                    f"Page {p} out of range [1, {total_pages}].", "PAGE_OUT_OF_RANGE", page=p, total=total_pages
                )

        if len(del_set) >= total_pages:
            raise ToolExecutionError(
                f"Cannot delete all {total_pages} pages from document.", "PAGES_ALL_DELETED", total=total_pages
            )

        keep_pages = [p - 1 for p in range(1, total_pages + 1) if p not in del_set]
        expected_count = len(keep_pages)

        doc = pymupdf.open(str(file_path))
        doc.select(keep_pages)

        with self.temp_manager.atomic_write(output_path) as swap_out:
            doc.save(str(swap_out), deflate=True)
            doc.close()
            PDFVerifier.verify_page_count(swap_out, expected_count)

        duration_ms = (time.time() - t0) * 1000

        return ToolResult(
            success=True,
            tool_name="pdf_delete_pages",
            output_path=str(output_path),
            verification_passed=True,
            metrics={"duration_ms": duration_ms, "remaining_pages": expected_count}
        )

    @one_at_a_time
    def extract_pages(
        self,
        file_path: Path,
        output_path: Path,
        pages_to_extract: List[int]
    ) -> ToolResult:
        """
        Extracts specific 1-indexed pages into a new PDF.
        """
        t0 = time.time()
        total_pages = PDFVerifier.require_readable(file_path)

        if not pages_to_extract:
            raise ToolExecutionError("No pages specified for extraction.", "PAGES_MISSING")

        for p in pages_to_extract:
            if p < 1 or p > total_pages:
                raise ToolExecutionError(
                    f"Page {p} out of range [1, {total_pages}].", "PAGE_OUT_OF_RANGE", page=p, total=total_pages
                )

        doc = pymupdf.open(str(file_path))
        extract_indices = [p - 1 for p in pages_to_extract]
        doc.select(extract_indices)

        with self.temp_manager.atomic_write(output_path) as swap_out:
            doc.save(str(swap_out), deflate=True)
            doc.close()
            PDFVerifier.verify_page_count(swap_out, len(pages_to_extract))

        duration_ms = (time.time() - t0) * 1000

        return ToolResult(
            success=True,
            tool_name="pdf_extract_pages",
            output_path=str(output_path),
            verification_passed=True,
            metrics={"duration_ms": duration_ms, "extracted_count": len(pages_to_extract)}
        )

    @one_at_a_time
    def add_watermark(
        self,
        file_path: Path,
        output_path: Path,
        text: str,
        opacity: float = 0.3,
        font_size: float = 36.0
    ) -> ToolResult:
        """
        Adds a diagonal semi-transparent text watermark across all pages.
        """
        t0 = time.time()
        total_pages = PDFVerifier.require_readable(file_path)

        doc = pymupdf.open(str(file_path))
        for page in doc:
            middle = pymupdf.Point(page.rect.width / 2, page.rect.height / 2)
            stamp(page, middle, text, turn=45, fontsize=font_size, color=(0.5, 0.5, 0.5), fill_opacity=opacity)

        with self.temp_manager.atomic_write(output_path) as swap_out:
            doc.save(str(swap_out), deflate=True)
            doc.close()
            PDFVerifier.verify_page_count(swap_out, total_pages)

        duration_ms = (time.time() - t0) * 1000

        return ToolResult(
            success=True,
            tool_name="pdf_watermark",
            output_path=str(output_path),
            verification_passed=True,
            metrics={"duration_ms": duration_ms}
        )

    @one_at_a_time
    def add_page_numbers(
        self,
        file_path: Path,
        output_path: Path,
        format_str: str = DEFAULT_NUMBER_FORMAT
    ) -> ToolResult:
        """
        Adds bottom-centered page numbers across all pages.
        """
        t0 = time.time()
        total_pages = PDFVerifier.require_readable(file_path)

        try:
            labels = [format_str.format(page=number, total=total_pages) for number in range(1, total_pages + 1)]
        except (KeyError, IndexError, ValueError, AttributeError):
            raise ToolExecutionError(f"Unknown number format: {format_str}", "NUMBER_FORMAT", value=format_str)

        doc = pymupdf.open(str(file_path))
        for page, text in zip(doc, labels):
            stamp(page, pymupdf.Point(page.rect.width / 2, page.rect.height - 28.6), text, fontsize=10, color=(0.2, 0.2, 0.2))

        with self.temp_manager.atomic_write(output_path) as swap_out:
            doc.save(str(swap_out), deflate=True)
            doc.close()
            PDFVerifier.verify_page_count(swap_out, total_pages)

        duration_ms = (time.time() - t0) * 1000

        return ToolResult(
            success=True,
            tool_name="pdf_page_numbers",
            output_path=str(output_path),
            verification_passed=True,
            metrics={"duration_ms": duration_ms}
        )

    @one_at_a_time
    def manage_metadata(
        self,
        file_path: Path,
        output_path: Path,
        metadata: Dict[str, str]
    ) -> ToolResult:
        """
        Updates document metadata fields (title, author, subject, keywords).
        """
        t0 = time.time()
        total_pages = PDFVerifier.require_readable(file_path)

        doc = pymupdf.open(str(file_path))
        current_meta = doc.metadata or {}
        current_meta.update(metadata)
        doc.set_metadata(current_meta)

        with self.temp_manager.atomic_write(output_path) as swap_out:
            doc.save(str(swap_out), deflate=True)
            doc.close()
            PDFVerifier.verify_page_count(swap_out, total_pages)

        duration_ms = (time.time() - t0) * 1000

        return ToolResult(
            success=True,
            tool_name="pdf_metadata",
            output_path=str(output_path),
            verification_passed=True,
            metrics={"duration_ms": duration_ms}
        )

    def page_images(self, file_path: Path, first: int = 1, last: Optional[int] = None, large: bool = False) -> Dict[str, Any]:
        """
        Small pictures of the pages first to last, at most PAGES_AT_ONCE. large: one page, in detail.
        The lock is released between pages, so other work does not wait for all of them.
        """
        with pdf_lock:
            total = PDFVerifier.require_readable(file_path)
            if not 1 <= first <= total:
                raise ToolExecutionError(f"Page {first} out of range [1, {total}].", "PAGE_OUT_OF_RANGE", page=first, total=total)
            doc = pymupdf.open(str(file_path))
        last = min(total, first + PAGES_AT_ONCE - 1, first if last is None or large else last)
        try:
            pages = [self._picture(doc, number, LARGE_PICTURE if large else PICTURE_SIZE) for number in range(first, last + 1)]
        finally:
            with pdf_lock:
                doc.close()
        return {"page_count": total, "pages": pages}

    @staticmethod
    @one_at_a_time
    def _picture(doc: pymupdf.Document, number: int, size: int) -> Dict[str, Any]:
        answer = {"page": number, "width": 0, "height": 0, "image": None}
        try:
            page = doc[number - 1]
            answer["width"], answer["height"] = round(page.rect.width, 1), round(page.rect.height, 1)
            zoom = size / max(page.rect.width, page.rect.height)
            pixels = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
            answer["image"] = "data:image/jpeg;base64," + base64.b64encode(pixels.tobytes("jpeg", jpg_quality=82)).decode("ascii")
        except Exception:  # one broken page must not hide the others; it keeps its number
            pass
        return answer

    @one_at_a_time
    def pdf_to_images(
        self,
        file_path: Path,
        output_dir: Path,
        dpi: int = 150,
        fmt: str = "png"
    ) -> ToolResult:
        """
        Renders every page of a PDF into high-quality images.
        """
        t0 = time.time()
        total_pages = PDFVerifier.require_readable(file_path)

        output_dir.mkdir(parents=True, exist_ok=True)
        doc = pymupdf.open(str(file_path))
        image_paths: List[str] = []
        stem = self._free_stem(output_dir, file_path.stem, "_page_")

        # Calculate matrix zoom from DPI (72 dpi is 1.0)
        zoom = dpi / 72.0
        matrix = pymupdf.Matrix(zoom, zoom)

        try:
            for idx, page in enumerate(doc, start=1):
                pix = page.get_pixmap(matrix=matrix, alpha=False)
                out_img = output_dir / f"{stem}_page_{idx}.{fmt.lower()}"
                pix.save(str(out_img))
                image_paths.append(str(out_img))
        finally:
            doc.close()

        if len(image_paths) != total_pages:
            raise VerificationError(
                f"Image extraction count mismatch: expected {total_pages}, generated {len(image_paths)}."
            )

        duration_ms = (time.time() - t0) * 1000
        return ToolResult(
            success=True,
            tool_name="pdf_to_images",
            output_paths=image_paths,
            verification_passed=True,
            metrics={"duration_ms": duration_ms, "images_rendered": len(image_paths)}
        )

    @one_at_a_time
    def images_to_pdf(
        self,
        image_paths: List[Path],
        output_path: Path
    ) -> ToolResult:
        """
        Combines a list of image files into a single unified PDF.
        """
        t0 = time.time()
        if not image_paths:
            raise ToolExecutionError("At least one image is required to build a PDF.", "FILE_MISSING")

        for img_path in image_paths:
            if not img_path.exists():
                raise ToolExecutionError(f"Image '{img_path.name}' does not exist.", "FILE_MISSING", file=img_path.name)

        with self.temp_manager.atomic_write(output_path) as swap_out:
            pdf_doc = pymupdf.open()
            for img_path in image_paths:
                # Open with PIL to read dimensions and convert any format (including WebP) to clean image stream
                try:
                    with Image.open(img_path, formats=IMAGE_FORMATS) as pil_img:
                        # Convert palette or exotic modes to RGB / RGBA
                        if pil_img.mode not in ("RGB", "RGBA"):
                            pil_img = pil_img.convert("RGB")
                        width, height = pil_img.size
                        img_buffer = io.BytesIO()
                        pil_img.save(img_buffer, format="PNG")
                        img_bytes = img_buffer.getvalue()
                except (OSError, ValueError, SyntaxError) as error:
                    raise ToolExecutionError(
                        f"Image '{img_path.name}' is unreadable.", "IMAGE_UNREADABLE", file=img_path.name
                    ) from error

                rect = pymupdf.Rect(0, 0, width, height)
                page = pdf_doc.new_page(width=width, height=height)
                page.insert_image(rect, stream=img_bytes)

            pdf_doc.save(str(swap_out), deflate=True)
            pdf_doc.close()
            PDFVerifier.verify_page_count(swap_out, len(image_paths))

        duration_ms = (time.time() - t0) * 1000

        return ToolResult(
            success=True,
            tool_name="images_to_pdf",
            output_path=str(output_path),
            verification_passed=True,
            metrics={"duration_ms": duration_ms, "pages_created": len(image_paths)}
        )

    @one_at_a_time
    def extract_text(self, file_path: Path) -> ToolResult:
        """
        Extracts clean plain text from native PDF text layer.
        """
        t0 = time.time()
        total_pages = PDFVerifier.require_readable(file_path)

        doc = pymupdf.open(str(file_path))
        extracted_pages: List[str] = []
        try:
            for page in doc:
                extracted_pages.append(page.get_text("text"))
        finally:
            doc.close()

        full_text = "\n--- PAGE BREAK ---\n".join(extracted_pages)
        duration_ms = (time.time() - t0) * 1000

        return ToolResult(
            success=True,
            tool_name="pdf_extract_text",
            data={"text": full_text, "char_count": len(full_text), "page_count": total_pages},
            verification_passed=True,
            metrics={"duration_ms": duration_ms}
        )

pdf_engine = PyMuPDFEngine()
