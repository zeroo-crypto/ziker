"""
Unit tests for OCR and Office Intelligence (Phase 4 Gate)
"""

import subprocess

import pytest
from pathlib import Path
from PIL import Image
import docx
import pymupdf as fitz

from backend.app.core.config import settings
from backend.app.core.exceptions import ToolExecutionError
from backend.app.engine.ocr.ocr_engine import OCREngine
from backend.app.engine.office.office_converter import OfficeConverter

@pytest.fixture(autouse=True)
def allow_tmp_sandbox(tmp_path):
    settings.add_allowed_root(tmp_path)

@pytest.fixture
def sample_image_ocr(tmp_path) -> Path:
    img_path = tmp_path / "raw_scan.png"
    img = Image.new("RGB", (300, 150), color=(240, 240, 240))
    img.save(img_path)
    return img_path

@pytest.fixture
def sample_docx(tmp_path) -> Path:
    doc_path = tmp_path / "sample_doc.docx"
    doc = docx.Document()
    doc.add_heading("ZEROo Local Document Agent", level=1)
    doc.add_paragraph("This is an offline document processing verification paragraph.")
    doc.save(str(doc_path))
    return doc_path

@pytest.fixture
def sample_pdf_with_text(tmp_path) -> Path:
    pdf_path = tmp_path / "already_text.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(fitz.Point(50, 100), "A" * 150)  # Rich text stream > 100 chars
    doc.save(str(pdf_path))
    doc.close()
    return pdf_path

def test_ocr_preprocess_image(tmp_path, sample_image_ocr):
    engine = OCREngine()
    out = tmp_path / "preprocessed.png"
    result = engine.preprocess_image(sample_image_ocr, out)
    assert result.exists()
    assert result.stat().st_size > 0

def test_ocr_native_text_bypass(tmp_path, sample_pdf_with_text):
    engine = OCREngine()
    out = tmp_path / "searchable_out.pdf"
    res = engine.make_searchable_pdf(sample_pdf_with_text, out)

    assert res.success is True
    assert res.data.get("method") == "native_bypass"
    assert out.exists()

def test_office_converter_status():
    converter = OfficeConverter()
    status = converter.get_status()
    assert "has_libreoffice" in status
    assert "can_convert_office_to_pdf" in status
    assert status["native_docx_text_extraction"] is True

def test_office_extract_docx_text(sample_docx):
    converter = OfficeConverter()
    text = converter.extract_docx_text(sample_docx)
    assert "ZEROo Local Document Agent" in text
    assert "offline document processing verification" in text

def test_other_programs_open_no_console(tmp_path, sample_image_ocr, sample_docx, monkeypatch):
    """R1: in the release build Tesseract and LibreOffice would show a black window."""
    flags = []

    def fake_run(cmd, **options):
        flags.append(options.get("creationflags"))
        return subprocess.CompletedProcess(cmd, 1, b"", b"berhenti di sini")

    monkeypatch.setattr(subprocess, "run", fake_run)
    ocr, office = OCREngine(), OfficeConverter()
    ocr._tesseract_bin = office._soffice_bin = sample_docx  # any file that exists
    with pytest.raises(ToolExecutionError):
        ocr.make_searchable_pdf(sample_image_ocr, tmp_path / "ocr.pdf")
    with pytest.raises(ToolExecutionError):
        office._convert_via_libreoffice(sample_docx, tmp_path / "kantor.pdf")
    assert flags == [subprocess.CREATE_NO_WINDOW] * 2
