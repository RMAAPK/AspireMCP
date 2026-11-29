"""Local, stdio MCP bridge for native Windows control of Vectric Aspire.

This first prototype controls Aspire through its visible Windows UI. It does not
inject code, patch process memory, or depend on Aspire's Lua gadget API.
"""
from __future__ import annotations

import base64
import ctypes
import json
import os
import struct
import sys
import time
import zlib
from ctypes import wintypes as wt
from typing import Any

SERVER_NAME = "aspire-native-control"
SERVER_VERSION = "0.1.0"

if os.name != "nt":
    raise SystemExit("aspire-native-control currently requires Windows.")

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
TH32CS_SNAPPROCESS = 0x00000002
GW_OWNER = 4
SW_RESTORE = 9
SRCCOPY = 0x00CC0020
CAPTUREBLT = 0x40000000
DIB_RGB_COLORS = 0
BI_RGB = 0
WM_NULL = 0x0000
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
MK_LBUTTON = 0x0001
SMTO_BLOCK = 0x0001
SMTO_ABORTIFHUNG = 0x0002
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_WHEEL = 0x0800
WHEEL_DELTA = 120


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD),
        ("cntUsage", wt.DWORD),
        ("th32ProcessID", wt.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wt.DWORD),
        ("cntThreads", wt.DWORD),
        ("th32ParentProcessID", wt.DWORD),
        ("pcPriClassBase", wt.LONG),
        ("dwFlags", wt.DWORD),
        ("szExeFile", wt.WCHAR * 260),
    ]


class RECT(ctypes.Structure):
    _fields_ = [("left", wt.LONG), ("top", wt.LONG), ("right", wt.LONG), ("bottom", wt.LONG)]


class POINT(ctypes.Structure):
    _fields_ = [("x", wt.LONG), ("y", wt.LONG)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wt.DWORD),
        ("biWidth", wt.LONG),
        ("biHeight", wt.LONG),
        ("biPlanes", wt.WORD),
        ("biBitCount", wt.WORD),
        ("biCompression", wt.DWORD),
        ("biSizeImage", wt.DWORD),
        ("biXPelsPerMeter", wt.LONG),
        ("biYPelsPerMeter", wt.LONG),
        ("biClrUsed", wt.DWORD),
        ("biClrImportant", wt.DWORD),
    ]


