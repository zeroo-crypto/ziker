"""
U5: PDF to Word and Excel. A value may never move to another place, and what is not a number may not become one.
"""

import datetime
import io
import json

import docx
import openpyxl
import pymupdf
import pytest
from docx.oxml.ns import qn
from docx.table import Table as WordTable
from PIL import Image

from backend.app.engine.pdf.layout import Paragraph, Picture, Table, read_page
from backend.app.engine.pdf.to_excel import Reading, guess_reading, value_of
from backend.app.engine.pdf.to_word import clean, font_name
from backend.app.main import app
from backend.app.privacy.audit_logger import audit_logger
from backend.tests.clients import page_client
from backend.tests.test_uploads import upload

client = page_client(app)
TEXT = ("Dengan hormat, bersama surat ini kami sampaikan bahwa rapat tahunan akan dilaksanakan pada hari Senin. "
        "Seluruh peserta diharapkan hadir tepat waktu dan membawa dokumen yang diperlukan untuk pembahasan anggaran.")


def send(route, content, data=None):
    return upload(route, "file", ["Laporan Budi.pdf"], content, data or {})


def word(content) -> docx.Document:
    response = send("to-word", content)
    assert response.status_code == 200, response.text
    return docx.Document(io.BytesIO(response.content))


def excel(content, **data) -> openpyxl.Workbook:
    response = send("to-excel", content, data)
    assert response.status_code == 200, response.text
    return openpyxl.load_workbook(io.BytesIO(response.content))


def made(draw, pages=1) -> bytes:
    with pymupdf.open() as doc:
        for number in range(pages):
            draw(doc.new_page(), number)
        return doc.tobytes()


def structure(content, page=0):
    with pymupdf.open(stream=content, filetype="pdf") as doc:
        return read_page(doc[page])


def rows_of(page, rows, xs, top=100, step=16, **style):
    for i, row in enumerate(rows):
        for x, text in zip(xs, row):
            if text:
                page.insert_text((x, top + i * step), text, fontsize=10, **style)


def boxed(page, rows, left=54, top=100, wide=110, high=22):
    for i, row in enumerate(rows):
        for j, text in enumerate(row):
            page.draw_rect(pymupdf.Rect(left + j * wide, top + i * high, left + (j + 1) * wide, top + (i + 1) * high), width=.6)
            if text:
                page.insert_text((left + j * wide + 5, top + i * high + 15), text, fontsize=10)


def statement(page, number=0):
    """Like a bank statement: no lines, and in every row either debit or credit is empty."""
    page.insert_text((54, 60), "MUTASI REKENING", fontsize=14)
    rows = [("Tanggal", "Keterangan", "Debit", "Kredit", "Saldo")]
    for i in range(number * 12, number * 12 + 12):
        rows.append((f"{i + 1:02d}/12/2026", f"Pembayaran nomor {i + 1}", "" if i % 2 else f"{i + 1}.500", f"{i + 1}.000" if i % 2 else "", f"{100 + i}.000,50"))
    rows_of(page, rows, (54, 130, 330, 420, 500))


# --- Reading the page ---

def test_empty_places_in_a_table_without_lines_stay_empty():
    tables = [e for e in structure(made(statement)).elements if isinstance(e, Table)]
    assert len(tables) == 1 and len(tables[0].cells) == 13
    for i, row in enumerate(tables[0].cells[1:]):
        debit, credit = row[2].text, row[3].text
        assert (debit, credit) == (("", f"{i + 1}.000") if i % 2 else (f"{i + 1}.500", ""))


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_a_page_on_its_side_is_read_like_the_others(rotation):
    def draw(page, _):
        page.insert_text((54, 60), "Judul Laporan", fontsize=18)
        page.insert_textbox(pymupdf.Rect(54, 80, 541, 140), TEXT, fontsize=11)
        boxed(page, [["Bulan", "Unit"], ["Januari", "120"], ["Februari", "98"]], top=160)
        page.set_rotation(rotation)

    elements = list(structure(made(draw)).elements)
    assert [type(e) for e in elements] == [Paragraph, Paragraph, Table]
    assert elements[1].text == TEXT and [[c.text for c in row] for row in elements[2].cells][1] == ["Januari", "120"]


