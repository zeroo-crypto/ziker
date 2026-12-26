"""
B3: an instruction for "all documents in this folder" reaches every matching file
"""

from pathlib import Path

import docx
import pymupdf
import pytest

from backend.app.core.config import settings
from backend.app.engine.filesystem import fs_engine as fs_module
from backend.app.main import app
from backend.tests.clients import page_client

client = page_client(app)
TEXT = "Isi dokumen yang cukup panjang untuk dilewati OCR"


def write_pdf(path: Path, pages: int = 2) -> None:
    with pymupdf.open() as document:
        for number in range(1, pages + 1):
            document.new_page().insert_text((50, 80), f"{TEXT} {path.stem} {number}")
        document.save(str(path))


@pytest.fixture
def folder(tmp_path) -> Path:
    settings.add_allowed_root(tmp_path)
    work = tmp_path / "kerja"
    work.mkdir()
    for name in ("a.pdf", "b.pdf", "c.pdf"):
        write_pdf(work / name)
    (work / "catatan.txt").write_text("bukan PDF", encoding="utf-8")
    return work


@pytest.fixture
def recycled(monkeypatch, tmp_path):
    """Stands in for the Recycle Bin. Files are kept, and nothing outside tmp_path is accepted."""
    names = []
    bin_folder = tmp_path / "tempat_sampah"
    bin_folder.mkdir()

    def fake_recycle(path):
        source = Path(path).resolve()
        assert source.is_relative_to(tmp_path.resolve()), f"di luar folder tes: {source}"
        names.append(source.name)
        source.rename(bin_folder / source.name)

    monkeypatch.setattr(fs_module.send2trash, "send2trash", fake_recycle)
    return names


def make_plan(prompt: str, folder: Path) -> dict:
    response = client.post("/api/agent/plan", json={"prompt": prompt, "source_dir": str(folder)})
    assert response.status_code == 200, response.text
    return response.json()["plan"]