class RGBQUAD(ctypes.Structure):
    _fields_ = [("rgbBlue", wt.BYTE), ("rgbGreen", wt.BYTE), ("rgbRed", wt.BYTE), ("rgbReserved", wt.BYTE)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", RGBQUAD * 1)]


# Explicit signatures avoid 64-bit handle truncation through ctypes defaults.
kernel32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = wt.HANDLE
kernel32.Process32FirstW.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32FirstW.restype = wt.BOOL
kernel32.Process32NextW.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32NextW.restype = wt.BOOL
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
kernel32.QueryFullProcessImageNameW.restype = wt.BOOL
kernel32.CloseHandle.argtypes = [wt.HANDLE]
kernel32.CloseHandle.restype = wt.BOOL

user32.EnumWindows.argtypes = [ctypes.c_void_p, wt.LPARAM]
user32.EnumWindows.restype = wt.BOOL
user32.EnumChildWindows.argtypes = [wt.HWND, ctypes.c_void_p, wt.LPARAM]
user32.EnumChildWindows.restype = wt.BOOL
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetWindowThreadProcessId.restype = wt.DWORD
user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]
user32.GetClassNameW.restype = ctypes.c_int
user32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(RECT)]
user32.GetWindowRect.restype = wt.BOOL
user32.GetClientRect.argtypes = [wt.HWND, ctypes.POINTER(RECT)]
user32.GetClientRect.restype = wt.BOOL
user32.GetWindow.argtypes = [wt.HWND, wt.UINT]
user32.GetWindow.restype = wt.HWND
user32.GetParent.argtypes = [wt.HWND]
user32.GetParent.restype = wt.HWND
user32.GetDlgCtrlID.argtypes = [wt.HWND]
user32.GetDlgCtrlID.restype = ctypes.c_int
user32.IsWindowVisible.argtypes = [wt.HWND]
user32.IsWindowVisible.restype = wt.BOOL
user32.IsWindowEnabled.argtypes = [wt.HWND]
user32.IsWindowEnabled.restype = wt.BOOL
user32.IsIconic.argtypes = [wt.HWND]
user32.IsIconic.restype = wt.BOOL
user32.IsWindow.argtypes = [wt.HWND]
user32.IsWindow.restype = wt.BOOL
user32.GetForegroundWindow.argtypes = []
user32.GetForegroundWindow.restype = wt.HWND
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.SetForegroundWindow.restype = wt.BOOL
user32.BringWindowToTop.argtypes = [wt.HWND]
user32.BringWindowToTop.restype = wt.BOOL
user32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
user32.SetCursorPos.restype = wt.BOOL
user32.mouse_event.argtypes = [wt.DWORD, wt.DWORD, wt.DWORD, wt.DWORD, ctypes.c_size_t]
user32.keybd_event.argtypes = [wt.BYTE, wt.BYTE, wt.DWORD, ctypes.c_size_t]
user32.SendMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.SendMessageW.restype = wt.LPARAM
user32.SendMessageTimeoutW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM, wt.UINT, wt.UINT, ctypes.POINTER(wt.DWORD)]
user32.SendMessageTimeoutW.restype = ctypes.c_size_t
user32.GetWindowDC.argtypes = [wt.HWND]
user32.GetWindowDC.restype = wt.HDC
user32.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
user32.ReleaseDC.restype = ctypes.c_int

gdi32.CreateCompatibleDC.argtypes = [wt.HDC]
gdi32.CreateCompatibleDC.restype = wt.HDC
gdi32.DeleteDC.argtypes = [wt.HDC]
gdi32.DeleteDC.restype = wt.BOOL
gdi32.CreateDIBSection.argtypes = [wt.HDC, ctypes.POINTER(BITMAPINFO), wt.UINT, ctypes.POINTER(ctypes.c_void_p), wt.HANDLE, wt.DWORD]
gdi32.CreateDIBSection.restype = wt.HBITMAP
gdi32.SelectObject.argtypes = [wt.HDC, wt.HGDIOBJ]
gdi32.SelectObject.restype = wt.HGDIOBJ
gdi32.DeleteObject.argtypes = [wt.HGDIOBJ]
gdi32.DeleteObject.restype = wt.BOOL
gdi32.BitBlt.argtypes = [wt.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HDC, ctypes.c_int, ctypes.c_int, wt.DWORD]
gdi32.BitBlt.restype = wt.BOOL


def _err(message: str) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": message}], "isError": True}


def _text(data: Any) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False, indent=2)}]}


def _process_path(pid: int) -> str | None:
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        buf = ctypes.create_unicode_buffer(32768)
        size = wt.DWORD(len(buf))
        if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return buf.value
        return None
    finally:
        kernel32.CloseHandle(handle)


def _aspire_processes() -> list[dict[str, Any]]:
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    invalid = ctypes.c_void_p(-1).value
    if not snap or ctypes.cast(snap, ctypes.c_void_p).value == invalid:
        raise OSError(ctypes.get_last_error(), "CreateToolhelp32Snapshot failed")
    found: list[dict[str, Any]] = []
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(entry)
        ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            if entry.szExeFile.lower() == "aspire.exe":
                path = _process_path(int(entry.th32ProcessID))
                found.append({"pid": int(entry.th32ProcessID), "name": entry.szExeFile, "path": path})
            ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        kernel32.CloseHandle(snap)
    return found


def _window_text(hwnd: int, capacity: int = 1024) -> str:
    buf = ctypes.create_unicode_buffer(capacity)
    user32.GetWindowTextW(hwnd, buf, capacity)
    return buf.value