def test_columns_are_read_one_after_the_other():
    def draw(page, _):
        page.insert_text((54, 60), "Buletin", fontsize=20)
        for i, x in enumerate((54, 306)):
            page.insert_textbox(pymupdf.Rect(x, 80, x + 235, 700), f"Kolom{i + 1} " + (TEXT + "\n\n") * 3, fontsize=10)

    layout = structure(made(draw))
    assert [len(band.columns) for band in layout.bands] == [1, 2]
    text = " ".join(e.text for e in layout.elements)
    assert text.index("Buletin") < text.index("Kolom1") < text.rindex("anggaran.", 0, text.index("Kolom2")) < text.index("Kolom2")


def test_a_list_is_not_a_table():
    def draw(page, _):
        for i, mark in enumerate(("(a)", "(b)", "(c)", "(d)")):
            page.insert_text((60, 100 + i * 34), mark, fontsize=10)
            page.insert_text((90, 100 + i * 34), "Butir yang cukup panjang sampai mendekati tepi kanan halaman ini, lalu berlanjut di", fontsize=10)
            page.insert_text((90, 112 + i * 34), "baris kedua.", fontsize=10)

    elements = list(structure(made(draw)).elements)
    assert [(type(e), e.kind) for e in elements] == [(Paragraph, "item")] * 4 and all(len(e.rows) == 2 for e in elements)


def test_merged_cells_and_fill():
    def draw(page, _):
        page.draw_rect(pymupdf.Rect(54, 100, 254, 122), fill=(.8, .9, 1), width=.6)
        page.insert_text((60, 115), "Penjualan", fontsize=10)
        boxed(page, [["Jan", "Feb"], ["1", "2"]], top=122, wide=100)

    table = next(e for e in structure(made(draw)).elements if isinstance(e, Table))
    assert table.cells[0][0].across == 2 and table.cells[0][1] is None and table.cells[0][0].fill in (0xCCE5FF, 0xCCE6FF)


def test_a_chart_becomes_a_picture_with_its_words():
    def draw(page, _):
        page.insert_text((54, 60), "Grafik penjualan", fontsize=11)
        for i, height in enumerate((40, 75, 55, 110)):
            page.draw_rect(pymupdf.Rect(90 + i * 60, 350 - height, 130 + i * 60, 350), fill=(.2, .5, .95), color=None)
            page.insert_text((98 + i * 60, 364), f"T{i + 1}", fontsize=9)
        page.draw_line((80, 350), (340, 350))
        page.draw_line((80, 230), (80, 350))

    elements = list(structure(made(draw)).elements)
    assert [type(e) for e in elements] == [Paragraph, Picture] and [p.text for p in elements[1].words] == ["T1", "T2", "T3", "T4"]


# --- Word ---

def test_word_keeps_text_look_and_table():
    def draw(page, _):
        page.insert_text((54, 60), "Judul Besar", fontsize=20, fontname="hebo")
        page.insert_textbox(pymupdf.Rect(54, 80, 541, 140), TEXT, fontsize=11)
        page.insert_text((54, 160), "Miring", fontsize=11, fontname="heit", color=(1, 0, 0))
        boxed(page, [["Bulan", "Unit"], ["Januari", "120"]], top=180)

    doc = word(made(draw))
    texts = [p.text for p in doc.paragraphs if p.text.strip()]
    assert texts == ["Judul Besar", TEXT, "Miring"]
    title, _, slanted = [p for p in doc.paragraphs if p.text.strip()]
    assert title.style.name == "Heading 1" and title.runs[0].bold and title.runs[0].font.size.pt == 20 and title.runs[0].font.name == "Arial"
    assert slanted.runs[0].italic and str(slanted.runs[0].font.color.rgb) == "FF0000"
    assert [[c.text for c in row.cells] for row in doc.tables[0].rows] == [["Bulan", "Unit"], ["Januari", "120"]]


