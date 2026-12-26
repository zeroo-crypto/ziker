"""
ZEROo Local Document Agent — Direct Document Toolbox Endpoints
Provides direct iLovePDF-style operations running 100% locally.
"""

import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

from backend.app.core.config import settings
from backend.app.core.exceptions import ToolExecutionError, VerificationError
from backend.app.core.temp_manager import TempFileManager
from backend.app.engine.ocr.ocr_engine import ocr_engine
from backend.app.engine.office.office_converter import office_converter
from backend.app.engine.pdf.pymupdf_engine import pdf_engine

router = APIRouter(prefix="/api/toolbox", tags=["Toolbox"])

@router.post("/merge")
async def merge_files(files: List[UploadFile] = File(...)):
    """
    Merges uploaded PDF files in exact received order and returns merged PDF.
    """
    if len(files) < 2:
        raise HTTPException(status_code=400, detail="At least 2 PDF files are required.")

    mgr = TempFileManager()
    saved_paths: List[Path] = []
    try:
        for f in files:
            p = mgr.temp_dir / f.filename
            with open(p, "wb") as dst:
                shutil.copyfileobj(f.file, dst)
            saved_paths.append(p)

        out_path = mgr.temp_dir / "merged_output.pdf"
        res = pdf_engine.merge_pdfs(saved_paths, out_path)

        if not res.success:
            raise HTTPException(status_code=500, detail="Merge operation failed.")

        return FileResponse(
            str(out_path),
            media_type="application/pdf",
            filename="merged_output.pdf",
            background=BackgroundTask(mgr.cleanup)
        )
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/compress")
async def compress_file(file: UploadFile = File(...), quality: str = Form("medium")):
    """
    Compresses PDF using stream optimization and returns compressed PDF.
    """
    mgr = TempFileManager()
    try:
        src = mgr.temp_dir / file.filename
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        out_path = mgr.temp_dir / f"compressed_{file.filename}"
        res = pdf_engine.compress_pdf(src, out_path, quality=quality)

        return FileResponse(
            str(out_path),
            media_type="application/pdf",
            filename=f"compressed_{file.filename}",
            headers={
                "X-Bytes-Saved": str(res.metrics.get("bytes_saved", 0)),
                "X-Compression-Ratio": str(res.metrics.get("compression_ratio", 1.0))
            },
            background=BackgroundTask(mgr.cleanup)
        )
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/rotate")
async def rotate_file(file: UploadFile = File(...), degrees: int = Form(90)):
    """
    Rotates all pages of PDF by 90, 180, or 270 degrees.
    """
    mgr = TempFileManager()
    try:
        src = mgr.temp_dir / file.filename
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        out_path = mgr.temp_dir / f"rotated_{file.filename}"
        pdf_engine.rotate_pages(src, out_path, degrees=degrees)

        return FileResponse(
            str(out_path),
            media_type="application/pdf",
            filename=f"rotated_{file.filename}",
            background=BackgroundTask(mgr.cleanup)
        )
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/watermark")
async def watermark_file(
    file: UploadFile = File(...),
    text: str = Form(...),
    opacity: float = Form(0.3),
    font_size: float = Form(36.0)
):
    """
    Adds diagonal text watermark to PDF.
    """
    mgr = TempFileManager()
    try:
        src = mgr.temp_dir / file.filename
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        out_path = mgr.temp_dir / f"watermarked_{file.filename}"
        pdf_engine.add_watermark(src, out_path, text=text, opacity=opacity, font_size=font_size)

        return FileResponse(
            str(out_path),
            media_type="application/pdf",
            filename=f"watermarked_{file.filename}",
            background=BackgroundTask(mgr.cleanup)
        )
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/extract-text")
async def extract_text_file(file: UploadFile = File(...)):
    """
    Extracts text layer from PDF.
    """
    mgr = TempFileManager()
    try:
        src = mgr.temp_dir / file.filename
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        res = pdf_engine.extract_text(src)
        mgr.cleanup()
        return res.data
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/images-to-pdf")
async def images_to_pdf_endpoint(files: List[UploadFile] = File(...)):
    """
    Combines uploaded images into a single PDF document.
    """
    if not files:
        raise HTTPException(status_code=400, detail="At least one image is required.")

    mgr = TempFileManager()
    saved_images: List[Path] = []
    try:
        for f in files:
            p = mgr.temp_dir / f.filename
            with open(p, "wb") as dst:
                shutil.copyfileobj(f.file, dst)
            saved_images.append(p)

        out_pdf = mgr.temp_dir / "images_combined.pdf"
        pdf_engine.images_to_pdf(saved_images, out_pdf)

        return FileResponse(
            str(out_pdf),
            media_type="application/pdf",
            filename="images_combined.pdf",
            background=BackgroundTask(mgr.cleanup)
        )
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/inspect")
async def inspect_pdf_endpoint(file: UploadFile = File(...)):
    """
    Inspects PDF attributes, page count, and renders a base64 thumbnail of page 1.
    """
    import base64
    import pymupdf
    mgr = TempFileManager()
    try:
        src = mgr.temp_dir / file.filename
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        doc = pymupdf.open(str(src))
        page_count = len(doc)
        meta = doc.metadata or {}
        is_encrypted = doc.is_encrypted

        # Render first page as thumbnail
        thumb_b64 = None
        first_page_dim = None
        has_text = False
        if page_count > 0 and not is_encrypted:
            page = doc[0]
            first_page_dim = {"width": round(page.rect.width, 1), "height": round(page.rect.height, 1)}
            text_snippet = page.get_text()[:200].strip()
            has_text = len(text_snippet) > 0
            
            # 72 DPI thumbnail
            pix = page.get_pixmap(dpi=72)
            thumb_bytes = pix.tobytes("png")
            thumb_b64 = f"data:image/png;base64,{base64.b64encode(thumb_bytes).decode('utf-8')}"

        doc.close()
        mgr.cleanup()

        return {
            "filename": file.filename,
            "size_bytes": src.stat().st_size if src.exists() else 0,
            "page_count": page_count,
            "is_encrypted": is_encrypted,
            "has_text_layer": has_text,
            "dimensions": first_page_dim,
            "metadata": meta,
            "thumbnail": thumb_b64
        }
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/split")
async def split_pdf_endpoint(
    file: UploadFile = File(...),
    ranges: Optional[str] = Form(None)
):
    """
    Splits PDF by ranges or per page. Returns a ZIP file containing the parts.
    ranges format: '1-2, 3-4' or empty for single pages.
    """
    import zipfile
    mgr = TempFileManager()
    try:
        src = mgr.temp_dir / file.filename
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        parsed_ranges = None
        if ranges and ranges.strip():
            parsed_ranges = []
            for part in ranges.split(","):
                part = part.strip()
                if "-" in part:
                    s, e = part.split("-", 1)
                    parsed_ranges.append((int(s.strip()), int(e.strip())))
                else:
                    p = int(part.strip())
                    parsed_ranges.append((p, p))

        split_dir = mgr.temp_dir / "split_parts"
        res = pdf_engine.split_pdf(src, split_dir, ranges=parsed_ranges)

        # Create zip archive of parts
        zip_path = mgr.temp_dir / f"split_{file.filename.replace('.pdf', '')}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for p_str in res.output_paths:
                p = Path(p_str)
                zf.write(p, arcname=p.name)

        return FileResponse(
            str(zip_path),
            media_type="application/zip",
            filename=zip_path.name,
            background=BackgroundTask(mgr.cleanup)
        )
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/reorder")
async def reorder_pdf_endpoint(
    file: UploadFile = File(...),
    new_order: str = Form(...)
):
    """
    Reorders pages of PDF. new_order is comma-separated 1-indexed pages (e.g. '3, 1, 2').
    """
    mgr = TempFileManager()
    try:
        src = mgr.temp_dir / file.filename
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        order_list = [int(p.strip()) for p in new_order.split(",") if p.strip()]
        out_path = mgr.temp_dir / f"reordered_{file.filename}"
        pdf_engine.reorder_pages(src, out_path, new_order=order_list)

        return FileResponse(
            str(out_path),
            media_type="application/pdf",
            filename=f"reordered_{file.filename}",
            background=BackgroundTask(mgr.cleanup)
        )
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/delete-pages")
async def delete_pages_endpoint(
    file: UploadFile = File(...),
    pages: str = Form(...)
):
    """
    Deletes pages from PDF. pages is comma-separated 1-indexed (e.g. '2, 4').
    """
    mgr = TempFileManager()
    try:
        src = mgr.temp_dir / file.filename
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        del_list = [int(p.strip()) for p in pages.split(",") if p.strip()]
        out_path = mgr.temp_dir / f"modified_{file.filename}"
        pdf_engine.delete_pages(src, out_path, pages_to_delete=del_list)

        return FileResponse(
            str(out_path),
            media_type="application/pdf",
            filename=f"modified_{file.filename}",
            background=BackgroundTask(mgr.cleanup)
        )
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/extract-pages")
async def extract_pages_endpoint(
    file: UploadFile = File(...),
    pages: str = Form(...)
):
    """
    Extracts pages from PDF into a new PDF.
    """
    mgr = TempFileManager()
    try:
        src = mgr.temp_dir / file.filename
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        ext_list = [int(p.strip()) for p in pages.split(",") if p.strip()]
        out_path = mgr.temp_dir / f"extracted_{file.filename}"
        pdf_engine.extract_pages(src, out_path, pages_to_extract=ext_list)

        return FileResponse(
            str(out_path),
            media_type="application/pdf",
            filename=f"extracted_{file.filename}",
            background=BackgroundTask(mgr.cleanup)
        )
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/page-numbers")
async def page_numbers_endpoint(
    file: UploadFile = File(...),
    format_str: str = Form("Page {page} of {total}")
):
    """
    Adds page numbers to PDF.
    """
    mgr = TempFileManager()
    try:
        src = mgr.temp_dir / file.filename
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        out_path = mgr.temp_dir / f"numbered_{file.filename}"
        pdf_engine.add_page_numbers(src, out_path, format_str=format_str)

        return FileResponse(
            str(out_path),
            media_type="application/pdf",
            filename=f"numbered_{file.filename}",
            background=BackgroundTask(mgr.cleanup)
        )
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/metadata")
async def metadata_endpoint(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    author: Optional[str] = Form(None),
    subject: Optional[str] = Form(None),
    keywords: Optional[str] = Form(None)
):
    """
    Updates PDF document metadata.
    """
    mgr = TempFileManager()
    try:
        src = mgr.temp_dir / file.filename
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        meta: Dict[str, str] = {}
        if title is not None: meta["title"] = title
        if author is not None: meta["author"] = author
        if subject is not None: meta["subject"] = subject
        if keywords is not None: meta["keywords"] = keywords

        out_path = mgr.temp_dir / f"updated_{file.filename}"
        pdf_engine.manage_metadata(src, out_path, metadata=meta)

        return FileResponse(
            str(out_path),
            media_type="application/pdf",
            filename=f"updated_{file.filename}",
            background=BackgroundTask(mgr.cleanup)
        )
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/pdf-to-images")
async def pdf_to_images_endpoint(
    file: UploadFile = File(...),
    dpi: int = Form(150),
    fmt: str = Form("png")
):
    """
    Renders PDF pages into images and returns them as a ZIP archive.
    """
    import zipfile
    mgr = TempFileManager()
    try:
        src = mgr.temp_dir / file.filename
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        out_dir = mgr.temp_dir / "images"
        res = pdf_engine.pdf_to_images(src, out_dir, dpi=dpi, fmt=fmt)

        zip_path = mgr.temp_dir / f"{file.filename.replace('.pdf', '')}_images.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for img_p in res.output_paths:
                p = Path(img_p)
                zf.write(p, arcname=p.name)

        return FileResponse(
            str(zip_path),
            media_type="application/zip",
            filename=zip_path.name,
            background=BackgroundTask(mgr.cleanup)
        )
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/ocr")
async def ocr_endpoint(
    file: UploadFile = File(...),
    language: str = Form("eng+ind")
):
    """
    Runs OCR on uploaded scanned PDF or image, outputting a searchable PDF.
    """
    mgr = TempFileManager()
    try:
        src = mgr.temp_dir / file.filename
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        out_pdf = mgr.temp_dir / f"searchable_{file.filename.replace('.png', '.pdf').replace('.jpg', '.pdf')}"
        res = ocr_engine.make_searchable_pdf(src, out_pdf, language=language)

        return FileResponse(
            str(out_pdf),
            media_type="application/pdf",
            filename=f"searchable_{Path(file.filename).stem}.pdf",
            background=BackgroundTask(mgr.cleanup)
        )
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/convert-office")
async def convert_office_endpoint(file: UploadFile = File(...)):
    """
    Converts DOCX to PDF or extracts text if converter is not installed.
    """
    mgr = TempFileManager()
    try:
        src = mgr.temp_dir / file.filename
        with open(src, "wb") as dst:
            shutil.copyfileobj(file.file, dst)

        out_dir = mgr.temp_dir / "converted"
        res = office_converter.convert_to_pdf(src, out_dir)
        return FileResponse(
            res.output_path,
            media_type="application/pdf",
            filename=f"{src.stem}.pdf",
            background=BackgroundTask(mgr.cleanup)
        )
    except (ToolExecutionError, VerificationError, ValueError) as e:
        mgr.cleanup()
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        mgr.cleanup()
        raise HTTPException(status_code=500, detail=str(e))