def _class_name(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, len(buf))
    return buf.value


def _rect(hwnd: int) -> dict[str, int]:
    r = RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(r)):
        raise OSError(ctypes.get_last_error(), "GetWindowRect failed")
    return {"left": int(r.left), "top": int(r.top), "right": int(r.right), "bottom": int(r.bottom),
            "width": int(r.right - r.left), "height": int(r.bottom - r.top)}


def _top_windows(pids: set[int]) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    CALLBACK = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def visit(hwnd: int, _lparam: int) -> bool:
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if int(pid.value) in pids:
            try:
                bounds = _rect(hwnd)
            except OSError:
                bounds = None
            result.append({
                "hwnd": int(hwnd), "pid": int(pid.value), "title": _window_text(hwnd),
                "className": _class_name(hwnd), "visible": bool(user32.IsWindowVisible(hwnd)),
                "enabled": bool(user32.IsWindowEnabled(hwnd)), "minimized": bool(user32.IsIconic(hwnd)),
                "ownerHwnd": int(user32.GetWindow(hwnd, GW_OWNER) or 0), "bounds": bounds,
            })
        return True

    callback = CALLBACK(visit)
    if not user32.EnumWindows(callback, 0):
        raise OSError(ctypes.get_last_error(), "EnumWindows failed")
    return result


def _select_instance(pid: int | None = None) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    processes = _aspire_processes()
    if pid is not None:
        processes = [p for p in processes if p["pid"] == int(pid)]
    if not processes:
        if pid is None:
            raise RuntimeError("No Aspire.exe process is running.")
        raise RuntimeError(f"No Aspire.exe process with PID {pid} is running.")
    windows = _top_windows({p["pid"] for p in processes})
    visible = [w for w in windows if w["visible"] and w["bounds"] and w["bounds"]["width"] > 0 and w["bounds"]["height"] > 0]
    main_candidates = [w for w in visible if w["ownerHwnd"] == 0 and (w["className"].startswith("AfxMDIFrame") or "Aspire" in w["title"])]
    if len(processes) > 1 and pid is None:
        candidates = [w for w in main_candidates if w["pid"] in {p["pid"] for p in processes}]
        if len(candidates) != 1:
            raise RuntimeError("Multiple Aspire instances are running; pass pid to choose one.")
        selected_pid = candidates[0]["pid"]
        process = next(p for p in processes if p["pid"] == selected_pid)
        main_candidates = candidates
    else:
        process = processes[0]
    candidates = [w for w in main_candidates if w["pid"] == process["pid"]]
    if not candidates:
        # Prefer an unowned visible window, then any visible Aspire-owned window.
        candidates = [w for w in visible if w["pid"] == process["pid"] and w["ownerHwnd"] == 0]
    if not candidates:
        raise RuntimeError(f"Aspire.exe PID {process['pid']} has no visible top-level window.")
    # For unusual multiple windows, prefer the largest visible unowned window.
    window = max(candidates, key=lambda w: (w["bounds"]["width"] * w["bounds"]["height"], "Aspire" in w["title"]))
    return process, window, windows


def _controls(pid: int | None = None) -> list[dict[str, Any]]:
    process, window, _ = _select_instance(pid)
    main = window["hwnd"]
    origin_x, origin_y = window["bounds"]["left"], window["bounds"]["top"]
    result: list[dict[str, Any]] = []
    CALLBACK = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def visit(hwnd: int, _lparam: int) -> bool:
        child_pid = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(child_pid))
        if int(child_pid.value) != process["pid"]:
            return True
        try:
            b = _rect(hwnd)
            bounds = {"x": b["left"] - origin_x, "y": b["top"] - origin_y,
                      "width": b["width"], "height": b["height"]}
        except OSError:
            bounds = None
        result.append({
            "hwnd": int(hwnd), "parentHwnd": int(user32.GetParent(hwnd) or 0),
            "controlId": int(user32.GetDlgCtrlID(hwnd)), "className": _class_name(hwnd),
            "text": _window_text(hwnd, 512), "visible": bool(user32.IsWindowVisible(hwnd)),
            "enabled": bool(user32.IsWindowEnabled(hwnd)), "bounds": bounds,
        })
        return True

    callback = CALLBACK(visit)
    if not user32.EnumChildWindows(main, callback, 0):
        # EnumChildWindows can return false when the tree is empty; that is not an error.
        pass
    return result