def test_word_starts_every_page_on_a_new_page():
    doc = word(made(statement, pages=3))
    assert len(doc.sections) == 3 and len(doc.tables) == 3
    assert [round(s.page_width.pt) for s in doc.sections] == [595] * 3


def test_word_has_real_columns_and_bullets():
    def draw(page, _):
        for i, x in enumerate((54, 306)):
            page.insert_textbox(pymupdf.Rect(x, 80, x + 235, 400), (TEXT + "\n\n") * 2, fontsize=10)
        for i, text in enumerate(("satu", "dua")):
            page.insert_text((60, 500 + i * 16), f"• {text}", fontsize=10)

    doc = word(made(draw))
    assert '"2"' in "".join(f'"{cols.get(qn("w:num"))}"' for cols in doc.element.body.iter(qn("w:cols")))
    assert [p.text for p in doc.paragraphs if p.style.name == "List Bullet"] == ["satu", "dua"]


def picture(color, size=(40, 40)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, "PNG")
    return buffer.getvalue()


def test_word_puts_a_picture_beside_or_behind_the_text():
    def draw(page, _):
        page.insert_image(page.rect, stream=picture("navy", (60, 85)), keep_proportion=False)
        page.insert_image(pymupdf.Rect(54, 92, 66, 104), stream=picture("red"))
        page.insert_text((80, 102), "Teks putih di atas gambar", fontsize=11, color=(1, 1, 1))

    doc = word(made(draw))
    anchors = list(doc.element.body.iter(qn("wp:anchor")))
    assert sorted(a.get("behindDoc") for a in anchors) == ["0", "1"] and not list(doc.element.body.iter(qn("wp:inline")))
    assert "Teks putih di atas gambar" in "\n".join(p.text for p in doc.paragraphs)


def test_word_does_not_show_a_recognized_scan_twice():
    def draw(page, _):
        page.insert_image(page.rect, stream=picture("white", (60, 85)), keep_proportion=False)
        page.insert_text((80, 102), "Teks hasil OCR yang tidak terlihat", fontsize=11, render_mode=3)

    doc = word(made(draw))
    assert not list(doc.element.body.iter(qn("w:drawing"))) and "Teks hasil OCR" in doc.paragraphs[0].text


@pytest.mark.parametrize("name,expected", [
    ("ABCDEF+Helvetica-Bold", "Arial"), ("TimesNewRomanPS-BoldItalicMT", "Times New Roman"), ("NimbusSans-Regular", "Arial"),
    ("CourierNewPSMT", "Courier New"), ("ArialMT", "Arial"),
])
def test_fonts_get_the_name_windows_knows(name, expected):
    assert font_name(name) == expected


def test_control_characters_do_not_break_the_file():
    """XML does not allow them, and some PDFs have them in their text."""
    assert clean("Awal\x01\x0b akhir\ud800\ufffe\t") == "Awal akhir\t"


# --- Excel ---

ID, EN = Reading(True, True), Reading(False, False)


@pytest.mark.parametrize("text,reading,value", [
    ("1.250.000", ID, 1250000), ("Rp 980.500,50", ID, 980500.5), ("Rp1.000,-", ID, 1000), ("-3,5%", ID, -.035), ("(450.000)", ID, -450000),
    ("120", ID, 120), ("0", ID, 0), ("0,75", ID, .75), ("1,250,000.75", EN, 1250000.75), ("$ 12.5", EN, 12.5), ("- 5", ID, -5),
    ("05/11/2026", ID, datetime.date(2026, 11, 5)), ("05/11/2026", EN, datetime.date(2026, 5, 11)),
])
def test_numbers_and_dates_become_values(text, reading, value):
    assert value_of(text, reading)[0] == value


