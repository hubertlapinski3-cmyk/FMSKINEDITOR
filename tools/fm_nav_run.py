"""Stage 5 navigation runs on the disposable Dortmund save.

Subcommands (one launch at a time; the caller spaces launches):
  discover   load the Dortmund career, visit every seed panel, run the plugin's `discover` on the panel that
             is actually open, return to Portal between panels, quit.
  phase1     load, then walk the PROMOTED tab entries (policy allow.tabs), recording the view reached for each.

Safety: the Dortmund save is restored from scanner\\saves-clean before launch and the launch is refused unless
it is the newest save (the start-screen load card follows mtime). Every other save is hashed before and after.
Quit is the plugin's ForceQuitGame(0); if fm.exe is still alive 15 s later the caller kills it and restores the
Dortmund save. No Preferences, settings, online, Workshop or save-management target is ever used.

Evidence goes OUTSIDE the repo: <out>/<stamp>/run.json (+ per-panel discover files written by the plugin).
"""
import argparse
import ctypes
import hashlib
import json
import re
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from skin_editor import inspector  # noqa: E402
from skin_editor import config as se_config  # noqa: E402
import fm_safety  # noqa: E402

GAME = Path(se_config.load()["game_dir"])
EXE = GAME / "fm.exe"
SAVES = Path.home() / "Documents" / "Sports Interactive" / "Football Manager 27" / "games"
LIVE_SAVE = SAVES / "Manager - Borussia Dortmund.fm"
CLEAN_SAVE = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\scanner\saves-clean\Manager - Borussia Dortmund.fm")
BEPLOG = GAME / "BepInEx" / "LogOutput.log"
DEFAULT_OUT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\sweep\nav")

SEED = ["PortalScreen", "SquadScreen", "TacticalPlannerTool", "RecruitmentScreen", "TrainingScreen",
        "ClubScreen", "CompetitionFixturesTool", "PlayerReport", "PlayerReportPersonal",
        "PlayerReportPerformance", "PlayerReportDevelopmentProgressReportCard", "NonPlayerReport",
        "NonPlayerReportPersonal"]
MAIN = {"PortalScreen": "Portal", "SquadScreen": "Squad", "TacticalPlannerTool": "Tactics",
        "RecruitmentScreen": "Recruitment", "TrainingScreen": "Training", "ClubScreen": "Club"}


def call(tool, params=None, timeout=30.0, tries=3):
    last = None
    for _ in range(tries):
        try:
            return inspector.call(tool, params or {}, timeout)
        except inspector.Fault:
            raise
        except Exception as e:
            last = e
            time.sleep(1.0)
    raise last


def game_pids():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq fm.exe", "/FO", "CSV", "/NH"],
                       capture_output=True, text=True)
    return [int(x) for x in re.findall(r'"fm\.exe","(\d+)"', r.stdout, re.I)]


def save_hashes():
    return {p.name: [p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()]
            for p in sorted(SAVES.iterdir()) if p.is_file()}


def restore_test_save():
    import shutil
    shutil.copyfile(CLEAN_SAVE, LIVE_SAVE)
    return hashlib.sha256(LIVE_SAVE.read_bytes()).hexdigest()


def resize(width, height):
    """Exact client size: restore the window first, then close the measured delta in a loop.

    0.2.17 G1: the previous version passed width+16/height+39 to SetWindowPos without SW_RESTORE, so a maximized
    window stayed maximized and the client kept the work-area size (2560x1385). The valid slot runs used this
    restore-then-delta mechanism (docs/rea/evidence/stage-5nav/test-slots-run.py::resize)."""
    u = ctypes.windll.user32
    hwnd = u.FindWindowW(None, "Football Manager 27")
    if not hwnd:
        raise SystemExit("client_size: no game window titled 'Football Manager 27'")
    u.ShowWindow(hwnd, 9)                      # SW_RESTORE: a maximized window ignores the size request
    time.sleep(1.0)
    rect = wintypes.RECT()
    for _ in range(6):
        u.GetClientRect(hwnd, ctypes.byref(rect))
        cw, ch = rect.right, rect.bottom
        if (cw, ch) == (width, height):
            break
        u.GetWindowRect(hwnd, ctypes.byref(rect))
        u.SetWindowPos(hwnd, 0, rect.left, rect.top,
                       rect.right - rect.left + (width - cw), rect.bottom - rect.top + (height - ch),
                       0x0002 | 0x0004 | 0x0040)   # NOMOVE | NOZORDER | SHOWWINDOW
        time.sleep(1.2)
    u.GetClientRect(hwnd, ctypes.byref(rect))
    return {"client_w": rect.right, "client_h": rect.bottom}


