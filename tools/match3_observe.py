"""MATCH3 Step 2: Observed launch (up to 600s, no readiness timeout, no force-quit during boot)."""
import ctypes
import json
import shutil
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

from PIL import ImageGrab

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import fm_nav_run  # noqa: E402
import fm_safety  # noqa: E402
import all1_sweep  # noqa: E402
import upd1_u3_verify  # noqa: E402

OUT_ROOT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\match3-observe")
CLEAN_DORTMUND = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\scanner\saves-clean\Manager - Borussia Dortmund.fm")
TO_DELETE = all1_sweep.TO_DELETE
CGC_DIR = all1_sweep.CGC_DIR

WM_CLOSE = 0x0010


def _foreground_info() -> dict:
    u = ctypes.windll.user32
    hwnd = u.GetForegroundWindow()
    if not hwnd:
        return {"hwnd": 0, "title": "", "pid": 0}
    buf = ctypes.create_unicode_buffer(512)
    u.GetWindowTextW(hwnd, buf, 512)
    pid = wintypes.DWORD(0)
    u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return {"hwnd": int(hwnd), "title": buf.value, "pid": int(pid.value)}


def _normal_window_close(wait_s: float = 20.0) -> dict:
    """Close FM27 via WM_CLOSE (normal window close, never ForceQuitGame or taskkill during boot)."""
    u = ctypes.windll.user32
    hwnd = u.FindWindowW(None, "Football Manager 27")
    sent = False
    if hwnd:
        sent = bool(u.PostMessageW(hwnd, WM_CLOSE, 0, 0))
    t0 = time.monotonic()
    while time.monotonic() - t0 < wait_s:
        if not fm_nav_run.game_pids():
            return {"method": "WM_CLOSE", "sent": sent, "closed": True, "seconds": round(time.monotonic() - t0, 1)}
        time.sleep(1.0)
    return {"method": "WM_CLOSE", "sent": sent, "closed": False, "seconds": round(time.monotonic() - t0, 1)}