def _ensure_responsive(hwnd: int, timeout_ms: int = 500) -> None:
    # A debuggee paused in x64dbg can make synchronous GUI calls hang. Probe with
    # a bounded WM_NULL before SetForegroundWindow or other synchronous actions.
    result = wt.DWORD()
    ok = user32.SendMessageTimeoutW(hwnd, WM_NULL, 0, 0,
                                    SMTO_BLOCK | SMTO_ABORTIFHUNG, timeout_ms,
                                    ctypes.byref(result))
    if not ok:
        raise RuntimeError("Aspire's UI thread did not respond to a 500 ms probe. It may be paused in the debugger; resume it before GUI actions.")


def _activate(hwnd: int) -> bool:
    if not user32.IsWindow(hwnd):
        raise RuntimeError("Aspire window disappeared before the action.")
    _ensure_responsive(hwnd)
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    if user32.GetForegroundWindow() == hwnd:
        return True
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.05)
    return user32.GetForegroundWindow() == hwnd


def _click_screen(x: int, y: int, button: str = "left") -> None:
    events = {
        "left": (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
        "right": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
        "middle": (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP),
    }
    if button not in events:
        raise ValueError("button must be left, right, or middle")
    if not user32.SetCursorPos(int(x), int(y)):
        raise OSError(ctypes.get_last_error(), "SetCursorPos failed")
    down, up = events[button]
    user32.mouse_event(down, 0, 0, 0, 0)
    user32.mouse_event(up, 0, 0, 0, 0)
    time.sleep(0.15)


def _scroll_screen(x: int, y: int, steps: int) -> None:
    if not -20 <= steps <= 20 or steps == 0:
        raise ValueError("steps must be between -20 and 20, excluding zero")
    if not user32.SetCursorPos(int(x), int(y)):
        raise OSError(ctypes.get_last_error(), "SetCursorPos failed")
    delta = ctypes.c_uint32(steps * WHEEL_DELTA).value
    user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, delta, 0)
    time.sleep(0.2)


def _send_unicode(text: str) -> None:
    # KEYEVENTF_UNICODE uses UTF-16 code units in wScan, including surrogate pairs.
    encoded = text.encode("utf-16-le", errors="strict")
    for (unit,) in struct.iter_unpack("<H", encoded):
        user32.keybd_event(0, unit, KEYEVENTF_UNICODE, 0)
        user32.keybd_event(0, unit, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, 0)


KEYS = {
    "CTRL": 0x11, "CONTROL": 0x11, "ALT": 0x12, "SHIFT": 0x10,
    "WIN": 0x5B, "WINDOWS": 0x5B,
    "ENTER": 0x0D, "RETURN": 0x0D, "ESC": 0x1B, "ESCAPE": 0x1B,
    "TAB": 0x09, "SPACE": 0x20, "BACKSPACE": 0x08, "DELETE": 0x2E,
    "INSERT": 0x2D, "HOME": 0x24, "END": 0x23, "PAGEUP": 0x21,
    "PAGEDOWN": 0x22, "UP": 0x26, "DOWN": 0x28, "LEFT": 0x25,
    "RIGHT": 0x27, "F1": 0x70, "F2": 0x71, "F3": 0x72, "F4": 0x73,
    "F5": 0x74, "F6": 0x75, "F7": 0x76, "F8": 0x77, "F9": 0x78,
    "F10": 0x79, "F11": 0x7A, "F12": 0x7B,
}
MODIFIERS = {"CTRL", "CONTROL", "ALT", "SHIFT", "WIN", "WINDOWS"}


