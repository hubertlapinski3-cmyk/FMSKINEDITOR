"""OC1/OC2: a real mouse click on a dropdown list row, checked first, made the way a person makes it.

The game only reacts to a real click on the entry (activating the row, its hitbox and four dropdown methods all did nothing). The runner
moves the real mouse and clicks, but only after the plugin (`pick-at`, read only) confirms that the element under the point is the intended
row's hitbox. UI units are not client pixels: client = UI * scale (2560/2500 = 1.024 at 2560x1440).

OC2: the lists open on hover, so the cursor goes to the tab label first, then down into the list in three steps, and the list must still be
open (and still hold the row) before the click; after every move into the click the cursor is read back and must be within 2 px of the target.

    python tools/fm_os_click.py pick-subpage <tab id> <entry text>      (game running, profile open; do not touch the mouse)
"""
import ctypes
import json
import sys
import time
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

TITLE = "Football Manager 27"
CLIENT = (2560, 1440)
TOLERANCE_PX = 2          # the cursor read back after a move must be this close to the target


class Win32:
    """The few Win32 calls os_click needs; tests replace this class with a recording fake."""

    def __init__(self):
        self.u = ctypes.windll.user32

    def find_window(self):
        return self.u.FindWindowW(None, TITLE)

    def foreground(self):
        return self.u.GetForegroundWindow()

    def show(self, hwnd):
        self.u.ShowWindow(hwnd, 5)                  # SW_SHOW (no restore: that would change a maximized window)

    def set_foreground(self, hwnd):
        self.u.SetForegroundWindow(hwnd)

    def thread_of(self, hwnd):
        return self.u.GetWindowThreadProcessId(hwnd, None)

    def current_thread(self):
        return ctypes.windll.kernel32.GetCurrentThreadId()

    def attach(self, thread, to_thread, on):
        """AttachThreadInput(thread, to_thread, on); True when Windows accepted it."""
        return bool(self.u.AttachThreadInput(thread, to_thread, bool(on)))

    def bring_to_top(self, hwnd):
        self.u.BringWindowToTop(hwnd)

    def alt_tap(self):
        """One Alt key press and release (SendInput). Alt lifts the foreground lock; it opens no menu in the game."""
        class KEYBDINPUT(ctypes.Structure):
            _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD),
                        ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG))]

        class INPUT(ctypes.Structure):
            class _U(ctypes.Union):
                _fields_ = [("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]
            _anonymous_ = ("u",)
            _fields_ = [("type", wintypes.DWORD), ("u", _U)]

        down = INPUT(1, INPUT._U(ki=KEYBDINPUT(0x12, 0, 0, 0, None)))            # VK_MENU down
        up = INPUT(1, INPUT._U(ki=KEYBDINPUT(0x12, 0, 0x0002, 0, None)))         # KEYEVENTF_KEYUP
        self.u.SendInput(1, ctypes.byref(down), ctypes.sizeof(INPUT))
        self.u.SendInput(1, ctypes.byref(up), ctypes.sizeof(INPUT))

    def client_size(self, hwnd):
        r = wintypes.RECT()
        self.u.GetClientRect(hwnd, ctypes.byref(r))
        return r.right, r.bottom

    def client_to_screen(self, hwnd, x, y):
        pt = wintypes.POINT(int(x), int(y))
        self.u.ClientToScreen(hwnd, ctypes.byref(pt))
        return pt.x, pt.y

    def cursor_pos(self):
        pt = wintypes.POINT()
        self.u.GetCursorPos(ctypes.byref(pt))
        return pt.x, pt.y

    def set_cursor(self, x, y):
        self.u.SetCursorPos(int(x), int(y))

    def dpi(self, hwnd):
        """(the window's DPI, this process's DPI awareness: 0 unaware, 1 system, 2 per monitor), None where Windows cannot say."""
        try:
            window_dpi = self.u.GetDpiForWindow(hwnd)
        except (AttributeError, OSError):
            window_dpi = None
        try:
            awareness = ctypes.c_int()
            ctypes.windll.shcore.GetProcessDpiAwareness(0, ctypes.byref(awareness))
            awareness = awareness.value
        except (AttributeError, OSError):
            awareness = None
        return window_dpi, awareness

    def window_rect(self, hwnd):
        r = wintypes.RECT()
        self.u.GetWindowRect(hwnd, ctypes.byref(r))
        return r.left, r.top, r.right, r.bottom

    def nchittest(self, hwnd, x, y):
        """WM_NCHITTEST for the screen point: HTCAPTION (2) over the title bar."""
        lparam = ((int(y) & 0xFFFF) << 16) | (int(x) & 0xFFFF)
        return self.u.SendMessageW(hwnd, 0x0084, 0, lparam)

    def _mouse(self, flags, dx=0, dy=0):
        class MOUSEINPUT(ctypes.Structure):
            _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                        ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG))]

        class INPUT(ctypes.Structure):
            class _U(ctypes.Union):
                _fields_ = [("mi", MOUSEINPUT)]
            _anonymous_ = ("u",)
            _fields_ = [("type", wintypes.DWORD), ("u", _U)]

        inp = INPUT(0, INPUT._U(mi=MOUSEINPUT(int(dx), int(dy), 0, flags, 0, None)))
        self.u.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))

    def rel_move(self, dx, dy):
        self._mouse(0x0001, dx, dy)                  # MOUSEEVENTF_MOVE, relative

    def left_down(self):
        self._mouse(0x0002)

    def left_up(self):
        self._mouse(0x0004)


