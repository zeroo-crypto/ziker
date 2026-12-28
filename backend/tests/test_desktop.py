"""
Tests for the desktop application parts that do not need a visible window
"""

import json
import re
import sys
import threading
import urllib.request
import uuid
from pathlib import Path
from types import SimpleNamespace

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


ROOT = Path(__file__).parents[2]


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
    name = f"Local\\ZIKer.Test.{uuid.uuid4().hex}"
    first = desktop_main.SingleInstance(name)
    second = desktop_main.SingleInstance(name)
    assert first.is_first and not second.is_first


def test_a_closed_window_no_longer_counts_as_open():
    name = f"Local\\ZIKer.Test.{uuid.uuid4().hex}"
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
        "save_result", "reveal", "pick_folder", "set_setting", "window_minimize", "window_toggle_max", "window_close",
        "save_folder", "pick_save_folder", "forget_save_folder", "open_data_folder",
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
    assert bridge.set_setting("motion", "system") and bridge.set_setting("motion", "full")
    assert bridge.set_setting("motion", "reduced") and not bridge.set_setting("motion", "")
    assert not bridge.set_setting("theme", "<script>") and not bridge.set_setting("window", "x")
    assert paths.load_settings() == {"theme": "dark", "page": "agent", "motion": "reduced"}
    saved = {**paths.load_settings(), "layout": "&token=1", "window": {"width": 1}}
    assert desktop_main.page_address("http://127.0.0.1:1", saved) == "http://127.0.0.1:1/?app=1&theme=dark&motion=reduced&page=agent"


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


def fake_window(steps, state="Normal", ready=True):
    """A window that writes down which scripts its page was told to run."""
    page = SimpleNamespace(ExecuteScriptAsync=steps.append) if ready else None
    return SimpleNamespace(native=SimpleNamespace(
        webview=SimpleNamespace(CoreWebView2=page), WindowState=SimpleNamespace(ToString=lambda: state)))


def test_page_rests_while_the_window_is_minimized():
    steps = []
    window = fake_window(steps)
    on_resize = desktop_main.rest_when_minimized(window)
    for state in ("Normal", "Minimized", "Minimized", "Maximized", "Normal"):
        window.native.WindowState.ToString = lambda: state
        on_resize(None, None)
    assert steps == ["window.setAsleep?.(true)", "window.setAsleep?.(false)"]


def test_page_fades_out_before_the_window_goes(monkeypatch):
    steps = []
    monkeypatch.setattr(desktop_main.time, "sleep", steps.append)
    desktop_main.fade_out(fake_window(steps, "Minimized"))
    desktop_main.fade_out(fake_window(steps, ready=False))
    assert steps == []
    desktop_main.fade_out(fake_window(steps, "Maximized"))
    assert steps == ["window.closeCurtain?.()", desktop_main.FADE_OUT]
    css = (Path(desktop_main.__file__).parents[1] / "backend/app/static/motion.css").read_text(encoding="utf-8")
    assert desktop_main.FADE_OUT * 1000 >= int(re.search(r"--m-quick:(\d+)ms", css)[1])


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


def test_missing_webview2_is_explained_instead_of_closing_silently(monkeypatch):
    """R12"""
    shown = []
    monkeypatch.setattr(desktop_main, "has_webview2", lambda: False)
    monkeypatch.setattr(desktop_main, "show_message", shown.append)
    monkeypatch.setattr(desktop_main.webview, "create_window", lambda *a, **k: pytest.fail("jendela tetap dibuat"))
    monkeypatch.setattr(desktop_main, "SingleInstance", lambda: SimpleNamespace(is_first=True))
    desktop_main.main()
    assert len(shown) == 1 and "WebView2" in shown[0]


def test_installer_can_see_that_the_application_is_open():
    installer = (ROOT / "packaging/installer.iss").read_text(encoding="utf-8-sig")
    assert desktop_main.APP_MUTEX in re.search(r"^AppMutex=(.+)$", installer, re.M)[1].strip().split(",")
    desktop_main.announce_to_installer()
    handle = desktop_main.kernel32.OpenMutexW(0x00100000, False, desktop_main.APP_MUTEX)  # SYNCHRONIZE
    assert handle
    desktop_main.kernel32.CloseHandle(handle)


def test_installer_puts_no_data_in_the_program_folder_and_asks_before_deleting_data():
    """R14"""
    installer = (ROOT / "packaging/installer.iss").read_text(encoding="utf-8-sig")
    assert "PrivilegesRequired=lowest" in installer and "[UninstallDelete]" not in installer
    assert "DelTree" in installer and installer.index("MsgBox") < installer.index("DelTree")


def test_webview2_itself_cannot_reach_the_internet(monkeypatch):
    """B20: it contacted Microsoft and Cloudflare at every start, without any request of the page."""
    monkeypatch.setenv("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", "--milik-pengguna")
    monkeypatch.setattr(desktop_main, "SingleInstance", lambda: SimpleNamespace(is_first=True))
    monkeypatch.setattr(desktop_main, "has_webview2", lambda: False)
    monkeypatch.setattr(desktop_main, "show_message", lambda text: None)
    desktop_main.main()
    arguments = desktop_main.os.environ["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"]
    assert '--host-resolver-rules="MAP * ~NOTFOUND , EXCLUDE 127.0.0.1"' in arguments
    assert arguments.endswith("--milik-pengguna")