def _press_keys(combo: str) -> None:
    parts = [p.strip().upper() for p in combo.split("+") if p.strip()]
    if not parts or len(parts) > 5:
        raise ValueError("Use one key or a combination such as CTRL+N or CTRL+SHIFT+S.")
    mods = [p for p in parts if p in MODIFIERS]
    keys = [p for p in parts if p not in MODIFIERS]
    if len(keys) != 1 or len(set(mods)) != len(mods):
        raise ValueError("A key combination must contain one non-modifier key and unique modifiers.")
    key = keys[0]
    if key in KEYS:
        vk = KEYS[key]
    elif len(key) == 1 and key.isascii() and key.isalnum():
        vk = ord(key)
    else:
        raise ValueError(f"Unsupported key name: {key}")
    mod_vks = [KEYS[m] for m in mods]
    for vk_mod in mod_vks:
        user32.keybd_event(vk_mod, 0, 0, 0)
    user32.keybd_event(vk, 0, 0, 0)
    user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)
    for vk_mod in reversed(mod_vks):
        user32.keybd_event(vk_mod, 0, KEYEVENTF_KEYUP, 0)
    time.sleep(0.12)


def _png_chunk(kind: bytes, data: bytes) -> bytes:
    body = kind + data
    return struct.pack("!I", len(data)) + body + struct.pack("!I", zlib.crc32(body) & 0xFFFFFFFF)


def _capture_png(hwnd: int) -> tuple[bytes, int, int]:
    bounds = _rect(hwnd)
    width, height = bounds["width"], bounds["height"]
    if width <= 0 or height <= 0 or width * height > 12_000_000:
        raise RuntimeError(f"Unexpected Aspire window dimensions: {width}x{height}.")

    screen_dc = user32.GetWindowDC(0)
    if not screen_dc:
        raise OSError(ctypes.get_last_error(), "GetWindowDC failed")
    mem_dc = None
    bitmap = None
    old_obj = None
    try:
        mem_dc = gdi32.CreateCompatibleDC(screen_dc)
        if not mem_dc:
            raise OSError(ctypes.get_last_error(), "CreateCompatibleDC failed")
        info = BITMAPINFO()
        info.bmiHeader = BITMAPINFOHEADER(
            ctypes.sizeof(BITMAPINFOHEADER), width, -height, 1, 32, BI_RGB,
            width * height * 4, 0, 0, 0, 0
        )
        bits = ctypes.c_void_p()
        bitmap = gdi32.CreateDIBSection(screen_dc, ctypes.byref(info), DIB_RGB_COLORS, ctypes.byref(bits), None, 0)
        if not bitmap or not bits.value:
            raise OSError(ctypes.get_last_error(), "CreateDIBSection failed")
        old_obj = gdi32.SelectObject(mem_dc, bitmap)
        # Capture only the visible screen region. PrintWindow can block indefinitely
        # in older MFC/Codejock views while Aspire is recalculating toolpaths.
        ok = gdi32.BitBlt(mem_dc, 0, 0, width, height, screen_dc,
                          bounds["left"], bounds["top"], SRCCOPY | CAPTUREBLT)
        if not ok:
            raise OSError(ctypes.get_last_error(), "BitBlt screen capture failed")
        bgra = ctypes.string_at(bits.value, width * height * 4)
        pixels = width * height
        rgba = bytearray(len(bgra))
        rgba[0::4] = bgra[2::4]
        rgba[1::4] = bgra[1::4]
        rgba[2::4] = bgra[0::4]
        rgba[3::4] = b"\xff" * pixels
        stride = width * 4
        rows = b"".join(b"\x00" + rgba[y * stride:(y + 1) * stride] for y in range(height))
        png = (b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", struct.pack("!2I5B", width, height, 8, 6, 0, 0, 0))
               + _png_chunk(b"IDAT", zlib.compress(rows, 6)) + _png_chunk(b"IEND", b""))
        return png, width, height
    finally:
        if old_obj:
            gdi32.SelectObject(mem_dc, old_obj)
        if bitmap:
            gdi32.DeleteObject(bitmap)
        if mem_dc:
            gdi32.DeleteDC(mem_dc)
        user32.ReleaseDC(0, screen_dc)


