"""
Test suite for ZEROo Local Document Agent API Endpoints
"""

import io
import zipfile
import pytest
import pymupdf as fitz
import docx

from backend.app.core.config import settings
from backend.app.main import app
from backend.tests.clients import page_client

client = page_client(app)

@pytest.fixture(autouse=True)
def allow_tmp(tmp_path):
    settings.add_allowed_root(tmp_path)

def _create_sample_pdf(num_pages: int = 2, text: str = "Sample Page") -> bytes:
    doc = fitz.open()
    for i in range(num_pages):
        page = doc.new_page(width=595, height=842)
        page.insert_text(fitz.Point(50, 50), f"{text} {i + 1}")
    b = io.BytesIO(doc.write())
    doc.close()
    return b.getvalue()

def test_root_endpoint():
    res = client.get("/")
    assert res.status_code == 200
    assert "ZEROo — Local Document Agent" in res.text or res.json().get("status") == "online"

def test_favicon_endpoint():
    res = client.get("/favicon.ico")
    assert res.status_code == 200
    assert "image/svg+xml" in res.headers.get("content-type", "")

def test_system_health():
    res = client.get("/api/system/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "pymupdf_version" in data["engines"]
    assert "ocr_available" in data["engines"]
    assert "can_convert_office_to_pdf" in data["engines"]["office_conversion"]
    assert data["engines"]["office_conversion"]["can_convert_office_to_pdf"] is True

def test_system_history():
    res = client.get("/api/system/history")
    assert res.status_code == 200
    assert "records" in res.json()

def test_agent_tools_catalog():
    res = client.get("/api/agent/tools")
    assert res.status_code == 200
    tools = res.json()["tools"]
    tool_names = [t["name"] for t in tools]
    assert "pdf_merge" in tool_names
    assert "pdf_compress" in tool_names
    assert "fs_list_dir" in tool_names

def test_agent_plan_endpoint():
    prompt = "Gabungkan semua PDF di folder ini dan kompres hasilnya."
    res = client.post("/api/agent/plan", json={"prompt": prompt, "source_dir": "."})
    assert res.status_code == 200
    data = res.json()
    assert "plan" in data
    assert len(data["plan"]["steps"]) >= 3

def test_agent_plan_page_numbers_and_convert():
    res1 = client.post("/api/agent/plan", json={"prompt": "Beri nomor halaman pada semua PDF di folder ini.", "source_dir": "."})
    assert res1.status_code == 200
    data1 = res1.json()
    assert any(s["tool_name"] == "pdf_page_numbers" for s in data1["plan"]["steps"])

    res2 = client.post("/api/agent/plan", json={"prompt": "Ubah dokumen document.docx ke PDF.", "source_dir": "."})
    assert res2.status_code == 200
    data2 = res2.json()
    assert any(s["tool_name"] == "office_convert_to_pdf" for s in data2["plan"]["steps"])

def test_toolbox_merge_api():
    b1 = _create_sample_pdf(1, "PDF 1")
    b2 = _create_sample_pdf(1, "PDF 2")

    files = [
        ("files", ("doc1.pdf", b1, "application/pdf")),
        ("files", ("doc2.pdf", b2, "application/pdf")),
    ]

    res = client.post("/api/toolbox/merge", files=files)
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    
    merged_doc = fitz.open(stream=res.content, filetype="pdf")
    assert len(merged_doc) == 2
    merged_doc.close()

def test_toolbox_inspect_api():
    b = _create_sample_pdf(3, "Inspect Test")
    files = {"file": ("test_inspect.pdf", b, "application/pdf")}
    res = client.post("/api/toolbox/inspect", files=files)
    assert res.status_code == 200
    data = res.json()
    assert data["filename"] == "test_inspect.pdf"
    assert data["page_count"] == 3
    assert data["has_text_layer"] is True
    assert data["thumbnail"].startswith("data:image/png;base64,")

def test_toolbox_split_api():
    b = _create_sample_pdf(4, "Split Test")
    files = {"file": ("test_split.pdf", b, "application/pdf")}
    res = client.post("/api/toolbox/split", files=files, data={"ranges": "1-2, 3-4"})
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/zip"

    # Verify zip content
    zf = zipfile.ZipFile(io.BytesIO(res.content))
    namelist = zf.namelist()
    assert len(namelist) == 2

def test_toolbox_compress_api():
    b = _create_sample_pdf(2, "Compress Test")
    files = {"file": ("test_compress.pdf", b, "application/pdf")}
    res = client.post("/api/toolbox/compress", files=files, data={"quality": "medium"})
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    doc = fitz.open(stream=res.content, filetype="pdf")
    assert len(doc) == 2
    doc.close()

def test_toolbox_rotate_api():
    b = _create_sample_pdf(2, "Rotate Test")
    files = {"file": ("test_rotate.pdf", b, "application/pdf")}
    res = client.post("/api/toolbox/rotate", files=files, data={"degrees": 180})
    assert res.status_code == 200
    doc = fitz.open(stream=res.content, filetype="pdf")
    assert doc[0].rotation == 180
    doc.close()

def test_toolbox_watermark_api():
    b = _create_sample_pdf(2, "Watermark Test")
    files = {"file": ("test_wm.pdf", b, "application/pdf")}
    res = client.post("/api/toolbox/watermark", files=files, data={"text": "CONFIDENTIAL", "opacity": 0.5, "font_size": 40})
    assert res.status_code == 200
    doc = fitz.open(stream=res.content, filetype="pdf")
    assert len(doc) == 2
    doc.close()

def test_toolbox_page_numbers_api():
    b = _create_sample_pdf(3, "Page Number Test")
    files = {"file": ("test_nums.pdf", b, "application/pdf")}
    res = client.post("/api/toolbox/page-numbers", files=files, data={"format_str": "Page {page} of {total}"})
    assert res.status_code == 200
    doc = fitz.open(stream=res.content, filetype="pdf")
    text = doc[0].get_text()
    assert "Page 1 of 3" in text
    doc.close()

def test_toolbox_metadata_api():
    b = _create_sample_pdf(2, "Metadata Test")
    files = {"file": ("test_meta.pdf", b, "application/pdf")}
    res = client.post(
        "/api/toolbox/metadata",
        files=files,
        data={"title": "Custom Title", "author": "ZEROo Agent", "subject": "Testing", "keywords": "test, pdf"}
    )
    assert res.status_code == 200
    doc = fitz.open(stream=res.content, filetype="pdf")
    assert doc.metadata["title"] == "Custom Title"
    assert doc.metadata["author"] == "ZEROo Agent"
    doc.close()

def test_toolbox_convert_office_api():
    # Create sample DOCX in memory
    docx_doc = docx.Document()
    docx_doc.add_heading("Document Title Test", 0)
    docx_doc.add_paragraph("This is a native DOCX to PDF conversion test running 100% locally.")
    docx_buf = io.BytesIO()
    docx_doc.save(docx_buf)

    files = {"file": ("sample.docx", docx_buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
    res = client.post("/api/toolbox/convert-office", files=files)
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"

    pdf_doc = fitz.open(stream=res.content, filetype="pdf")
    assert len(pdf_doc) >= 1
    text = "".join(p.get_text() for p in pdf_doc)
    assert "Document Title Test" in text
    pdf_doc.close()

def test_toolbox_images_to_pdf_webp_api():
    from PIL import Image
    img = Image.new("RGB", (150, 150), color="orange")
    b = io.BytesIO()
    img.save(b, format="WEBP")

    files = [
        ("files", ("test_image.webp", b.getvalue(), "image/webp"))
    ]
    res = client.post("/api/toolbox/images-to-pdf", files=files)
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"

    doc = fitz.open(stream=res.content, filetype="pdf")
    assert len(doc) == 1
    doc.close()

