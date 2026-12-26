"""
ZEROo PDF Agent — Entry point of the desktop application

Run from the project folder: python -m desktop.main
"""

import ctypes
import threading
import time
from ctypes import wintypes
from urllib.parse import urlencode

import webview

from desktop import frame, paths
from desktop.bridge import PREFERENCES, Bridge
from desktop.server import HoldResults, LocalServer, ResultStore

TITLE = "ZEROo PDF Agent"
MIN_SIZE = (960, 640)
DEFAULT_SIZE = (1280, 800)
BACKGROUND = {"light": "#f1f3f8", "dark": "#2a2b31"}  # --bar in styles.css, so no white screen appears first
FADE_OUT = 0.16  # seconds; a little longer than --m-quick in motion.css (L2)
CLOSE_WHILE_BUSY = "Proses masih berjalan. Tutup dan batalkan?"

ERROR_ALREADY_EXISTS = 183
ASFW_ANY = -1
SW_RESTORE = 9
INFINITE = 0xFFFFFFFF

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.CreateEventW.restype = wintypes.HANDLE
kernel32.CreateEventW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.SetEvent.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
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
        self._released = False

    def call_first(self) -> None:
        user32.AllowSetForegroundWindow(ASFW_ANY)
        kernel32.SetEvent(self._event)

    def on_call(self, action) -> None:
        def wait():
            while kernel32.WaitForSingleObject(self._event, INFINITE) == 0:
                if self._released:
                    kernel32.CloseHandle(self._event)
                    return
                action()

        self._waiting = threading.Thread(target=wait, daemon=True)
        self._waiting.start()

    def release(self) -> None:
        """
        Lets the next start open its own window. The process lives a few seconds longer than its
        window, and in that time it cannot answer a call.
        """
        self._released = True
        kernel32.SetEvent(self._event)
        self._waiting.join(1)


def bring_to_front(window) -> None:
    if not window.native:
        return  # still starting; it will appear by itself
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


def page_address(server_url: str, saved: dict) -> str:
    """The page gets its preferences in the address, so it is drawn in the right theme from the start."""
    preferences = {key: saved[key] for key, allowed in PREFERENCES.items() if saved.get(key) in allowed}
    return f"{server_url}/?{urlencode({'app': 1, **preferences})}"


def may_close(window) -> bool:
    """R9: asks first when a tool is still running."""
    from backend.app.privacy.audit_logger import audit_logger

    return not audit_logger.running or window.create_confirmation_dialog(TITLE, CLOSE_WHILE_BUSY)


def tell_page(window, script: str) -> bool:
    """Runs a script in the page. Only for the thread of the window, so it waits for no answer."""
    page = window.native.webview.CoreWebView2
    if page is not None:
        page.ExecuteScriptAsync(script)
    return page is not None


def is_minimized(window) -> bool:
    return window.native.WindowState.ToString() == "Minimized"


def rest_when_minimized(window):
    """Handler for Resize. WebView2 keeps drawing a minimized page, so the page is told to pause its loops."""
    asleep = False

    def on_resize(sender, args):
        nonlocal asleep
        if is_minimized(window) != asleep:
            asleep = not asleep
            tell_page(window, f"window.setAsleep?.({str(asleep).lower()})")

    return on_resize


def fade_out(window) -> None:
    """L2: the page fades before the window goes."""
    if not is_minimized(window) and tell_page(window, "window.closeCurtain?.()"):
        time.sleep(FADE_OUT)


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
    settings = paths.load_settings()
    saved = settings.get("window", {})
    background = BACKGROUND.get(settings.get("theme"), BACKGROUND["light"])
    window = webview.create_window(
        TITLE,
        html=f"<!DOCTYPE html><html><body style='margin:0;background:{background}'></body></html>",
        js_api=bridge,
        background_color=background,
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
        window.native.Resize += rest_when_minimized(window)
        frame.remove_title_bar(window.native.Handle.ToInt64())

    def start():
        nonlocal server
        server = load_backend(results)
        window.load_url(page_address(server.url, settings))

    window.events.before_show += before_show
    if saved.get("maximized"):
        # pywebview loses this state when it is set before the window is visible.
        window.events.shown += window.maximize

    def closing():
        if not may_close(window):
            return False
        remember_size(window)
        instance.release()
        fade_out(window)

    window.events.closing += closing
    instance.on_call(lambda: bring_to_front(window))
    try:
        webview.start(start)
    finally:
        if server:
            server.stop()
        results.clear()


if __name__ == "__main__":
    main()