def _status(pid: int | None = None) -> dict[str, Any]:
    processes = _aspire_processes()
    windows = _top_windows({p["pid"] for p in processes}) if processes else []
    if pid is not None:
        processes = [p for p in processes if p["pid"] == int(pid)]
        windows = [w for w in windows if w["pid"] == int(pid)]
    windows = [w for w in windows if w["visible"] and w["bounds"] and w["bounds"]["width"] > 0 and w["bounds"]["height"] > 0]
    for window in windows:
        if window["className"].startswith("AfxMDIFrame"):
            result = wt.DWORD()
            ok = user32.SendMessageTimeoutW(window["hwnd"], WM_NULL, 0, 0,
                                            SMTO_BLOCK | SMTO_ABORTIFHUNG, 300,
                                            ctypes.byref(result))
            window["uiResponsive"] = bool(ok)
    return {"processes": processes, "windows": windows,
            "foregroundHwnd": int(user32.GetForegroundWindow() or 0)}


TOOLS = [
    {"name": "aspire_status", "description": "Read-only: locate Aspire.exe processes and their top-level windows.",
     "inputSchema": {"type": "object", "properties": {"pid": {"type": "integer", "description": "Optional Aspire PID to filter."}}, "required": []},
     "annotations": {"readOnlyHint": True, "openWorldHint": False}},
    {"name": "aspire_controls", "description": "Read-only: enumerate native child HWND controls for Aspire's main window, including control IDs and screen-window-relative bounds.",
     "inputSchema": {"type": "object", "properties": {"pid": {"type": "integer"}, "includeHidden": {"type": "boolean", "default": False}, "limit": {"type": "integer", "default": 300}}, "required": []},
     "annotations": {"readOnlyHint": True, "openWorldHint": False}},
    {"name": "aspire_screenshot", "description": "Read-only: capture the selected Aspire main window as a PNG image.",
     "inputSchema": {"type": "object", "properties": {"pid": {"type": "integer", "description": "Optional Aspire PID to select."}}, "required": []},
     "annotations": {"readOnlyHint": True, "openWorldHint": False}},
    {"name": "aspire_click", "description": "Click inside Aspire's main window. x/y are relative to the top-left of the full-window screenshot. This sends a real mouse click and can change the active job.",
     "inputSchema": {"type": "object", "properties": {"x": {"type": "integer"}, "y": {"type": "integer"}, "button": {"type": "string", "enum": ["left", "right", "middle"], "default": "left"}, "pid": {"type": "integer"}}, "required": ["x", "y"]},
     "annotations": {"readOnlyHint": False, "openWorldHint": False}},
    {"name": "aspire_click_control", "description": "Click an unambiguous visible child control by Win32 control ID and optional exact text/class. Inspect aspire_controls first. This uses bounded foreground checks and real mouse input; it avoids blocking synchronous button messages.",
     "inputSchema": {"type": "object", "properties": {"controlId": {"type": "integer"}, "className": {"type": "string", "description": "Optional exact class filter."}, "text": {"type": "string", "description": "Optional exact visible text filter."}, "pid": {"type": "integer"}}, "required": ["controlId"]},
     "annotations": {"readOnlyHint": False, "openWorldHint": False}},
    {"name": "aspire_scroll", "description": "Scroll the Aspire window at screenshot-relative x/y. Positive steps scroll up; negative steps scroll down.",
     "inputSchema": {"type": "object", "properties": {"x": {"type": "integer"}, "y": {"type": "integer"}, "steps": {"type": "integer", "description": "Wheel notches; positive=up, negative=down, range -20..20."}, "pid": {"type": "integer"}}, "required": ["x", "y", "steps"]},
     "annotations": {"readOnlyHint": False, "openWorldHint": False}},
    {"name": "aspire_type_text", "description": "Type Unicode text into the currently focused Aspire control. Focus Aspire and click the intended field first.",
     "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}, "pid": {"type": "integer"}}, "required": ["text"]},
     "annotations": {"readOnlyHint": False, "openWorldHint": False}},
    {"name": "aspire_press_keys", "description": "Send one key or a shortcut to Aspire, such as CTRL+N, ENTER, ESC, or CTRL+SHIFT+S.",
     "inputSchema": {"type": "object", "properties": {"keys": {"type": "string"}, "pid": {"type": "integer"}}, "required": ["keys"]},
     "annotations": {"readOnlyHint": False, "openWorldHint": False}},
]
TOOL_BY_NAME = {tool["name"]: tool for tool in TOOLS}