def client_size():
    u = ctypes.windll.user32
    hwnd = u.FindWindowW(None, "Football Manager 27")
    if not hwnd:
        raise SystemExit("client_size: no game window titled 'Football Manager 27'")
    rect = wintypes.RECT()
    u.GetClientRect(hwnd, ctypes.byref(rect))
    return rect.right, rect.bottom


def ensure_client(width=2560, height=1440):
    """Guard: after the main menu, before the load card. Read, resize ONCE, re-read, then fault+quit."""
    cw, ch = client_size()
    if (cw, ch) == (width, height):
        return {"client_w": cw, "client_h": ch, "resized": False}
    resize(width, height)
    cw, ch = client_size()
    if (cw, ch) != (width, height):
        quit_cleanly()
        raise SystemExit("client_size: measured %sx%s, required %sx%s" % (cw, ch, width, height))
    return {"client_w": cw, "client_h": ch, "resized": True}


STEAM_EXE = Path(r"C:\Program Files (x86)\Steam\steam.exe")
FM27_APP_ID = "4530370"
STARTUP_READINESS_TIMEOUT = 180.0  # max(1.5 * 96.0s Step 1 max = 144.0s, 180.0s minimum)


def _process_start_epoch(pid: int) -> float | None:
    """Return process creation time as Unix epoch seconds, or None if unavailable."""
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, int(pid))  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    try:
        ct, et, kt, ut = wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME(), wintypes.FILETIME()
        if not k.GetProcessTimes(h, ctypes.byref(ct), ctypes.byref(et), ctypes.byref(kt), ctypes.byref(ut)):
            return None
        ft = (ct.dwHighDateTime << 32) | ct.dwLowDateTime
        return (ft - 116444736000000000) / 10_000_000.0
    finally:
        k.CloseHandle(h)


def find_fm_processes_after(since_epoch: float, pids_fn=None, start_fn=None) -> list[int]:
    """Find fm.exe PIDs started at or after `since_epoch` (allows 2s clock slack)."""
    pids = (pids_fn or game_pids)()
    get_start = start_fn or _process_start_epoch
    matched = []
    for pid in pids:
        st = get_start(pid)
        if st is None or st >= since_epoch - 2.0:
            matched.append(pid)
    return matched


def crash_reporter_pids():
    """Return PIDs of any running UnityCrashHandler64 process."""
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq UnityCrashHandler64.exe", "/FO", "CSV", "/NH"],
                       capture_output=True, text=True)
    return [int(x) for x in re.findall(r'"UnityCrashHandler64\.exe","(\d+)"', r.stdout, re.I)]


def check_pre_launch_clean():
    """Pre-launch check: refuse if fm.exe is running; clear stale UnityCrashHandler64 if present."""
    running = game_pids()
    if running:
        raise SystemExit("fm.exe is already running (pids %s); close it first" % running)
    crash_pids = crash_reporter_pids()
    for pid in crash_pids:
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
    return {"fm_pids": running, "cleared_crash_pids": crash_pids}


def normal_window_close(wait=20.0):
    """Close FM27 via WM_CLOSE (normal window close; never ForceQuitGame during boot)."""
    u = ctypes.windll.user32
    hwnd = u.FindWindowW(None, "Football Manager 27")
    sent = bool(u.PostMessageW(hwnd, 0x0010, 0, 0)) if hwnd else False
    t0 = time.monotonic()
    while time.monotonic() - t0 < wait:
        if not game_pids():
            return True, round(time.monotonic() - t0, 1), [], "WM_CLOSE"
        time.sleep(1.0)
    leftover = game_pids()
    return False, round(time.monotonic() - t0, 1), leftover, f"WM_CLOSE_timeout(sent={sent})"


def is_panel_manager_error(err_or_res) -> bool:
    """Return True if an exception or plugin reply indicates the PanelManager startup race."""
    if isinstance(err_or_res, dict):
        if err_or_res.get("panelManagerAvailable") is False:
            return True
        err_text = str(err_or_res.get("error") or err_or_res.get("message") or "")
    else:
        err_text = str(err_or_res or "")
    low = err_text.lower()
    return "panel_manager_missing" in low or "panelmanager" in low


