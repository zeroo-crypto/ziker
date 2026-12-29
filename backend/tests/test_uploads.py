"""
B1 and B2: the name of an uploaded file never decides where the file is stored
"""

import io
import zipfile
from urllib.parse import unquote

import docx
import pymupdf
import pytest
from PIL import Image

from backend.app.core.config import settings
from backend.app.main import app
from backend.tests.clients import page_client

client = page_client(app)


def pdf(*pages: str) -> bytes:
    with pymupdf.open() as document:
        for text in pages:
            document.new_page().insert_text((50, 80), text)
        return document.tobytes()


def png(color: str) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (60, 60), color).save(buffer, "PNG")
    return buffer.getvalue()


def word(text: str) -> bytes:
    buffer = io.BytesIO()
    document = docx.Document()
    document.add_paragraph(text)
    document.save(buffer)
    return buffer.getvalue()


TWO_PAGES = pdf("Halaman satu dengan teks yang cukup panjang", "Halaman dua dengan teks yang cukup panjang")
with pymupdf.open(stream=TWO_PAGES, filetype="pdf") as _document:
    LOCKED = _document.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="sandi", owner_pw="sandi")

def _signature() -> tuple:
    image = Image.new("RGB", (200, 100), "red")
    image.paste("blue", (100, 0, 200, 100))
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return ("ttd.png", buffer.getvalue(), "image/png")


SIGNATURE = _signature()

# Every route that accepts a file: (route, form field, extension, content, form data)
ROUTES = [
    ("merge", "files", "pdf", TWO_PAGES, {}),
    ("images-to-pdf", "files", "png", png("red"), {}),
    ("compress", "file", "pdf", TWO_PAGES, {}),
    ("rotate", "file", "pdf", TWO_PAGES, {"degrees": 90}),
    ("watermark", "file", "pdf", TWO_PAGES, {"text": "RAHASIA"}),
    ("extract-text", "file", "pdf", TWO_PAGES, {}),
    ("inspect", "file", "pdf", TWO_PAGES, {}),
    ("page-images", "file", "pdf", TWO_PAGES, {}),
    ("split", "file", "pdf", TWO_PAGES, {}),
    ("reorder", "file", "pdf", TWO_PAGES, {"new_order": "2,1"}),
    ("delete-pages", "file", "pdf", TWO_PAGES, {"pages": "1"}),
    ("extract-pages", "file", "pdf", TWO_PAGES, {"pages": "1"}),
    ("page-numbers", "file", "pdf", TWO_PAGES, {}),
    ("metadata", "file", "pdf", TWO_PAGES, {"title": "Judul"}),
    ("pdf-to-images", "file", "pdf", TWO_PAGES, {}),
    ("protect", "file", "pdf", TWO_PAGES, {"password": "sandi"}),
    ("unlock", "file", "pdf", LOCKED, {"password": "sandi"}),
    ("find-text", "file", "pdf", TWO_PAGES, {"text": "teks"}),
    ("redact", "file", "pdf", TWO_PAGES, {"areas": '{"1": [[0, 0, 0.5, 0.5]]}'}),
    ("crop", "file", "pdf", TWO_PAGES, {"box": "[0, 0, 0.5, 0.5]"}),
    ("sign", "file", "pdf", TWO_PAGES, {"box": "[0, 0, 0.5, 0.5]", "image": SIGNATURE}),
    ("form-fields", "file", "pdf", TWO_PAGES, {}),
    ("fill-form", "file", "pdf", TWO_PAGES, {}),
    ("repair", "file", "pdf", TWO_PAGES, {}),
    ("to-word", "file", "pdf", TWO_PAGES, {}),
    ("to-excel", "file", "pdf", TWO_PAGES, {"everything": "true"}),
    ("ocr", "file", "pdf", TWO_PAGES, {}),
    ("convert-office", "file", "docx", word("Isi dokumen"), {}),
]
ONLY_LOOKING = ("inspect", "page-images", "find-text", "form-fields")  # not an operation, so not in the audit log
every_route = pytest.mark.parametrize("route,field,ext,content,data", ROUTES, ids=[r[0] for r in ROUTES])


def upload(route, field, names, content, data):
    files = [(field, (name, content, "application/octet-stream")) for name in names]
    files += [(key, value) for key, value in data.items() if isinstance(value, tuple)]
    data = {key: value for key, value in data.items() if not isinstance(value, tuple)}
    return client.post(f"/api/toolbox/{route}", files=files, data=data)


