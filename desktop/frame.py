"""
ZEROo PDF Agent — Window without the Windows title bar

The window keeps its normal Windows styles, so resizing, Snap, and maximizing stay native.
Only the title bar is removed, by giving its area to the page (WM_NCCALCSIZE). The left,
right, and bottom resize borders are the invisible ones Windows always draws. The top one
disappears with the title bar, so a thin child window takes its place.

Every function here must run on the thread that owns the window.
"""

import ctypes
from ctypes import wintypes

GRIP_HEIGHT = 5
CORNER_WIDTH = 12

WM_SIZE = 0x0005
WM_WINDOWPOSCHANGING = 0x0046
WM_WINDOWPOSCHANGED = 0x0047
WM_NCDESTROY = 0x0082
WM_NCCALCSIZE = 0x0083
WM_NCHITTEST = 0x0084
WM_NCLBUTTONDOWN = 0x00A1
WM_NCLBUTTONDBLCLK = 0x00A3
HTTOP, HTTOPLEFT, HTTOPRIGHT = 12, 13, 14
SM_CYFRAME, SM_CXPADDEDBORDER = 33, 92
SIZE_RESTORED = 0
ABM_GETSTATE, ABS_AUTOHIDE = 4, 1
AUTOHIDE_TASKBAR_GAP = 2
WS_CHILD, WS_VISIBLE, WS_CLIPSIBLINGS = 0x40000000, 0x10000000, 0x04000000
WS_EX_LAYERED, LWA_ALPHA = 0x00080000, 0x2
SWP_NOSIZE, SWP_NOMOVE, SWP_NOZORDER, SWP_NOACTIVATE = 0x1, 0x2, 0x4, 0x10
SWP_FRAMECHANGED, SWP_SHOWWINDOW, SWP_HIDEWINDOW = 0x20, 0x40, 0x80

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
SUBCLASSPROC = ctypes.WINFUNCTYPE(
    LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM, ctypes.c_size_t, ctypes.c_size_t
)


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR),
    ]


class WINDOWPOS(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND), ("hwndInsertAfter", wintypes.HWND), ("x", ctypes.c_int), ("y", ctypes.c_int),
        ("cx", ctypes.c_int), ("cy", ctypes.c_int), ("flags", wintypes.UINT),
    ]


class APPBARDATA(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uCallbackMessage", wintypes.UINT),
        ("uEdge", wintypes.UINT), ("rc", wintypes.RECT), ("lParam", wintypes.LPARAM),
    ]


# Private library objects: pywebview uses ctypes.windll with its own argument types.
user32 = ctypes.WinDLL("user32", use_last_error=True)
comctl32 = ctypes.WinDLL("comctl32")
kernel32 = ctypes.WinDLL("kernel32")
shell32 = ctypes.WinDLL("shell32")

user32.DefWindowProcW.restype = LRESULT
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.CreateWindowExW.restype = wintypes.HWND
user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int, ctypes.c_int,
    ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
]
user32.SetLayeredWindowAttributes.argtypes = [wintypes.HWND, wintypes.COLORREF, wintypes.BYTE, wintypes.DWORD]
user32.SetWindowPos.argtypes = [
    wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT,
]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.IsZoomed.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]
user32.GetParent.restype = wintypes.HWND
user32.GetParent.argtypes = [wintypes.HWND]
user32.GetDpiForWindow.argtypes = [wintypes.HWND]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
shell32.SHAppBarMessage.restype = ctypes.c_size_t
shell32.SHAppBarMessage.argtypes = [wintypes.DWORD, ctypes.POINTER(APPBARDATA)]
comctl32.SetWindowSubclass.argtypes = [wintypes.HWND, SUBCLASSPROC, ctypes.c_size_t, ctypes.c_size_t]
comctl32.RemoveWindowSubclass.argtypes = [wintypes.HWND, SUBCLASSPROC, ctypes.c_size_t]
comctl32.DefSubclassProc.restype = LRESULT
comctl32.DefSubclassProc.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]


def border_thickness(dpi: int = 96) -> int:
    """Thickness of one invisible resize border, in physical pixels."""
    return user32.GetSystemMetricsForDpi(SM_CYFRAME, dpi) + user32.GetSystemMetricsForDpi(SM_CXPADDEDBORDER, dpi)


def _taskbar_hides() -> bool:
    data = APPBARDATA(cbSize=ctypes.sizeof(APPBARDATA))
    return bool(shell32.SHAppBarMessage(ABM_GETSTATE, ctypes.byref(data)) & ABS_AUTOHIDE)


