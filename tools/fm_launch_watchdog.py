"""Launch the game with a watchdog and prove the inspector answered, then quit it cleanly.

Read-only on the game: it starts fm.exe, asks the inspector for `status` through its pipe, and closes the window.
It never clicks, never loads a save, never writes to the game folder. The save folder is hashed before and after
and any difference is a failure (the owner's careers must not change).

Usage (from the repo root, with the app venv):
  .\\.venv\\Scripts\\python.exe tools/fm_launch_watchdog.py --runs 3
Report: one JSON per launch under %USERPROFILE%\\Documents\\FMSKINSTUDIO\\scanner-runs\\
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skin_editor import inspector                      # noqa: E402
from skin_editor import config as se_config            # noqa: E402
from fm_nav_run import ensure_client                    # noqa: E402  G1/H1: exact 2560x1440 guard
import fm_safety                                        # noqa: E402  K3: snapshot + diff

GAME = Path(se_config.load()["game_dir"])
EXE = GAME / "fm.exe"
SAVES = Path.home() / "Documents" / "Sports Interactive" / "Football Manager 27" / "games"
BEPLOG = GAME / "BepInEx" / "LogOutput.log"
OUT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\scanner-runs")


def save_hashes():
    out = {}
    for p in sorted(SAVES.iterdir()) if SAVES.is_dir() else []:
        if p.is_file():
            out[p.name] = [p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()]
    return out


def game_pids():
    """Every running fm.exe, from tasklist (PowerShell's Get-Process missed a live process once)."""
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq fm.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True)
    out = []
    for line in r.stdout.splitlines():
        parts = [x.strip('"') for x in line.split('","')]
        if len(parts) >= 2 and parts[0].lower() == "fm.exe":
            out.append(int(parts[1]))
    return out


READY_PANELS = {"MainMenu", "OverviewTitleBar", "PortalScreen", "SquadScreen"}
NOT_READY = {"LoadingScreen", "IntroPanelBackground", "SplashScreen", "BootScreen"}


def wait_ready(timeout):
    """Poll until the game is on a REAL, settled screen, not merely answering a pipe.

    Two failed proof launches showed why: `status` answered with scene BootToInit / LoadingScreen and quitting then
    hung (kill+restore). Readiness therefore requires a menu/career panel, no loading/intro panel, and the same panel
    set on two consecutive checks. Returns (status, panel_ids, seconds)."""
    t0 = time.time()
    last = None
    ids = []
    previous = None
    while time.time() - t0 < timeout:
        try:
            last = inspector.call("status", {}, 3.0)
            if (last.get("roots") or 0) > 0 and last.get("scene") != "BootToInit":
                try:
                    ids = [p.get("id") for p in inspector.call("panels", {"texts": False}, 20.0).get("panels", [])]
                except Exception:
                    ids = []
                ok = any(x in READY_PANELS for x in ids) and not any(x in NOT_READY for x in ids)
                if ok and previous is not None and sorted(ids) == sorted(previous):
                    return last, ids, round(time.time() - t0, 1)
                previous = ids
        except Exception:
            last = None
        time.sleep(2.0)
    return last, ids, round(time.time() - t0, 1)


def log_actions_since(offset):
    """The plugin's own line about whether actions are enabled, from the tail of the BepInEx log.

    The log is truncated at start-up, so a byte offset is not reliable: read the last 16 KB."""
    if not BEPLOG.is_file():
        return None
    size = BEPLOG.stat().st_size
    with BEPLOG.open("rb") as f:
        f.seek(max(0, size - 16384))
        text = f.read().decode("utf-8", "replace")
    for line in reversed(text.splitlines()):
        if "Inspector" in line and "actions:" in line:
            return line.strip()
    return None


CLEAN_SAVE = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\scanner\saves-clean\Manager - Borussia Dortmund.fm")
LIVE_SAVE = SAVES / "Manager - Borussia Dortmund.fm"

# Preferences/config files, hashed before and after every run; any change is a failure. Named explicitly here so
# the report can say exactly what was watched.
SI_DOCS = Path.home() / "Documents" / "Sports Interactive" / "Football Manager 27"
SI_LOCAL = Path.home() / "AppData" / "Local" / "Sports Interactive" / "Football Manager 27"
PREFS_FILES = [
    SI_DOCS / "config.xml",                       # FM preferences/config (root)
    SI_DOCS / "games" / "config.xml",             # the save folder's config.xml
    SI_LOCAL / "cloud" / "profiles" / "profiles.xml",
]
PREFS_DIRS = [
    SI_LOCAL / "Preferences",                     # Preferences\version 6\*.xml (active profile, session counters)
]


def prefs_hashes():
    out = {}
    files = [p for p in PREFS_FILES if p.is_file()]
    for d in PREFS_DIRS:
        if d.is_dir():
            files.extend(p for p in d.rglob("*") if p.is_file())
    for p in sorted(set(files)):
        try:
            out[str(p)] = [p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()]
        except OSError:
            pass
    return out



def restore_test_save():
    """Copy the clean Dortmund save back over the live one; returns the sha256 of what was written."""
    import shutil
    shutil.copyfile(CLEAN_SAVE, LIVE_SAVE)
    return hashlib.sha256(LIVE_SAVE.read_bytes()).hexdigest()


