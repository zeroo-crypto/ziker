"""
T3: what the user reads about an operation. Audit log (B8, B9), messages (B12, B16), progress (B13 to B15),
inspector values (B6), and an audit log that can be emptied (PRD 5.2)
"""

import html
import inspect
import json
import os
import re
import threading
import time
from pathlib import Path

import pymupdf
import pytest

from backend.app.agent.orchestrator import agent_orchestrator
from backend.app.agent.tool_registry import tool_registry
from backend.app.api import routes_toolbox
from backend.app.core.config import settings
from backend.app.core.exceptions import ToolExecutionError
from backend.app.core.messages import MESSAGES, code_of, text_of
from backend.app.core.temp_manager import TempFileManager
from backend.app.engine.pdf.pymupdf_engine import PyMuPDFEngine, pdf_engine
from backend.app.main import app
from backend.app.privacy.audit_logger import audit_logger
from backend.tests.clients import page_client
from backend.tests.test_uploads import ONLY_LOOKING, ROUTES, TWO_PAGES, every_route, upload

client = page_client(app)
APP_FOLDER = Path(routes_toolbox.__file__).parents[1]
ENGLISH = re.compile(r"\b(the|cannot|must|page|pages|is not|failed|invalid|document|file type)\b", re.IGNORECASE)


def log():
    if not audit_logger.log_file.exists():
        return []
    return [json.loads(line) for line in audit_logger.log_file.read_text(encoding="utf-8").splitlines()]


def locked_pdf() -> bytes:
    with pymupdf.open() as document:
        document.new_page().insert_text((50, 80), "Rahasia besar")
        return document.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="sandi", owner_pw="sandi")


# --- B8 and B9: every operation is recorded once, successful or not, without content ---

@every_route
def test_success_and_failure_are_recorded_once(route, field, ext, content, data):
    names = [f"Gaji Budi.{ext}"] * (2 if route == "merge" else 1)
    assert upload(route, field, names, content, data).status_code == 200
    if route in ONLY_LOOKING:
        assert log() == []  # looking at a file is not an operation
        return
    assert upload(route, field, [f"Gaji Budi.{ext}"] * 2, b"rusak", data).status_code == 400
    done, failed = log()
    assert done["success"] and done["error_code"] is None and done["input_file_count"] == len(names)
    assert not failed["success"] and failed["error_code"] in MESSAGES and failed["error_code"] != "UNEXPECTED"
    assert failed["tool_name"] == done["tool_name"]
    assert "Budi" not in json.dumps(log())


def test_agent_records_every_file_and_no_folder_reading(tmp_path):
    settings.add_allowed_root(tmp_path)
    for name in ("a", "b"):
        (tmp_path / f"{name}.pdf").write_bytes(TWO_PAGES)
    (tmp_path / "c.pdf").write_bytes(b"rusak")
    report = run_agent("Beri nomor halaman pada semua PDF di folder ini.", tmp_path)
    assert (report["files_succeeded"], report["files_failed"]) == (2, 1)
    assert [(r["tool_name"], r["success"]) for r in log()] == [
        ("pdf_page_numbers", True), ("pdf_page_numbers", True), ("pdf_page_numbers", False)
    ]


def test_nothing_counts_as_running_after_success_and_failure():
    upload("compress", "file", ["a.pdf"], TWO_PAGES, {})
    upload("compress", "file", ["a.pdf"], b"rusak", {})
    assert audit_logger.running == 0


def test_history_explains_a_failure_and_survives_a_damaged_line():
    upload("compress", "file", ["a.pdf"], b"rusak", {})
    with audit_logger.log_file.open("a", encoding="utf-8") as file:
        file.write('{"terpotong\n')
    records = client.get("/api/system/history").json()["records"]
    assert [r["reason"] for r in records] == [MESSAGES["PDF_UNREADABLE"].reason]


def test_log_can_be_emptied():
    upload("compress", "file", ["a.pdf"], TWO_PAGES, {})
    assert client.get("/api/system/history").json()["records"]
    assert client.delete("/api/system/history").status_code == 200
    assert client.get("/api/system/history").json()["records"] == []
    assert client.delete("/api/system/history").status_code == 200  # already empty


# --- B12 and B16: messages in Indonesian that name the user's file ---