def ui_to_client(ui_x, ui_y, scale):
    """UI (panel) units to client pixels."""
    return int(round(ui_x * scale)), int(round(ui_y * scale))


def _default_call():
    import fm_nav_run
    return fm_nav_run.call


class _Run:
    """One timed, logged operation: the log lines and the refusal helper shared by os_click and pick_subpage."""

    def __init__(self, clock):
        self.clock, self.t0, self.log = clock, clock(), []

    def note(self, step, **kw):
        self.log.append(dict(step=step, ms=int((self.clock() - self.t0) * 1000), **kw))

    def refuse(self, why, **kw):
        self.note("refused", reason=why, **kw)
        return {"clicked": False, "refused": why, "log": self.log}


FOREGROUND_BUDGET_S = 1.5


def attach_bring(w32, hwnd):
    """Method 2: attach this thread to the input threads of the current foreground window and of the game window, bring the game to the top
    and make it the foreground window, then detach both. The detach always runs, also when a call raises."""
    me = w32.current_thread()
    targets = {w32.thread_of(w32.foreground()), w32.thread_of(hwnd)} - {me, 0}
    attached = []
    try:
        for t in sorted(targets):
            if w32.attach(me, t, True):
                attached.append(t)
        w32.bring_to_top(hwnd)
        w32.set_foreground(hwnd)
    finally:
        for t in attached:
            w32.attach(me, t, False)
    return attached


def bring_to_foreground(w32, hwnd, run, sleep, clock, call):
    """Make the game the foreground window. Stops at the first method after which GetForegroundWindow says so:
    1 SetForegroundWindow; 2 AttachThreadInput around BringWindowToTop and SetForegroundWindow; 3 one Alt press and SetForegroundWindow, which is
    refused if the game's open panels changed (nothing may open in the game). Gives up after 1.5 s. Returns (ok, reason)."""
    t0 = clock()
    w32.show(hwnd)

    def tried(name, started, **kw):
        ok = w32.foreground() == hwnd
        run.note("foreground method " + name, ok=ok, took_ms=int((clock() - started) * 1000), **kw)
        return ok

    s = clock()
    w32.set_foreground(hwnd)
    sleep(0.1)
    if tried("1 SetForegroundWindow", s):
        return True, None
    if clock() - t0 < FOREGROUND_BUDGET_S:
        s = clock()
        try:
            attached = attach_bring(w32, hwnd)
            sleep(0.1)
            if tried("2 AttachThreadInput", s, attached_threads=attached):
                return True, None
        except Exception as e:                       # the detach already ran in attach_bring's finally
            run.note("foreground method 2 AttachThreadInput", ok=False, error="%s: %s" % (type(e).__name__, e))
    if clock() - t0 < FOREGROUND_BUDGET_S:
        s = clock()
        before = _panels(call)
        w32.alt_tap()
        w32.set_foreground(hwnd)
        sleep(0.15)
        after = _panels(call)
        ok = tried("3 Alt press", s, panels_before=before, panels_after=after)
        if set(before) != set(after):
            return False, "the Alt press changed the open panels %s -> %s" % (before, after)
        if ok:
            return True, None
    return False, "the game window is not in the foreground and could not be brought there"


