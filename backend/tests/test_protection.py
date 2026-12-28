"""
U3: passwords and redaction. What was redacted must be gone from the file, not only from the screen.
"""

import io
import json

import pymupdf
import pytest
from PIL import Image, ImageDraw

from backend.app.main import app
from backend.app.privacy.audit_logger import audit_logger
from backend.tests.clients import page_client
from backend.tests.test_uploads import TWO_PAGES, upload

client = page_client(app)
SECRET = "3174000011112222"


def send(route, content, data):
    return upload(route, "file", ["Slip Budi.pdf"], content, data)


def opened(response) -> pymupdf.Document:
    assert response.status_code == 200, response.text
    return pymupdf.open(stream=response.content, filetype="pdf")


def everything_in(content: bytes) -> bytes:
    """The file with every stream unpacked, so that nothing hides behind compression."""
    with pymupdf.open(stream=content, filetype="pdf") as doc:
        parts = [content]
        for xref in range(1, doc.xref_length()):
            parts.append(doc.xref_object(xref).encode("utf-8", "replace"))
            if doc.xref_is_stream(xref):
                parts.append(doc.xref_stream(xref) or b"")
    return b"\n".join(parts)


def contains(content: bytes, word: str) -> bool:
    data = everything_in(content)
    plain, wide = word.encode(), word.encode("utf-16-be")
    return any(form in data or form.hex().encode() in data.lower() for form in (plain, wide))


def boxes_around(content: bytes, text: str) -> str:
    return json.dumps(send("find-text", content, {"text": text}).json()["pages"])


# --- Passwords ---

@pytest.mark.parametrize("password", ["sandi", "Kata Sandi é", " spasi ", "x" * 40])
def test_protect_then_unlock(password):
    locked = send("protect", TWO_PAGES, {"password": password})
    with opened(locked) as doc:
        assert doc.needs_pass and not doc.authenticate("") and not doc.authenticate(password[:-1] + "?") and doc.authenticate(password)
    with opened(send("unlock", locked.content, {"password": password})) as doc:
        assert not doc.needs_pass and len(doc) == 2 and "Halaman satu" in doc[0].get_text()


@pytest.mark.parametrize("route,locked,password,expected", [
    ("protect", False, "", "PASSWORD_MISSING"),
    ("protect", False, "x" * 41, "PASSWORD_TOO_LONG"),
    ("protect", True, "sandi", "PDF_LOCKED"),
    ("unlock", True, "salah", "PASSWORD_WRONG"),
    ("unlock", True, "", "PASSWORD_MISSING"),
    ("unlock", False, "sandi", "NOT_LOCKED"),
])
def test_wrong_passwords_are_explained(route, locked, password, expected):
    content = send("protect", TWO_PAGES, {"password": "sandi"}).content if locked else TWO_PAGES
    response = send(route, content, {"password": password})
    assert response.status_code == 400 and response.json()["error"] == expected


def test_the_password_is_not_written_to_the_log():
    send("protect", TWO_PAGES, {"password": "SangatRahasia"})
    send("unlock", TWO_PAGES, {"password": "SangatRahasia"})
    log = audit_logger.log_file.read_text(encoding="utf-8")
    assert log.count("\n") == 2 and "SangatRahasia" not in log and "Budi" not in log


# --- Redaction ---

def page_with_secret(rotation=0, **more) -> bytes:
    with pymupdf.open() as doc:
        page = doc.new_page()
        for i, text in enumerate(("Baris atas biasa", f"NIK {SECRET} tetap", "Baris bawah biasa")):
            page.insert_text((50, 100 + i * 12), text, fontsize=12, **more)
        page.set_rotation(rotation)
        doc.new_page().insert_text((50, 80), "Halaman kedua")
        return doc.tobytes()


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_redacted_text_is_gone_and_its_neighbours_stay(rotation):
    source = page_with_secret(rotation)
    assert contains(source, SECRET)
    response = send("redact", source, {"areas": boxes_around(source, SECRET)})
    with opened(response) as doc:
        assert doc[0].get_text().split("\n")[:1] == ["Baris atas biasa"] and "Baris bawah biasa" in doc[0].get_text()
        assert "NIK" in doc[0].get_text() and "tetap" in doc[0].get_text() and "Halaman kedua" in doc[1].get_text()
        assert doc[0].rotation == rotation
        area = json.loads(boxes_around(source, SECRET))["1"][0]
        picture = doc[0].get_pixmap(clip=None)
        x, y = int((area[0] + area[2]) / 2 * picture.width), int((area[1] + area[3]) / 2 * picture.height)
        assert picture.pixel(x, y) == (0, 0, 0)  # black exactly where the reader saw it
    assert not contains(response.content, SECRET) and not contains(response.content, SECRET[:8])


def test_invisible_text_of_ocr_is_removed_too():
    source = page_with_secret(render_mode=3)
    assert not contains(send("redact", source, {"areas": boxes_around(source, SECRET)}).content, SECRET)


def test_text_inside_a_form_xobject_is_removed():
    with pymupdf.open(stream=page_with_secret(), filetype="pdf") as inner, pymupdf.open() as doc:
        for _ in range(2):
            page = doc.new_page()
            page.show_pdf_page(page.rect, inner, 0)
        source = doc.tobytes()
    both = send("redact", source, {"areas": boxes_around(source, SECRET)})
    assert not contains(both.content, SECRET)
    first = send("redact", source, {"areas": json.dumps({"1": json.loads(boxes_around(source, SECRET))["1"]})})
    with opened(first) as doc:
        assert SECRET not in doc[0].get_text() and SECRET in doc[1].get_text()  # only where it was marked