# --- U2: the new name keeps the old settings ---

@pytest.fixture
def local_app_data(tmp_path, monkeypatch):
    monkeypatch.delenv("PDF_AGENT_DATA_DIR", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    return tmp_path


def test_settings_and_log_of_the_old_name_are_taken_over(local_app_data):
    old = local_app_data / "ZEROo" / "PDFAgent"
    old.mkdir(parents=True)
    (old / "settings.json").write_text('{"theme": "dark"}', encoding="utf-8")
    (old / "audit.jsonl").write_text("{}\n", encoding="utf-8")
    assert paths.load_settings() == {"theme": "dark"}
    assert paths.data_dir() == local_app_data / "ZIKer"
    assert (paths.data_dir() / "audit.jsonl").exists() and not (local_app_data / "ZEROo").exists()


def test_old_folder_never_replaces_the_new_one(local_app_data):
    for folder, theme in (("ZIKer", "light"), ("ZEROo/PDFAgent", "dark")):
        (local_app_data / folder).mkdir(parents=True)
        (local_app_data / folder / "settings.json").write_text(f'{{"theme": "{theme}"}}', encoding="utf-8")
    assert paths.load_settings() == {"theme": "light"}
    assert (local_app_data / "ZEROo" / "PDFAgent" / "settings.json").exists()


def test_old_folder_in_use_is_still_read(local_app_data):
    old = local_app_data / "ZEROo" / "PDFAgent"
    old.mkdir(parents=True)
    (old / "settings.json").write_text('{"theme": "dark"}', encoding="utf-8")
    with open(old / "settings.json", encoding="utf-8"):  # Windows does not rename a folder with an open file
        assert paths.data_dir() == old and paths.load_settings() == {"theme": "dark"}
    assert paths.data_dir() == old  # the same answer until the application starts again


def test_the_old_name_is_only_used_to_find_the_old_version():
    for name in ("backend/app/static/index.html", "backend/app/static/app.js", "backend/app/static/macos.js", "desktop/bridge.py", "packaging/pdf-agent.spec", "packaging/build.ps1"):
        assert not re.search(r"ZEROo\b", (ROOT / name).read_text(encoding="utf-8")), name
    assert desktop_main.TITLE == "ZIKer"


def test_installer_replaces_the_old_name_but_keeps_its_data():
    installer = (ROOT / "packaging/installer.iss").read_text(encoding="utf-8-sig")
    assert "7B0C4D2E-5B7E-4C1B-9C55-2F0F6A3D81E4" in installer and "7B0C4D2E" not in re.search(r"^AppId=.*$", installer, re.M)[0]
    assert "/VERYSILENT" in installer  # a silent uninstall never deletes the data (R14)
    assert "ZEROo.PDFAgent" in re.search(r"^AppMutex=(.+)$", installer, re.M)[1]


def test_a_swipe_or_the_back_button_cannot_leave_the_page():
    """A swipe to the left went back to the empty page of the start, and the application began anew."""
    url = "http://127.0.0.1:5000"
    assert desktop_main.leaves_page(f"{url}/?app=1", "about:blank", url) and desktop_main.leaves_page(f"{url}/?app=1", "data:text/html,x", url)
    assert not desktop_main.leaves_page("about:blank", f"{url}/?app=1", url) and not desktop_main.leaves_page(f"{url}/?app=1", f"blob:{url}/1", url)
    source = Path(desktop_main.__file__).read_text(encoding="utf-8")
    assert "IsSwipeNavigationEnabled = False" in source and "NavigationStarting += stay_on_page" in source


class FakeDialogs:
    def __init__(self, *answers):
        self.answers, self.started_in = list(answers), []

    def create_file_dialog(self, kind, directory="", **_):
        self.started_in.append(directory)
        return self.answers.pop(0)


def test_the_save_dialog_starts_in_the_chosen_folder(data_dir, tmp_path):
    chosen, used = tmp_path / "Hasil", tmp_path / "Lain"
    chosen.mkdir(), used.mkdir()
    results = ResultStore(tmp_path / "r")
    bridge = Bridge(results)
    bridge._folder = used
    bridge._window = FakeDialogs([str(chosen)], None, None, None)
    assert bridge.save_folder() == {"path": None} and bridge.pick_save_folder() == {"path": str(chosen)}

    def start_folder():
        path = results.new_file()
        path.write_bytes(b"x")
        bridge.save_result(results.add(path, "a.pdf"), "a.pdf")
        return bridge._window.started_in[-1]

    assert start_folder() == str(chosen)
    chosen.rmdir()  # for example a USB stick that was taken out
    assert start_folder() == str(used)
    assert bridge.forget_save_folder() == {"path": None} and start_folder() == str(used)


def test_theme_can_follow_windows(monkeypatch):
    assert desktop_main.is_dark("dark") and not desktop_main.is_dark("light") and not desktop_main.is_dark(None)
    for light, dark in ((0, True), (1, False)):
        monkeypatch.setattr(desktop_main.winreg, "QueryValueEx", lambda key, name, light=light: (light, 4))
        assert desktop_main.is_dark("system") is dark


def test_results_for_word_and_excel_have_their_own_type_in_the_save_dialog():
    from desktop.bridge import FILE_TYPES

    assert {".pdf", ".zip", ".docx", ".xlsx"} <= set(FILE_TYPES)