def _window(w32, run, sleep, clock, call):
    """The game window, in the foreground, with a client of exactly 2560x1440 and its DPI logged; (hwnd, None) or (None, refusal)."""
    hwnd = w32.find_window()
    if not hwnd:
        return None, run.refuse("no game window titled %r" % TITLE)
    if w32.foreground() != hwnd:
        ok, why = bring_to_foreground(w32, hwnd, run, sleep, clock, call)
        if not ok:
            return None, run.refuse(why)
    size = w32.client_size(hwnd)
    window_dpi, awareness = w32.dpi(hwnd)
    run.note("client size and display scaling", size=list(size), window_dpi=window_dpi, process_dpi_awareness=awareness)
    if tuple(size) != CLIENT:
        return None, run.refuse("client is %sx%s, required %sx%s" % (size[0], size[1], CLIENT[0], CLIENT[1]))
    return hwnd, None


PRESS_HOLD_S = 0.08       # OC4: left-down, hold, left-up
PATH_STEPS, PATH_SECONDS = 12, 0.3
FOCUS_SETTLE_S = 0.3
HTCAPTION = 2


def press(w32, sleep):
    w32.left_down()
    sleep(PRESS_HOLD_S)
    w32.left_up()


def relative_path(w32, target, sleep, steps=PATH_STEPS, seconds=PATH_SECONDS):
    """Move the real cursor to the screen point in `steps` SendInput relative moves over about `seconds`. Each step asks for the remaining
    distance over the steps left and re-reads the position (pointer acceleration changes what a relative move does); the last step closes
    whatever is left."""
    for i in range(steps):
        now = w32.cursor_pos()
        left = steps - i
        w32.rel_move(round((target[0] - now[0]) / left), round((target[1] - now[1]) / left))
        sleep(seconds / steps)
    return steps


