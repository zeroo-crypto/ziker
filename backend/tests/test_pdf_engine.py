"""
Comprehensive Deterministic Test Suite for PDF Engine (Phase 2 Gate)
"""

import pytest
from pathlib import Path
import pymupdf as fitz
from PIL import Image

from backend.app.engine.pdf.pymupdf_engine import PyMuPDFEngine
from backend.app.engine.pdf.verifier import PDFVerifier

@pytest.fixture
def sample_pdf_3pages(tmp_path) -> Path:
    pdf_path = tmp_path / "doc_3pages.pdf"
    doc = fitz.open()
    for i in range(1, 4):
        page = doc.new_page(width=595, height=842)
        page.insert_text(fitz.Point(50, 100), f"Page {i} Deterministic Content")
    doc.save(str(pdf_path))
    doc.close()
    return pdf_path

@pytest.fixture
def sample_pdf_2pages(tmp_path) -> Path:
    pdf_path = tmp_path / "doc_2pages.pdf"
    doc = fitz.open()
    for i in range(1, 3):
        page = doc.new_page(width=595, height=842)
        page.insert_text(fitz.Point(50, 100), f"Annex Page {i} Content")
    doc.save(str(pdf_path))
    doc.close()
    return pdf_path

@pytest.fixture
def sample_image(tmp_path) -> Path:
    img_path = tmp_path / "sample_page.png"
    img = Image.new("RGB", (200, 300), color=(73, 109, 137))
    img.save(img_path)
    return img_path

def test_pdf_merge(tmp_path, sample_pdf_3pages, sample_pdf_2pages):
    engine = PyMuPDFEngine()
    out = tmp_path / "merged.pdf"
    result = engine.merge_pdfs([sample_pdf_3pages, sample_pdf_2pages], out)

    assert result.success is True
    assert result.verification_passed is True
    readable, count = PDFVerifier.verify_readable(out)
    assert readable is True
    assert count == 5

def test_pdf_split(tmp_path, sample_pdf_3pages):
    engine = PyMuPDFEngine()
    out_dir = tmp_path / "split_output"
    result = engine.split_pdf(sample_pdf_3pages, out_dir, ranges=[(1, 2), (3, 3)])

    assert result.success is True
    assert len(result.output_paths) == 2
    assert PDFVerifier.verify_page_count(Path(result.output_paths[0]), 2) is True
    assert PDFVerifier.verify_page_count(Path(result.output_paths[1]), 1) is True

def test_pdf_compress(tmp_path, sample_pdf_3pages):
    engine = PyMuPDFEngine()
    out = tmp_path / "compressed.pdf"
    result = engine.compress_pdf(sample_pdf_3pages, out)

    assert result.success is True
    assert result.verification_passed is True
    assert out.exists()
    readable, count = PDFVerifier.verify_readable(out)
    assert readable is True
    assert count == 3

def test_pdf_rotate(tmp_path, sample_pdf_3pages):
    engine = PyMuPDFEngine()
    out = tmp_path / "rotated.pdf"
    result = engine.rotate_pages(sample_pdf_3pages, out, degrees=90, pages=[1])

    assert result.success is True
    doc = fitz.open(str(out))
    assert doc[0].rotation == 90
    assert doc[1].rotation == 0
    doc.close()

def test_pdf_reorder(tmp_path, sample_pdf_3pages):
    engine = PyMuPDFEngine()
    out = tmp_path / "reordered.pdf"
    result = engine.reorder_pages(sample_pdf_3pages, out, new_order=[3, 1, 2])

    assert result.success is True
    doc = fitz.open(str(out))
    assert "Page 3" in doc[0].get_text()
    assert "Page 1" in doc[1].get_text()
    assert "Page 2" in doc[2].get_text()
    doc.close()

def test_pdf_delete_pages(tmp_path, sample_pdf_3pages):
    engine = PyMuPDFEngine()
    out = tmp_path / "deleted.pdf"
    result = engine.delete_pages(sample_pdf_3pages, out, pages_to_delete=[2])

    assert result.success is True
    readable, count = PDFVerifier.verify_readable(out)
    assert count == 2

def test_pdf_extract_pages(tmp_path, sample_pdf_3pages):
    engine = PyMuPDFEngine()
    out = tmp_path / "extracted.pdf"
    result = engine.extract_pages(sample_pdf_3pages, out, pages_to_extract=[1, 3])

    assert result.success is True
    readable, count = PDFVerifier.verify_readable(out)
    assert count == 2

def test_pdf_watermark(tmp_path, sample_pdf_3pages):
    engine = PyMuPDFEngine()
    out = tmp_path / "watermarked.pdf"
    result = engine.add_watermark(sample_pdf_3pages, out, text="CONFIDENTIAL ZIKer")

    assert result.success is True
    doc = fitz.open(str(out))
    assert "CONFIDENTIAL ZIKer" in doc[0].get_text()
    doc.close()

def test_pdf_page_numbers(tmp_path, sample_pdf_3pages):
    engine = PyMuPDFEngine()
    out = tmp_path / "numbered.pdf"
    result = engine.add_page_numbers(sample_pdf_3pages, out)

    assert result.success is True
    doc = fitz.open(str(out))
    assert "Halaman 1 dari 3" in doc[0].get_text()
    doc.close()

def test_pdf_metadata(tmp_path, sample_pdf_3pages):
    engine = PyMuPDFEngine()
    out = tmp_path / "metadata.pdf"
    meta = {"title": "ZIKer Blueprint", "author": "ZIKer Core"}
    result = engine.manage_metadata(sample_pdf_3pages, out, meta)

    assert result.success is True
    doc = fitz.open(str(out))
    assert doc.metadata["title"] == "ZIKer Blueprint"
    assert doc.metadata["author"] == "ZIKer Core"
    doc.close()

def test_images_to_pdf_and_back(tmp_path, sample_image):
    engine = PyMuPDFEngine()
    pdf_out = tmp_path / "from_image.pdf"
    # Convert image to PDF
    res1 = engine.images_to_pdf([sample_image], pdf_out)
    assert res1.success is True
    readable, count = PDFVerifier.verify_readable(pdf_out)
    assert count == 1

    # Convert PDF back to images
    img_dir = tmp_path / "rendered_images"
    res2 = engine.pdf_to_images(pdf_out, img_dir, dpi=150)
    assert res2.success is True
    assert len(res2.output_paths) == 1
    assert Path(res2.output_paths[0]).exists()

def test_webp_image_to_pdf(tmp_path):
    engine = PyMuPDFEngine()
    # Create sample WebP image
    webp_path = tmp_path / "test_anime.webp"
    img = Image.new("RGB", (200, 300), color="purple")
    img.save(str(webp_path), format="WEBP")

    pdf_out = tmp_path / "from_webp.pdf"
    res = engine.images_to_pdf([webp_path], pdf_out)
    assert res.success is True
    readable, count = PDFVerifier.verify_readable(pdf_out)
    assert readable is True
    assert count == 1

def test_pdf_extract_text(sample_pdf_3pages):
    engine = PyMuPDFEngine()
    result = engine.extract_text(sample_pdf_3pages)
    assert result.success is True
    assert "Page 1 Deterministic Content" in result.data["text"]
    assert "Page 2 Deterministic Content" in result.data["text"]
    assert "Page 3 Deterministic Content" in result.data["text"]
