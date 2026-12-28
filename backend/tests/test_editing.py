"""
U4: cropping, signatures, forms, repair. The result has to look like the preview, also on pages that are turned.
"""

import io
import json

import pymupdf
import pytest
from PIL import Image

from backend.app.main import app
from backend.app.privacy.audit_logger import audit_logger
from backend.tests.clients import page_client
from backend.tests.test_uploads import LOCKED, SIGNATURE, TWO_PAGES, upload

client = page_client(app)


def send(route, content, data=None):
    return upload(route, "file", ["Kontrak Budi.pdf"], content, data or {})


def opened(response) -> pymupdf.Document:
    assert response.status_code == 200, response.text
    return pymupdf.open(stream=response.content, filetype="pdf")


def drawn(rotation=0, media=None) -> bytes:
    """A page with colours that tell where one is looking."""
    with pymupdf.open() as doc:
        for _ in range(2):
            page = doc.new_page()
            if media:
                doc.xref_set_key(page.xref, "MediaBox", media)
                page = doc.reload_page(page)
            page.draw_rect(pymupdf.Rect(100, 150, 250, 260), fill=(1, 0, 0), color=None)
            page.draw_rect(pymupdf.Rect(300, 400, 420, 700), fill=(0, 0, 1), color=None)
            page.set_rotation(rotation)
        return doc.tobytes()


def seen(content: bytes, box=None, page=0) -> Image.Image:
    with pymupdf.open(stream=content, filetype="pdf") as doc:
        page = doc[page]
        w, h = page.rect.width, page.rect.height
        clip = pymupdf.Rect(box[0] * w, box[1] * h, box[2] * w, box[3] * h) if box else None
        picture = page.get_pixmap(clip=clip, dpi=72, alpha=False)
        return Image.frombytes("RGB", (picture.width, picture.height), picture.samples)


def difference(a: Image.Image, b: Image.Image) -> float:
    """Part of the pixels that clearly differ."""
    b = b.resize(a.size)
    return sum(abs(x[0] - y[0]) + abs(x[1] - y[1]) + abs(x[2] - y[2]) > 150 for x, y in zip(a.getdata(), b.getdata())) / (a.width * a.height)


# --- Cropping ---

@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("media", [None, "[10 20 605 862]"])
def test_crop_shows_what_was_chosen(rotation, media):
    source, box = drawn(rotation, media), [.1, .12, .77, .81]
    result = send("crop", source, {"box": json.dumps(box), "pages": "all"})
    for page in (0, 1):
        assert difference(seen(source, box, page), seen(result.content, page=page)) < .02


def test_crop_twice_and_only_one_page():
    once = send("crop", drawn(), {"box": "[0.1, 0.1, 0.9, 0.9]", "pages": "all"}).content
    twice = send("crop", once, {"box": "[0.1, 0.1, 0.9, 0.9]", "pages": "2"}).content
    assert difference(seen(once, [.1, .1, .9, .9], 1), seen(twice, page=1)) < .02
    assert seen(twice, page=0).size == seen(once, page=0).size


@pytest.mark.parametrize("data,expected", [
    ({"box": "", "pages": "all"}, "AREAS_INVALID"), ({"box": "[0, 0, 1]", "pages": "all"}, "AREAS_INVALID"),
    ({"box": "[0, 0, 0.5, 0.5]", "pages": "7"}, "PAGE_OUT_OF_RANGE"), ({"box": "[0, 0, 0.5, 0.5]", "pages": "satu"}, "PAGES_NOT_NUMBERS"),
])
def test_wrong_crop_is_explained(data, expected):
    assert send("crop", TWO_PAGES, data).json()["error"] == expected


# --- Signatures ---

@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_signature_stands_upright_where_it_was_put(rotation):
    with pymupdf.open() as doc:
        for _ in range(3):
            doc.new_page().set_rotation(rotation)
        source = doc.tobytes()
    w, h = seen(source).size
    box = [.2, .3, .2 + 200 / w, .3 + 100 / h]  # the picture is 2:1, red on the left, blue on the right
    result = send("sign", source, {"image": SIGNATURE, "box": json.dumps(box), "pages": "2"})
    picture = seen(result.content, page=1)
    left, top = int(.2 * w), int(.3 * h)
    assert picture.getpixel((left + 50, top + 50)) == (255, 0, 0) and picture.getpixel((left + 150, top + 50)) == (0, 0, 255)
    assert picture.getpixel((left - 8, top + 50)) == (255, 255, 255) == picture.getpixel((left + 50, top + 108))
    assert all(seen(result.content, page=n).getcolors() == [(w * h, (255, 255, 255))] for n in (0, 2))


def test_signature_on_every_page_is_stored_once():
    result = send("sign", TWO_PAGES, {"image": SIGNATURE, "box": "[0.5, 0.8, 0.8, 0.9]", "pages": "all"})
    with opened(result) as doc:
        assert len({image[0] for page in doc for image in page.get_images()}) == 1
        assert [len(page.get_images()) for page in doc] == [1, 1] and "Halaman satu" in doc[0].get_text()