@WNDPROC
def _grip_proc(hwnd, msg, wparam, lparam):
    if msg == WM_NCHITTEST:
        rect = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        x = ctypes.c_short(lparam & 0xFFFF).value
        if x < rect.left + CORNER_WIDTH:
            return HTTOPLEFT
        return HTTOPRIGHT if x >= rect.right - CORNER_WIDTH else HTTOP
    if msg in (WM_NCLBUTTONDOWN, WM_NCLBUTTONDBLCLK):
        user32.PostMessageW(user32.GetParent(hwnd), msg, wparam, lparam)
        return 0
    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)


def _create_grip(parent: int) -> int:
    instance = kernel32.GetModuleHandleW(None)
    name = "ZEROoTopGrip"
    window_class = WNDCLASSW(lpfnWndProc=_grip_proc, hInstance=instance, lpszClassName=name)
    user32.RegisterClassW(ctypes.byref(window_class))
    grip = user32.CreateWindowExW(
        WS_EX_LAYERED, name, None, WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS, 0, 0, 0, 0, parent, None, instance, None
    )
    # Alpha 1 cannot be seen but still receives the mouse; alpha 0 would not.
    user32.SetLayeredWindowAttributes(grip, 0, 1, LWA_ALPHA)
    return grip


_grips = {}
_not_normal = set()  # windows that are maximized or minimized
_restored_size = {}  # size chosen by Windows, only while a window is being restored


def _place_grip(hwnd: int) -> None:
    grip = _grips.get(hwnd)
    if not grip:
        return
    if user32.IsZoomed(hwnd):
        user32.SetWindowPos(grip, 0, 0, 0, 0, 0, SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE | SWP_HIDEWINDOW)
        return
    rect = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    height = GRIP_HEIGHT * user32.GetDpiForWindow(hwnd) // 96
    user32.SetWindowPos(grip, 0, 0, 0, rect.right, height, SWP_NOACTIVATE | SWP_SHOWWINDOW)


@SUBCLASSPROC
def _frame_proc(hwnd, msg, wparam, lparam, _id, _data):
    if msg == WM_NCCALCSIZE:
        # The first RECT is the window rectangle; Windows turns it into the page rectangle.
        rect = ctypes.cast(lparam, ctypes.POINTER(wintypes.RECT)).contents
        top = rect.top
        result = comctl32.DefSubclassProc(hwnd, msg, wparam, lparam)
        rect.top = top
        if user32.IsZoomed(hwnd):
            # A maximized window extends past the screen by one border on every side.
            rect.top += border_thickness(user32.GetDpiForWindow(hwnd))
            if _taskbar_hides():
                # A page that covers the whole screen would keep a hidden taskbar from appearing.
                rect.bottom -= AUTOHIDE_TASKBAR_GAP
        return result
    if msg == WM_WINDOWPOSCHANGING and hwnd in _restored_size:
        position = ctypes.cast(lparam, ctypes.POINTER(WINDOWPOS)).contents
        position.cx, position.cy = _restored_size[hwnd]
    if msg == WM_WINDOWPOSCHANGED and hwnd in _not_normal and not (user32.IsZoomed(hwnd) or user32.IsIconic(hwnd)):
        # While handling this message WinForms resizes the window again and adds the height of a
        # title bar that no longer exists. Keep the size Windows restored.
        position = ctypes.cast(lparam, ctypes.POINTER(WINDOWPOS)).contents
        _restored_size[hwnd] = (position.cx, position.cy)
        _not_normal.discard(hwnd)
        try:
            return comctl32.DefSubclassProc(hwnd, msg, wparam, lparam)
        finally:
            del _restored_size[hwnd]
    result = comctl32.DefSubclassProc(hwnd, msg, wparam, lparam)
    if msg == WM_SIZE:
        if wparam != SIZE_RESTORED:
            _not_normal.add(hwnd)
        _place_grip(hwnd)
    elif msg == WM_NCDESTROY:
        _grips.pop(hwnd, None)
        _not_normal.discard(hwnd)
        comctl32.RemoveWindowSubclass(hwnd, _frame_proc, 1)
    return result


def remove_title_bar(hwnd: int) -> None:
    """Gives the title bar area of `hwnd` to the page while keeping native window behaviour."""
    if not comctl32.SetWindowSubclass(hwnd, _frame_proc, 1, 0):
        raise OSError("Bingkai jendela tidak bisa diubah.")
    user32.SetWindowPos(
        hwnd, 0, 0, 0, 0, 0, SWP_NOSIZE | SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED
    )
    _grips[hwnd] = _create_grip(hwnd)
    _place_grip(hwnd)