def files_outside_temp(tmp_path):
    temp = settings.temp_dir_path
    return [p for p in tmp_path.rglob("*") if p.is_file() and temp not in p.parents and p.name != "audit.jsonl"]


def test_every_upload_route_is_listed_above():
    upload_routes = {
        path.rsplit("/", 1)[1] for path in app.openapi()["paths"] if path.startswith("/api/toolbox/")
    }
    assert upload_routes == {r[0] for r in ROUTES}


@every_route
@pytest.mark.parametrize("prefix", ["..\\..\\..\\", "../../../", "absolute"])
def test_name_with_folders_stays_inside_the_temp_folder(tmp_path, route, field, ext, content, data, prefix):
    target = tmp_path / f"keluar.{ext}"
    name = str(target) if prefix == "absolute" else f"{prefix}keluar.{ext}"
    response = upload(route, field, [name, name] if route == "merge" else [name], content, data)
    assert files_outside_temp(tmp_path) == []
    assert response.status_code == 200, response.text
    assert ".." not in response.headers.get("content-disposition", "")


@every_route
def test_file_type_outside_the_list_is_rejected(tmp_path, route, field, ext, content, data):
    for name in ["..\\..\\..\\x.bat", "x.exe", "tanpa_ekstensi", f"x.{ext}.cmd"]:
        response = upload(route, field, [name, name], content, data)
        assert response.status_code == 400, name
    assert files_outside_temp(tmp_path) == []
    assert list(settings.temp_dir_path.rglob("*.bat")) == []


def test_image_format_cannot_choose_the_folder(tmp_path):
    for fmt in ["/../../../../keluar.png", "exe"]:
        assert upload("pdf-to-images", "file", ["a.pdf"], TWO_PAGES, {"fmt": fmt}).status_code == 400, fmt
    assert files_outside_temp(tmp_path) == []


def test_merge_keeps_both_files_with_the_same_name():
    files = [
        ("files", ("laporan.pdf", pdf("Isi laporan Januari"), "application/pdf")),
        ("files", ("laporan.pdf", pdf("Isi laporan Februari"), "application/pdf")),
    ]
    response = client.post("/api/toolbox/merge", files=files)
    assert response.status_code == 200
    with pymupdf.open(stream=response.content, filetype="pdf") as merged:
        assert [page.get_text().strip() for page in merged] == ["Isi laporan Januari", "Isi laporan Februari"]


def test_images_keep_both_files_with_the_same_name():
    files = [("files", ("foto.png", png(color), "image/png")) for color in ("red", "blue")]
    response = client.post("/api/toolbox/images-to-pdf", files=files)
    assert response.status_code == 200
    with pymupdf.open(stream=response.content, filetype="pdf") as album:
        centers = [page.get_pixmap().pixel(int(page.rect.width / 2), int(page.rect.height / 2)) for page in album]
    assert [(r > 200, b > 200) for r, _, b in centers] == [(True, False), (False, True)]


@pytest.mark.parametrize("route,download,inside", [
    ("split", "split_Laporan 2026.zip", ["Laporan 2026_part1_p1-1.pdf", "Laporan 2026_part2_p2-2.pdf"]),
    ("pdf-to-images", "Laporan 2026_images.zip", ["Laporan 2026_page_1.png", "Laporan 2026_page_2.png"]),
])
def test_results_carry_the_original_name(route, download, inside):
    response = upload(route, "file", ["Laporan 2026.pdf"], TWO_PAGES, {})
    assert unquote(response.headers["content-disposition"]).endswith(f"''{download}")
    assert zipfile.ZipFile(io.BytesIO(response.content)).namelist() == inside


def test_error_names_the_file_the_user_chose():
    response = upload("compress", "file", ["rusak.pdf"], b"bukan pdf", {})
    assert response.status_code == 400
    assert "rusak.pdf" in response.json()["detail"]


def test_temp_folder_is_empty_after_success_and_failure():
    upload("compress", "file", ["a.pdf"], TWO_PAGES, {})
    upload("compress", "file", ["a.pdf"], b"bukan pdf", {})
    upload("compress", "file", ["a.bat"], TWO_PAGES, {})
    assert list(settings.temp_dir_path.glob("session_*")) == []


def test_a_picture_is_read_as_what_its_name_says():
    """Pillow recognizes a file by its content, and has readers for many old formats with known flaws."""
    ico = io.BytesIO()
    Image.new("RGB", (32, 32), "red").save(ico, "ICO")
    response = client.post("/api/toolbox/images-to-pdf", files=[("files", ("foto.png", ico.getvalue(), "image/png"))])
    assert response.json()["error"] == "IMAGE_UNREADABLE"