def test_signature_ignores_a_scale_left_open_by_the_page():
    with pymupdf.open(stream=TWO_PAGES, filetype="pdf") as doc:
        xref = doc[0].get_contents()[0]
        doc.update_stream(xref, b"0.1 0 0 0.1 0 0 cm\n" + doc.xref_stream(xref))
        source = doc.tobytes()
    picture = seen(send("sign", source, {"image": SIGNATURE, "box": "[0.2, 0.3, 0.6, 0.4]", "pages": "1"}).content)
    assert (255, 0, 0) in {picture.getpixel((x, int(.35 * picture.height))) for x in range(picture.width)}


@pytest.mark.parametrize("image,expected", [(None, "SIGNATURE_MISSING"), (("ttd.png", b"rusak", "image/png"), "IMAGE_UNREADABLE"), (("ttd.exe", b"MZ", "image/png"), "FILE_TYPE")])
def test_wrong_signature_is_explained(image, expected):
    data = {"box": "[0, 0, 0.5, 0.5]", "pages": "all", **({"image": image} if image else {})}
    assert send("sign", TWO_PAGES, data).json()["error"] == expected


# --- Forms ---

def form(rotation=0) -> bytes:
    with pymupdf.open() as doc:
        page = doc.new_page()
        for name, kind, rect, more in [
            ("nama", pymupdf.PDF_WIDGET_TYPE_TEXT, (50, 50, 250, 70), {"text_maxlen": 12}),
            ("alamat", pymupdf.PDF_WIDGET_TYPE_TEXT, (50, 80, 250, 130), {"field_flags": pymupdf.PDF_TX_FIELD_IS_MULTILINE}),
            ("nomor", pymupdf.PDF_WIDGET_TYPE_TEXT, (300, 50, 400, 70), {"field_flags": 1, "field_value": "tetap"}),
            ("setuju", pymupdf.PDF_WIDGET_TYPE_CHECKBOX, (50, 140, 65, 155), {}),
            ("kota", pymupdf.PDF_WIDGET_TYPE_COMBOBOX, (50, 170, 200, 190), {"choice_values": ["Jakarta", "Bandung"], "field_value": "Jakarta"}),
        ]:
            widget = pymupdf.Widget()
            widget.field_name, widget.field_type, widget.rect = name, kind, pymupdf.Rect(rect)
            for key, value in more.items():
                setattr(widget, key, value)
            page.add_widget(widget)
        # PyMuPDF does not make groups of radio buttons, so this one is written by hand.
        parent, kids = doc.get_new_xref(), []
        doc.update_object(parent, "<<>>")
        for i, state in enumerate(("Pria", "Wanita")):
            on, off, kid = (doc.get_new_xref() for _ in range(3))
            for xref, drawing in ((on, b"4 4 6 6 re f"), (off, b"0 0 14 14 re S")):
                doc.update_object(xref, "<</Type/XObject/Subtype/Form/BBox[0 0 14 14]>>")
                doc.update_stream(xref, drawing)
            doc.update_object(kid, f"<</Type/Annot/Subtype/Widget/Parent {parent} 0 R/Rect[50 {600 - i * 30} 64 {614 - i * 30}]/AS/Off/F 4"
                                   f"/P {page.xref} 0 R/AP<</N<</{state} {on} 0 R/Off {off} 0 R>>>>>>")
            kids.append(f"{kid} 0 R")
        doc.update_object(parent, f"<</FT/Btn/Ff 49152/T(kelamin)/V/Off/Kids[{' '.join(kids)}]>>")
        for xref, key, extra in ((page.xref, "Annots", kids), (doc.pdf_catalog(), "AcroForm/Fields", [f"{parent} 0 R"])):
            doc.xref_set_key(xref, key, doc.xref_get_key(xref, key)[1].rstrip("]") + " " + " ".join(extra) + "]")
        page.set_rotation(rotation)
        return doc.tobytes()


def fields_of(content):
    return send("form-fields", content).json()["fields"]


def by_name(fields):
    return {field["name"] if field["kind"] != "radio" else f"radio{field['id']}": field for field in fields}


@pytest.mark.parametrize("rotation", [0, 90])
def test_fields_are_listed_with_their_place(rotation):
    source = form(rotation)
    fields = fields_of(source)
    assert [field["kind"] for field in fields] == ["text", "text", "check", "choice", "radio", "radio"]
    assert "nomor" not in by_name(fields)  # read only
    assert by_name(fields)["alamat"]["multiline"] and by_name(fields)["nama"]["limit"] == 12
    assert by_name(fields)["kota"]["choices"] == [["Jakarta", "Jakarta"], ["Bandung", "Bandung"]]
    box = by_name(fields)["nama"]["box"]
    assert box == pytest.approx([50 / 595, 50 / 842, 250 / 595, 70 / 842] if not rotation else [1 - 70 / 842, 50 / 595, 1 - 50 / 842, 250 / 595], abs=.002)


