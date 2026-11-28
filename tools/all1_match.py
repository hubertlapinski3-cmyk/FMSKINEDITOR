"""ALL1 S2: Match phase sweep across M1 (Small), M2 (Medium), and M3 (Large).

Safely advances 'Manager - Borussia Dortmund' into the next match using only
the game's own flow, pauses immediately via `match-pause`, sweeps all open panels
and the 23 match-context PanelIDs at Small, Medium, and Large, then quits without
saving, restores the Dortmund save byte-exact, moves any new autosaves to
_to_delete, and runs full Rule 2 restore & checks.
"""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import fm_nav_run  # noqa: E402
import fm_safety  # noqa: E402
import all1_sweep  # noqa: E402
import upd1_u3_verify  # noqa: E402

PLAN_PATH = all1_sweep.PLAN_PATH
OUT_ROOT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\all1-match")
CLEAN_DORTMUND = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\scanner\saves-clean\Manager - Borussia Dortmund.fm")
SCREENS_DIR = all1_sweep.SCREENS_DIR
TO_DELETE = all1_sweep.TO_DELETE
CGC_DIR = all1_sweep.CGC_DIR

MATCH_SCENE_PREFIX = "206aed28"
SAVE_KEYWORDS = ("save game", "overwrite", "do you want to save", "save changes", "confirm save")
ACTION_BLOCK_KEYWORDS = ("quit game", "exit game", "resign", "retire")


def _visible_texts(limit: int = 40) -> list:
    try:
        res = fm_nav_run.call("find", {"query": "", "limit": limit}, 10.0, tries=1)
        return [
            {"name": m.get("name"), "text": m.get("text"), "path": m.get("path")}
            for m in (res.get("matches") or [])
            if m.get("text")
        ]
    except Exception:
        return []


def _check_blocking_dialog(texts: list) -> str | None:
    for t in texts:
        low = (t.get("text") or "").lower()
        for kw in SAVE_KEYWORDS:
            if kw in low:
                return f"save_prompt: {t.get('text')!r}"
        for kw in ACTION_BLOCK_KEYWORDS:
            if kw in low:
                return f"blocked_dialog: {t.get('text')!r}"
    return None