def wait_startup_ready(timeout=STARTUP_READINESS_TIMEOUT, interval=2.0, call_fn=None, sleep_fn=time.sleep, clock_fn=time.monotonic):
    """Poll every 2s up to timeout (default 255s) until status is online on main menu and a harmless read succeeds without PanelManager error."""
    fn = call_fn or call
    t0 = clock_fn()
    last_err = None
    last_status = None
    while True:
        try:
            st = fn("status", {}, 5.0, tries=1)
            last_status = st
            online = st.get("online", True) is not False
            roots = (st.get("roots") or 0) > 0
            scene = st.get("scene") or ""
            if online and roots and scene not in ("LoadingScreen", "SplashScreen"):
                panels_res = fn("panels", {"texts": False}, 15.0, tries=1)
                ready = [p.get("id") for p in (panels_res.get("panels") or []) if p.get("id")]
                on_menu = any(x in ("MainMenu", "OverviewTitleBar", "PortalScreen", "SquadScreen") for x in ready)
                loading = any(x in ("LoadingScreen", "SplashScreen") for x in ready)
                if on_menu and not loading:
                    read_res = fn("current-ids", {}, 10.0, tries=1)
                    if not is_panel_manager_error(read_res):
                        return st, read_res, ready
                    last_err = "panel_manager_missing in current-ids"
                else:
                    last_err = f"panels not ready: {ready}"
            else:
                last_err = f"status not ready: online={online} roots={st.get('roots')} scene={scene!r}"
        except Exception as exc:
            last_err = f"{type(exc).__name__}: {exc}"
        if clock_fn() - t0 >= timeout:
            raise SystemExit(f"startup_not_ready after {timeout}s: {last_err}; last_status={last_status}")
        sleep_fn(interval)


def wait_pipe_online(timeout=90.0, interval=2.0, call_fn=None, sleep_fn=time.sleep, clock_fn=time.monotonic,
                     since_epoch=None, pids_fn=None):
    """Wait until the inspector pipe answers `status` after launch; follow any restarted fm.exe PID."""
    fn = call_fn or call
    t0 = clock_fn()
    seen_pids = []
    while True:
        if since_epoch is not None:
            for pid in find_fm_processes_after(since_epoch, pids_fn=pids_fn):
                if pid not in seen_pids:
                    seen_pids.append(pid)
        try:
            st = fn("status", {}, 5.0, tries=1)
            if isinstance(st, dict) and st.get("online", True) is not False:
                if st.get("pid") and st["pid"] not in seen_pids:
                    seen_pids.append(st["pid"])
                st["_observed_pids"] = seen_pids
                return st
        except Exception:
            pass
        if clock_fn() - t0 >= timeout:
            raise SystemExit(f"pipe_not_online after {timeout}s (pids={seen_pids})")
        sleep_fn(interval)


def launch(wait=STARTUP_READINESS_TIMEOUT, use_steam=True):
    check_pre_launch_clean()
    fm_safety.cfg_guard()
    restored = restore_test_save()
    if not LIVE_SAVE.is_file():
        raise SystemExit("refusing to launch: missing test save %s" % LIVE_SAVE)
    before = save_hashes()
    launch_epoch = time.time()
    if use_steam and STEAM_EXE.is_file():
        proc = subprocess.Popen([str(STEAM_EXE), "-applaunch", FM27_APP_ID], cwd=str(STEAM_EXE.parent))
    else:
        proc = subprocess.Popen([str(EXE)], cwd=str(GAME))
    pipe_st = wait_pipe_online(timeout=90.0, interval=2.0, since_epoch=launch_epoch)
    try:
        status, _read_res, ready = wait_startup_ready(timeout=wait, interval=2.0)
        if pipe_st.get("_observed_pids"):
            status["_observed_pids"] = pipe_st["_observed_pids"]
        if status.get("pid") and status["pid"] not in status.get("_observed_pids", []):
            status.setdefault("_observed_pids", []).append(status["pid"])
    except BaseException:
        quit_cleanly()
        raise
    return proc, status, before, restored, ready


def wait_load_card(timeout=120.0):
    """Wait until the start screen's exact load card is visible (its class is anchor-loadmostrecentsave)."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            d = call("find", {"query": "anchor-loadmostrecentsave", "field": "class",
                              "visibleOnly": True, "max": 5}, 15.0, tries=1)
            if d.get("matches"):
                return d["matches"][0]
        except Exception:
            pass
        time.sleep(2.0)
    return None


def load_fault_capture(call, out_root, stamp):
    """Step 5: save the open panels' texts and a screenshot before a load fault quits."""
    folder = Path(out_root) / stamp
    folder.mkdir(parents=True, exist_ok=True)
    record = {"stamp": stamp}
    try:
        record["panels"] = call("panels", {"texts": True, "maxTexts": 8000}, 40.0)
    except Exception as e:
        record["panels_error"] = "%s: %s" % (type(e).__name__, e)
    try:
        record["screenshot"] = call("screenshot", {"file": "load-fault-" + stamp}, 30.0)
    except Exception as e:
        record["screenshot_error"] = "%s: %s" % (type(e).__name__, e)
    (folder / "fault.json").write_text(json.dumps(record, indent=1, default=str), encoding="utf-8")
    return folder


