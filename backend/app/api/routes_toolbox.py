"""
ZIKer — Direct Document Toolbox Endpoints
Provides direct iLovePDF-style operations running 100% locally.

The routes are plain functions, so FastAPI runs them in worker threads and the application keeps
answering while a document is processed (B14).
"""

import base64
import zipfile
from pathlib import Path
from typing import List, Optional

import pymupdf
from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from backend.app.core.exceptions import ToolExecutionError
from backend.app.core.file_types import IMAGES, OFFICE, PDF
from backend.app.core.uploads import UploadWorkspace, upload_job, workspace
from backend.app.engine.ocr.ocr_engine import ocr_engine
from backend.app.engine.office.office_converter import office_converter
from backend.app.engine.pdf.editing import editing_engine, parse_box, parse_pages
from backend.app.engine.pdf.lock import pdf_lock
from backend.app.engine.pdf.protection import parse_boxes, protection_engine
from backend.app.engine.pdf.pymupdf_engine import DEFAULT_NUMBER_FORMAT, pdf_engine
from backend.app.engine.pdf.to_excel import excel_exporter
from backend.app.engine.pdf.to_word import word_exporter
from backend.app.engine.pdf.verifier import PDFVerifier

router = APIRouter(prefix="/api/toolbox", tags=["Toolbox"])


OFFICE_MEDIA = "application/vnd.openxmlformats-officedocument."
MEDIA_TYPES = {
    ".pdf": "application/pdf", ".zip": "application/zip",
    ".docx": f"{OFFICE_MEDIA}wordprocessingml.document", ".xlsx": f"{OFFICE_MEDIA}spreadsheetml.sheet",
}


def page_list(text: str) -> List[int]:
    """'3, 1, 2' as numbers."""
    try:
        pages = [int(part) for part in text.split(",") if part.strip()]
    except ValueError:
        raise ToolExecutionError(f"Not a list of pages: {text}", "PAGES_NOT_NUMBERS", value=text)
    if not pages:
        raise ToolExecutionError("No page numbers were given.", "PAGES_MISSING")
    return pages


def range_list(text: str) -> List[tuple]:
    """'1-2, 5' as [(1, 2), (5, 5)]."""
    try:
        bounds = [[int(number) for number in part.split("-", 1)] for part in text.split(",") if part.strip()]
    except ValueError:
        raise ToolExecutionError(f"Not a list of page ranges: {text}", "PAGES_NOT_NUMBERS", value=text)
    return [(numbers[0], numbers[-1]) for numbers in bounds]


def download(work: UploadWorkspace, path: Path, filename: str, headers: Optional[dict] = None) -> FileResponse:
    """Sends a result, then deletes the temporary folder of the request."""
    return FileResponse(
        str(path),
        media_type=MEDIA_TYPES[path.suffix],
        filename=filename,
        headers=headers,
        background=BackgroundTask(work.cleanup),
    )


def zip_parts(work: UploadWorkspace, source, parts: List[str]) -> Path:
    zip_path = work.output(".zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for part in map(Path, parts):
            archive.write(part, arcname=source.part_name(part))
    return zip_path


@router.post("/merge")
def merge_files(files: List[UploadFile] = File(...)):
    """
    Merges uploaded PDF files in exact received order and returns merged PDF.
    """
    with upload_job("pdf_merge", len(files)) as (work, job):
        sources = [work.save(f, PDF).path for f in files]
        out_path = work.output(".pdf")
        job.result = pdf_engine.merge_pdfs(sources, out_path)
        return download(work, out_path, "merged_output.pdf")


@router.post("/compress")
def compress_file(file: UploadFile = File(...), quality: str = Form("medium")):
    """
    Compresses PDF using stream optimization and returns compressed PDF.
    """
    with upload_job("pdf_compress") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".pdf")
        job.result = pdf_engine.compress_pdf(src.path, out_path, quality=quality)
        return download(work, out_path, f"compressed_{src.name}", {
            "X-Bytes-Saved": str(job.result.metrics.get("bytes_saved", 0)),
            "X-Compression-Ratio": str(job.result.metrics.get("compression_ratio", 1.0)),
        })


@router.post("/rotate")
def rotate_file(file: UploadFile = File(...), degrees: int = Form(90)):
    """
    Rotates all pages of PDF by 90, 180, or 270 degrees.
    """
    with upload_job("pdf_rotate") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".pdf")
        job.result = pdf_engine.rotate_pages(src.path, out_path, degrees=degrees)
        return download(work, out_path, f"rotated_{src.name}")