def test_text_split_over_letters_with_actual_text_is_removed():
    with pymupdf.open(stream=page_with_secret(), filetype="pdf") as doc:
        xref = doc[0].get_contents()[0]
        extra = f"\nBT /helv 12 Tf 50 400 Td /Span <</ActualText({SECRET})>> BDC (xxxxxxxxxxxxxxxx) Tj EMC ET\n"
        doc.update_stream(xref, doc.xref_stream(xref) + extra.encode())
        source = doc.tobytes()
    areas = {"1": json.loads(boxes_around(source, "NIK " + SECRET))["1"] + [[0.05, 0.5, 0.4, 0.54]]}
    assert not contains(send("redact", source, {"areas": json.dumps(areas)}).content, SECRET)


def test_pixels_of_an_image_are_removed():
    image = Image.new("RGB", (400, 100), "white")
    ImageDraw.Draw(image).rectangle((0, 0, 199, 99), fill="red")
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_image(pymupdf.Rect(100, 100, 500, 200), stream=buffer.getvalue())
        size = page.rect
        source = doc.tobytes()
    box = [90 / size.width, 90 / size.height, 305 / size.width, 210 / size.height]
    with opened(send("redact", source, {"areas": json.dumps({"1": [box]})})) as doc:
        for xref, *_ in doc[0].get_images():
            picture = pymupdf.Pixmap(doc, xref)
            colors = {picture.pixel(x, y)[:3] for x in range(0, picture.width, 7) for y in range(0, picture.height, 7)}
            assert (255, 0, 0) not in colors and len(colors) <= 2


def test_letters_drawn_as_shapes_are_removed_but_a_border_stays():
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.draw_rect(pymupdf.Rect(40, 40, 400, 300), color=(0, 0, 1))
        for x in range(100, 200, 20):
            page.draw_circle((x, 150), 8, fill=(1, 0, 0))
        source = doc.tobytes()
    with opened(send("redact", source, {"areas": json.dumps({"1": [[.15, .17, .36, .185]]})})) as doc:
        kinds = [(path["fill"], path["color"]) for path in doc[0].get_drawings()]
        assert not [kind for kind in kinds if kind[0] == (1.0, 0.0, 0.0)] and [kind for kind in kinds if kind[1] == (0.0, 0.0, 1.0)]


def test_other_places_with_the_same_content_are_emptied():
    with pymupdf.open(stream=page_with_secret(), filetype="pdf") as doc:
        page = doc[0]
        doc.set_metadata({"title": f"Slip {SECRET}", "author": "Budi"})
        doc.set_xml_metadata(f"<x>{SECRET}</x>")
        doc.set_toc([[1, f"NIK {SECRET}", 1], [1, "Bab dua", 2]])
        doc.embfile_add("asal.txt", SECRET.encode())
        page.add_text_annot((60, 104), f"cek {SECRET}")
        widget = pymupdf.Widget()
        widget.field_name, widget.field_type, widget.field_value = "nik", pymupdf.PDF_WIDGET_TYPE_TEXT, SECRET
        widget.rect = pymupdf.Rect(60, 100, 160, 118)
        page.add_widget(widget)
        source = doc.tobytes()
    response = send("redact", source, {"areas": boxes_around(source, "NIK " + SECRET)})
    assert not contains(response.content, SECRET)
    with opened(response) as doc:
        assert [entry[1] for entry in doc.get_toc()] == ["■■■", "Bab dua"]
        assert not doc.metadata["title"] and not doc.metadata["author"] and doc.embfile_count() == 0


def test_an_earlier_version_inside_the_file_is_dropped(tmp_path):
    """Word processors and signers append changes, so the old text can still stand in the file."""
    path = tmp_path / "a.pdf"
    path.write_bytes(page_with_secret())
    with pymupdf.open(str(path)) as doc:
        doc[0].insert_text((50, 300), "tambahan")
        doc.saveIncr()
    source = path.read_bytes()
    assert source.count(b"%%EOF") == 2
    response = send("redact", source, {"areas": boxes_around(source, SECRET)})
    assert response.content.count(b"%%EOF") == 1 and not contains(response.content, SECRET)


@pytest.mark.parametrize("areas,expected", [
    ("{}", "AREAS_MISSING"), ('{"1": []}', "AREAS_MISSING"), ("bukan", "AREAS_INVALID"), ("[1]", "AREAS_INVALID"),
    ('{"1": [[0, 0, 2, 1]]}', "AREAS_INVALID"), ('{"1": [[0.5, 0, 0.5, 1]]}', "AREAS_INVALID"), ('{"1": [[0, 0, NaN, 1]]}', "AREAS_INVALID"),
    ('{"9": [[0, 0, 0.5, 0.5]]}', "PAGE_OUT_OF_RANGE"),
])
def test_wrong_areas_are_explained(areas, expected):
    response = send("redact", TWO_PAGES, {"areas": areas})
    assert response.status_code == 400 and response.json()["error"] == expected


def test_found_text_is_not_written_to_the_log():
    assert send("find-text", TWO_PAGES, {"text": "tidak ada"}).json() == {"pages": {}, "count": 0}
    assert send("find-text", TWO_PAGES, {"text": "halaman"}).json()["count"] == 2
    assert send("find-text", TWO_PAGES, {"text": "  "}).json()["error"] == "TEXT_MISSING"
    assert not audit_logger.log_file.exists()


def test_one_large_picture_of_a_page():
    page = send("page-images", TWO_PAGES, {"first": 2, "large": True}).json()["pages"]
    assert len(page) == 1 and page[0]["page"] == 2 and page[0]["image"].startswith("data:image/jpeg")
    small = send("page-images", TWO_PAGES, {"first": 2, "last": 2}).json()["pages"][0]
    assert len(page[0]["image"]) > 2 * len(small["image"])
