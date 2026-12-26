"""
ZEROo PDF Agent — Entry point of the desktop application

Run from the project folder: python -m desktop.main
"""

import ctypes
import threading
from ctypes import wintypes

import webview

from desktop import frame, paths
from desktop.bridge import Bridge
from desktop.server import HoldResults, LocalServer, ResultStore

TITLE = "ZEROo PDF Agent"
MIN_SIZE = (960, 640)
DEFAULT_SIZE = (1280, 800)
BACKGROUND = "#2a3f86"  # same as body in styles.css, so no white screen appears first
SPLASH = f"<!DOCTYPE html><html><body style='margin:0;background:{BACKGROUND}'></body></html>"

ERROR_ALREADY_EXISTS = 183
ASFW_ANY = -1
SW_RESTORE = 9
INFINITE = 0xFFFFFFFF

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.CreateEventW.restype = wintypes.HANDLE
kernel32.CreateEventW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.SetEvent.argtypes = [wintypes.HANDLE]
kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
user32 = ctypes.WinDLL("user32")
user32.IsIconic.argtypes = [wintypes.HWND]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetForegroundWindow.argtypes = [wintypes.HWND]


class SingleInstance:
    """A named Windows event: the first process owns it, later ones use it to call the first."""

    def __init__(self, name: str = "Local\\ZEROo.PDFAgent.Show"):
        self._event = kernel32.CreateEventW(None, False, False, name)
        self.is_first = ctypes.get_last_error() != ERROR_ALREADY_EXISTS

    def call_first(self) -> None:
        user32.AllowSetForegroundWindow(ASFW_ANY)
        kernel32.SetEvent(self._event)

    def on_call(self, action) -> None:
        def wait():
            while kernel32.WaitForSingleObject(self._event, INFINITE) == 0:
                action()

        threading.Thread(target=wait, daemon=True).start()


def bring_to_front(window) -> None:
    hwnd = window.native.Handle.ToInt64()
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    user32.SetForegroundWindow(hwnd)


def load_backend(results: ResultStore) -> LocalServer:
    """Imports the PDF engines and starts the server with its data outside the program folder."""
    from backend.app.core.config import settings

    settings.CUSTOM_TEMP_DIR = paths.data_dir() / "tmp"

    from backend.app.main import app
    from backend.app.privacy.audit_logger import audit_logger

    audit_logger.log_file = paths.data_dir() / "audit.jsonl"
    server = LocalServer(HoldResults(app, results))
    server.start()
    return server


def window_size(saved: dict) -> dict:
    """Page size from the last session, enlarged by the invisible resize borders."""
    border = frame.border_thickness()
    width = max(MIN_SIZE[0], int(saved.get("width", DEFAULT_SIZE[0])))
    height = max(MIN_SIZE[1], int(saved.get("height", DEFAULT_SIZE[1])))
    return {
        "width": width + 2 * border,
        "height": height + border,
        "min_size": (MIN_SIZE[0] + 2 * border, MIN_SIZE[1] + border),
    }


def remember_size(window) -> None:
    form = window.native
    scale = user32.GetDpiForWindow(form.Handle.ToInt64()) / 96
    state = form.WindowState.ToString()
    bounds = form.Bounds if state == "Normal" else form.RestoreBounds
    border = frame.border_thickness()
    paths.save_settings({"window": {
        "width": round(bounds.Width / scale) - 2 * border,
        "height": round(bounds.Height / scale) - border,
        "maximized": state == "Maximized",
    }})


def main() -> None:
    instance = SingleInstance()
    if not instance.is_first:
        instance.call_first()
        return

    webview.settings["ALLOW_DOWNLOADS"] = True  # files made in the page itself, such as extracted text
    results = ResultStore(paths.data_dir() / "tmp")
    bridge = Bridge(results)
    saved = paths.load_settings().get("window", {})
    window = webview.create_window(
        TITLE,
        html=SPLASH,
        js_api=bridge,
        background_color=BACKGROUND,
        text_select=True,  # styles.css already decides what can be selected
        **window_size(saved),
    )
    bridge._window = window
    server = None

    def before_show():
        def enable_drag_region(sender, args):
            if args.IsSuccess:
                sender.CoreWebView2.Settings.IsNonClientRegionSupportEnabled = True

        window.native.webview.CoreWebView2InitializationCompleted += enable_drag_region
        frame.remove_title_bar(window.native.Handle.ToInt64())

    def start():
        nonlocal server
        instance.on_call(lambda: bring_to_front(window))
        server = load_backend(results)
        window.load_url(f"{server.url}/?app=1")

    window.events.before_show += before_show
    if saved.get("maximized"):
        # pywebview loses this state when it is set before the window is visible.
        window.events.shown += window.maximize
    window.events.closing += lambda: remember_size(window)
    try:
        webview.start(start)
    finally:
        if server:
            server.stop()
        results.clear()


if __name__ == "__main__":
    main()