@pytest.mark.parametrize("text", [
    "3174000011112222", "081234567890", "0012345678", "1.2.3", "007", "+62 812 3456", "022-123456", "=1+1", "12 kg", "1.25.000",
    "9876543210", "31/02/2026", "(12", "-", "", "A1", "1/2", "12:30", "1,2,3",
])
def test_what_is_not_an_amount_stays_text(text):
    assert value_of(text, ID) == (text, None)


@pytest.mark.parametrize("texts,comma", [(["1.250.000,50"], True), (["1,250.50", "12.5"], False), (["1.430"], True), (["12,5", "3,25"], True)])
def test_the_way_numbers_are_written_is_found(texts, comma):
    assert guess_reading(texts).comma is comma
    assert guess_reading(texts, "point").comma is False


def test_a_table_over_several_pages_is_one_sheet():
    book = excel(made(statement, pages=3))
    assert book.sheetnames == ["Tabel 1"]
    sheet = book["Tabel 1"]
    assert sheet.max_row == 37 and [c.value for c in sheet[1]] == ["Tanggal", "Keterangan", "Debit", "Kredit", "Saldo"]
    for i in range(36):
        date, _, debit, credit, balance = [c.value for c in sheet[i + 2]]
        assert (debit, credit) == ((None, (i + 1) * 1000) if i % 2 else ((i + 1) * 1000 + 500, None)) and balance == (100 + i) * 1000 + .5


def test_identity_numbers_and_formulas_stay_text():
    content = made(lambda page, _: boxed(page, [["NIK", "Telepon", "Rumus"], ["3174000011112222", "081234567890", '=HYPERLINK("x")'], ["3273000099998888", "0215550000", "+1"]], wide=150))
    sheet = excel(content)["Tabel 1"]
    assert [c.value for c in sheet[2]] == ["3174000011112222", "081234567890", '=HYPERLINK("x")']
    assert sheet["C2"].data_type == "s" and sheet["A2"].number_format == "@"


def test_everything_has_one_sheet_for_each_page():
    def draw(page, number):
        page.insert_text((54, 60), f"Judul {number + 1}", fontsize=16)
        boxed(page, [["a", "1.500"], ["b", "2.500"]])

    book = excel(made(draw, pages=2), everything="true")
    assert book.sheetnames == ["Halaman 1", "Halaman 2"]
    assert book["Halaman 2"]["A1"].value == "Judul 2" and book["Halaman 2"]["B3"].value == 2500


@pytest.mark.parametrize("route,draw,expected", [
    ("to-excel", lambda p, _: p.insert_textbox(pymupdf.Rect(54, 80, 541, 200), TEXT, fontsize=11), "NO_TABLES"),
    ("to-excel", lambda p, _: p.insert_image(p.rect, stream=picture("white")), "NO_TEXT"),
    ("to-word", lambda p, _: p.insert_image(p.rect, stream=picture("white")), "NO_TEXT"),
])
def test_nothing_to_convert_is_explained(route, draw, expected):
    assert send(route, made(draw)).json()["error"] == expected


def test_scanned_pages_between_others_are_counted():
    def draw(page, number):
        if number == 1:
            page.insert_image(page.rect, stream=picture("gray", (60, 85)), keep_proportion=False)
        else:
            page.insert_textbox(pymupdf.Rect(54, 80, 541, 200), TEXT, fontsize=11)

    response = send("to-word", made(draw, pages=3))
    assert response.headers["X-Scanned-Pages"] == "1"


def test_the_log_has_numbers_but_no_content():
    send("to-excel", made(statement))
    record = json.loads(audit_logger.log_file.read_text(encoding="utf-8"))
    assert record["tool_name"] == "pdf_to_excel" and record["meta"]["tables"] == 1 and "Pembayaran" not in json.dumps(record)