@router.post("/watermark")
def watermark_file(
    file: UploadFile = File(...),
    text: str = Form(...),
    opacity: float = Form(0.3),
    font_size: float = Form(36.0)
):
    """
    Adds diagonal text watermark to PDF.
    """
    with upload_job("pdf_watermark") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".pdf")
        job.result = pdf_engine.add_watermark(src.path, out_path, text=text, opacity=opacity, font_size=font_size)
        return download(work, out_path, f"watermarked_{src.name}")


@router.post("/extract-text")
def extract_text_file(file: UploadFile = File(...)):
    """
    Extracts text layer from PDF.
    """
    with upload_job("pdf_extract_text") as (work, job):
        src = work.save(file, PDF)
        job.result = pdf_engine.extract_text(src.path)
        work.cleanup()
        return job.result.data


@router.post("/images-to-pdf")
def images_to_pdf_endpoint(files: List[UploadFile] = File(...)):
    """
    Combines uploaded images into a single PDF document.
    """
    with upload_job("images_to_pdf", len(files)) as (work, job):
        sources = [work.save(f, IMAGES).path for f in files]
        out_path = work.output(".pdf")
        job.result = pdf_engine.images_to_pdf(sources, out_path)
        return download(work, out_path, "images_combined.pdf")


@router.post("/inspect")
def inspect_pdf_endpoint(file: UploadFile = File(...)):
    """
    Inspects PDF attributes, page count, and renders a base64 thumbnail of page 1.
    Looking at a file is not an operation, so it is not written to the audit log.
    """
    with workspace() as work:
        src = work.save(file, PDF)
        answer = {
            "filename": src.name,
            "size_bytes": src.path.stat().st_size,
            "page_count": 0,
            "is_encrypted": False,
            "has_text_layer": False,
            "dimensions": None,
            "metadata": {},
            "thumbnail": None,
        }
        try:
            answer["page_count"] = PDFVerifier.require_readable(src.path)
            with pdf_lock, pymupdf.open(str(src.path)) as doc:
                page = doc[0]
                answer["metadata"] = doc.metadata or {}
                answer["dimensions"] = {"width": round(page.rect.width, 1), "height": round(page.rect.height, 1)}
                answer["has_text_layer"] = bool(page.get_text().strip())
                image = base64.b64encode(page.get_pixmap(dpi=72).tobytes("png")).decode("ascii")
                answer["thumbnail"] = f"data:image/png;base64,{image}"
        except ToolExecutionError as error:
            if error.code != "PDF_LOCKED":
                raise
            answer["is_encrypted"] = True
        work.cleanup()
        return answer


@router.post("/page-images")
def page_images_endpoint(file: UploadFile = File(...), first: int = Form(1), last: Optional[int] = Form(None), large: bool = Form(False)):
    """
    Small pictures of the pages first to last. The page asks for them piece by piece. large: one page, in detail.
    Like /inspect this only looks at a file, so it is not written to the audit log.
    """
    with workspace() as work:
        answer = pdf_engine.page_images(work.save(file, PDF).path, first, last, large)
        work.cleanup()
        return answer


@router.post("/split")
def split_pdf_endpoint(file: UploadFile = File(...), ranges: Optional[str] = Form(None)):
    """
    Splits PDF by ranges or per page. Returns a ZIP file containing the parts.
    ranges format: '1-2, 3-4' or empty for single pages.
    """
    with upload_job("pdf_split") as (work, job):
        src = work.save(file, PDF)
        job.result = pdf_engine.split_pdf(src.path, work.output(), ranges=range_list(ranges or "") or None)
        return download(work, zip_parts(work, src, job.result.output_paths), f"split_{src.stem}.zip")


@router.post("/reorder")
def reorder_pdf_endpoint(file: UploadFile = File(...), new_order: str = Form(...)):
    """
    Reorders pages of PDF. new_order is comma-separated 1-indexed pages (e.g. '3, 1, 2').
    """
    with upload_job("pdf_reorder") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".pdf")
        job.result = pdf_engine.reorder_pages(src.path, out_path, new_order=page_list(new_order))
        return download(work, out_path, f"reordered_{src.name}")


