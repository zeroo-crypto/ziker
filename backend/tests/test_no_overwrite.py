"""
The agent never replaces a file that is already in the folder, and a result that fails its check is never saved
"""

import subprocess
from pathlib import Path

import docx
import pymupdf
import pytest
from PIL import Image

from backend.app.core.exceptions import VerificationError
from backend.app.engine.ocr.ocr_engine import OCREngine
from backend.app.engine.office import office_converter as office_module
from backend.app.engine.office.office_converter import OfficeConverter
from backend.app.engine.pdf.pymupdf_engine import PyMuPDFEngine
from backend.app.engine.pdf.verifier import PDFVerifier
from backend.tests.test_agent_batch import TEXT, folder, make_plan, run, text_of, write_pdf  # noqa: F401

NOTE = b"\n% catatan pengguna"


def files_of(folder: Path) -> dict:
    return {path: path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def pages_of(path) -> int:
    with pymupdf.open(str(path)) as document:
        return len(document)


def write_word(path: Path, text: str) -> None:
    document = docx.Document()
    document.add_paragraph(text)
    document.save(str(path))


# --- Agent ---

@pytest.mark.parametrize("prompt", [
    "Gabungkan semua PDF di folder ini.",
    "Gabungkan semua PDF di folder ini lalu kompres.",
    "Gabungkan semua gambar di folder ini menjadi PDF.",
    "Beri watermark 'RAHASIA' ke semua dokumen di folder ini.",
    "Beri watermark 'DRAF' ke semua PDF di folder ini lalu kompres.",
    "Beri nomor halaman pada semua PDF di folder ini.",
    "Kompres semua PDF di folder ini.",
    "Putar 90 derajat semua PDF di folder ini.",
    "Jalankan OCR pada semua PDF di folder ini.",
    "Hapus halaman 2 dari semua PDF di folder ini.",
    "Ekstrak halaman 1 dari semua PDF di folder ini.",
    "Susun ulang semua PDF di folder ini.",
    "Pisahkan semua PDF di folder ini.",
    "Ubah pdf ke gambar untuk semua PDF di folder ini.",
    "Ubah dokumen docx di folder ini ke PDF.",
])
def test_second_run_leaves_every_existing_file_alone(folder, prompt):
    for name in "abc":
        write_pdf(folder / f"{name}.pdf", pages=3)
    for name in ("satu", "dua"):
        Image.new("RGB", (40, 30), "white").save(folder / f"{name}.png")
        write_word(folder / f"{name}.docx", f"Isi {name}")
    first = run(prompt, folder)
    assert first["status"] == "COMPLETED", first
    for path in first["final_outputs"]:  # the user has changed the results since
        with open(path, "ab") as result:
            result.write(NOTE)
    before = files_of(folder)

    second = run(prompt, folder)

    after = files_of(folder)
    changed = [path.name for path, content in before.items() if after.get(path) != content]
    assert changed == []
    made = [Path(path) for path in second["final_outputs"]]
    assert second["status"] == "COMPLETED" and made and not set(made) & set(before)
    assert all(path.is_file() for path in made)


def test_merge_with_an_earlier_result_in_the_folder(folder):
    earlier = folder / "merged.pdf"
    write_pdf(earlier, pages=5)
    before = earlier.read_bytes()
    report = run("Gabungkan semua PDF di folder ini.", folder)
    assert report["status"] == "COMPLETED", report
    assert earlier.read_bytes() == before
    assert Path(report["final_output"]).name == "merged_2.pdf" and pages_of(report["final_output"]) == 11


def test_merge_of_named_files_keeps_the_existing_result(folder):
    target = folder / "hasil.pdf"
    write_pdf(target, pages=1)
    before = target.read_bytes()
    report = run(f"Gabungkan '{folder / 'a.pdf'}' dan '{folder / 'b.pdf'}', simpan ke '{target}'", folder)
    assert report["status"] == "COMPLETED", report
    assert target.read_bytes() == before and Path(report["final_output"]).name == "hasil_2.pdf"


def test_word_document_does_not_replace_the_pdf_of_the_user(folder):
    write_word(folder / "a.docx", "Isi Word")
    before = (folder / "a.pdf").read_bytes()
    report = run("Ubah dokumen docx di folder ini ke PDF.", folder)
    assert report["status"] == "COMPLETED", report
    assert (folder / "a.pdf").read_bytes() == before
    assert "Isi Word" in text_of(folder / "a_2.pdf")


def test_plan_shows_the_name_that_will_be_used(folder):
    write_pdf(folder / "merged.pdf")
    prompt = "Gabungkan semua PDF di folder ini."
    plan = make_plan(prompt, folder)
    assert "merged_2.pdf”" in plan["steps"][-1]["description"]
    assert Path(run(prompt, folder, plan=plan)["final_output"]).name == "merged_2.pdf"


def test_parts_of_one_document_share_their_name(folder):
    write_pdf(folder / "x [1].pdf")
    parts = folder / "Split_Pages"
    parts.mkdir()
    old = parts / "x [1]_part1_p1-1.pdf"
    old.write_bytes(b"milik pengguna")
    run("Pisahkan semua PDF di folder ini.", folder)
    assert old.read_bytes() == b"milik pengguna"
    names = [p.name for p in parts.iterdir() if p.name.startswith("x")]
    assert sorted(names) == ["x [1]_2_part1_p1-1.pdf", "x [1]_2_part2_p2-2.pdf", old.name]


# --- Engine: the check comes before the file is replaced, so RESULT_INVALID tells the truth ---

ENGINE = PyMuPDFEngine()
TOOLS = {
    "merge": lambda a, b, out: ENGINE.merge_pdfs([a, b], out),
    "merge ke masukannya sendiri": lambda a, b, out: ENGINE.merge_pdfs([a, out], out),
    "compress": lambda a, b, out: ENGINE.compress_pdf(a, out),
    "rotate": lambda a, b, out: ENGINE.rotate_pages(a, out),
    "reorder": lambda a, b, out: ENGINE.reorder_pages(a, out, [2, 1]),
    "delete": lambda a, b, out: ENGINE.delete_pages(a, out, [1]),
    "extract": lambda a, b, out: ENGINE.extract_pages(a, out, [1]),
    "watermark": lambda a, b, out: ENGINE.add_watermark(a, out, "DRAF"),
    "numbers": lambda a, b, out: ENGINE.add_page_numbers(a, out),
    "metadata": lambda a, b, out: ENGINE.manage_metadata(a, out, {"title": "Baru"}),
    "images": lambda a, b, out: ENGINE.images_to_pdf([a.with_suffix(".png")], out),
}


@pytest.mark.parametrize("tool", TOOLS)
def test_result_that_fails_its_check_replaces_nothing(folder, monkeypatch, tool):
    Image.new("RGB", (40, 30), "white").save(folder / "a.png")
    before = files_of(folder)

    def refuse(*_args, **_kwargs):
        raise VerificationError("hasil sengaja ditolak")

    for check in ("verify_merge", "verify_compress", "verify_page_count"):
        monkeypatch.setattr(PDFVerifier, check, refuse)
    with pytest.raises(VerificationError):
        TOOLS[tool](folder / "a.pdf", folder / "b.pdf", folder / "c.pdf")
    assert files_of(folder) == before


def test_merge_into_one_of_its_own_inputs_is_checked_against_the_original(folder):
    ENGINE.merge_pdfs([folder / "a.pdf", folder / "b.pdf"], folder / "b.pdf")
    assert pages_of(folder / "b.pdf") == 4


def test_damaged_ocr_result_replaces_nothing(folder, monkeypatch):
    image, target = folder / "pindai.png", folder / "c.pdf"
    Image.new("RGB", (40, 30), "white").save(image)
    before = files_of(folder)
    engine = OCREngine()
    engine._tesseract_bin = image  # any existing file

    def tesseract(command, **_options):
        Path(command[2] + ".pdf").write_bytes(b"bukan pdf")
        return subprocess.CompletedProcess(command, 0, b"", b"")

    monkeypatch.setattr("backend.app.engine.ocr.ocr_engine.subprocess.run", tesseract)
    with pytest.raises(VerificationError):
        engine.make_searchable_pdf(image, target)
    assert files_of(folder) == before


@pytest.mark.parametrize("damaged", [False, True])
def test_libreoffice_result_never_replaces_an_existing_pdf(folder, monkeypatch, damaged):
    write_word(folder / "a.docx", "Isi Word")
    before = files_of(folder)
    converter = OfficeConverter()
    converter._soffice_bin = folder / "a.docx"  # any existing file

    def soffice(command, **_options):
        made = Path(command[command.index("--outdir") + 1]) / "a.pdf"
        made.write_bytes(b"bukan pdf") if damaged else write_pdf(made, pages=3)
        return subprocess.CompletedProcess(command, 0, b"", b"")

    monkeypatch.setattr(office_module.subprocess, "run", soffice)
    if damaged:
        with pytest.raises(VerificationError):
            converter.convert_to_pdf(folder / "a.docx", folder)
        assert files_of(folder) == before
    else:
        result = converter.convert_to_pdf(folder / "a.docx", folder)
        after = files_of(folder)
        assert Path(result.output_path).name == "a_2.pdf" and pages_of(result.output_path) == 3
        assert {path: after[path] for path in before} == before and len(after) == len(before) + 1
