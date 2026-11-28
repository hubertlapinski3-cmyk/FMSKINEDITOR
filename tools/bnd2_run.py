"""BND2 Launch 1: slot add/remove + navigate-away re-read + out-of-sample sweep."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import fm_nav_run  # noqa: E202
import fm_safety  # noqa: E202
import fs1_sweep  # noqa: E202

CGC_DIR = Path(os.environ.get("USERPROFILE", r"%USERPROFILE%")) / "AppData" / "LocalLow" / "Sports Interactive" / "Football Manager 27" / "CustomGridCompositions"
SLOTS_DIR = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\bnd2-slots")
OUT_ROOT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\bnd2-run")
FS1_MEAS = ROOT / "docs" / "rea" / "data" / "fullscreen-2k-measurements.json"
INV_SCRIPT = ROOT / "docs" / "rea" / "evidence" / "stage-3e" / "inventory.py"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cgc_snapshot() -> dict:
    return {p.name: sha256_file(p) for p in sorted(CGC_DIR.iterdir()) if p.is_file()}


def main() -> int:
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out_dir = OUT_ROOT / stamp
    out_dir.mkdir(parents=True, exist_ok=True)

    fs1_comps = {c["composition"] for c in json.loads(FS1_MEAS.read_text(encoding="utf-8")).get("compositions", [])}
    sq_live = CGC_DIR / "SquadComposition-Large"
    sq_orig = SLOTS_DIR / "SquadComposition-Large.orig"
    sq_add = SLOTS_DIR / "SquadComposition-Large.add"
    sq_rem = SLOTS_DIR / "SquadComposition-Large.remove"
    orig_hash = sha256_file(sq_orig)

    result = {
        "stamp": stamp,
        "custom_before": cgc_snapshot(),
        "slot_add": {},
        "slot_remove": {},
        "squad_restored_sha256": None,
        "oos_steps": [],
        "oos_measurements": {},
        "postflight": {},
    }

    # Preflight
    fm_safety.cfg_guard()
    subprocess.run([sys.executable, str(INV_SCRIPT), str(out_dir / "inventory-pre.json"), "bnd2-pre"], check=True)
    fm_safety.pre(out_dir / "safety-pre.json")

    # Write "add" file before launch
    shutil.copyfile(sq_add, sq_live)
    result["slot_add"]["written_sha256"] = sha256_file(sq_live)

    proc, status, saves_before, save_restored, ready = fm_nav_run.launch()
    result["launch_status"] = status
    result["save_restored"] = save_restored

    try:
        result["mode_check"] = fm_nav_run.check_live_mode(expected_w=2560, expected_h=1440, require_fullscreen=True)
        result["load"] = fm_nav_run.load_career(target_text="SQUAD", save_name="Manager - Borussia Dortmund")
        result["after_load_panels"] = fm_nav_run.wait_career()

        # 1. Slot ADD check
        fm_nav_run.call("navigate", {"entry": "Squad", "timeoutMs": 12000}, 20.0)
        fm_nav_run.wait_panel("SquadScreen", 10)
        time.sleep(0.6)
        result["slot_add"]["grid_read"] = fm_nav_run.call("grid-read", {"composition": "SquadComposition-Large"}, 20.0)
        result["slot_add"]["tree"] = fs1_sweep.extract_grid_hosts("SquadScreen")
        result["slot_add"]["screenshot"] = fm_nav_run.call("screenshot", {"file": f"bnd2-{stamp}-slot-add"}, 20.0)

        # 2. Slot REMOVE check via navigate-away re-read
        shutil.copyfile(sq_rem, sq_live)
        result["slot_remove"]["written_sha256"] = sha256_file(sq_live)
        fm_nav_run.call("navigate", {"entry": "Portal", "timeoutMs": 12000}, 20.0)
        fm_nav_run.wait_panel("PortalScreen", 10)
        time.sleep(0.5)
        fm_nav_run.call("navigate", {"entry": "Squad", "timeoutMs": 12000}, 20.0)
        fm_nav_run.wait_panel("SquadScreen", 10)
        time.sleep(0.6)
        result["slot_remove"]["grid_read"] = fm_nav_run.call("grid-read", {"composition": "SquadComposition-Large"}, 20.0)
        result["slot_remove"]["tree"] = fs1_sweep.extract_grid_hosts("SquadScreen")
        result["slot_remove"]["screenshot"] = fm_nav_run.call("screenshot", {"file": f"bnd2-{stamp}-slot-remove"}, 20.0)

        # 3. Restore SquadComposition-Large
        shutil.copyfile(sq_orig, sq_live)
        result["squad_restored_sha256"] = sha256_file(sq_live)
        assert result["squad_restored_sha256"] == orig_hash, "SquadComposition-Large restore mismatch!"

        # 4. Out-of-sample sweep
        seen_oos = {}

        def record_visible(route_label: str):
            time.sleep(0.45)
            lo = fm_nav_run.call("list-open", {}, 20.0)
            step_comps = []
            tree_cache = {}
            for pinfo in (lo.get("panels") or []):
                pname = pinfo.get("panel") or ""
                for g in (pinfo.get("grids") or []):
                    cname = g.get("composition") or ""
                    if not cname or cname in fs1_comps:
                        continue
                    step_comps.append(cname)
                    if cname in seen_oos:
                        continue
                    gr = fm_nav_run.call("grid-read", {"composition": cname}, 20.0)
                    matches = gr.get("matches") or gr.get("grids") or []
                    if not matches:
                        continue
                    g_panel = matches[0].get("panel") or pname
                    if g_panel not in tree_cache:
                        tree_cache[g_panel] = fs1_sweep.extract_grid_hosts(g_panel)
                    shot = fm_nav_run.call("screenshot", {"file": f"bnd2-{stamp}-oos-{len(seen_oos)+1:02d}-{cname[:32]}"}, 20.0)
                    seen_oos[cname] = {
                        "route": route_label,
                        "panel": g_panel,
                        "grid": matches[0],
                        "tree": tree_cache[g_panel],
                        "screenshot": shot,
                    }
            result["oos_steps"].append({"route": route_label, "oos_comps_visible": step_comps})
            print(f"[OOS] {route_label:46s} -> visible_oos={step_comps} (total={len(seen_oos)})", flush=True)

        # 4a. open-subtab StaffResponsibilitiesCard (club_oid=907)
        try:
            fm_nav_run.call("open-subtab", {
                "m_id": 3128627712,
                "guid": "5cb9ef71c6606fd488afd48f21597843",
                "objectUniqueID": 907,
                "allowNone": False,
            }, 20.0)
            record_visible("open-subtab:StaffResponsibilitiesCard")
        except Exception as ex:
            result["oos_steps"].append({"route": "open-subtab:StaffResponsibilitiesCard", "error": str(ex)})

        # 4b. Proven navigate entries from nav-policy.json
        nav_entries = [
            "TacticalPlannerTool/Set Pieces",
            "TacticalPlannerTool/Penalties",
            "TacticalPlannerTool/Opposition",
            "TacticalPlannerTool/Tactics Feedback",
            "TacticalPlannerTool/Data Hub",
            "SquadScreen/Borussia Dortmund U19",
            "SquadScreen/Borussia Dortmund II",
            "SquadScreen/Dynamics",
            "SquadScreen/Loans",
            "SquadScreen/Youth Setup",
            "PortalScreen/Messages",
            "PortalScreen/Calendar",
            "PortalScreen/News",
            "PortalScreen/Competitions",
            "PortalScreen/Career",
            "PlayerSearchReport/Scouting",
            "PlayerSearchReport/Planner",
            "PlayerSearchReport/TransferRoom",
            "PlayerSearchReport/Transfers",
            "PlayerSearchReport/Shortlists",
            "PlayerSearchReport/Staff Recruitment",
            "TacticalEffectivenessCard/Individual Training",
            "TacticalEffectivenessCard/Mentoring",
            "TacticalEffectivenessCard/Training Intensity",
            "TacticalEffectivenessCard/Coach Assignments",
            "TacticalEffectivenessCard/Medical Centre",
            "ClubProfileCard/Club Profile",
            "ClubProfileCard/Club Vision",
            "ClubProfileCard/Supporters",
            "ClubProfileCard/Staff",
            "ClubProfileCard/Responsibilities",
            "ClubProfileCard/Finances",
            "ClubProfileCard/Club History",
        ]
        for entry in nav_entries:
            try:
                fm_nav_run.call("navigate", {"entry": entry, "timeoutMs": 12000}, 20.0)
                record_visible(f"navigate:{entry}")
            except Exception as ex:
                result["oos_steps"].append({"route": f"navigate:{entry}", "error": str(ex)})
                print(f"[OOS] navigate:{entry} ERROR: {ex}", flush=True)

        # 4c. PlayerReport (Waldemar Anton) via invoke-text-link + profile-tab
        try:
            fm_nav_run.call("navigate", {"entry": "Squad", "timeoutMs": 12000}, 20.0)
            fm_nav_run.wait_panel("SquadScreen", 10)
            time.sleep(0.5)
            fm_nav_run.call("invoke-text-link", {"panel": "SquadScreen", "element": "primary-text", "text": "Waldemar Anton", "linkId": 0}, 20.0)
            fm_nav_run.wait_panel("PlayerReport", 8)
            record_visible("invoke-text-link:Waldemar Anton")

            for pt in [
                "PlayerReport/Performance",
                "PlayerReport/Contract",
                "PlayerReport/Transfer",
                "PlayerReport/Career",
                "PlayerReport/Comparison",
                "PlayerReport/Development",
                "PlayerReport/Personal",
            ]:
                try:
                    fm_nav_run.call("profile-tab", {"id": pt}, 20.0)
                    record_visible(f"profile-tab:{pt}")
                except Exception as ex:
                    result["oos_steps"].append({"route": f"profile-tab:{pt}", "error": str(ex)})
        except Exception as ex:
            result["oos_steps"].append({"route": "player_waldemar_anton", "error": str(ex)})

        result["oos_measurements"] = seen_oos
    finally:
        # Always restore SquadComposition-Large before quitting
        if sha256_file(sq_live) != orig_hash:
            shutil.copyfile(sq_orig, sq_live)
        fm_nav_run.quit_cleanly()

    # Postflight
    inv_pre = json.loads((out_dir / "inventory-pre.json").read_text(encoding="utf-8"))
    subprocess.run([sys.executable, str(INV_SCRIPT), str(out_dir / "inventory-post.json"), "bnd2-post"], check=True)
    inv_post = json.loads((out_dir / "inventory-post.json").read_text(encoding="utf-8"))
    inv_diffs = fs1_sweep.inventory_diff(inv_pre, inv_post)

    fm_safety.post(out_dir / "safety-pre.json", out_dir / "safety-post.json")
    safety_post = json.loads((out_dir / "safety-post.json").read_text(encoding="utf-8"))
    cfg_ok = fm_safety.cfg_guard()

    result["postflight"] = {
        "cfg_guard": cfg_ok,
        "inventory_diffs": inv_diffs,
        "custom_after": cgc_snapshot(),
        "safety_post": safety_post,
        "oos_count": len(result["oos_measurements"]),
    }
    res_path = out_dir / "results.json"
    res_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"DONE: {res_path} | oos_count={len(result['oos_measurements'])} | inv_diffs={inv_diffs} | cfg_guard={cfg_ok}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