def _handle_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(args, dict):
        return _err("Tool arguments must be a JSON object.")
    pid = args.get("pid")
    if pid is not None:
        pid = int(pid)

    try:
        if name == "aspire_status":
            return _text(_status(pid))
        if name == "aspire_controls":
            limit = max(1, min(int(args.get("limit", 300)), 1000))
            include_hidden = bool(args.get("includeHidden", False))
            controls = _controls(pid)
            if not include_hidden:
                controls = [c for c in controls if c["visible"]]
            return _text({"count": len(controls[:limit]), "truncated": len(controls) > limit, "controls": controls[:limit]})
        if name == "aspire_screenshot":
            _, window, _ = _select_instance(pid)
            png, width, height = _capture_png(window["hwnd"])
            return {"content": [{"type": "text", "text": f"Aspire window screenshot ({width}x{height}); hwnd={window['hwnd']}, pid={window['pid']}."},
                                {"type": "image", "data": base64.b64encode(png).decode("ascii"), "mimeType": "image/png"}]}
        if name == "aspire_click":
            x, y = int(args["x"]), int(args["y"])
            button = str(args.get("button", "left")).lower()
            _, window, _ = _select_instance(pid)
            b = window["bounds"]
            if x < 0 or y < 0 or x >= b["width"] or y >= b["height"]:
                return _err(f"Click ({x},{y}) is outside Aspire window bounds {b['width']}x{b['height']}.")
            if not _activate(window["hwnd"]):
                return _err("Could not focus Aspire; refusing to send a click to another foreground window.")
            _click_screen(b["left"] + x, b["top"] + y, button)
            return _text({"ok": True, "clicked": {"x": x, "y": y, "button": button}, "pid": window["pid"], "hwnd": window["hwnd"]})
        if name == "aspire_click_control":
            control_id = int(args["controlId"])
            class_filter = args.get("className")
            text_filter = args.get("text")
            process, window, _ = _select_instance(pid)
            matches = [c for c in _controls(process["pid"]) if c["controlId"] == control_id and c["visible"] and c["enabled"] and c["bounds"]]
            if class_filter:
                matches = [c for c in matches if c["className"] == class_filter]
            if text_filter is not None:
                matches = [c for c in matches if c["text"] == text_filter]
            if len(matches) != 1:
                return _err(f"Expected exactly one visible enabled controlId={control_id}; found {len(matches)}. Use aspire_controls and add exact text/class filters.")
            c = matches[0]
            x = c["bounds"]["x"] + c["bounds"]["width"] // 2
            y = c["bounds"]["y"] + c["bounds"]["height"] // 2
            if x < 0 or y < 0 or x >= window["bounds"]["width"] or y >= window["bounds"]["height"]:
                return _err("The control center is outside the Aspire screenshot/window; scroll it into view before clicking.")
            if not _activate(window["hwnd"]):
                return _err("Could not focus Aspire; refusing to send a click to another foreground window.")
            _click_screen(window["bounds"]["left"] + x, window["bounds"]["top"] + y)
            return _text({"ok": True, "clicked": c, "pid": process["pid"]})
        if name == "aspire_scroll":
            x, y, steps = int(args["x"]), int(args["y"]), int(args["steps"])
            _, window, _ = _select_instance(pid)
            b = window["bounds"]
            if x < 0 or y < 0 or x >= b["width"] or y >= b["height"]:
                return _err(f"Scroll point ({x},{y}) is outside Aspire window bounds {b['width']}x{b['height']}.")
            if not _activate(window["hwnd"]):
                return _err("Could not focus Aspire; refusing to scroll another foreground window.")
            _scroll_screen(b["left"] + x, b["top"] + y, steps)
            return _text({"ok": True, "scrolled": {"x": x, "y": y, "steps": steps}, "pid": window["pid"]})
        if name == "aspire_type_text":
            text = str(args["text"])
            if len(text) > 20000:
                return _err("Text input exceeds the 20,000-character safety limit.")
            process, window, _ = _select_instance(pid)
            if not _activate(window["hwnd"]):
                return _err("Could not focus Aspire; refusing to type into another foreground window.")
            _send_unicode(text)
            return _text({"ok": True, "characters": len(text), "pid": process["pid"]})
        if name == "aspire_press_keys":
            combo = str(args["keys"])
            process, window, _ = _select_instance(pid)
            if not _activate(window["hwnd"]):
                return _err("Could not focus Aspire; refusing to send keys to another foreground window.")
            _press_keys(combo)
            return _text({"ok": True, "keys": combo, "pid": process["pid"]})
        return _err(f"Unknown Aspire tool: {name}")
    except Exception as exc:
        return _err(f"{type(exc).__name__}: {exc}")