def run(prompt: str, folder: Path, confirmed: bool = False, plan: dict | None = None) -> dict:
    body = {"plan": plan or make_plan(prompt, folder), "prompt": prompt, "confirmed": confirmed}
    response = client.post("/api/agent/execute", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def text_of(path: Path) -> str:
    with pymupdf.open(str(path)) as document:
        return "\n".join(page.get_text() for page in document)


@pytest.mark.parametrize("prompt,expected", [
    ("Beri watermark 'RAHASIA' ke semua dokumen di folder ini.", "watermarked_{}.pdf"),
    ("Beri nomor halaman pada semua PDF di folder ini.", "numbered_{}.pdf"),
    ("Kompres semua PDF di folder ini.", "Compressed/{}_compressed.pdf"),
    ("Putar 90 derajat semua PDF di folder ini.", "rotated_90deg_{}.pdf"),
    ("Jalankan OCR pada semua PDF di folder ini.", "searchable_{}.pdf"),
    ("Hapus halaman 2 dari semua PDF di folder ini.", "modified_{}.pdf"),
    ("Ekstrak halaman 1 dari semua PDF di folder ini.", "extracted_pages_{}.pdf"),
    ("Susun ulang semua PDF di folder ini.", "reordered_{}.pdf"),
    ("Pisahkan semua PDF di folder ini.", "Split_Pages/{}_part2_p2-2.pdf"),
    ("Ubah pdf ke gambar untuk semua PDF di folder ini.", "images_output/{}_page_2.png"),
    ("Salin semua PDF di folder ini.", "copy_{}.pdf"),
    ("Beri watermark 'DRAF' ke semua PDF di folder ini lalu kompres.", "watermarked_{}_compressed.pdf"),
])
def test_every_matching_file_is_processed(folder, prompt, expected):
    report = run(prompt, folder)
    assert report["status"] == "COMPLETED", report
    for name in "abc":
        assert (folder / expected.format(name)).is_file(), sorted(p.name for p in folder.rglob("*"))
    assert (report["files_total"], report["files_succeeded"], report["files_failed"]) == (3, 3, 0)
    assert [entry["name"] for entry in report["file_results"]] == ["a.pdf", "b.pdf", "c.pdf"]
    assert (folder / "catatan.txt").read_text(encoding="utf-8") == "bukan PDF"


def test_each_result_holds_its_own_document(folder):
    run("Beri watermark 'RAHASIA' ke semua dokumen di folder ini.", folder)
    for name in "abc":
        text = text_of(folder / f"watermarked_{name}.pdf")
        assert "RAHASIA" in text and f"{TEXT} {name} 1" in text
        assert "RAHASIA" not in text_of(folder / f"{name}.pdf")


def test_damaged_file_does_not_stop_the_others_and_is_reported(folder):
    (folder / "b.pdf").write_bytes(b"bukan pdf")
    report = run("Beri watermark 'RAHASIA' ke semua dokumen di folder ini.", folder)
    assert report["status"] == "PARTIAL"
    assert (report["files_total"], report["files_succeeded"], report["files_failed"]) == (3, 2, 1)
    failed = [entry for entry in report["file_results"] if not entry["success"]]
    assert [entry["name"] for entry in failed] == ["b.pdf"] and failed[0]["error"]
    assert (folder / "watermarked_a.pdf").exists() and (folder / "watermarked_c.pdf").exists()


def test_run_where_every_file_fails_is_a_failure(folder):
    for name in "abc":
        (folder / f"{name}.pdf").write_bytes(b"bukan pdf")
    report = run("Beri nomor halaman pada semua PDF di folder ini.", folder)
    assert report["status"] == "FAILED" and report["files_failed"] == 3


def test_folder_without_a_match_is_a_failure(tmp_path):
    settings.add_allowed_root(tmp_path)
    empty = tmp_path / "kosong"
    empty.mkdir()
    assert run("Kompres semua PDF di folder ini.", empty)["status"] == "FAILED"


def test_merge_stops_when_one_file_failed_before_it(folder):
    (folder / "b.pdf").write_bytes(b"bukan pdf")
    report = run("Beri watermark 'DRAF' ke semua PDF di folder ini lalu gabungkan.", folder)
    assert report["status"] == "FAILED"
    assert not (folder / "combined_document.pdf").exists()


def test_files_named_in_the_instruction_are_all_processed(folder):
    prompt = f"Beri nomor halaman pada '{folder / 'a.pdf'}' dan '{folder / 'c.pdf'}'"
    report = run(prompt, folder)
    assert report["status"] == "COMPLETED" and report["files_total"] == 2
    assert (folder / "numbered_a.pdf").exists() and (folder / "numbered_c.pdf").exists()
    assert not (folder / "numbered_b.pdf").exists()


def test_single_output_name_never_overwrites_another_result(folder):
    target = folder / "hasil.pdf"
    prompt = f"Beri watermark 'DRAF' ke semua PDF di folder ini, beri nomor halaman, simpan ke '{target}'"
    report = run(prompt, folder)
    outputs = [path for entry in report["file_results"] for path in entry["outputs"]]
    assert len(outputs) == len(set(outputs)) == 3
    for name, path in zip("abc", outputs):
        assert f"{TEXT} {name} 1" in text_of(Path(path))


def test_relative_destination_is_inside_the_working_folder(folder):
    report = run("Cari semua PDF kurang dari 20 MB, kompres, dan simpan hasilnya ke folder Compressed.", folder)
    assert report["status"] == "COMPLETED"
    assert sorted(p.name for p in (folder / "Compressed").iterdir()) == [f"{n}_compressed.pdf" for n in "abc"]


def test_word_documents_are_matched_by_their_own_type(folder):
    for name in ("satu.docx", "dua.docx"):
        document = docx.Document()
        document.add_paragraph(f"Isi {name}")
        document.save(str(folder / name))
    report = run("Ubah dokumen docx di folder ini ke PDF.", folder)
    assert report["status"] == "COMPLETED" and report["files_total"] == 2
    assert "Isi satu.docx" in text_of(folder / "satu.pdf") and "Isi dua.docx" in text_of(folder / "dua.pdf")


def test_text_of_every_file_is_returned(folder):
    report = run("Ekstrak teks dari semua PDF di folder ini.", folder)
    for name in "abc":
        assert f"{TEXT} {name} 1" in report["extracted_text"]


# --- Actions that move or delete files (ADR-003) ---

def test_plan_names_the_files_before_the_user_confirms(folder, recycled):
    plan = make_plan("Hapus semua dokumen di folder ini.", folder)
    assert plan["requires_confirmation"] is True
    assert [Path(p).name for p in plan["files"]] == ["a.pdf", "b.pdf", "c.pdf"]
    assert plan["estimated_files_affected"] == 3
    assert run("Hapus semua dokumen di folder ini.", folder, plan=plan)["status"] == "AWAITING_CONFIRMATION"
    assert recycled == []


def test_only_files_shown_in_the_plan_are_recycled(folder, recycled):
    prompt = "Hapus semua dokumen di folder ini."
    plan = make_plan(prompt, folder)
    write_pdf(folder / "baru.pdf")
    report = run(prompt, folder, confirmed=True, plan=plan)
    assert report["status"] == "COMPLETED" and report["files_total"] == 3
    assert recycled == ["a.pdf", "b.pdf", "c.pdf"]
    assert (folder / "baru.pdf").exists() and (folder / "catatan.txt").exists()


def test_move_puts_every_file_inside_the_folder(folder, recycled):
    archive = folder / "Arsip"
    report = run(f"Pindahkan semua PDF di folder ini ke folder '{archive}'", folder, confirmed=True)
    assert report["status"] == "COMPLETED"
    assert sorted(p.name for p in archive.iterdir()) == ["a.pdf", "b.pdf", "c.pdf"]
    assert sorted(p.name for p in folder.iterdir()) == ["Arsip", "catatan.txt"]


def test_move_never_replaces_an_existing_file(folder, recycled):
    archive = folder / "Arsip"
    archive.mkdir()
    (archive / "b.pdf").write_bytes(b"versi lama")
    report = run(f"Pindahkan semua PDF di folder ini ke folder '{archive}'", folder, confirmed=True)
    assert report["status"] == "PARTIAL" and report["files_failed"] == 1
    assert (archive / "b.pdf").read_bytes() == b"versi lama"
    assert (folder / "b.pdf").exists() and "b.pdf" not in recycled


def test_one_new_name_for_many_files_changes_nothing(folder):
    report = run("Ganti nama semua PDF di folder ini menjadi 'baru.pdf'", folder, confirmed=True)
    assert report["status"] == "FAILED"
    assert sorted(p.name for p in folder.iterdir()) == ["a.pdf", "b.pdf", "c.pdf", "catatan.txt"]


def test_new_name_is_not_taken_for_a_second_file(folder):
    report = run(f"Ganti nama '{folder / 'a.pdf'}' menjadi 'baru.pdf'", folder, confirmed=True)
    assert report["status"] == "COMPLETED" and report["files_total"] == 1
    assert (folder / "baru.pdf").exists() and not (folder / "a.pdf").exists()
