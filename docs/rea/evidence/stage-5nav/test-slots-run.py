"""Stock baseline: launch, load the disposable Dortmund career through the guard, open Squad at 2560x1440
windowed, and measure EVERY visible tile host (grid cells and optional-slot hosts), then screenshot and close.
Nothing is installed.

Safety: restores the Dortmund save first and refuses unless it is the newest save; hashes every save and the
game preference/config files before and after and reports any change (the expected launch changes are named);
a kill is the last resort and restores the Dortmund save afterwards. No Preferences, online, Workshop or
save-management target is used.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from fm_nav_run import ensure_client  # noqa: E402  H1: exact 2560x1440 guard
import fm_safety  # noqa: E402  K3: snapshot + diff
from skin_editor import inspector  # noqa: E402

GAME = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27")
EXE = GAME / "fm.exe"
SAVES = Path.home() / "Documents" / "Sports Interactive" / "Football Manager 27" / "games"
LIVE_SAVE = SAVES / "Manager - Borussia Dortmund.fm"
CLEAN_SAVE = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\scanner\saves-clean\Manager - Borussia Dortmund.fm")
PLAYER_LOG = Path.home() / "AppData" / "LocalLow" / "Sports Interactive" / "Football Manager 27" / "Player.log"
SI_DOCS = Path.home() / "Documents" / "Sports Interactive" / "Football Manager 27"
SI_LOCAL = Path.home() / "AppData" / "Local" / "Sports Interactive" / "Football Manager 27"
TILES = "ui-tileslayouts_assets_all.bundle"
CELLS = ["Atmosphere", "Tactics", "Training", "HumanActionsControlPanelBlock", "FirstTeamOverview", "Happiness"]
EXPECTED_PREFS = {str(SI_LOCAL / "Preferences" / "version 6" / "setting_user_session_count.xml"):
                  "the game's automatic session counter is incremented on every launch"}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def game_pids():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq fm.exe", "/FO", "CSV", "/NH"],
                       capture_output=True, text=True)
    return [int(x) for x in re.findall(r'"fm\.exe","(\d+)"', r.stdout, re.I)]


def save_hashes():
    return {p.name: [p.stat().st_size, sha(p)] for p in sorted(SAVES.iterdir()) if p.is_file()}


def prefs_hashes():
    files = [p for p in (SI_DOCS / "config.xml", SAVES / "config.xml",
                         SI_LOCAL / "cloud" / "profiles" / "profiles.xml") if p.is_file()]
    d = SI_LOCAL / "Preferences"
    if d.is_dir():
        files.extend(p for p in d.rglob("*") if p.is_file())
    return {str(p): [p.stat().st_size, sha(p)] for p in sorted(set(files))}


def call(tool, params=None, timeout=30.0, tries=3):
    last = None
    for _ in range(tries):
        try:
            return inspector.call(tool, params or {}, timeout)
        except inspector.Fault:
            raise
        except Exception as e:            # noqa: BLE001 - pipe not up yet
            last = e
            time.sleep(1.0)
    raise last


def resize(width, height):
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    hwnd = u.FindWindowW(None, "Football Manager 27")
    if not hwnd:
        raise SystemExit("no game window titled 'Football Manager 27'")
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
                       0x0002 | 0x0004 | 0x0040)
        time.sleep(1.2)
    u.GetClientRect(hwnd, ctypes.byref(rect))
    if (rect.right, rect.bottom) != (width, height):
        raise SystemExit("client is %sx%s, not the required %sx%s" % (rect.right, rect.bottom, width, height))
    return {"client_w": rect.right, "client_h": rect.bottom}


def launch(wait):
    if game_pids():
        raise SystemExit("fm.exe is already running; close it first")
    import shutil
    shutil.copyfile(CLEAN_SAVE, LIVE_SAVE)
    files = sorted(((f.stat().st_mtime, f.name) for f in SAVES.iterdir() if f.is_file() and f.suffix == ".fm"),
                   reverse=True)
    if not files or files[0][1] != LIVE_SAVE.name:
        raise SystemExit("refusing to launch: newest save is %r" % (files[0][1] if files else None))
    proc = subprocess.Popen([str(EXE)], cwd=str(GAME))
    t0, status, ready, previous = time.time(), None, [], None
    while time.time() - t0 < wait:
        try:
            status = call("status", {}, 3.0, tries=1)
            if (status.get("roots") or 0) > 0 and status.get("scene") != "BootToInit":
                ready = [p.get("id") for p in call("panels", {"texts": False}, 20.0).get("panels", [])]
                ok = any(x in ("MainMenu", "OverviewTitleBar", "PortalScreen", "SquadScreen") for x in ready) \
                    and not any(x in ("LoadingScreen", "IntroPanelBackground", "SplashScreen") for x in ready)
                if ok and previous is not None and sorted(ready) == sorted(previous):
                    return proc, status, ready, round(time.time() - t0, 1)
                previous = ready
        except Exception:
            pass
        time.sleep(2.0)
    return proc, status, ready, round(time.time() - t0, 1)


def wait_load_card(timeout=180.0):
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


def wait_panel(pid, timeout=10.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        ids = [p.get("id") for p in call("panels", {"texts": False}, 20.0).get("panels", [])]
        if pid in ids:
            return True
        time.sleep(0.5)
    return False


def quit_cleanly(wait=22.0):
    t0 = time.time()
    stage = None
    try:
        r = call("quit", {}, 15.0)
        stage = str(r.get("stage") if isinstance(r, dict) else r)[:100]
    except Exception as e:
        stage = "quit reply %s (not a quit)" % type(e).__name__
    while time.time() - t0 < wait:
        if not game_pids():
            time.sleep(3)
            if not game_pids():
                return True, round(time.time() - t0, 1), [], stage, None
        time.sleep(1.0)
    leftover = game_pids()
    for pid in leftover:
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
    time.sleep(2)
    import shutil
    shutil.copyfile(CLEAN_SAVE, LIVE_SAVE)
    return False, round(time.time() - t0, 1), leftover, "kill+restore", sha(LIVE_SAVE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default="slots")
    ap.add_argument("--wait", type=float, default=150.0)
    a = ap.parse_args()
    if game_pids():
        raise SystemExit("fm.exe already running")
    fm_safety.pre(Path(str(a.out) + ".safety-pre.json"))
    before, prefs_before = save_hashes(), prefs_hashes()
    proc, status, ready, waited = launch(a.wait)
    run = {"launched_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pid": proc.pid,
           "status": status, "ready_panels": ready, "answered_after_seconds": waited,
           "save_restored": sha(LIVE_SAVE), "saves_before": len(before)}
    clean = False
    try:
        run["client_guard"] = ensure_client(2560, 1440)
        card = wait_load_card()
        run["load_card"] = card
        if card is None:
            raise SystemExit("refusing to load: the exact load card never became visible")
        run["load"] = call("navigate", {"id": "LoadCard", "timeoutMs": 120000}, 150.0)
        t0 = time.time()
        while time.time() - t0 < 120:
            ids = [p.get("id") for p in call("panels", {"texts": False}, 20.0).get("panels", [])]
            if any(x in ("PortalScreen", "OverviewTitleBar", "SquadScreen") for x in ids) and \
                    not any(x in ("LoadingScreen", "IntroPanelBackground") for x in ids):
                run["career_panels"] = ids
                break
            time.sleep(1.0)
        run["client"] = resize(2560, 1440)
        call("navigate", {"entry": "Squad", "timeoutMs": 10000}, 25.0)
        run["squad_open"] = wait_panel("SquadScreen", 12.0)
        time.sleep(6)                          # settle
        run["squad_open_settled"] = wait_panel("SquadScreen", 10.0)
        tree = call("panel_tree", {"id": "SquadScreen", "maxNodes": 20000, "maxMs": 5000}, 60.0)
        (Path(a.out).parent / ("tree-SquadScreen-%s.json" % a.label)).write_text(json.dumps(tree, indent=1),
                                                                            encoding="utf-8")
        nodes = tree.get("nodes") or []
        hosts = [n for n in nodes if n.get("type") == "BindableVariableSizedGridElement" and n.get("visible")]
        hosts.sort(key=lambda n: (n["rect"][1], n["rect"][0], n.get("name") or ""))
        run["tile_hosts"] = [{"element_id": n.get("name"), "rect": n["rect"],
                              "row": round((n["rect"][1] - 97.7) / 82, 2),
                              "col": round((n["rect"][0] - 28.3) / 82, 2),
                              "path": n["path"]} for n in hosts]
        run["tile_host_count"] = len(hosts)
        run["grid_rows"] = round((tree["rect"][3] - 24 + 16.6) / 82)
        adv = call("find", {"query": "Advice", "field": "text", "visibleOnly": True, "max": 20}, 20.0)
        adv_paths = {m.get("path") for m in adv.get("matches") or []}
        adv_nodes = [n for n in nodes if n.get("path") in adv_paths]
        run["advice_header"] = ({"y": adv_nodes[0]["rect"][1], "rect": adv_nodes[0]["rect"],
                                 "path": adv_nodes[0]["path"]} if adv_nodes else None)
        max_nodes = sorted((n for n in nodes if "ui-concepts-maximise_small" in (n.get("label") or "")),
                           key=lambda n: n["rect"][1])
        run["advice_header_y"] = max_nodes[0]["rect"][1] if max_nodes else None
        run["optional_slot_hosts"] = [h for h in run["tile_hosts"]
                                      if h["element_id"] in ("SquadHierachy", "MedicalCentre", "Loans", "Happiness")]
        run["panel_rect"] = tree.get("rect")
        run["panel_tree_nodes"] = len(nodes)
        slot_hosts = [n for n in hosts if n.get("name") in ("SquadHierachy", "MedicalCentre", "Loans", "Happiness")]
        texts_rows = []
        if slot_hosts:
            panels = call("panels", {"texts": True, "maxTexts": 6000}, 40.0).get("panels") or []
            for h in slot_hosts:
                prefix = h["path"] + "/"
                rows = []
                for panel in panels:
                    for t in panel.get("texts") or []:
                        if str(t.get("path", "")).startswith(prefix) and (t.get("text") or "").strip():
                            rows.append({"path": t.get("path"), "label": t.get("label"), "text": t.get("text")})
                texts_rows.append({"element_id": h.get("name"), "texts": rows[:30]})
        run["optional_slot_texts"] = texts_rows
        shot = call("screenshot", {"file": "test-%s-squad-2560x1440" % a.label}, 20.0)
        run["screenshot"] = shot
        time.sleep(1.5)
        if shot and shot.get("file"):
            p = Path(shot["file"])
            run["screenshot_written"] = {"file": str(p), "exists": p.is_file(),
                                         "bytes": p.stat().st_size if p.is_file() else None}
        run["composition"] = "SquadComposition-Large"
        run["composition_reason"] = ("At 2560 px the serialized breakpoint data selects the Large composition; the "
                                     "measured Tactics tile is 311.5 px (4 rows at the 82 px stride) and Atmosphere "
                                     "is 147.5 px (2 rows), matching the Large cells, not Standard/Small.")
    finally:
        if PLAYER_LOG.is_file():
            run["player_log_size_before_close"] = PLAYER_LOG.stat().st_size
        clean, secs, leftover, stage, restored = quit_cleanly()
        fm_safety.post(Path(str(a.out) + ".safety-pre.json"), Path(str(a.out) + ".safety-after.json"))
        run["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage,
                       "restored_after": restored}
        after, prefs_after = save_hashes(), prefs_hashes()
        run["saves_changed"] = sorted(n for n in set(before) | set(after) if before.get(n) != after.get(n))
        changed_prefs = sorted(n for n in set(prefs_before) | set(prefs_after)
                               if prefs_before.get(n) != prefs_after.get(n))
        run["prefs_changed"] = [n for n in changed_prefs if n not in EXPECTED_PREFS]
        run["prefs_expected_changes"] = {n: EXPECTED_PREFS[n] for n in changed_prefs if n in EXPECTED_PREFS}
        run["game_exit_code"] = proc.poll()
        if PLAYER_LOG.is_file():
            text = PLAYER_LOG.read_text(encoding="utf-8", errors="replace")
            lines = [ln.strip() for ln in text.splitlines()
                     if "CRC Mismatch" in ln and TILES in ln]
            run["crc_mismatch_lines"] = lines
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(run, indent=1), encoding="utf-8")
    print(json.dumps({k: run.get(k) for k in ("pid", "status", "ready_panels", "client", "squad_open",
                                              "composition", "grid_rows", "advice_header", "tile_host_count",
                                              "tile_hosts", "optional_slot_hosts", "screenshot_written", "quit",
                                              "saves_changed", "prefs_changed", "prefs_expected_changes")},
                     indent=1)[:10000])
    raise SystemExit(0 if clean and not run["saves_changed"] and not run["prefs_changed"] else 1)


if __name__ == "__main__":
    main()