@pytest.mark.parametrize("flatten", [False, True])
def test_answers_are_in_the_result(flatten):
    source = form()
    fields = by_name(fields_of(source))
    radios = [field for field in fields.values() if field["kind"] == "radio"]
    answers = {
        fields["nama"]["id"]: "Budi Santoso Panjang", fields["alamat"]["id"]: "Jalan Melati 5\nBandung é",
        fields["setuju"]["id"]: True, fields["kota"]["id"]: "Bandung", radios[1]["id"]: True, radios[0]["id"]: False,
    }
    response = send("fill-form", source, {"values": json.dumps(answers), "flatten": flatten})
    with opened(response) as doc:
        text = doc[0].get_text()
        assert "Budi Santoso" in text and "Panjang" not in text and "Jalan Melati 5" in text and "Bandung é" in text and "Jakarta" not in text
        if flatten:
            assert not list(doc[0].widgets())
        else:
            now = [(widget.field_name, widget.field_value) for widget in doc[0].widgets() if widget.field_name != "nomor"]
            assert dict(now[:4]) == {"nama": "Budi Santoso", "alamat": "Jalan Melati 5\nBandung é", "setuju": "Yes", "kota": "Bandung"}
            assert [value for name, value in now if name == "kelamin"] == ["Off", "Wanita"]
    assert difference(seen(source), seen(response.content)) > 0


def test_a_ticked_answer_can_be_taken_back():
    source = form()
    fields = by_name(fields_of(source))
    ticked = send("fill-form", source, {"values": json.dumps({fields["setuju"]["id"]: True})}).content
    field = by_name(fields_of(ticked))["setuju"]
    assert field["value"] is True
    again = send("fill-form", ticked, {"values": json.dumps({field["id"]: False})}).content
    assert by_name(fields_of(again))["setuju"]["value"] is False


@pytest.mark.parametrize("values", ["bukan", "[1]", '{"999999": "x"}', '{"a": "x"}'])
def test_wrong_answers_are_explained(values):
    assert send("fill-form", form(), {"values": values}).json()["error"] == "FIELDS_INVALID"


def test_answers_are_not_written_to_the_log():
    source = form()
    send("fill-form", source, {"values": json.dumps({by_name(fields_of(source))["nama"]["id"]: "Budi"})})
    log = audit_logger.log_file.read_text(encoding="utf-8")
    assert log.count("\n") == 1 and "Budi" not in log


# --- Repair ---

def many_pages() -> bytes:
    with pymupdf.open() as doc:
        for i in range(12):
            doc.new_page().insert_text((50, 80), f"Isi halaman {i + 1}")
        return doc.tobytes()


@pytest.mark.parametrize("damage", [
    lambda d: d[:-300], lambda d: d.replace(b"startxref", b"startxxxx"), lambda d: b"sampah\n" * 300 + d, lambda d: d.replace(b"\nxref", b"\nxxxx"),
], ids=["tail missing", "no startxref", "junk in front", "no xref"])
def test_damaged_file_is_complete_again(damage):
    response = send("repair", damage(many_pages()))
    with opened(response) as doc:
        assert not doc.is_repaired and [page.get_text().strip() for page in doc] == [f"Isi halaman {i + 1}" for i in range(12)]
    assert response.headers["X-Pages-Recovered"] == "12"


def test_pages_of_an_unfinished_download_are_saved():
    """Many programs write the list of pages at the end, and that is what a download that stopped is missing."""
    source = many_pages()
    with pymupdf.open(stream=source, filetype="pdf") as doc:
        roots = [doc.pdf_catalog(), int(doc.xref_get_key(doc.pdf_catalog(), "Pages")[1].split()[0])]
    for xref in roots:
        source = source.replace(f"\n{xref} 0 obj".encode(), b"\nxx 0 xxx")
    with opened(send("repair", source[:int(len(source) * .8)])) as doc:
        assert not doc.is_repaired and len(doc) >= 6 and doc[0].get_text().startswith("Isi halaman")


@pytest.mark.parametrize("content,expected", [(b"rusak", "REPAIR_FAILED"), (b"%PDF-1.7\n" + bytes(range(256)) * 9, "REPAIR_FAILED"), (LOCKED, "PDF_LOCKED")])
def test_what_cannot_be_repaired_is_explained(content, expected):
    response = send("repair", content)
    assert response.status_code == 400 and response.json()["error"] == expected


def test_a_healthy_file_is_told_apart():
    response = send("repair", TWO_PAGES)
    assert response.headers["X-Was-Damaged"] == "0" and response.headers["X-Pages-Recovered"] == "2"