@pytest.mark.parametrize("route,data,expected", [
    ("split", {"ranges": "5-9"}, "RANGE_INVALID"),
    ("split", {"ranges": "satu"}, "PAGES_NOT_NUMBERS"),
    ("rotate", {"degrees": 45}, "ANGLE_INVALID"),
    ("reorder", {"new_order": "1"}, "ORDER_INCOMPLETE"),
    ("delete-pages", {"pages": "1,2"}, "PAGES_ALL_DELETED"),
    ("delete-pages", {"pages": "7"}, "PAGE_OUT_OF_RANGE"),
    ("extract-pages", {"pages": " , "}, "PAGES_MISSING"),
    ("page-numbers", {"format_str": "Halaman {halaman}"}, "NUMBER_FORMAT"),
    ("pdf-to-images", {"fmt": "exe"}, "IMAGE_FORMAT"),
    ("rotate", {"degrees": "miring"}, "INVALID_INPUT"),
])
def test_wrong_input_is_explained_in_indonesian(route, data, expected):
    response = upload(route, "file", ["a.pdf"], TWO_PAGES, data)
    assert 400 <= response.status_code < 500
    assert response.json()["error"] == expected
    detail = re.sub(r"\{\w+\}", "", response.json()["detail"])  # {page} and {total} are typed as they are
    assert not ENGLISH.search(detail)


@pytest.mark.parametrize("route", [r[0] for r in ROUTES if r[2] == "pdf" and r[0] not in ("inspect", "page-images", "unlock")])
def test_locked_pdf_is_named_as_locked(route):
    data = next(r[4] for r in ROUTES if r[0] == route)
    field = next(r[1] for r in ROUTES if r[0] == route)
    response = upload(route, field, ["slip.pdf", "slip.pdf"] if route == "merge" else ["slip.pdf"], locked_pdf(), data)
    assert response.status_code == 400 and response.json()["error"] == "PDF_LOCKED"
    assert "slip.pdf" in response.json()["detail"]


def test_unknown_error_does_not_show_internal_text():
    message = text_of(RuntimeError(r"C:\Users\nama\rahasia"))
    assert "rahasia" not in message and message == MESSAGES["UNEXPECTED"].text


def test_every_code_in_the_program_has_a_message():
    raised = set()
    for path in APP_FOLDER.rglob("*.py"):
        raised |= set(re.findall(r'(?:Error|Violation)\([^"]*(?:f?"[^"]*",?\s*)+?"([A-Z]+_[A-Z_]+)"', path.read_text(encoding="utf-8")))
    assert len(raised) > 15 and raised <= set(MESSAGES), raised - set(MESSAGES)


def test_locked_target_file_is_explained(tmp_path):
    error = ToolExecutionError("x", "FILE_IN_USE", file="laporan.pdf")
    assert code_of(error) == "FILE_IN_USE" and "laporan.pdf" in text_of(error)


# --- B6: the inspector ---

def test_inspector_shows_the_real_size():
    body = upload("inspect", "file", ["a.pdf"], TWO_PAGES, {}).json()
    assert body["size_bytes"] == len(TWO_PAGES)
    assert (body["filename"], body["page_count"], body["is_encrypted"]) == ("a.pdf", 2, False)


def test_inspector_recognizes_a_locked_pdf():
    body = upload("inspect", "file", ["a.pdf"], locked_pdf(), {}).json()
    assert body["is_encrypted"] is True and body["thumbnail"] is None


# --- B4 and defaults ---

def test_watermark_uses_the_chosen_size():
    response = upload("watermark", "file", ["a.pdf"], TWO_PAGES, {"text": "DRAF", "font_size": 72})
    with pymupdf.open(stream=response.content, filetype="pdf") as document:
        blocks = document[0].get_text("dict")["blocks"]
    assert max(span["size"] for b in blocks for line in b.get("lines", []) for span in line["spans"]) == pytest.approx(72, abs=1)


def test_page_number_is_centered(tmp_path):
    source, out = tmp_path / "a.pdf", tmp_path / "b.pdf"
    source.write_bytes(TWO_PAGES)
    pdf_engine.add_page_numbers(source, out)
    with pymupdf.open(str(out)) as document:
        x0, _, x1, _ = next(b[:4] for b in document[0].get_text("blocks") if "Halaman 1 dari 2" in b[4])
        assert (x0 + x1) / 2 == pytest.approx(document[0].rect.width / 2, abs=2)


# --- B13 to B15: the agent ---

def make_plan(prompt, folder):
    return client.post("/api/agent/plan", json={"prompt": prompt, "source_dir": str(folder)}).json()["plan"]