def check_live_mode(expected_w=2560, expected_h=1440, require_fullscreen=True):
    """FS1 Check C: verify Unity Screen width/height, fullScreen and fullScreenMode before loading or measuring."""
    st = call("status", {}, 15.0)
    scr = st.get("screen") or [0, 0]
    sw = int(st.get("screenWidth") or (scr[0] if len(scr) > 0 else 0) or 0)
    sh = int(st.get("screenHeight") or (scr[1] if len(scr) > 1 else 0) or 0)
    fs = st.get("fullScreen")
    fsm = st.get("fullScreenMode")
    info = {
        "width": sw,
        "height": sh,
        "fullScreen": fs,
        "fullScreenMode": fsm,
        "plugin": st.get("plugin"),
        "scale": st.get("scale"),
    }
    bad_size = (sw, sh) != (expected_w, expected_h)
    bad_fs = require_fullscreen and (fs is not True or str(fsm or "").lower() == "windowed")
    if bad_size or bad_fs:
        quit_cleanly()
        raise SystemExit(
            f"live_mode_mismatch: got {sw}x{sh} fullScreen={fs!r} fullScreenMode={fsm!r}, "
            f"expected {expected_w}x{expected_h} fullscreen={require_fullscreen}"
        )
    return info


def confirm_save_listed(save_name="Manager - Borussia Dortmund", saves_dir=None, call_fn=None):
    """Confirm the named save exists in the saves folder (and in any open save browser)."""
    sdir = Path(saves_dir) if saves_dir is not None else SAVES
    save_file = sdir / f"{save_name}.fm"
    if not save_file.is_file():
        return False
    if call_fn is not None:
        try:
            panels_res = call_fn("panels", {"texts": False}, 10.0, tries=1)
            open_ids = [p.get("id") for p in (panels_res.get("panels") or []) if p.get("id")]
            if "LoadGameBrowserFullscreen" in open_ids:
                hits = call_fn("find", {"query": save_name, "field": "text", "visibleOnly": False, "max": 10}, 10.0, tries=1)
                if not (hits.get("matches")):
                    return False
        except Exception:
            pass
    return True


def _has_career_text(call_fn) -> str | None:
    """Read-only UI text check for 'Borussia Dortmund' or 'Manager' on OverviewTitleBar or visible UI."""
    try:
        pr = call_fn("panels", {"texts": True, "maxTexts": 4000}, 20.0, tries=1)
        panels = pr.get("panels") or []
        for prefer in (True, False):
            for p in panels:
                if prefer and p.get("id") != "OverviewTitleBar":
                    continue
                for t in (p.get("texts") or []):
                    txt = t.get("text") or ""
                    if "Borussia Dortmund" in txt or "Manager" in txt:
                        return txt[:120]
    except Exception:
        pass
    for needle in ("Borussia Dortmund", "Manager"):
        try:
            res = call_fn("find", {"query": needle, "field": "text", "visibleOnly": True, "max": 5}, 10.0, tries=1)
            if res.get("matches"):
                return (res["matches"][0].get("text") or needle)[:120]
        except Exception:
            pass
    return None