def _sweep_match_entry(entry: str, stamp: str, match_catalog: list, out_data: dict):
    cfg = all1_sweep.ENTRY_CONFIG[entry]
    shots_dir = SCREENS_DIR / "all1" / entry / "match"
    shots_dir.mkdir(parents=True, exist_ok=True)

    set_res = fm_nav_run.call("set-info-display", {"level": cfg["level"]}, 20.0)
    time.sleep(0.5)
    disp = fm_nav_run.call("get-display", {}, 15.0)
    al = disp.get("adaptiveLayouts") or {}
    gl = disp.get("gridLayout") or {}
    dm = disp.get("documentManager") or {}
    scale = float(disp.get("panelScale") or 0)

    entry_rec = {
        "entry": entry,
        "display_set": set_res,
        "display_verified": disp,
        "live_scale": scale,
        "active_breakpoint": gl.get("activeBreakpoint"),
        "selected_match_level": al.get("selectedScalingLevelMatch"),
        "opened_count": 0,
        "timeouts": 0,
        "variants_seen": {},
        "compositions_read": {},
        "panel_measurements": {},
        "results": [],
        "screenshots": [],
    }

    # First sweep currently open live match screens via list-open
    def capture_current(label: str, idx: int, open_res=None):
        lo = fm_nav_run.call("list-open", {}, 20.0, tries=1)
        comps = []
        for pinfo in (lo.get("panels") or []):
            for g in (pinfo.get("grids") or []):
                cname = g.get("composition")
                if cname and cname not in comps:
                    comps.append(cname)
        seen_grids = []
        tree_cache = {}
        for cname in comps:
            for vtag in ("Small", "Standard", "Large", "FMC", "IM", "Phone"):
                if vtag.lower() in cname.lower():
                    entry_rec["variants_seen"][vtag] = entry_rec["variants_seen"].get(vtag, 0) + 1
            gr = fm_nav_run.call("grid-read", {"composition": cname}, 20.0, tries=1)
            for gg in (gr.get("matches") or gr.get("grids") or []):
                seen_grids.append(gg)
                gn = ((gg.get("composition") or {}).get("name")) or cname
                g_panel = gg.get("panel") or label
                if gn not in entry_rec["compositions_read"]:
                    if g_panel not in tree_cache:
                        tree_cache[g_panel] = all1_sweep.extract_grid_hosts(g_panel)
                    entry_rec["compositions_read"][gn] = gg
                    entry_rec["panel_measurements"][gn] = {"panel": g_panel, "grid": gg, "tree": tree_cache[g_panel]}

        shot_path = None
        shot_name = f"all1-{entry}-match-{stamp}-{idx:02d}-{label}"[:120]
        sh = fm_nav_run.call("screenshot", {"file": shot_name}, 20.0, tries=1)
        if isinstance(sh, dict) and sh.get("file"):
            src_f = Path(sh["file"])
            if src_f.is_file():
                dst_f = shots_dir / src_f.name
                shutil.move(str(src_f), str(dst_f))
                shot_path = str(dst_f)
                entry_rec["screenshots"].append(shot_path)
        return lo, seen_grids, shot_path

    lo0, grids0, shot0 = capture_current("live-match", 0)
    entry_rec["results"].append({
        "index": 0,
        "panel": "MatchLiveView",
        "opened": True,
        "list_open": lo0,
        "grids": grids0,
        "screenshot": shot0,
    })
    entry_rec["opened_count"] += 1

    # Then sweep the 23 match-context PanelIDs
    for idx, item in enumerate(match_catalog, 1):
        mid = item["m_id"]
        guid = item.get("guid") or ""
        panel = item["name"]
        rec = {
            "index": idx,
            "m_id": mid,
            "guid": guid,
            "panel": panel,
            "opened": False,
            "reason": None,
            "timeout": False,
            "grids": [],
            "error": None,
        }
        t0 = time.time()
        try:
            open_res = fm_nav_run.call(
                "open-subtab",
                {"m_id": mid, "objectUniqueID": -1, "guid": guid, "allowNone": True},
                20.0,
                tries=1,
            )
            rec["open_res"] = open_res
            time.sleep(0.35)
            lo = fm_nav_run.call("list-open", {}, 20.0, tries=1)
            ap_before = (open_res or {}).get("activePanelBefore") or ""
            ap = (open_res or {}).get("activePanel") or panel
            open_names = {pinfo.get("panel") for pinfo in (lo.get("panels") or []) if pinfo.get("panel")}
            did_open = (panel in open_names) or (ap == panel) or (bool(ap) and ap != ap_before)
            if did_open:
                lo, seen_grids, shot_path = capture_current(panel, idx, open_res)
                rec["list_open"] = lo
                rec["grids"] = seen_grids
                rec["screenshot"] = shot_path
                rec["opened"] = True
                entry_rec["opened_count"] += 1
            else:
                rec["list_open"] = lo
                rec["reason"] = "no_effect"
        except Exception as exc:
            msg = f"{type(exc).__name__}: {exc}"
            rec["error"] = msg[:400]
            if "timeout" in msg.lower() or (time.time() - t0) >= 19.5:
                rec["timeout"] = True
                rec["reason"] = "timeout"
                entry_rec["timeouts"] += 1
            else:
                rec["reason"] = "error"
        entry_rec["results"].append(rec)

    out_data["entries"][entry] = entry_rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe-only", action="store_true", help="Only advance toward match and log dialogs/screens, then quit cleanly.")
    args = ap.parse_args()

    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out_dir = OUT_ROOT / stamp
    out_dir.mkdir(parents=True, exist_ok=True)

    catalog = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    match_catalog = [x for x in catalog if not x.get("skip") and x.get("context") == "match"]
    match_catalog.sort(key=lambda x: x.get("name", ""))

    # Verify clean Dortmund backup exists and matches live Dortmund save before launch
    if not CLEAN_DORTMUND.is_file():
        raise SystemExit(f"Clean Dortmund backup missing: {CLEAN_DORTMUND}")
    clean_sha = all1_sweep.sha256_file(CLEAN_DORTMUND)

    # Rule 2 pre-launch snapshots
    fm_safety.cfg_guard()
    inv_pre = all1_sweep.run_inventory(out_dir / "inventory-pre.json", "all1-match-pre")
    prefs_dir_pre = out_dir / "prefs-v6-pre"
    prefs_pre_hashes = all1_sweep.snapshot_prefs_v6(prefs_dir_pre)
    reg_pre = out_dir / "reg-pre.reg"
    all1_sweep.reg_export(reg_pre)
    views_dir_pre = out_dir / "custom-views-pre"
    views_pre = upd1_u3_verify.snapshot_custom_views(views_dir_pre)
    fm_safety.pre(out_dir / "safety-pre.json")
    saves_pre = all1_sweep.dir_hashes(fm_nav_run.SAVES)
    cgc_pre = all1_sweep.dir_hashes(CGC_DIR)

    # Ensure Dortmund save in games/ is clean before launch
    dort_live = fm_nav_run.SAVES / "Manager - Borussia Dortmund.fm"
    if not dort_live.is_file() or all1_sweep.sha256_file(dort_live) != clean_sha:
        shutil.copy2(CLEAN_DORTMUND, dort_live)
        saves_pre = all1_sweep.dir_hashes(fm_nav_run.SAVES)

    result = {
        "stamp": stamp,
        "clean_dortmund_sha256": clean_sha,
        "match_catalog_count": len(match_catalog),
        "match_reached": False,
        "stopped_reason": None,
        "steps": [],
        "pause": None,
        "entries": {},
        "postflight": {},
    }

    proc, status, _, save_restored, ready = fm_nav_run.launch()
    result["launch_status"] = status

    try:
        # Wait for pipe + PanelManager + StartScreen document to settle (up to 90s)
        for _ in range(45):
            try:
                lo_probe = fm_nav_run.call("list-open", {}, 10.0, tries=1)
                if len(lo_probe.get("panels") or []) > 0:
                    break
            except Exception:
                pass
            time.sleep(2.0)
        time.sleep(1.5)

        fm_nav_run.check_live_mode(expected_w=2560, expected_h=1440, require_fullscreen=True)
        fm_nav_run.load_career(target_text="SQUAD", save_name="Manager - Borussia Dortmund")
        fm_nav_run.wait_career()

        # Start at M1 Small
        fm_nav_run.call("set-info-display", {"level": "Small"}, 20.0)
        time.sleep(0.5)

        # Advance toward match via Continue / Review Team Selection
        for step_idx in range(1, 45):
            disp = fm_nav_run.call("get-display", {}, 15.0)
            scene = disp.get("scene") or ""
            lo = fm_nav_run.call("list-open", {}, 15.0)
            open_panels = [p.get("panel") for p in (lo.get("panels") or []) if p.get("panel")]
            vis_texts = _visible_texts(30)
            step_rec = {
                "step": step_idx,
                "scene": scene,
                "open_panels": open_panels,
                "sample_texts": vis_texts[:10],
                "action": None,
            }

            if scene.startswith(MATCH_SCENE_PREFIX):
                result["match_reached"] = True
                result["steps"].append(step_rec)
                break

            pause_probe = fm_nav_run.call("match-pause", {}, 15.0)
            if pause_probe.get("found"):
                result["match_reached"] = True
                result["pause"] = pause_probe
                result["steps"].append(step_rec)
                break

            if "MatchLoadingScreen" in open_panels or not open_panels:
                step_rec["action"] = "waiting_match_loading"
                result["steps"].append(step_rec)
                time.sleep(3.0)
                continue

            blocker = _check_blocking_dialog(vis_texts)
            if blocker:
                result["stopped_reason"] = blocker
                step_rec["action"] = f"STOPPED: {blocker}"
                result["steps"].append(step_rec)
                break

            # Click Continue / non-saving match-entry button
            try:
                nav_res = fm_nav_run.call("match-continue", {}, 15.0, tries=1)
                step_rec["action"] = {"match_continue": nav_res}
                if not nav_res.get("clicked"):
                    result["steps"].append(step_rec)
                    result["stopped_reason"] = f"step {step_idx} no_safe_advance_button"
                    break
            except Exception as exc:
                step_rec["action"] = {"match_continue_error": f"{type(exc).__name__}: {exc}"}
                result["steps"].append(step_rec)
                result["stopped_reason"] = f"step {step_idx} continue_error: {type(exc).__name__}: {exc}"
                break

            result["steps"].append(step_rec)
            time.sleep(2.5)

        if result["match_reached"] and not args.probe_only:
            if not result["pause"]:
                result["pause"] = fm_nav_run.call("match-pause", {}, 15.0)
            for entry in ("M1", "M2", "M3"):
                _sweep_match_entry(entry, stamp, match_catalog, result)

        try:
            fm_nav_run.call("set-info-display", {"level": "Small"}, 15.0)
        except Exception:
            pass
    finally:
        clean, secs, leftover, stage, _ = fm_nav_run.quit_cleanly()
        result["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage}

        # Restore Dortmund save byte-exact from CLEAN_DORTMUND
        shutil.copy2(CLEAN_DORTMUND, dort_live)
        dort_restored_ok = all1_sweep.sha256_file(dort_live) == clean_sha

        # Move any new autosave files to _to_delete
        saves_after = all1_sweep.dir_hashes(fm_nav_run.SAVES)
        new_saves = sorted(set(saves_after) - set(saves_pre))
        moved_autosaves = []
        if new_saves:
            TO_DELETE.mkdir(parents=True, exist_ok=True)
            for nm in new_saves:
                p = fm_nav_run.SAVES / nm
                if p.is_file():
                    shutil.move(str(p), str(TO_DELETE / f"{stamp}-{nm}"))
                    moved_autosaves.append(nm)

        # Check all non-Dortmund saves unchanged
        other_changed = [
            nm for nm in saves_pre
            if nm not in ("Manager - Borussia Dortmund.fm", "last save overwrite backup.fm")
            and saves_after.get(nm) != saves_pre.get(nm)
        ]

        # Full Rule 2 restore
        all1_sweep.reg_import(reg_pre)
        prefs_restore = all1_sweep.restore_prefs_v6(prefs_dir_pre, prefs_pre_hashes)
        views_restore = upd1_u3_verify.restore_custom_views(views_dir_pre, views_pre)
        fm_safety.post(out_dir / "safety-pre.json", out_dir / "safety-after.json", restore=False)
        inv_post = all1_sweep.run_inventory(out_dir / "inventory-post.json", "all1-match-post")
        inv_diffs = all1_sweep.inventory_diff(inv_pre, inv_post)
        cgc_after = all1_sweep.dir_hashes(CGC_DIR)

        cfg_ok = True
        cfg_err = None
        try:
            fm_safety.cfg_guard()
        except SystemExit as ce:
            cfg_ok = False
            cfg_err = str(ce)

        result["postflight"] = {
            "dortmund_restored_byte_exact": dort_restored_ok,
            "other_saves_changed": other_changed,
            "moved_autosaves": moved_autosaves,
            "cfg_guard_pass": cfg_ok,
            "cfg_guard_error": cfg_err,
            "prefs_restore": prefs_restore,
            "custom_views": views_restore,
            "reg_restored": True,
            "inventory_diffs": inv_diffs,
            "aa_files": inv_post.get("aa_files"),
            "custom_unchanged": cgc_after == cgc_pre,
        }
        (out_dir / "match-results.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
        print(
            f"ALL1 MATCH DONE: reached={result['match_reached']} stop={result['stopped_reason']} "
            f"dort_ok={dort_restored_ok} other_changed={other_changed} autosaves={moved_autosaves} "
            f"cfg={cfg_ok} inv_diffs={inv_diffs} cgc_ok={cgc_after == cgc_pre}"
        )

    if not result["postflight"]["cfg_guard_pass"] or result["postflight"]["other_saves_changed"] or not result["postflight"]["custom_unchanged"] or result["postflight"]["inventory_diffs"] or not result["postflight"]["dortmund_restored_byte_exact"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
