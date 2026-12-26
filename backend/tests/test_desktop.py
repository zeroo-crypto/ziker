"""
Tests for the desktop application parts that do not need a visible window
"""

import json
import sys
import threading
import urllib.request
import uuid

import pymupdf
import pytest

if sys.platform != "win32":
    pytest.skip("Aplikasi desktop hanya untuk Windows", allow_module_level=True)
pytest.importorskip("webview")

from backend.app.core.config import settings
from backend.app.core.session_guard import SESSION_TOKEN
from backend.app.main import app
from backend.app.privacy.audit_logger import audit_logger
from backend.tests.clients import page_client
from desktop import main as desktop_main
from desktop import paths
from desktop.bridge import Bridge
from desktop.server import HoldResults, LocalServer, ResultStore


@pytest.fixture(autouse=True)
def data_dir(tmp_path, monkeypatch):
    folder = tmp_path / "data"
    monkeypatch.setenv("PDF_AGENT_DATA_DIR", str(folder))
    return folder


@pytest.fixture
def results(tmp_path):
    return ResultStore(tmp_path / "held")


class FakeWindow:
    """Stands in for the Save dialog: answers with `chosen` and remembers what it was asked."""

    def __init__(self, chosen):
        self.chosen = chosen
        self.asked = None

    def create_file_dialog(self, dialog_type, **options):
        self.asked = options
        return self.chosen


def make_bridge(results, chosen):
    bridge = Bridge(results)
    bridge._window = FakeWindow(chosen)
    return bridge


def hold(results, content=b"isi", filename="hasil.pdf"):
    path = results.new_file()
    path.write_bytes(content)
    return results.add(path, filename), path


def compress(client, headers):
    document = pymupdf.open()
    document.new_page()
    return client.post(
        "/api/toolbox/compress",
        files={"file": ("uji.pdf", document.tobytes(), "application/pdf")},
        data={"quality": "medium"},
        headers=headers,
    )


def test_settings_are_merged_and_survive_a_damaged_file(data_dir):
    paths.save_settings({"theme": "dark"})
    paths.save_settings({"window": {"width": 1000}})
    assert paths.load_settings() == {"theme": "dark", "window": {"width": 1000}}
    (data_dir / "settings.json").write_text("{rusak", encoding="utf-8")
    assert paths.load_settings() == {}


def test_window_is_never_smaller_than_the_minimum():
    small = desktop_main.window_size({"width": 10, "height": 10})
    assert (small["width"], small["height"]) == small["min_size"]


def test_only_the_first_instance_is_first():
    name = f"Local\\ZEROo.Test.{uuid.uuid4().hex}"
    first = desktop_main.SingleInstance(name)
    second = desktop_main.SingleInstance(name)
    assert first.is_first and not second.is_first


def test_a_closed_window_no_longer_counts_as_open():
    name = f"Local\\ZEROo.Test.{uuid.uuid4().hex}"
    first = desktop_main.SingleInstance(name)
    called = threading.Event()
    first.on_call(called.set)
    second = desktop_main.SingleInstance(name)
    second.call_first()
    assert called.wait(5)
    desktop_main.kernel32.CloseHandle(second._event)  # Windows does this when the second process ends
    first.release()
    assert desktop_main.SingleInstance(name).is_first


def test_app_request_holds_the_file_and_returns_json(results):
    response = compress(page_client(HoldResults(app, results)), {"X-ZEROO-App": "1"})
    body = response.json()
    held = results.get(body["result_id"])
    assert body["filename"].endswith(".pdf")
    assert body["size_bytes"] == held.path.stat().st_size
    assert held.path.read_bytes().startswith(b"%PDF")
    assert "x-bytes-saved" in body["metrics"] and "x-bytes-saved" in response.headers


def test_web_request_still_returns_the_file(results):
    response = compress(page_client(HoldResults(app, results)), {})
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_app_request_passes_errors_and_other_json_through(results):
    client = page_client(HoldResults(app, results))
    failed = client.post(
        "/api/toolbox/compress",
        files={"file": ("uji.pdf", b"bukan pdf", "application/pdf")},
        headers={"X-ZEROO-App": "1"},
    )
    assert failed.status_code >= 400 and "result_id" not in failed.text
    assert "result_id" not in client.get("/api/system/health", headers={"X-ZEROO-App": "1"}).json()


