"""BND2 Launch 2: Out-of-sample sweep across parent-scoped navigate tabs, open-subtab (with guid), and PlayerReport profile-tab/profile-subpage."""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import fm_nav_run  # noqa: E402
import fm_safety  # noqa: E402
import fs1_sweep  # noqa: E402

CGC_DIR = Path(os.environ.get("USERPROFILE", r"%USERPROFILE%")) / "AppData" / "LocalLow" / "Sports Interactive" / "Football Manager 27" / "CustomGridCompositions"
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
    out_dir = OUT_ROOT / f"{stamp}-launch2"
    out_dir.mkdir(parents=True, exist_ok=True)

    fs1_comps = {c["composition"] for c in json.loads(FS1_MEAS.read_text(encoding="utf-8")).get("compositions", [])}
    result = {
        "stamp": stamp,
        "custom_before": cgc_snapshot(),
        "oos_steps": [],
        "oos_measurements": {},
        "postflight": {},
    }

    fm_safety.cfg_guard()
    subprocess.run([sys.executable, str(INV_SCRIPT), str(out_dir / "inventory-pre.json"), "bnd2-l2-pre"], check=True)
    fm_safety.pre(out_dir / "safety-pre.json")

    proc, status, saves_before, save_restored, ready = fm_nav_run.launch()
    result["launch_status"] = status
    result["save_restored"] = save_restored

    try:
        result["mode_check"] = fm_nav_run.check_live_mode(expected_w=2560, expected_h=1440, require_fullscreen=True)
        result["load"] = fm_nav_run.load_career(target_text="SQUAD", save_name="Manager - Borussia Dortmund")
        result["after_load_panels"] = fm_nav_run.wait_career()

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
            print(f"[OOS] {route_label:48s} -> {step_comps} (total={len(seen_oos)})", flush=True)

        # 1. Parent-scoped navigate tabs from nav-policy.json
        groups = [
            ("Tactics", [
                "TacticalPlannerTool/Set Pieces",
                "TacticalPlannerTool/Penalties",
                "TacticalPlannerTool/Opposition",
                "TacticalPlannerTool/Tactics Feedback",
                "TacticalPlannerTool/Data Hub",
            ]),
            ("Squad", [
                "SquadScreen/Borussia Dortmund U19",
                "SquadScreen/Borussia Dortmund II",
                "SquadScreen/Dynamics",
                "SquadScreen/Loans",
                "SquadScreen/Youth Setup",
            ]),
            ("Portal", [
                "PortalScreen/Messages",
                "PortalScreen/Calendar",
                "PortalScreen/News",
                "PortalScreen/Competitions",
                "PortalScreen/Career",
            ]),
            ("Recruitment", [
                "PlayerSearchReport/Scouting",
                "PlayerSearchReport/Planner",
                "PlayerSearchReport/TransferRoom",
                "PlayerSearchReport/Transfers",
                "PlayerSearchReport/Shortlists",
                "PlayerSearchReport/Staff Recruitment",
            ]),
            ("Training", [
                "TacticalEffectivenessCard/Individual Training",
                "TacticalEffectivenessCard/Mentoring",
                "TacticalEffectivenessCard/Training Intensity",
                "TacticalEffectivenessCard/Coach Assignments",
                "TacticalEffectivenessCard/Medical Centre",
            ]),
            ("Club", [
                "ClubProfileCard/Club Profile",
                "ClubProfileCard/Club Vision",
                "ClubProfileCard/Supporters",
                "ClubProfileCard/Staff",
                "ClubProfileCard/Responsibilities",
                "ClubProfileCard/Finances",
                "ClubProfileCard/Club History",
            ]),
        ]
        for parent, children in groups:
            try:
                fm_nav_run.call("navigate", {"entry": parent, "timeoutMs": 12000}, 20.0)
                record_visible(f"navigate:{parent}")
            except Exception as ex:
                result["oos_steps"].append({"route": f"navigate:{parent}", "error": str(ex)})
                continue
            for child in children:
                try:
                    fm_nav_run.call("navigate", {"entry": child, "timeoutMs": 12000}, 20.0)
                    record_visible(f"navigate:{child}")
                except Exception as ex:
                    result["oos_steps"].append({"route": f"navigate:{child}", "error": str(ex)})

        # 2. open-subtab with explicit guid + club_oid=907
        for label, mid, guid in [
            ("StaffResponsibilitiesCard", 3128627712, "5cb9ef71c6606fd488afd48f21597843"),
            ("Data Hub", 2384599296, "18d422cf9dec91e4cbacb588c83d7a48"),
            ("TeamReportSite", 242408448, "b96211c5068254e4287314ac009797f1"),
            ("ClubAllStaffTool", 1204137728, "9ba550b513bf5144da547e7d87df80da"),
            ("SquadYouthSetupReport", 4045698048, "fdc4ca40b0312734b9a99317f9d351d0"),
        ]:
            try:
                fm_nav_run.call("open-subtab", {"m_id": mid, "guid": guid, "objectUniqueID": 907, "allowNone": False}, 20.0)
                record_visible(f"open-subtab:{label}")
            except Exception as ex:
                result["oos_steps"].append({"route": f"open-subtab:{label}", "error": str(ex)})

        # 3. Waldemar Anton -> profile-tab + profile-subpage dropdowns
        try:
            fm_nav_run.call("navigate", {"entry": "Squad", "timeoutMs": 12000}, 20.0)
            fm_nav_run.wait_panel("SquadScreen", 10)
            time.sleep(0.5)
            fm_nav_run.call("invoke-text-link", {"panel": "SquadScreen", "element": "primary-text", "text": "Waldemar Anton", "linkId": 0}, 20.0)
            fm_nav_run.wait_panel("PlayerReport", 8)
            record_visible("invoke-text-link:Waldemar Anton")

            try:
                fm_nav_run.call("profile-tab", {"id": "PlayerReport/Comparison"}, 20.0)
                record_visible("profile-tab:PlayerReport/Comparison")
            except Exception as ex:
                result["oos_steps"].append({"route": "profile-tab:PlayerReport/Comparison", "error": str(ex)})

            for pt in [
                "PlayerReport/Performance",
                "PlayerReport/Contract",
                "PlayerReport/Transfer",
                "PlayerReport/Career",
                "PlayerReport/Development",
                "PlayerReport/Personal",
            ]:
                try:
                    listed = fm_nav_run.call("profile-subpage", {"id": pt}, 20.0)
                    items = listed.get("items") or []
                    for it in items:
                        txt = (it.get("text") or "").strip() if isinstance(it, dict) else str(it).strip()
                        if not txt:
                            continue
                        try:
                            fm_nav_run.call("profile-subpage", {"id": pt, "text": txt}, 20.0)
                            record_visible(f"profile-subpage:{pt}:{txt}")
                        except Exception as ex2:
                            result["oos_steps"].append({"route": f"profile-subpage:{pt}:{txt}", "error": str(ex2)})
                except Exception as ex:
                    result["oos_steps"].append({"route": f"profile-subpage-list:{pt}", "error": str(ex)})
        except Exception as ex:
            result["oos_steps"].append({"route": "player_waldemar_anton", "error": str(ex)})

        result["oos_measurements"] = seen_oos
    finally:
        fm_nav_run.quit_cleanly()

    inv_pre = json.loads((out_dir / "inventory-pre.json").read_text(encoding="utf-8"))
    subprocess.run([sys.executable, str(INV_SCRIPT), str(out_dir / "inventory-post.json"), "bnd2-l2-post"], check=True)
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
    print(f"DONE L2: {res_path} | oos_count={len(result['oos_measurements'])} | inv_diffs={inv_diffs} | cfg_guard={cfg_ok}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
