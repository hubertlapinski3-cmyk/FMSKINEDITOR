"""CU1 (diagnostic, no game): does the runner move the VISIBLE cursor, on which screen, with which method?

Logs the session ids, the desktop names and every monitor, waits 5 s, then moves the cursor slowly (1.5 s) to the centre of monitor 1 and of
monitor 2 and holds it 4 s each, first with SetCursorPos and then with SendInput relative moves, reading the position back after every move.
The runner's own process state is kept (no DPI awareness change), because that is what a click run uses.
    python tools/fm_cursor_diag.py <out.json>
"""
import ctypes
import json
import os
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

u = ctypes.windll.user32
k = ctypes.windll.kernel32


def sessions():
    sid = wintypes.DWORD()
    k.ProcessIdToSessionId(os.getpid(), ctypes.byref(sid))
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq explorer.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout
    explorer = [row.replace('"', "").split(",")[3] for row in out.splitlines() if row.lower().startswith('"explorer.exe"')]
    return {"runner_pid": os.getpid(), "runner_session": sid.value, "explorer_sessions": explorer,
            "console_session": k.WTSGetActiveConsoleSessionId()}


def desktop_name(handle):
    buf = ctypes.create_unicode_buffer(256)
    need = wintypes.DWORD()
    if not handle:
        return "unavailable (error %s)" % ctypes.get_last_error()
    ok = u.GetUserObjectInformationW(handle, 2, buf, ctypes.sizeof(buf), ctypes.byref(need))     # UOI_NAME
    return buf.value if ok else "unreadable (error %s)" % k.GetLastError()


def desktops():
    inp = u.OpenInputDesktop(0, False, 0x0001)
    res = {"input_desktop": desktop_name(inp), "thread_desktop": desktop_name(u.GetThreadDesktop(k.GetCurrentThreadId()))}
    if inp:
        u.CloseDesktop(inp)
    return res


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


def monitors():
    found = []
    proc = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def cb(hmon, hdc, rect, data):
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        u.GetMonitorInfoW(hmon, ctypes.byref(mi))
        dx, dy = wintypes.UINT(), wintypes.UINT()
        try:
            ctypes.windll.shcore.GetDpiForMonitor(hmon, 0, ctypes.byref(dx), ctypes.byref(dy))
            dpi = dx.value
        except (AttributeError, OSError):
            dpi = None
        r = mi.rcMonitor
        found.append({"rect": [r.left, r.top, r.right, r.bottom], "primary": bool(mi.dwFlags & 1), "dpi": dpi,
                      "centre": [(r.left + r.right) // 2, (r.top + r.bottom) // 2]})
        return 1

    u.EnumDisplayMonitors(None, None, proc(cb), 0)
    found.sort(key=lambda m: (not m["primary"], m["rect"][0], m["rect"][1]))     # monitor 1 = primary
    for i, m in enumerate(found, 1):
        m["number"] = i
    return found


def awareness():
    try:
        a = ctypes.c_int()
        ctypes.windll.shcore.GetProcessDpiAwareness(0, ctypes.byref(a))
        return a.value
    except (AttributeError, OSError):
        return None


def pos():
    pt = wintypes.POINT()
    u.GetCursorPos(ctypes.byref(pt))
    return [pt.x, pt.y]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG))]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT)]
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


def rel_move(dx, dy):
    inp = INPUT(0, INPUT._U(mi=MOUSEINPUT(int(dx), int(dy), 0, 0x0001, 0, None)))        # MOUSEEVENTF_MOVE, relative
    u.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def slow_set_cursor(target, seconds=1.5, steps=30):
    start = pos()
    for i in range(1, steps + 1):
        u.SetCursorPos(int(start[0] + (target[0] - start[0]) * i / steps), int(start[1] + (target[1] - start[1]) * i / steps))
        time.sleep(seconds / steps)


def slow_relative(target, seconds=1.5, steps=30):
    """Relative SendInput moves: each step asks for the remaining distance / steps left and re-reads the position (pointer acceleration
    changes what a relative move does, so the loop corrects it)."""
    for i in range(steps):
        now = pos()
        left = steps - i
        rel_move((target[0] - now[0]) / left, (target[1] - now[1]) / left)
        time.sleep(seconds / steps)
    for _ in range(40):                                                   # final correction
        now = pos()
        if abs(now[0] - target[0]) <= 1 and abs(now[1] - target[1]) <= 1:
            break
        rel_move(target[0] - now[0], target[1] - now[1])
        time.sleep(0.03)


def main(out):
    report = {"sessions": sessions(), "desktops": desktops(), "process_dpi_awareness": awareness(),
              "virtual_screen": [u.GetSystemMetrics(76), u.GetSystemMetrics(77), u.GetSystemMetrics(78), u.GetSystemMetrics(79)]}
    mons = monitors()
    report["monitors"] = mons
    report["q13_window"] = {"note": "the Q13 run record keeps no window rectangle; its screen points are the client points plus the window origin",
                            "q13_screen_points": {"tab label": [266, 100], "row centre": [298, 167], "client of the row centre": [297, 136]},
                            "inferred_window_origin": [1, 31], "inferred_monitor": next((m["number"] for m in mons
                                if m["rect"][0] <= 298 < m["rect"][2] and m["rect"][1] <= 167 < m["rect"][3]), None)}
    print(json.dumps({k_: report[k_] for k_ in ("sessions", "desktops", "process_dpi_awareness", "monitors")}, indent=1), flush=True)
    start = pos()
    report["start_position"] = start
    print("Watch both screens now; the pointer will move slowly on screen 1, then screen 2.", flush=True)
    time.sleep(5)
    passes = []
    for name, mover in (("first pass: SetCursorPos", slow_set_cursor), ("second pass: SendInput relative moves", slow_relative)):
        rec = {"pass": name, "moves": []}
        for m in mons[:2]:
            mover(m["centre"])
            at_move = pos()
            time.sleep(4)
            rec["moves"].append({"monitor": m["number"], "target": m["centre"], "read_back_after_move": at_move, "read_back_after_hold": pos()})
            print(name, "monitor", m["number"], "target", m["centre"], "read back", at_move, flush=True)
        passes.append(rec)
    u.SetCursorPos(*start)
    report["passes"] = passes
    report["restored"] = {"target": start, "read_back": pos()}
    Path(out).write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("restored to", start, "read back", pos(), "| written", out, flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