def test_save_copies_the_result_and_removes_the_held_file(results, tmp_path):
    result_id, held = hold(results)
    target = tmp_path / "laporan.pdf"
    bridge = make_bridge(results, (str(target),))
    answer = bridge.save_result(result_id, "laporan")
    assert answer["status"] == "saved" and answer["path"] == str(target)
    assert target.read_bytes() == b"isi"
    assert bridge._window.asked["save_filename"] == "laporan.pdf"
    assert not held.exists()


def test_save_canceled_removes_the_held_file(results):
    result_id, held = hold(results)
    assert make_bridge(results, None).save_result(result_id, "a.pdf")["status"] == "canceled"
    assert not held.exists()


def test_failed_save_reports_an_error_and_keeps_the_result(results, tmp_path):
    result_id, held = hold(results)
    blocker = tmp_path / "bukan_folder"
    blocker.write_text("berkas")
    answer = make_bridge(results, (str(blocker / "a.pdf"),)).save_result(result_id, "a.pdf")
    assert answer["status"] == "error" and answer["message"]
    assert held.exists()


def test_unknown_result_is_an_error(results):
    assert make_bridge(results, None).save_result("tidak-ada", "a.pdf")["status"] == "error"


def test_page_can_only_call_the_agreed_functions(results):
    public = {name for name in dir(Bridge(results)) if not name.startswith("_")}
    assert public == {
        "save_result", "reveal", "pick_folder", "set_setting", "window_minimize", "window_toggle_max", "window_close"
    }


def test_only_files_of_this_session_can_be_shown_in_explorer(results, tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr("desktop.bridge.subprocess.Popen", opened.append)
    result_id, _ = hold(results)
    target = tmp_path / "laporan akhir.pdf"
    bridge = make_bridge(results, (str(target),))
    assert bridge.reveal(result_id)["status"] == "error"
    bridge.save_result(result_id, "laporan akhir")
    assert bridge.reveal(result_id)["status"] == "shown"
    assert opened == [f'explorer /select,"{target}"']

    other = tmp_path / "milik_sendiri.pdf"
    other.write_bytes(b"x")
    assert bridge.reveal(str(other))["status"] == "error"
    monkeypatch.setattr("backend.app.agent.orchestrator.agent_orchestrator.created", {str(other)})
    assert bridge.reveal(str(other))["status"] == "shown"
    target.unlink()
    assert bridge.reveal(result_id)["status"] == "error" and len(opened) == 2


def test_chosen_folder_is_allowed_until_the_application_closes(results, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "ALLOWED_ROOTS", [])
    assert make_bridge(results, None).pick_folder() == {"status": "canceled", "path": None}
    assert settings.ALLOWED_ROOTS == []
    assert make_bridge(results, (str(tmp_path),)).pick_folder()["path"] == str(tmp_path)
    assert settings.ALLOWED_ROOTS == [tmp_path.resolve()]


def test_only_known_preferences_are_remembered_and_sent_to_the_page(results):
    bridge = make_bridge(results, None)
    assert bridge.set_setting("theme", "dark") and bridge.set_setting("page", "agent")
    assert not bridge.set_setting("theme", "<script>") and not bridge.set_setting("window", "x")
    assert paths.load_settings() == {"theme": "dark", "page": "agent"}
    saved = {**paths.load_settings(), "layout": "&token=1", "window": {"width": 1}}
    assert desktop_main.page_address("http://127.0.0.1:1", saved) == "http://127.0.0.1:1/?app=1&theme=dark&page=agent"


def test_closing_asks_only_while_something_runs(monkeypatch):
    questions = []

    class Window:
        def create_confirmation_dialog(self, title, message):
            questions.append(message)
            return False

    assert desktop_main.may_close(Window()) and questions == []
    monkeypatch.setattr(audit_logger, "running", 1)
    assert not desktop_main.may_close(Window())
    assert questions == ["Proses masih berjalan. Tutup dan batalkan?"]


def test_local_server_uses_a_free_port_on_this_device_only():
    server = LocalServer(app)
    server.start()
    try:
        assert server.url.startswith("http://127.0.0.1:") and server.port != 8765
        request = urllib.request.Request(f"{server.url}/api/system/health", headers={"X-ZEROO-Token": SESSION_TOKEN})
        with urllib.request.urlopen(request, timeout=10) as response:
            assert json.load(response)
    finally:
        server.stop()