def quit_cleanly(pid, wait=15.0):
    """ForceQuitGame(0), then wait `wait` seconds for the PROCESS to exit. Offline is not a quit.

    If fm.exe is still alive, the caller ends it and restores the Dortmund save (owner's rule). Returns
    (clean, seconds, leftover, stage, restored_sha)."""
    t0 = time.time()
    stage = "force-quit"
    try:
        r = inspector.call("quit", {}, 15.0)
        stage = "force-quit: " + str(r.get("api") if isinstance(r, dict) else r)[:80]
    except Exception as e:
        stage = "force-quit: reply %s (not a quit)" % type(e).__name__
    while time.time() - t0 < wait:
        if not game_pids():
            time.sleep(3)                       # a late respawn would show up here
            if not game_pids():
                return True, round(time.time() - t0, 1), [], stage, None
        time.sleep(1.0)
    leftover = game_pids()
    for left in leftover:
        subprocess.run(["taskkill", "/PID", str(left), "/F"], capture_output=True)
    time.sleep(2)
    restored = restore_test_save()
    return False, round(time.time() - t0, 1), leftover, "kill+restore: still alive %ds after ForceQuitGame" % int(wait), restored


def quit_stage_from_log():
    """The last plugin quit line (which stage closed it): dialog Yes, Application.Quit, or the guard."""
    if not BEPLOG.is_file():
        return None
    size = BEPLOG.stat().st_size
    with BEPLOG.open("rb") as f:
        f.seek(max(0, size - 16384))
        text = f.read().decode("utf-8", "replace")
    last = None
    for line in text.splitlines():
        if "[Inspector] quit" in line:
            last = line.strip()
    return last


def one_run(n, wait, keep_open=False):
    running = game_pids()
    if running:
        raise SystemExit("fm.exe is already running (pids %s); close it first" % running)
    if not keep_open:
        pass
    # owner's rule: restore the Dortmund test save from the clean copy at the start of every session
    restored = restore_test_save()
    print("test save restored from the clean copy: sha256 %s" % restored[:16])

    # ...and refuse to launch unless the Dortmund file is the NEWEST save: the start screen's
    # "load most recent career" card follows file modification time.
    files = sorted(((f.stat().st_mtime, f.name) for f in SAVES.iterdir() if f.is_file() and f.suffix == ".fm"),
                   reverse=True)
    if not files or files[0][1] != LIVE_SAVE.name:
        raise SystemExit("refusing to launch: the newest save is %r, not %r (the load card would show another career)"
                         % (files[0][1] if files else None, LIVE_SAVE.name))
    print("newest save is %s (%.1f s ahead of the next)" % (files[0][1], files[0][0] - files[1][0] if len(files) > 1 else 0))
    before = save_hashes()
    prefs_before = prefs_hashes()
    offset = BEPLOG.stat().st_size if BEPLOG.is_file() else 0

    safety_pre = OUT / ("watchdog-%s-safety-pre.json" % n)
    fm_safety.pre(safety_pre)
    proc = subprocess.Popen([str(EXE)], cwd=str(GAME))
    status, ready_ids, waited = wait_ready(wait)
    client = ensure_client(2560, 1440)
    log_line = log_actions_since(offset)
    # cold-start settle: a first launch is not ready to quit the moment the UI answers
    if status is not None and not keep_open:
        time.sleep(20)
    if keep_open:
        clean, quit_seconds, leftover, quit_via, restored = None, None, [], None, None
    else:
        clean, quit_seconds, leftover, quit_via, restored = quit_cleanly(proc.pid)
        fm_safety.post(safety_pre, OUT / ("watchdog-%s-safety-after.json" % n))
    after = save_hashes()
    prefs_after = prefs_hashes()

    changed = sorted(n for n in set(before) | set(after) if before.get(n) != after.get(n))
    prefs_changed = sorted(n for n in set(prefs_before) | set(prefs_after)
                           if prefs_before.get(n) != prefs_after.get(n))
    report = {
        "run": n, "launched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "exe": str(EXE), "pid": proc.pid,
        "answered_after_seconds": waited,
        "status": status,
        "ready_panels": ready_ids,
        "plugin_log_line": log_line,
        "actions_enabled": bool(log_line and "actions: True" in log_line),
        "clean_quit": clean, "quit_seconds": quit_seconds, "quit_via": quit_via, "restored_save_sha256": restored,
        "quit_stage": quit_stage_from_log(),
        "still_running_after": leftover,
        "saves_before": len(before), "saves_changed": changed,
        "prefs_hashed": sorted(prefs_before), "prefs_changed": prefs_changed,
        "game_exit_code": proc.poll(),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / ("launch-%s-%d.json" % (time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()), n))
    path.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("run", "answered_after_seconds", "actions_enabled", "clean_quit",
                                             "quit_seconds", "quit_via", "restored_save_sha256", "still_running_after", "saves_changed",
                                             "prefs_changed", "ready_panels", "plugin_log_line")}, indent=1))
    print("report:", path)
    return (status is not None and bool(ready_ids) and report["actions_enabled"] and clean is not False
            and not changed and not prefs_changed)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--wait", type=float, default=120.0)
    ap.add_argument("--keep-open", action="store_true", help="leave the game running after the check (the last launch)")
    ap.add_argument("--gap", type=float, default=45.0, help="seconds to wait between launches")
    a = ap.parse_args()
    ok = True
    for i in range(1, a.runs + 1):
        print("=== launch %d/%d ===" % (i, a.runs))
        ok = one_run(i, a.wait, keep_open=a.keep_open and i == a.runs) and ok
        if i < a.runs:
            print("... waiting %.0fs before the next launch" % a.gap)
            time.sleep(a.gap)
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