def run_agent(prompt, folder):
    return client.post("/api/agent/execute", json={"plan": make_plan(prompt, folder), "prompt": prompt}).json()


@pytest.mark.parametrize("prompt", [
    "Gabungkan semua PDF di folder ini, urutkan berdasarkan nama file, kemudian kompres hasilnya.",
    "Cari semua PDF lebih dari 20 MB, kompres, dan simpan hasilnya ke folder Compressed.",
    "Beri watermark ke semua dokumen di folder ini.", "Beri nomor halaman pada semua PDF di folder ini.",
    "Ubah semua dokumen Word di folder ini ke PDF.", "Hapus semua dokumen di folder ini.",
    "Putar semua PDF 90 derajat.", "Pisahkan laporan.pdf", "Ekstrak teks dari laporan.pdf",
    "Hapus halaman 2 dari laporan.pdf", "Pindahkan semua PDF ke folder Arsip",
])
def test_steps_are_described_in_indonesian(prompt, tmp_path):
    settings.add_allowed_root(tmp_path)
    (tmp_path / "laporan.pdf").write_bytes(TWO_PAGES)
    plan = make_plan(prompt, tmp_path)
    assert plan["steps"]
    for step in plan["steps"]:
        words = step["description"].replace(str(tmp_path), "").replace("Compressed", "")
        assert "$" not in words and not re.search(r"\b(to|from|the|into|files?|document|all|apply|merge|scan)\b", words, re.IGNORECASE), words
    assert "CONFIDENTIAL" not in json.dumps(plan)


def test_every_example_on_the_page_gives_a_plan(tmp_path):
    settings.add_allowed_root(tmp_path)
    examples = re.findall(r'class="chip" data-prompt="([^"]+)"', (APP_FOLDER / "static" / "index.html").read_text(encoding="utf-8"))
    assert len(examples) == 5
    assert [e for e in examples if not make_plan(html.unescape(e), tmp_path)["steps"]] == []


def test_progress_changes_while_the_plan_runs(tmp_path, monkeypatch):
    settings.add_allowed_root(tmp_path)
    for name in ("a", "b", "c"):
        (tmp_path / f"{name}.pdf").write_bytes(TWO_PAGES)
    prompt = "Beri watermark 'DRAF' ke semua dokumen di folder ini."
    plan = make_plan(prompt, tmp_path)
    started, go_on = threading.Semaphore(0), threading.Semaphore(0)
    real = PyMuPDFEngine.add_watermark

    def slow(self, *args, **kwargs):
        started.release()
        assert go_on.acquire(timeout=10)
        return real(self, *args, **kwargs)

    monkeypatch.setattr(PyMuPDFEngine, "add_watermark", slow)
    body = {"plan": plan, "prompt": prompt}
    worker = threading.Thread(target=lambda: page_client(app).post("/api/agent/execute", json=body))
    worker.start()
    seen = []
    for _ in range(3):
        assert started.acquire(timeout=10)
        seen.append(client.get(f"/api/agent/progress/{plan['plan_id']}").json()["steps"])
        go_on.release()
    worker.join(10)
    assert [steps[0]["status"] for steps in seen] == ["COMPLETED"] * 3
    assert [(steps[1]["status"], steps[1]["done"], steps[1]["total"]) for steps in seen] == [
        ("RUNNING", 0, 3), ("RUNNING", 1, 3), ("RUNNING", 2, 3)
    ]
    assert agent_orchestrator.progress(plan["plan_id"]) == []


def test_upload_routes_leave_the_event_loop_free():
    """An `async def` route runs its engine on the event loop, and the application stops answering (B14)."""
    slow = [r.path for r in routes_toolbox.router.routes if inspect.iscoroutinefunction(r.endpoint)]
    assert slow == []


# --- R11: folders left behind ---

def test_only_old_working_folders_are_removed(tmp_path):
    for name in ("session_lama", "results_lama", "session_baru", "milik_orang_lain"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "isi.pdf").write_bytes(b"x")
        if not name.endswith("baru"):
            os.utime(tmp_path / name, (time.time() - 90000,) * 2)
    TempFileManager.remove_stale(tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir() if p.name != "app_data") == ["milik_orang_lain", "session_baru"]


def test_agent_tools_all_have_a_name_on_the_page():
    script = (APP_FOLDER / "static" / "app.js").read_text(encoding="utf-8")
    table = script[script.index("const OPERATIONS"):script.index("const operationName")]
    assert set(tool_registry._tools) <= set(re.findall(r"(\w+): \"", table))