def _response(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _dispatch(message: dict[str, Any]) -> dict[str, Any] | None:
    method = message.get("method")
    req_id = message.get("id")
    params = message.get("params") or {}
    if req_id is None:
        # Notifications (for example notifications/initialized) have no response.
        return None
    if method == "initialize":
        requested = params.get("protocolVersion", "2024-11-05")
        supported = {"2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"}
        version = requested if requested in supported else "2024-11-05"
        return _response(req_id, {
            "protocolVersion": version,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            "instructions": "Controls Vectric Aspire through its visible native Windows UI. Inspect Aspire with aspire_status, aspire_controls, and aspire_screenshot before actions. Actions are real GUI input; review screenshots and confirm destructive/save/export actions with the user. No process-memory writes or Lua gadget dependency.",
        })
    if method == "ping":
        return _response(req_id, {})
    if method == "tools/list":
        return _response(req_id, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        if name not in TOOL_BY_NAME:
            return _response(req_id, _err(f"Unknown tool: {name}"))
        result = _handle_tool(name, params.get("arguments") or {})
        return _response(req_id, result)
    return _error(req_id, -32601, f"Method not found: {method}")


def main() -> None:
    # MCP stdio transport: one UTF-8 JSON-RPC message per line. Keep stdout protocol-only.
    for raw in sys.stdin.buffer:
        line = raw.strip()
        if not line:
            continue
        try:
            message = json.loads(line.decode("utf-8"))
            if not isinstance(message, dict):
                raise ValueError("JSON-RPC message must be an object")
            response = _dispatch(message)
            if response is not None:
                sys.stdout.write(json.dumps(response, ensure_ascii=False, separators=(",", ":")) + "\n")
                sys.stdout.flush()
        except Exception as exc:
            print(f"MCP request error: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
            try:
                req_id = message.get("id") if isinstance(message, dict) else None
                if req_id is not None:
                    sys.stdout.write(json.dumps(_error(req_id, -32603, str(exc)), separators=(",", ":")) + "\n")
                    sys.stdout.flush()
            except Exception:
                pass


if __name__ == "__main__":
    main()