def wait_career_loaded(timeout=180.0, interval=2.0, call_fn=None, sleep_fn=time.sleep, clock_fn=time.monotonic):
    """Poll up to 180s until PortalScreen is present, MainMenu is absent, two list-open reads 2s apart match, and career text is visible."""
    fn = call_fn or call
    t0 = clock_fn()
    last_panels = []
    prev_list_open = None
    main_menu_polls = 0
    while True:
        try:
            st = fn("status", {}, 5.0, tries=1)
            panels_res = fn("panels", {"texts": False}, 15.0, tries=1)
            last_panels = [p.get("id") for p in (panels_res.get("panels") or []) if p.get("id")]
            loading = any(
                x in ("LoadingScreen", "LoadGameBrowserFullscreen", "LoadGameLoadingScreen", "SplashScreen")
                for x in last_panels
            )
            has_portal = "PortalScreen" in last_panels
            has_main_menu = "MainMenu" in last_panels
            if has_portal and not has_main_menu and not loading:
                lo = fn("list-open", {}, 15.0, tries=1)
                cur_set = sorted(p.get("panel") for p in (lo.get("panels") or []) if p.get("panel"))
                if prev_list_open is not None and cur_set == prev_list_open and cur_set:
                    hit_text = _has_career_text(fn)
                    if hit_text:
                        return {
                            "status": "career",
                            "scene": st.get("scene"),
                            "panels": last_panels,
                            "list_open": cur_set,
                            "career_text": hit_text,
                            "seconds": round(clock_fn() - t0, 1),
                        }
                prev_list_open = cur_set
                main_menu_polls = 0
            elif has_main_menu and not loading and not has_portal:
                prev_list_open = None
                main_menu_polls += 1
                if main_menu_polls >= 2:
                    return {
                        "status": "main_menu",
                        "scene": st.get("scene"),
                        "panels": last_panels,
                        "seconds": round(clock_fn() - t0, 1),
                    }
            else:
                prev_list_open = None
                main_menu_polls = 0
        except Exception:
            prev_list_open = None
        if clock_fn() - t0 >= timeout:
            return {
                "status": "timeout",
                "panels": last_panels,
                "seconds": round(clock_fn() - t0, 1),
            }
        sleep_fn(interval)