@router.post("/delete-pages")
def delete_pages_endpoint(file: UploadFile = File(...), pages: str = Form(...)):
    """
    Deletes pages from PDF. pages is comma-separated 1-indexed (e.g. '2, 4').
    """
    with upload_job("pdf_delete_pages") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".pdf")
        job.result = pdf_engine.delete_pages(src.path, out_path, pages_to_delete=page_list(pages))
        return download(work, out_path, f"modified_{src.name}")


@router.post("/extract-pages")
def extract_pages_endpoint(file: UploadFile = File(...), pages: str = Form(...)):
    """
    Extracts pages from PDF into a new PDF.
    """
    with upload_job("pdf_extract_pages") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".pdf")
        job.result = pdf_engine.extract_pages(src.path, out_path, pages_to_extract=page_list(pages))
        return download(work, out_path, f"extracted_{src.name}")


@router.post("/page-numbers")
def page_numbers_endpoint(file: UploadFile = File(...), format_str: str = Form(DEFAULT_NUMBER_FORMAT)):
    """
    Adds page numbers to PDF.
    """
    with upload_job("pdf_page_numbers") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".pdf")
        job.result = pdf_engine.add_page_numbers(src.path, out_path, format_str=format_str)
        return download(work, out_path, f"numbered_{src.name}")


@router.post("/metadata")
def metadata_endpoint(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    author: Optional[str] = Form(None),
    subject: Optional[str] = Form(None),
    keywords: Optional[str] = Form(None)
):
    """
    Updates PDF document metadata. A field that is not sent keeps its value.
    """
    with upload_job("pdf_metadata") as (work, job):
        src = work.save(file, PDF)
        fields = {"title": title, "author": author, "subject": subject, "keywords": keywords}
        out_path = work.output(".pdf")
        job.result = pdf_engine.manage_metadata(
            src.path, out_path, metadata={name: value for name, value in fields.items() if value is not None}
        )
        return download(work, out_path, f"updated_{src.name}")


@router.post("/protect")
def protect_endpoint(file: UploadFile = File(...), password: str = Form("")):
    """
    Encrypts a PDF, so that opening it needs the password.
    """
    with upload_job("pdf_protect") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".pdf")
        job.result = protection_engine.protect(src.path, out_path, password)
        return download(work, out_path, f"locked_{src.name}")


@router.post("/unlock")
def unlock_endpoint(file: UploadFile = File(...), password: str = Form("")):
    """
    Removes the password from a PDF. The user has to know it.
    """
    with upload_job("pdf_unlock") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".pdf")
        job.result = protection_engine.unlock(src.path, out_path, password)
        return download(work, out_path, f"unlocked_{src.name}")


@router.post("/find-text")
def find_text_endpoint(file: UploadFile = File(...), text: str = Form("")):
    """
    Where a text stands on the pages. Only looks at the file, so it is not written to the audit log.
    """
    with workspace() as work:
        pages = protection_engine.find_text(work.save(file, PDF).path, text)
        work.cleanup()
        return {"pages": pages, "count": sum(map(len, pages.values()))}


@router.post("/redact")
def redact_endpoint(file: UploadFile = File(...), areas: str = Form("")):
    """
    Removes the content under the marked areas for good. areas: see parse_boxes.
    """
    with upload_job("pdf_redact") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".pdf")
        job.result = protection_engine.redact(src.path, out_path, parse_boxes(areas))
        return download(work, out_path, f"redacted_{src.name}")


@router.post("/crop")
def crop_endpoint(file: UploadFile = File(...), box: str = Form(""), pages: str = Form("all")):
    """
    Shows only a part of the pages. box: see parse_box. pages: 'all' or one number.
    """
    with upload_job("pdf_crop") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".pdf")
        job.result = editing_engine.crop(src.path, out_path, parse_box(box), parse_pages(pages))
        return download(work, out_path, f"cropped_{src.name}")


@router.post("/sign")
def sign_endpoint(
    file: UploadFile = File(...), image: Optional[UploadFile] = File(None), box: str = Form(""), pages: str = Form("all")
):
    """
    Puts a picture of a signature on the pages. box: see parse_box. pages: 'all' or one number.
    """
    with upload_job("pdf_sign") as (work, job):
        src = work.save(file, PDF)
        if image is None:
            raise ToolExecutionError("No signature was given.", "SIGNATURE_MISSING")
        picture = work.save(image, IMAGES)
        out_path = work.output(".pdf")
        job.result = editing_engine.sign(src.path, out_path, picture.path, parse_box(box), parse_pages(pages))
        return download(work, out_path, f"signed_{src.name}")


