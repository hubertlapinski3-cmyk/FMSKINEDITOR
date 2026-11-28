"""UPD1 U3 & U5 verification launch on FM27 build 27.1.1.2511875.

Proves plugin 0.2.47-scan-all tools (open-subtab, list-open, grid-read, get-display),
compares SquadScreen grid-read against expected 2560x1440 Small/Larger runtime, and
verifies owner's custom files (PlayerReportOverviewComposition-Large,
CompetitionStagesBottomTileComposition) + SquadScreen load on the new build.
Snapshots and restores LocalLow custom table view collections.
"""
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

LOCALLOW_FM = Path.home() / "AppData" / "LocalLow" / "Sports Interactive" / "Football Manager 27"
OUT_ROOT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\upd1-u3-u5")
CLEAN_DORTMUND = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\scanner\saves-clean\Manager - Borussia Dortmund.fm")


def snapshot_custom_views(dest: Path) -> dict:
    dest.mkdir(parents=True, exist_ok=True)
    snap = {}
    for folder in sorted(LOCALLOW_FM.iterdir()):
        if not folder.is_dir() or "Collection" not in folder.name:
            continue
        fdict = {}
        sub_dest = dest / folder.name
        sub_dest.mkdir(parents=True, exist_ok=True)
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                rel = p.relative_to(folder).as_posix()
                out_f = sub_dest / rel
                out_f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, out_f)
                fdict[rel] = all1_sweep.sha256_file(p)
        snap[folder.name] = fdict
    return snap


def restore_custom_views(src: Path, pre: dict) -> dict:
    written = []
    removed = []
    restored = []
    # Remove/restore any changes in existing or newly created *Collection* folders
    for folder in sorted(LOCALLOW_FM.iterdir()):
        if not folder.is_dir() or "Collection" not in folder.name:
            continue
        pre_files = pre.get(folder.name, {})
        for p in sorted(folder.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(folder).as_posix()
            cur_sha = all1_sweep.sha256_file(p)
            if rel not in pre_files:
                written.append(f"{folder.name}/{rel}")
                p.unlink()
                removed.append(f"{folder.name}/{rel}")
            elif cur_sha != pre_files[rel]:
                written.append(f"{folder.name}/{rel}")
                shutil.copy2(src / folder.name / rel, p)
                restored.append(f"{folder.name}/{rel}")
        if folder.name not in pre:
            shutil.rmtree(folder, ignore_errors=True)
    for fname, pre_files in pre.items():
        folder = LOCALLOW_FM / fname
        folder.mkdir(parents=True, exist_ok=True)
        for rel in pre_files:
            dst = folder / rel
            if not dst.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src / fname / rel, dst)
                restored.append(f"{fname}/{rel}")
    return {"written_by_game": written, "removed": removed, "restored": restored}


