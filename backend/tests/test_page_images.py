"""
T5: small pictures of the pages, and stamps that land where the preview shows them (B18)
"""

import base64
import io
import json

import pymupdf
import pytest
from PIL import Image, ImageChops, ImageStat

from backend.app.core.config import settings
from backend.app.engine.pdf.pymupdf_engine import PAGES_AT_ONCE, pdf_engine
from backend.app.main import app
from backend.app.privacy.audit_logger import audit_logger
from backend.tests.clients import page_client

client = page_client(app)


def document(pages=1, size=(595, 842), rotation=0, **save) -> bytes:
    with pymupdf.open() as doc:
        for number in range(1, pages + 1):
            page = doc.new_page(width=size[0], height=size[1])
            page.insert_text((50, 80), f"Halaman {number}", fontsize=30)
            page.set_rotation(rotation)
        return doc.tobytes(**save)


def ask(content: bytes, **data):
    return client.post("/api/toolbox/page-images", files={"file": ("Laporan.pdf", content, "application/pdf")}, data=data)


def picture(page: dict) -> Image.Image:
    kind, data = page["image"].split(",", 1)
    assert kind.startswith("data:image/")
    return Image.open(io.BytesIO(base64.b64decode(data)))


# --- Pictures of the pages ---

def test_asked_pages_come_back_in_order():
    answer = ask(document(12), first=4, last=7).json()
    assert answer["page_count"] == 12
    assert [page["page"] for page in answer["pages"]] == [4, 5, 6, 7]
    images = [picture(page).convert("L") for page in answer["pages"]]
    assert all(ImageStat.Stat(ImageChops.difference(images[0], other)).sum[0] > 0 for other in images[1:])


@pytest.mark.parametrize("size,rotation,shape", [
    ((595, 842), 0, (595, 842)), ((842, 595), 0, (842, 595)), ((595, 842), 90, (842, 595)), ((14000, 200), 0, (14000, 200)),
])
def test_picture_has_the_shape_of_the_page_and_stays_small(size, rotation, shape):
    page = ask(document(size=size, rotation=rotation)).json()["pages"][0]
    assert (page["width"], page["height"]) == shape
    image = picture(page)
    assert max(image.size) <= 240
    assert image.width == pytest.approx(240 * min(1, shape[0] / shape[1]), abs=1.5)


def test_one_answer_never_holds_the_whole_document():
    """1.000 pages must not stop the application (PRD 8)."""
    content = document(1000)
    assert len(ask(content, first=1, last=1000).json()["pages"]) == PAGES_AT_ONCE
    assert [page["page"] for page in ask(content, first=990, last=2000).json()["pages"]] == list(range(990, 1001))


@pytest.mark.parametrize("first", [0, -3, 13])
def test_pages_outside_the_document_are_refused(first):
    answer = ask(document(12), first=first, last=first + 2)
    assert answer.status_code == 400 and answer.json()["error"] == "PAGE_OUT_OF_RANGE"


@pytest.mark.parametrize("content,code", [
    (b"", "PDF_UNREADABLE"), (b"%PDF-1.7 rusak", "PDF_UNREADABLE"),
    (document(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="sandi", owner_pw="sandi"), "PDF_LOCKED"),
], ids=["kosong", "rusak", "terkunci"])
def test_unreadable_files_get_a_reason(content, code):
    answer = ask(content)
    assert answer.status_code == 400 and answer.json()["error"] == code


def test_a_page_that_cannot_be_drawn_does_not_hide_the_others(monkeypatch):
    draw = pymupdf.Page.get_pixmap

    def fail_on_second(page, *args, **kwargs):
        if page.number == 1:
            raise RuntimeError("broken page")
        return draw(page, *args, **kwargs)

    monkeypatch.setattr(pymupdf.Page, "get_pixmap", fail_on_second)
    pages = ask(document(3), last=3).json()["pages"]
    assert [page["image"] is None for page in pages] == [False, True, False]


def test_looking_leaves_nothing_behind():
    before = audit_logger.log_file.read_bytes() if audit_logger.log_file.exists() else b""
    assert ask(document(2)).status_code == 200
    after = audit_logger.log_file.read_bytes() if audit_logger.log_file.exists() else b""
    assert before == after
    assert [path for path in settings.temp_dir_path.rglob("*") if path.is_file()] == []


# --- B18: where stamps land ---

def blank(path, size, rotation=0):
    with pymupdf.open() as doc:
        doc.new_page(width=size[0], height=size[1]).set_rotation(rotation)
        doc.save(path)
    return path


def look(path) -> Image.Image:
    with pymupdf.open(path) as doc:
        pixels = doc[0].get_pixmap(dpi=72)
    return Image.frombytes("RGB", (pixels.width, pixels.height), pixels.samples).convert("L")


def ink(image: Image.Image):
    return ImageChops.invert(image).point(lambda value: 255 if value > 20 else 0).getbbox()


STAMPS = {
    "watermark": lambda source, target: pdf_engine.add_watermark(source, target, text="RAHASIA", opacity=1, font_size=60),
    "nomor": lambda source, target: pdf_engine.add_page_numbers(source, target),
}


@pytest.mark.parametrize("stamp", STAMPS)
@pytest.mark.parametrize("rotation", [90, 180, 270])
def test_rotated_pages_look_like_upright_ones(tmp_path, stamp, rotation):
    """Scanners store a page on its side and turn it with /Rotate. The stamp must follow what the reader sees."""
    size = (595, 842)
    shown = size if rotation == 180 else size[::-1]
    STAMPS[stamp](blank(tmp_path / "a.pdf", size, rotation), tmp_path / "putar.pdf")
    STAMPS[stamp](blank(tmp_path / "b.pdf", shown), tmp_path / "tegak.pdf")
    turned, upright = look(tmp_path / "putar.pdf"), look(tmp_path / "tegak.pdf")
    assert turned.size == upright.size
    assert ink(turned) == pytest.approx(ink(upright), abs=2)
    assert ImageStat.Stat(ImageChops.difference(turned, upright)).mean[0] < .5


@pytest.mark.parametrize("size", [(595, 842), (842, 595), (300, 300)])
@pytest.mark.parametrize("text", ["RAHASIA", "HOH"])  # letters with ink on both sides, so the box shows the middle
def test_watermark_is_in_the_middle(tmp_path, size, text):
    pdf_engine.add_watermark(blank(tmp_path / "a.pdf", size), tmp_path / "hasil.pdf", text=text, opacity=1, font_size=48)
    left, top, right, bottom = ink(look(tmp_path / "hasil.pdf"))
    assert ((left + right) / 2, (top + bottom) / 2) == pytest.approx((size[0] / 2, size[1] / 2), abs=4)
    assert right - left > 60 and bottom - top > 60  # diagonal


def test_page_numbers_are_at_the_bottom_centre(tmp_path):
    pdf_engine.add_page_numbers(blank(tmp_path / "a.pdf", (595, 842), 90), tmp_path / "hasil.pdf")
    left, top, right, bottom = ink(look(tmp_path / "hasil.pdf"))
    assert (left + right) / 2 == pytest.approx(842 / 2, abs=3)
    assert top > 595 - 40 and right - left > 4 * (bottom - top)