def load_career(target_text="SQUAD", save_name="Manager - Borussia Dortmund",
                expected_w=2560, expected_h=1440, require_fullscreen=True,
                call_fn=None, saves_dir=None, stage_shot_fn=None,
                sleep_fn=time.sleep, clock_fn=time.monotonic):
    """FS1 Check B/C: verify fullscreen 2560x1440, confirm save listed, load Dortmund with 1 main-menu retry."""
    fn = call_fn or call
    if not confirm_save_listed(save_name=save_name, saves_dir=saves_dir, call_fn=fn):
        raise SystemExit(f"save_not_listed: {save_name!r} not found before load-named-save")

    mode = check_live_mode(expected_w=expected_w, expected_h=expected_h, require_fullscreen=require_fullscreen) if call_fn is None else {
        "width": expected_w, "height": expected_h, "fullScreen": require_fullscreen
    }
    if stage_shot_fn:
        stage_shot_fn("main_menu")

    last_exc = None
    last_poll = None
    r = {}
    for attempt in range(2):
        try:
            r = fn("load-named-save", {"name": save_name}, 150.0)
        except Exception as exc:
            last_exc = exc
            r = {"error": f"{type(exc).__name__}: {exc}"}
        if stage_shot_fn:
            stage_shot_fn(f"load_screen_try{attempt + 1}")
        last_poll = wait_career_loaded(timeout=180.0, interval=2.0,
                                       call_fn=fn, sleep_fn=sleep_fn, clock_fn=clock_fn)
        if last_poll.get("status") == "career":
            break
        if last_poll.get("status") != "main_menu" or attempt == 1:
            if stage_shot_fn:
                stage_shot_fn("load_failed")
            if call_fn is None:
                load_fault_capture(fn, Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\load-faults"),
                                   time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
            if last_exc is not None:
                raise last_exc
            raise SystemExit(f"load_career_failed: status={last_poll.get('status')} panels={last_poll.get('panels')}")

    r["mode"] = mode
    r["career_poll"] = last_poll
    if call_fn is None:
        r["settled"] = wait_career_settled(60.0, target_text)
    else:
        r["settled"] = {"seconds": 0.0, "panels": last_poll.get("panels", []), "target": target_text}
    if stage_shot_fn:
        stage_shot_fn("career_settled")
    return r


def settle_verdict(flags, entry_visible, elapsed, timeout):
    """K2: ready only after LoadingScreen has been absent for 2 consecutive polls AND the target entry is visible."""
    clean = 0
    for loading in reversed(flags):
        if loading:
            break
        clean += 1
    if clean >= 2 and entry_visible:
        return "ready"
    if elapsed >= timeout:
        return "timeout"
    return "wait"


def wait_career_settled(timeout=60.0, target_text="SQUAD"):
    """Poll every 500 ms until the career screen settles, then return; fault + quit on timeout.

    The game can confirm Manager while LoadingScreen is still open (I2), so the first navigation must wait for
    two clean polls and a visible main-tab entry (SQUAD lives in the same bar as the first navigation target).
    """
    flags = []
    t0 = time.time()
    ids = []
    while True:
        ids = open_panels()
        flags.append("LoadingScreen" in ids)
        elapsed = time.time() - t0
        visible = False
        if not flags[-1]:
            try:
                visible = bool(call("find", {"query": target_text, "field": "text",
                                             "visibleOnly": True, "max": 5}, 15.0).get("matches"))
            except Exception:
                visible = False
        verdict = settle_verdict(flags, visible, elapsed, timeout)
        if verdict == "ready":
            return {"seconds": round(elapsed, 1), "panels": ids, "target": target_text}
        if verdict == "timeout":
            load_fault_capture(call, Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\load-faults"),
                               time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
            quit_cleanly()
            raise SystemExit("career_not_settled: open panels=" + ",".join(ids) +
                             "; target entry '" + target_text + "' not visible")
        time.sleep(0.5)



def quit_dialogs(reply):
    """W1: forward the quit reply's dialog records (title/description/buttons/clicked)."""
    return list((reply or {}).get("dialogs") or []) if isinstance(reply, dict) else []


LAST_QUIT_DIALOGS = []
LAST_QUIT_STEPS = []   # Q3: the plugin's step log of the quit, polled while the game is closing
LAST_QUIT_REPLY = None   # L3b: the raw quit reply, kept so a run record can show which path closed the game
LAST_CLOSE_LOG = []      # MATCH4: ordered close attempts (plugin_quit -> wm_close -> process_close -> forced_kill)


def poll_quit_steps(previous):
    """Q3: read the plugin's quit step log (read-only `steps` tool); keep the last answer when the pipe is gone."""
    try:
        r = call("steps", {}, 3.0, tries=1)
        return list((r or {}).get("quit") or previous)
    except Exception:
        return previous


def read_steps(which):
    """Q3: the plugin's step log of the last "quit" or "subpage" action; [] when the pipe is not answering."""
    try:
        return list((call("steps", {}, 5.0, tries=1) or {}).get(which) or [])
    except Exception:
        return []


def quit_cleanly(wait=60.0, call_fn=None, pids_fn=None, wm_close_fn=None, run_fn=None, sleep_fn=time.sleep, clock_fn=time.monotonic):
    """Close order: plugin quit -> WM_CLOSE -> non-forced process close -> forced kill only after 60s."""
    global LAST_QUIT_DIALOGS, LAST_QUIT_REPLY, LAST_QUIT_STEPS, LAST_CLOSE_LOG
    fn = call_fn or call
    get_pids = pids_fn or game_pids
    sub_run = run_fn or subprocess.run
    LAST_QUIT_STEPS = []
    LAST_CLOSE_LOG = []
    t0 = clock_fn()
    stage = None

    def _wait_exit(step_wait):
        global LAST_QUIT_STEPS
        end = min(clock_fn() + step_wait, t0 + wait)
        while clock_fn() < end:
            if call_fn is None:
                LAST_QUIT_STEPS = poll_quit_steps(LAST_QUIT_STEPS)
            if not get_pids():
                return True
            sleep_fn(1.0)
        return not get_pids()

    # 1. Plugin quit
    try:
        r = fn("quit", {}, 15.0)
        LAST_QUIT_DIALOGS = quit_dialogs(r)
        LAST_QUIT_REPLY = r
        stage = str(r.get("api") if isinstance(r, dict) else r)[:100]
        ok = _wait_exit(15.0)
        LAST_CLOSE_LOG.append({"step": "plugin_quit", "ok": ok, "stage": stage})
        if ok:
            return True, round(clock_fn() - t0, 1), [], stage, None
    except Exception as e:
        stage = "quit reply %s (not a quit)" % type(e).__name__
        LAST_CLOSE_LOG.append({"step": "plugin_quit", "ok": False, "stage": stage})

    # 2. WM_CLOSE
    if wm_close_fn is not None:
        wm_ok, _wm_s, _left, wm_stage = wm_close_fn(15.0)
    else:
        wm_ok, _wm_s, _left, wm_stage = normal_window_close(15.0)
    LAST_CLOSE_LOG.append({"step": "wm_close", "ok": wm_ok, "stage": wm_stage})
    if wm_ok:
        return True, round(clock_fn() - t0, 1), [], wm_stage, None

    # 3. Normal process close without force
    pids = get_pids()
    for pid in pids:
        sub_run(["taskkill", "/PID", str(pid)], capture_output=True)
    pc_ok = _wait_exit(15.0)
    LAST_CLOSE_LOG.append({"step": "process_close", "ok": pc_ok, "pids": pids})
    if pc_ok:
        return True, round(clock_fn() - t0, 1), [], "process_close", None

    # 4. Forced kill only if all three fail within 60s
    while clock_fn() - t0 < wait and get_pids():
        sleep_fn(1.0)
    leftover = get_pids()
    for pid in leftover:
        sub_run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
    LAST_CLOSE_LOG.append({"step": "forced_kill", "ok": True, "pids": leftover})
    sleep_fn(2.0)
    restored = restore_test_save() if call_fn is None else None
    return False, round(clock_fn() - t0, 1), leftover, "forced_kill", restored


def open_panels():
    return [p["id"] for p in call("panels", {"texts": False}, 25.0).get("panels", [])]


def wait_panel(pid, timeout=8.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pid in open_panels():
            return True
        time.sleep(0.4)
    return False


def go_portal():
    for _ in range(3):
        try:
            call("navigate", {"id": "PortalScreen", "timeoutMs": 8000}, 20.0)
            if wait_panel("PortalScreen", 6):
                return True
        except Exception:
            time.sleep(1.0)
    return False


def player_rows(panel):
    """The visible player-name NavigableLink in a panel (the exact player-row route)."""
    d = call("find", {"query": "player-name-button-template", "field": "name", "visibleOnly": True, "max": 20}, 20.0)
    hits = [m for m in d.get("matches", []) if m.get("visible")]
    return hits


def open_profile_from_squad():
    """Click one player row through the allow-listed player-row role. Returns the new panel id or None."""
    hits = player_rows("SquadScreen")
    if not hits:
        return None, "no visible player-name row found"
    row = hits[0]
    text = (row.get("text") or "").strip()
    expect = "player-name-button-template"
    before = set(open_panels())
    try:
        r = call("navigate", {"path": row["path"], "expect": expect, "timeoutMs": 12000}, 25.0)
    except Exception as e:
        return None, "%s: %s" % (type(e).__name__, str(e)[:300])
    time.sleep(1.5)
    after = set(open_panels())
    new = [p for p in after - before if p.startswith("PlayerReport") or p.startswith("NonPlayer")]
    return (new[0] if new else (sorted(after - before)[0] if after - before else None)), {"row": row, "text": text, "reply": r}


def wait_career(timeout=90.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        ids = open_panels()
        if any(x in ("PortalScreen", "OverviewTitleBar", "SquadScreen") for x in ids):
            return ids
        time.sleep(1.0)
    return open_panels()


def discover_panel(stamp, pid, **kwargs):
    return call("discover", dict({"panel": pid, "allOpen": False, "file": "%s-%s" % (stamp, pid)}, **kwargs), 90.0)


def cmd_discover(args):
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out = Path(args.out) / stamp
    out.mkdir(parents=True, exist_ok=True)
    fm_safety.pre(out / "safety-pre.json")
    proc, status, before, restored, ready = launch()
    run = {"stamp": stamp, "mode": "discover", "status": status, "ready_panels": ready, "save_restored": restored,
           "plugin": (status or {}).get("plugin"), "taken_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "seed": SEED, "client": check_live_mode(), "panels": [], "failures": []}
    try:
        run["load"] = load_career()
        run["after_load_panels"] = wait_career()
        for pid in SEED:
            rec = {"panel": pid, "visited": False, "discover": None, "reason": None}
            try:
                if pid in MAIN:
                    call("navigate", {"id": pid, "timeoutMs": 10000}, 25.0)
                    rec["visited"] = wait_panel(pid, 8)
                    rec["via"] = "main-tab " + MAIN[pid]
                elif pid == "CompetitionFixturesTool":
                    call("navigate", {"id": pid, "timeoutMs": 10000}, 25.0)
                    rec["visited"] = wait_panel(pid, 8)
                    rec["via"] = "sub-panel id"
                else:
                    # profile panels: main tab, then one exact player row, then the profile sub-tabs
                    base = "SquadScreen" if not pid.startswith("NonPlayer") else "ClubScreen"
                    call("navigate", {"id": base, "timeoutMs": 10000}, 25.0)
                    wait_panel(base, 8)
                    opened, why = open_profile_from_squad()
                    rec["player_row"] = why
                    rec["visited"] = opened is not None
                    rec["via"] = "player-row -> " + str(opened)
                    if not rec["visited"]:
                        rec["reason"] = str(why)[:400]
                if rec["visited"]:
                    if pid not in open_panels():
                        rec["reason"] = "panel list does not contain %s: %s" % (pid, open_panels())
                    else:
                        rec["discover"] = discover_panel(stamp, pid)
                        rec["panels_after_discover"] = open_panels()
                else:
                    rec["reason"] = rec["reason"] or ("panel not open after navigation: %s" % open_panels())
            except Exception as e:
                rec["reason"] = "%s: %s" % (type(e).__name__, str(e)[:500])
                run["failures"].append({"panel": pid, "error": rec["reason"]})
            run["panels"].append(rec)
            go_portal()
    finally:
        clean, secs, leftover, stage, restored_after = quit_cleanly()
        fm_safety.post(out / "safety-pre.json", out / "safety-after.json")
        run["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage,
                       "restored_after": restored_after, "dialogs": LAST_QUIT_DIALOGS,
                       "steps": LAST_QUIT_STEPS}
        run["saves_before"] = len(before)
        after = save_hashes()
        run["saves_changed"] = sorted(n for n in set(before) | set(after) if before.get(n) != after.get(n))
        (out / "run.json").write_text(json.dumps(run, indent=1), encoding="utf-8")
        print("written:", out / "run.json")
    return 0 if run["quit"]["clean"] and not run["saves_changed"] else 1


def cmd_phase1(args):
    policy = json.loads((ROOT / "inspector" / "nav-policy.json").read_text(encoding="utf-8"))
    entries = policy["allow"]["tabs"]
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out = Path(args.out) / stamp
    out.mkdir(parents=True, exist_ok=True)
    fm_safety.pre(out / "safety-pre.json")
    proc, status, before, restored, ready = launch()
    run = {"stamp": stamp, "mode": "phase1", "status": status, "ready_panels": ready, "save_restored": restored,
           "plugin": (status or {}).get("plugin"), "taken_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "client": check_live_mode(), "entries": entries, "reached": [], "missed": [], "steps": []}
    try:
        run["load"] = load_career()
        run["career_panels"] = wait_career()
        order = ["PortalScreen", "SquadScreen", "TacticalPlannerTool", "RecruitmentScreen",
                 "TrainingScreen", "ClubScreen"]
        for panel in order:
            group = [e for e in entries if e.get("panel") == panel and e["kind"] == "sub-tab"]
            mains = [e for e in entries if e["kind"] == "tab" and e.get("panel") == panel]
            if mains:
                try:
                    call("navigate", {"entry": mains[0]["Id"], "timeoutMs": 10000}, 25.0)
                except Exception as e:
                    run["missed"].append({"view": panel + "/-", "why": str(e)[:300]})
            if not wait_panel(panel, 8):
                run["missed"].append({"view": panel + "/*", "why": "main panel not open: %s" % open_panels()})
                go_portal()
                continue
            opened = open_panels()
            base = [p for p in opened if p in (panel,) or p.startswith("PlayerReport") or p.startswith("NonPlayer")]
            reached_panel = panel if panel in opened else (base[0] if base else None)
            run["reached"].append({"panel": reached_panel or panel, "sub": "Overview", "via": "panel open"})
            for e in group:
                try:
                    r = call("navigate", {"entry": e["id"], "option": e.get("text"), "timeoutMs": 8000}, 20.0)
                    run["reached"].append({"panel": panel, "sub": e.get("text"), "via": "promoted entry",
                                           "reply": {k: r.get(k) for k in ("handler", "role", "how", "waitedMs", "openPanels")}})
                except Exception as ex:
                    run["missed"].append({"view": panel + "/" + str(e.get("text")), "why": str(ex)[:300]})
                time.sleep(0.3)
            go_portal()
    finally:
        clean, secs, leftover, stage, restored_after = quit_cleanly()
        fm_safety.post(out / "safety-pre.json", out / "safety-after.json")
        run["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage,
                       "restored_after": restored_after, "dialogs": LAST_QUIT_DIALOGS,
                       "steps": LAST_QUIT_STEPS}
        run["saves_before"] = len(before)
        after = save_hashes()
        run["saves_changed"] = sorted(n for n in set(before) | set(after) if before.get(n) != after.get(n))
        (out / "run.json").write_text(json.dumps(run, indent=1), encoding="utf-8")
        print("written:", out / "run.json")
    return 0 if run["quit"]["clean"] and not run["saves_changed"] else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["discover", "phase1"])
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    a = ap.parse_args()
    return cmd_discover(a) if a.command == "discover" else cmd_phase1(a)


if __name__ == "__main__":
    raise SystemExit(main())