@router.post("/form-fields")
def form_fields_endpoint(file: UploadFile = File(...)):
    """
    The fields of a form. Only looks at the file, so it is not written to the audit log.
    """
    with workspace() as work:
        fields = editing_engine.form_fields(work.save(file, PDF).path)
        work.cleanup()
        return {"fields": fields}


@router.post("/fill-form")
def fill_form_endpoint(file: UploadFile = File(...), values: str = Form("{}"), flatten: bool = Form(False)):
    """
    Fills in a form. values: see EditingEngine.fill_form.
    """
    with upload_job("pdf_fill_form") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".pdf")
        job.result = editing_engine.fill_form(src.path, out_path, values, flatten)
        return download(work, out_path, f"filled_{src.name}")


@router.post("/repair")
def repair_endpoint(file: UploadFile = File(...)):
    """
    Saves the pages of a damaged PDF in a new file.
    """
    with upload_job("pdf_repair") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".pdf")
        job.result = editing_engine.repair(src.path, out_path)
        return download(work, out_path, f"repaired_{src.name}", {
            "X-Pages-Recovered": str(job.result.metrics["pages"]),
            "X-Was-Damaged": str(job.result.metrics["was_damaged"]),
        })


@router.post("/to-word")
def to_word_endpoint(file: UploadFile = File(...)):
    """
    Writes the text, tables, and pictures of a PDF as a Word document.
    """
    with upload_job("pdf_to_word") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".docx")
        job.result = word_exporter.convert(src.path, out_path)
        return download(work, out_path, f"{src.stem}.docx", {
            "X-Scanned-Pages": str(job.result.metrics["scanned_pages"]), "X-Text-Kept": str(job.result.metrics["text_kept"]),
        })


@router.post("/to-excel")
def to_excel_endpoint(file: UploadFile = File(...), everything: bool = Form(False), numbers: str = Form("auto")):
    """
    Writes the tables of a PDF as an Excel workbook. everything: also the text outside the tables.
    numbers: how the document writes them, 'auto', 'comma' for 1.234,56 or 'point' for 1,234.56.
    """
    with upload_job("pdf_to_excel") as (work, job):
        src = work.save(file, PDF)
        out_path = work.output(".xlsx")
        job.result = excel_exporter.convert(src.path, out_path, everything, numbers)
        return download(work, out_path, f"{src.stem}.xlsx", {
            "X-Scanned-Pages": str(job.result.metrics["scanned_pages"]), "X-Tables": str(job.result.metrics["tables"]),
        })


@router.post("/pdf-to-images")
def pdf_to_images_endpoint(file: UploadFile = File(...), dpi: int = Form(150), fmt: str = Form("png")):
    """
    Renders PDF pages into images and returns them as a ZIP archive.
    """
    with upload_job("pdf_to_images") as (work, job):
        if fmt.lower() not in ("png", "jpg", "jpeg"):
            raise ToolExecutionError(f"Unsupported image format: {fmt}", "IMAGE_FORMAT")
        src = work.save(file, PDF)
        job.result = pdf_engine.pdf_to_images(src.path, work.output(), dpi=dpi, fmt=fmt)
        return download(work, zip_parts(work, src, job.result.output_paths), f"{src.stem}_images.zip")


@router.post("/ocr")
def ocr_endpoint(file: UploadFile = File(...), language: str = Form("eng+ind")):
    """
    Runs OCR on uploaded scanned PDF or image, outputting a searchable PDF.
    """
    with upload_job("ocr_document") as (work, job):
        src = work.save(file, PDF | IMAGES)
        out_path = work.output(".pdf")
        job.result = ocr_engine.make_searchable_pdf(src.path, out_path, language=language)
        return download(work, out_path, f"searchable_{src.stem}.pdf")


@router.post("/convert-office")
def convert_office_endpoint(file: UploadFile = File(...)):
    """
    Converts an Office document to PDF.
    """
    with upload_job("office_convert_to_pdf") as (work, job):
        src = work.save(file, OFFICE)
        job.result = office_converter.convert_to_pdf(src.path, work.output())
        return download(work, Path(job.result.output_path), f"{src.stem}.pdf")