def main() -> int:
    running = fm_nav_run.game_pids()
    if running:
        raise SystemExit(f"fm.exe already running (pids {running}); close it first")

    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out_dir = OUT_ROOT / stamp
    shots_dir = out_dir / "screenshots"
    shots_dir.mkdir(parents=True, exist_ok=True)

    clean_sha = all1_sweep.sha256_file(CLEAN_DORTMUND)
    fm_safety.cfg_guard()
    inv_pre = all1_sweep.run_inventory(out_dir / "inventory-pre.json", "match3-observe-pre")
    prefs_dir_pre = out_dir / "prefs-v6-pre"
    prefs_pre_hashes = all1_sweep.snapshot_prefs_v6(prefs_dir_pre)
    reg_pre = out_dir / "reg-pre.reg"
    all1_sweep.reg_export(reg_pre)
    views_dir_pre = out_dir / "custom-views-pre"
    views_pre = upd1_u3_verify.snapshot_custom_views(views_dir_pre)
    fm_safety.pre(out_dir / "safety-pre.json")
    saves_pre = all1_sweep.dir_hashes(fm_nav_run.SAVES)
    cgc_pre = all1_sweep.dir_hashes(CGC_DIR)

    dort_live = fm_nav_run.SAVES / "Manager - Borussia Dortmund.fm"
    if not dort_live.is_file() or all1_sweep.sha256_file(dort_live) != clean_sha:
        shutil.copy2(CLEAN_DORTMUND, dort_live)
        saves_pre = all1_sweep.dir_hashes(fm_nav_run.SAVES)

    rec = {
        "stamp": stamp,
        "boot_settled": False,
        "boot_seconds": None,
        "state_changes": [],
        "foreground_non_game": [],
        "screenshots": [],
        "quit": None,
        "postflight": {},
    }

    proc = subprocess.Popen([str(fm_nav_run.EXE)], cwd=str(fm_nav_run.GAME))
    t0 = time.monotonic()
    last_state = None
    seen_fg = set()
    shot_idx = 0

    try:
        while time.monotonic() - t0 < 600.0:
            elapsed = round(time.monotonic() - t0, 1)

            # OS-level screenshot every 10s
            try:
                shot_idx += 1
                img = ImageGrab.grab()
                sp = shots_dir / f"obs-{shot_idx:03d}-{int(elapsed):03d}s.png"
                img.save(sp)
                rec["screenshots"].append(str(sp))
            except Exception as exc:
                rec["screenshots"].append(f"error: {exc}")

            # Foreground window check
            fg = _foreground_info()
            if fg["pid"] != proc.pid and "football manager 27" not in (fg["title"] or "").lower():
                key = (fg["pid"], fg["title"])
                if key not in seen_fg:
                    seen_fg.add(key)
                    rec["foreground_non_game"].append({"t": elapsed, **fg})

            # Poll pipe status + panels + current-ids
            scene = None
            roots = None
            panels = []
            pm_ok = False
            try:
                st = fm_nav_run.call("status", {}, 3.0, tries=1)
                scene = st.get("scene")
                roots = st.get("roots")
                if (roots or 0) > 0:
                    pr = fm_nav_run.call("panels", {"texts": False}, 5.0, tries=1)
                    panels = [p.get("id") for p in (pr.get("panels") or []) if p.get("id")]
                    if "MainMenu" in panels and "LoadingScreen" not in panels and "SplashScreen" not in panels:
                        cid = fm_nav_run.call("current-ids", {}, 5.0, tries=1)
                        pm_ok = not fm_nav_run.is_panel_manager_error(cid)
            except Exception:
                pass

            cur_state = (scene, roots, tuple(panels), pm_ok)
            if cur_state != last_state:
                last_state = cur_state
                rec["state_changes"].append({
                    "t": elapsed,
                    "scene": scene,
                    "roots": roots,
                    "panels": panels,
                    "pm_ok": pm_ok,
                })
                print(f"[{elapsed:5.1f}s] scene={scene!r} roots={roots} panels={panels} pm_ok={pm_ok}", flush=True)

            if "MainMenu" in panels and pm_ok:
                rec["boot_settled"] = True
                rec["boot_seconds"] = elapsed
                break

            if proc.poll() is not None:
                rec["process_exited"] = proc.returncode
                break

            time.sleep(10.0)
    finally:
        if rec["boot_settled"]:
            clean, secs, leftover, stage, _ = fm_nav_run.quit_cleanly()
            rec["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage}
        else:
            rec["quit"] = _normal_window_close(20.0)

        if fm_nav_run.BEPLOG.is_file():
            shutil.copy2(fm_nav_run.BEPLOG, out_dir / "LogOutput.log")

        shutil.copy2(CLEAN_DORTMUND, dort_live)
        dort_ok = all1_sweep.sha256_file(dort_live) == clean_sha

        saves_after = all1_sweep.dir_hashes(fm_nav_run.SAVES)
        new_saves = sorted(set(saves_after) - set(saves_pre))
        moved = []
        if new_saves:
            TO_DELETE.mkdir(parents=True, exist_ok=True)
            for nm in new_saves:
                p = fm_nav_run.SAVES / nm
                if p.is_file():
                    shutil.move(str(p), str(TO_DELETE / f"{stamp}-{nm}"))
                    moved.append(nm)

        other_changed = [
            nm for nm in saves_pre
            if nm not in ("Manager - Borussia Dortmund.fm", "last save overwrite backup.fm")
            and saves_after.get(nm) != saves_pre.get(nm)
        ]

        all1_sweep.reg_import(reg_pre)
        prefs_restore = all1_sweep.restore_prefs_v6(prefs_dir_pre, prefs_pre_hashes)
        views_restore = upd1_u3_verify.restore_custom_views(views_dir_pre, views_pre)
        fm_safety.post(out_dir / "safety-pre.json", out_dir / "safety-after.json", restore=False)
        inv_post = all1_sweep.run_inventory(out_dir / "inventory-post.json", "match3-observe-post")
        inv_diffs = all1_sweep.inventory_diff(inv_pre, inv_post)
        cgc_after = all1_sweep.dir_hashes(CGC_DIR)
        cfg_ok = True
        try:
            fm_safety.cfg_guard()
        except SystemExit:
            cfg_ok = False

        rec["postflight"] = {
            "dort_ok": dort_ok,
            "other_changed": other_changed,
            "moved_autosaves": moved,
            "cfg_ok": cfg_ok,
            "inv_diffs": inv_diffs,
            "aa_files": inv_post.get("aa_files"),
            "cgc_ok": cgc_after == cgc_pre,
            "prefs_restore": prefs_restore,
            "views_restore": views_restore,
        }
        (out_dir / "observe-result.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        print(f"OBSERVE DONE: settled={rec['boot_settled']} boot_s={rec['boot_seconds']} cfg={cfg_ok} cgc={cgc_after == cgc_pre}", flush=True)

    return 0 if rec["boot_settled"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