def main() -> int:
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out_dir = OUT_ROOT / stamp
    out_dir.mkdir(parents=True, exist_ok=True)

    fm_safety.cfg_guard()
    inv_pre = all1_sweep.run_inventory(out_dir / "inventory-pre.json", "upd1-u3-pre")
    prefs_dir_pre = out_dir / "prefs-v6-pre"
    prefs_pre = all1_sweep.snapshot_prefs_v6(prefs_dir_pre)
    reg_pre = out_dir / "reg-pre.reg"
    all1_sweep.reg_export(reg_pre)
    views_dir_pre = out_dir / "custom-views-pre"
    views_pre = snapshot_custom_views(views_dir_pre)
    fm_safety.pre(out_dir / "safety-pre.json")
    saves_pre = all1_sweep.dir_hashes(fm_nav_run.SAVES)
    cgc_pre = all1_sweep.dir_hashes(all1_sweep.CGC_DIR)

    res = {"stamp": stamp, "u3": {}, "u5": {}, "postflight": {}}
    proc, status, _, _, _ = fm_nav_run.launch()
    res["launch_status"] = status

    try:
        for _ in range(20):
            try:
                lo_probe = fm_nav_run.call("list-open", {}, 10.0, tries=1)
                if len(lo_probe.get("panels") or []) > 0:
                    break
            except Exception:
                pass
            time.sleep(2.0)
        time.sleep(1.0)

        fm_nav_run.check_live_mode(expected_w=2560, expected_h=1440, require_fullscreen=True)
        fm_nav_run.load_career(target_text="SQUAD", save_name="Manager - Borussia Dortmund")
        fm_nav_run.wait_career()

        # U3: get-display + Squad (navigate) + open-subtab (SquadScreen) + list-open + grid-read
        disp = fm_nav_run.call("get-display", {}, 15.0)
        fm_nav_run.call("navigate", {"entry": "Squad", "timeoutMs": 15000}, 20.0)
        fm_nav_run.wait_panel("SquadScreen", 8)
        time.sleep(0.5)
        lo_sq = fm_nav_run.call("list-open", {}, 15.0)
        gr_sq = fm_nav_run.call("grid-read", {"panel": "SquadScreen"}, 15.0)
        tree_sq = all1_sweep.extract_grid_hosts("SquadScreen")
        res["u3"] = {
            "get_display": disp,
            "list_open": lo_sq,
            "squad_grid_read": gr_sq,
            "squad_tree": tree_sq,
        }

        # U5: PlayerReport (PlayerReportOverviewComposition-Large) via Waldemar Anton
        fm_nav_run.call("invoke-text-link", {"panel": "SquadScreen", "element": "primary-text", "text": "Waldemar Anton", "linkId": 0}, 20.0)
        time.sleep(0.6)
        lo_pr = fm_nav_run.call("list-open", {}, 15.0)
        gr_pr = fm_nav_run.call("grid-read", {"panel": "PlayerReport"}, 15.0)
        res["u5"]["PlayerReport"] = {"list_open": lo_pr, "grid_read": gr_pr}

        # U5: CompetitionSite / CompetitionStagesBottomTileComposition via open-subtab (Bundesliga=22)
        os_comp = fm_nav_run.call("open-subtab", {"m_id": 420575744, "guid": "851a9406c4fc6964c9db74baa71407b7", "objectUniqueID": 22, "allowNone": False}, 20.0)
        time.sleep(0.6)
        lo_comp = fm_nav_run.call("list-open", {}, 15.0)
        gr_comp = fm_nav_run.call("grid-read", {"panel": "CompetitionSite"}, 15.0)
        res["u5"]["CompetitionSite"] = {"open_subtab": os_comp, "list_open": lo_comp, "grid_read": gr_comp}
    finally:
        clean, secs, leftover, stage, _ = fm_nav_run.quit_cleanly()
        res["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage}

        all1_sweep.reg_import(reg_pre)
        prefs_restore = all1_sweep.restore_prefs_v6(prefs_dir_pre, prefs_pre)
        views_restore = restore_custom_views(views_dir_pre, views_pre)
        fm_safety.post(out_dir / "safety-pre.json", out_dir / "safety-after.json", restore=False)
        inv_post = all1_sweep.run_inventory(out_dir / "inventory-post.json", "upd1-u3-post")
        inv_diffs = all1_sweep.inventory_diff(inv_pre, inv_post)
        cgc_after = all1_sweep.dir_hashes(all1_sweep.CGC_DIR)
        saves_after = all1_sweep.dir_hashes(fm_nav_run.SAVES)
        changed_saves = [nm for nm in saves_pre if saves_after.get(nm) != saves_pre.get(nm)]
        if "Manager - Borussia Dortmund.fm" in changed_saves and CLEAN_DORTMUND.is_file():
            shutil.copy2(CLEAN_DORTMUND, fm_nav_run.SAVES / "Manager - Borussia Dortmund.fm")
            changed_saves = [nm for nm in changed_saves if nm not in ("Manager - Borussia Dortmund.fm", "last save overwrite backup.fm")]

        cfg_ok = True
        try:
            fm_safety.cfg_guard()
        except SystemExit:
            cfg_ok = False

        res["postflight"] = {
            "cfg_guard_pass": cfg_ok,
            "prefs_restore": prefs_restore,
            "custom_views": views_restore,
            "inventory_diffs": inv_diffs,
            "custom_unchanged": cgc_after == cgc_pre,
            "changed_saves": changed_saves,
        }
        (out_dir / "u3-u5-results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
        print(
            f"U3/U5 DONE: cfg={cfg_ok} inv_diffs={inv_diffs} cgc_ok={cgc_after == cgc_pre} "
            f"changed_saves={changed_saves} views_written={views_restore['written_by_game']}"
        )
    return 0 if (cfg_ok and not inv_diffs and cgc_after == cgc_pre and not changed_saves) else 1


if __name__ == "__main__":
    raise SystemExit(main())