def focus_click(w32, hwnd, call, run, sleep):
    """OC4: activate the window the way a person does: one click on the window's own title bar (outside the game's UI, so it triggers nothing in the
    game). The point is the middle of the non-client strip above the client area, at least 8 px inside it, and must answer WM_NCHITTEST with
    HTCAPTION. 300 ms later the game itself must report isFocused. Returns None, or the refusal text."""
    before = call("status", {}, 15.0).get("isFocused")
    left, top, right, _bottom = w32.window_rect(hwnd)
    client_top = w32.client_to_screen(hwnd, 0, 0)[1]
    strip = client_top - top
    pt = ((left + right) // 2, top + strip // 2)
    if strip < 16:
        return "the window's title strip is %d px high; the focus click needs at least 8 px inside it" % strip
    hit = w32.nchittest(hwnd, *pt)
    run.note("focus click point", point=list(pt), strip_px=strip, nchittest=hit, is_focused_before=before)
    if hit != HTCAPTION:
        return "the focus click point %s,%s is not on the title bar (WM_NCHITTEST %s, HTCAPTION is %d)" % (pt[0], pt[1], hit, HTCAPTION)
    w32.set_cursor(*pt)
    sleep(0.05)
    press(w32, sleep)
    sleep(FOCUS_SETTLE_S)
    after = call("status", {}, 15.0).get("isFocused")
    run.note("focus click sent", is_focused_before=before, is_focused_after=after)
    if after is not True:
        return "the game does not report itself focused after the title-bar click (isFocused %r)" % (after,)
    return None


def os_click(ui_point, expect_path, scale, call=None, w32=None, sleep=time.sleep, clock=time.time, restore_to=None, hitbox_rect=None,
             focus=True, require_open=False):
    """Click the UI point with the real mouse if, and only if, pick-at says the element under it is (or sits inside) the hitbox whose
    relative path is `expect_path`, and the cursor read back after the move is within 2 px of the target. Returns {clicked, refused, log};
    on a refusal nothing was clicked and the cursor is put back where it was (or at `restore_to`).
    OC4: first (focus=True) one click on the title bar and the game must report isFocused; the cursor then goes to the point in 12 relative
    SendInput steps over about 300 ms, and 200 ms later the game's own pointer position must lie inside `hitbox_rect` (x, y, w, h in UI units; the
    point +-3 when not given); the press is left-down, 80 ms, left-up. require_open: the list must still be open at that moment."""
    call = call or _default_call()
    w32 = w32 or Win32()
    run = _Run(clock)
    hwnd, refusal = _window(w32, run, sleep, clock, call)
    if refusal:
        return refusal
    saved = restore_to or w32.cursor_pos()
    if focus:
        why = focus_click(w32, hwnd, call, run, sleep)
        if why:
            w32.set_cursor(*saved)
            return run.refuse(why)
    cx, cy = ui_to_client(ui_point[0], ui_point[1], scale)
    run.note("point", ui=list(ui_point), scale=scale, client=[cx, cy])
    if not (0 <= cx < CLIENT[0] and 0 <= cy < CLIENT[1]):
        return run.refuse("the client point %s,%s is outside the client" % (cx, cy))
    pick = call("pick-at", {"x": ui_point[0], "y": ui_point[1]}, 15.0)
    chain = [pick.get("picked")] + list(pick.get("ancestors") or [])
    paths = [c.get("path") for c in chain if c]
    run.note("pick-at", picked=(pick.get("picked") or {}).get("path"), pickScale=pick.get("scale"), chain=paths[:12])
    if expect_path not in paths:
        return run.refuse("pick mismatch: the element under the point is %s, not inside the hitbox %s" % (paths[:1], expect_path))
    sx, sy = w32.client_to_screen(hwnd, cx, cy)
    steps = relative_path(w32, (sx, sy), sleep)
    sleep(0.2)
    got = w32.cursor_pos()
    run.note("cursor moved by relative steps", steps=steps, target=[sx, sy], read_back=list(got), cursor_was=list(saved))
    if abs(got[0] - sx) > TOLERANCE_PX or abs(got[1] - sy) > TOLERANCE_PX:
        w32.set_cursor(*saved)
        return run.refuse("the cursor reads back at %s,%s, more than %d px from the target %s,%s" % (got[0], got[1], TOLERANCE_PX, sx, sy),
                          target=[sx, sy], read_back=list(got))
    status = call("status", {}, 15.0)
    ptr = status.get("pointerUi")
    box = hitbox_rect or [ui_point[0] - 3, ui_point[1] - 3, 6, 6]
    inside = bool(ptr) and box[0] <= ptr[0] <= box[0] + box[2] and box[1] <= ptr[1] <= box[1] + box[3]
    run.note("pointer as the game sees it", pointerUi=ptr, pointerScreen=status.get("pointerScreen"), source=status.get("pointerSource"),
             hitbox=list(box), inside=inside, is_focused=status.get("isFocused"))
    if not inside:
        w32.set_cursor(*saved)
        return run.refuse("the game reports the pointer at %s, outside the hitbox %s (nothing clicked)" % (ptr, list(box)))
    if require_open:                                 # the list must still be open, holding the row, right before the press
        pick = call("pick-at", {"x": ui_point[0], "y": ui_point[1]}, 15.0)
        chain = [pick.get("picked")] + list(pick.get("ancestors") or [])
        names, paths = [c.get("name") for c in chain if c], [c.get("path") for c in chain if c]
        run.note("list check", floating_root_in_chain="floating-element-root" in names, row_hitbox_in_chain=expect_path in paths)
        if "floating-element-root" not in names or expect_path not in paths:
            w32.set_cursor(*saved)
            return run.refuse("the list closed or no longer holds the row before the click (nothing clicked)")
    if w32.foreground() != hwnd:                     # OC3: another window may have taken the focus during the cursor path
        w32.set_cursor(*saved)
        return run.refuse("the game lost the foreground before the click (nothing clicked)")
    t = clock()
    press(w32, sleep)
    run.note("left press and release sent", hold_ms=int(PRESS_HOLD_S * 1000), took_ms=int((clock() - t) * 1000))
    sleep(0.05)
    w32.set_cursor(*saved)
    run.note("cursor restored", cursor=list(saved))
    return {"clicked": True, "refused": None, "log": run.log, "client": [cx, cy], "screen": [sx, sy]}


def _panels(call):
    return [p["id"] for p in call("panels", {"texts": False}, 25.0).get("panels", [])]


def tab_centre(call, tab):
    """UI centre of the tab label (the text of the tab id after the last '/') in OverviewTitleBar, from panel_tree; None unless exactly one."""
    label = tab.split("/")[-1]
    tree = call("panel_tree", {"id": "OverviewTitleBar", "maxNodes": 20000, "maxMs": 4000}, 60.0)
    hits = [n for n in tree.get("nodes", []) if (n.get("text") or "").strip() == label and "secondary-navigation-tab-text" in (n.get("label") or "")
            and n.get("visible", True)]
    if len(hits) != 1:
        return None
    r = hits[0]["rect"]
    return [round(r[0] + r[2] / 2.0, 1), round(r[1] + r[3] / 2.0, 1)]


def pick_subpage(tab, text, call=None, w32=None, sleep=time.sleep, clock=time.time):
    """Click the list row the way a person does: the cursor to the tab label (300 ms), the list opened (profile-subpage keepOpen), the cursor down
    to the row in 3 steps over about 150 ms and 150 ms of rest, a check that the list is still open and still holds the row, then os_click's
    checks and the click. Waits 2 s and reports the open panels before and after. Never clicks a row without a NavEntry."""
    call = call or _default_call()
    w32 = w32 or Win32()
    before = _panels(call)
    out = {"tab": tab, "text": text, "panels_before": before}
    run = _Run(clock)

    def done(result, why=None, **kw):
        return dict(out, result=result, refused=why, path_log=run.log, **kw)

    hwnd, refusal = _window(w32, run, sleep, clock, call)
    if refusal:
        return done("refused", refusal["refused"])
    tc = tab_centre(call, tab)
    if tc is None:
        return done("refused", "the tab label %r is not exactly once in OverviewTitleBar" % tab.split("/")[-1])
    scale = call("pick-at", {"x": tc[0], "y": tc[1]}, 15.0).get("scale")
    if not scale:
        return done("refused", "pick-at at the tab label reported no scale")
    start = w32.cursor_pos()

    def back():
        w32.set_cursor(*start)

    tab_screen = w32.client_to_screen(hwnd, *ui_to_client(tc[0], tc[1], scale))
    why = focus_click(w32, hwnd, call, run, sleep)                # the game must count itself focused before the list is touched
    if why:
        back()
        return done("refused", why)
    w32.set_cursor(*tab_screen)                                   # 1. onto the tab label
    run.note("cursor on the tab label", ui=tc, screen=list(tab_screen))
    sleep(0.3)
    reply = call("profile-subpage", {"id": tab, "keepOpen": True}, 40.0, tries=1)          # 2. the list, left open
    rows = reply.get("items") or []
    out["rows"] = [(r.get("text"), r.get("hasNavEntry")) for r in rows]
    hits = [r for r in rows if r.get("text") == text]
    if len(hits) != 1:
        back()
        return done("refused", "%d rows with the text %r" % (len(hits), text))
    row = hits[0]
    if not row.get("hasNavEntry"):
        back()
        return done("refused", "the row %r has no NavEntry (an action, never clicked)" % text)
    if not row.get("hitboxCenter") or not row.get("hitboxPath") or not row.get("scale"):
        back()
        return done("refused", "the row has no hitbox rectangle in the reply")
    out["row"] = {k: row.get(k) for k in ("hitboxRect", "hitboxCenter", "clientRect", "clientCenter", "hitboxPath", "scale")}
    cx, cy = ui_to_client(row["hitboxCenter"][0], row["hitboxCenter"][1], row["scale"])
    row_screen = w32.client_to_screen(hwnd, cx, cy)
    click = os_click(row["hitboxCenter"], row["hitboxPath"], row["scale"], call=call, w32=w32, sleep=sleep, clock=clock, restore_to=start,
                     hitbox_rect=row.get("hitboxRect"), focus=False, require_open=True)   # 3. relative path, pointer check, list check, press
    out["click"] = click
    if not click["clicked"]:
        back()
        return done("refused", click["refused"])
    sleep(2.0)
    after = _panels(call)
    return dict(out, panels_after=after, result="selected" if set(before) != set(after) else "no change", refused=None, path_log=run.log)


def main(argv):
    if len(argv) == 4 and argv[1] == "pick-subpage":
        print(json.dumps(pick_subpage(argv[2], argv[3]), indent=1, default=str))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
