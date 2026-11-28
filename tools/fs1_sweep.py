"""FS1 fullscreen 2560x1440 Small measurement sweep across globalnavigation + Waldemar Anton subtabs."""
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

import fm_nav_run  # noqa: E402
import fm_safety  # noqa: E402

PLAN_PATH = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\fs1-sweep-plan.json")
OUT_ROOT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\fs1-sweep")
INV_SCRIPT = ROOT / "docs" / "rea" / "evidence" / "stage-3e" / "inventory.py"
CGC_DIR = Path(os.environ.get("USERPROFILE", r"%USERPROFILE%")) / "AppData" / "LocalLow" / "Sports Interactive" / "Football Manager 27" / "CustomGridCompositions"
PLAYER_LOG = Path(os.environ.get("USERPROFILE", r"%USERPROFILE%")) / "AppData" / "LocalLow" / "Sports Interactive" / "Football Manager 27" / "Player.log"
SCREENS_DIR = Path(r"the Crimson workspace\workspace\notes\ui-dumps\screens")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cgc_snapshot() -> dict:
    if not CGC_DIR.is_dir():
        return {}
    return {p.name: sha256_file(p) for p in sorted(CGC_DIR.iterdir()) if p.is_file()}


def run_inventory(out_json: Path, label: str) -> dict:
    subprocess.run([sys.executable, str(INV_SCRIPT), str(out_json), label], check=True, capture_output=True, text=True)
    return json.loads(out_json.read_text(encoding="utf-8"))


def inventory_diff(a: dict, b: dict) -> list:
    diffs = []
    if a.get("aa_files") != b.get("aa_files"):
        diffs.append(f"aa_files: {a.get('aa_files')} != {b.get('aa_files')}")
    for k in sorted(set(a.get("control") or {}) | set(b.get("control") or {})):
        sa = (a.get("control") or {}).get(k, {}).get("sha256")
        sb = (b.get("control") or {}).get(k, {}).get("sha256")
        if sa != sb:
            diffs.append(f"control {k}: {sa} != {sb}")
    ia, ib = a.get("aa_inventory") or {}, b.get("aa_inventory") or {}
    for k in sorted(set(ia) | set(ib)):
        if (ia.get(k) or {}).get("sha256") != (ib.get(k) or {}).get("sha256"):
            diffs.append(f"aa {k}")
    return diffs


def extract_grid_hosts(panel_id: str) -> dict:
    """Measure GridLayoutElementContent and BindableVariableSizedGridElement host rects on `panel_id`."""
    try:
        tree = fm_nav_run.call("panel_tree", {"id": panel_id, "maxNodes": 20000, "maxMs": 2500}, 15.0)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}", "content_rects": [], "hosts": []}
    content_rects = []
    hosts = []
    for n in (tree.get("nodes") or []):
        name = n.get("name") or ""
        typ = n.get("type") or ""
        classes = n.get("classes") or []
        rect = n.get("rect")
        vis = n.get("visible")
        if name == "GridLayoutElementContent" or typ == "ScalableBindableGridLayoutElement":
            content_rects.append({"name": name, "type": typ, "rect": rect, "visible": vis, "path": n.get("path"), "depth": n.get("depth")})
        elif typ == "BindableVariableSizedGridElement" or ("si-tile" in classes and name):
            hosts.append({"element_id": name, "type": typ, "rect": rect, "visible": vis, "path": n.get("path"), "depth": n.get("depth")})
    return {
        "panel_rect": tree.get("rect"),
        "partial": tree.get("partial"),
        "content_rects": content_rects,
        "hosts": hosts,
    }


def main() -> int:
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out_dir = OUT_ROOT / stamp
    out_dir.mkdir(parents=True, exist_ok=True)
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))

    result = {
        "stamp": stamp,
        "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "custom_before": cgc_snapshot(),
        "mode_check": None,
        "player_log_new_lines": [],
        "squad_baseline": None,
        "contexts": {},
        "results": [],
        "timeouts": 0,
        "opened_count": 0,
        "total_targets": 0,
        "compositions_read": {},
        "panel_measurements": {},
        "screenshots": [],
        "postflight": {},
    }

    fm_safety.cfg_guard()
    inv_pre = run_inventory(out_dir / "inventory-pre.json", "fs1-pre")
    fm_safety.pre(out_dir / "safety-pre.json")
    log_offset = PLAYER_LOG.stat().st_size if PLAYER_LOG.is_file() else 0

    proc, status, saves_before, save_restored, ready = fm_nav_run.launch()
    result["launch_status"] = status
    result["ready_panels"] = ready
    result["save_restored"] = save_restored

    try:
        # Check C: real display mode from plugin + Player.log BEFORE loading or measuring
        mode = fm_nav_run.check_live_mode(expected_w=2560, expected_h=1440, require_fullscreen=True)
        result["mode_check"] = mode
        if PLAYER_LOG.is_file():
            raw = PLAYER_LOG.read_bytes()[log_offset:].decode("utf-8", errors="replace")
            interesting = [
                ln.strip() for ln in raw.splitlines()
                if any(k in ln.lower() for k in ("display", "fullscreen", "screen=", "resolution", "render"))
            ]
            result["player_log_new_lines"] = interesting[:40]

        # Check B: load Dortmund by explicit name
        load_res = fm_nav_run.load_career(target_text="SQUAD", save_name="Manager - Borussia Dortmund")
        result["load"] = load_res
        result["after_load_panels"] = fm_nav_run.wait_career()

        # Check Portal/CompetitionFixturesTool initial context ID right after load
        try:
            comp_ids = fm_nav_run.call("current-ids", {}, 15.0)
            result["contexts"]["portal_initial"] = comp_ids
        except Exception as e:
            result["contexts"]["portal_initial_error"] = f"{type(e).__name__}: {e}"

        # Step 4.1: Measure fullscreen content rect on Squad
        fm_nav_run.call("navigate", {"entry": "Squad", "timeoutMs": 15000}, 20.0)
        fm_nav_run.wait_panel("SquadScreen", 8)
        time.sleep(0.5)
        sq_open = fm_nav_run.call("list-open", {}, 20.0)
        sq_grid = fm_nav_run.call("grid-read", {"panel": "SquadScreen"}, 20.0)
        sq_hosts = extract_grid_hosts("SquadScreen")
        sq_shot = fm_nav_run.call("screenshot", {"file": f"fs1-{stamp}-SquadScreen-baseline"}, 20.0)
        result["squad_baseline"] = {
            "list_open": sq_open,
            "grid_read": sq_grid,
            "tree_measure": sq_hosts,
            "screenshot": sq_shot,
        }
        for g in (sq_grid.get("grids") or []):
            comp_name = ((g.get("composition") or {}).get("name")) or ""
            if comp_name:
                result["compositions_read"][comp_name] = g
                result["panel_measurements"][comp_name] = {"panel": "SquadScreen", "grid": g, "tree": sq_hosts}

        # Resolve live context IDs
        squad_ids = fm_nav_run.call("current-ids", {}, 15.0)
        squad_oid = squad_ids.get("m_currentSecondaryTabObjectUniqueID")
        result["contexts"]["squad"] = squad_ids

        fm_nav_run.call("navigate", {"entry": "Club", "timeoutMs": 15000}, 20.0)
        fm_nav_run.wait_panel("ClubScreen", 8)
        time.sleep(0.5)
        club_ids = fm_nav_run.call("current-ids", {}, 15.0)
        result["contexts"]["club"] = club_ids

        # Navigate back to Portal and try opening Bundesliga / CompetitionSite if available
        comp_oid = None
        init_comp = result["contexts"].get("portal_initial") or {}
        if init_comp.get("objectUniqueIDValid") and init_comp.get("m_currentSecondaryTabObjectUniqueID") not in (None, -1, 907):
            comp_oid = init_comp["m_currentSecondaryTabObjectUniqueID"]

        # Build grouped execution list
        none_items = [r for r in plan["globalnav_items"] if not r.get("skip") and r["context"] == "none"]
        club_items = [r for r in plan["globalnav_items"] if not r.get("skip") and r["context"] == "club"]
        comp_items = [r for r in plan["globalnav_items"] if not r.get("skip") and r["context"] == "competition"]
        player_items = [r for r in (plan["player_profile_items"] + [x for x in plan["globalnav_items"] if x["context"] == "player"]) if not r.get("skip")]

        targets = []
        for r in none_items:
            targets.append(("none", -1, True, r))
        for r in club_items:
            oid = 907 if "club" in (r.get("oid_path") or "").lower() else (squad_oid if squad_oid and squad_oid != -1 else 907)
            targets.append(("club", oid, False, r))
        for r in comp_items:
            oid = comp_oid if (comp_oid and comp_oid != -1) else (907 if "club" in (r.get("oid_path") or "").lower() else (squad_oid if squad_oid and squad_oid != -1 else -1))
            targets.append(("competition", oid, oid == -1, r))
        for r in player_items:
            targets.append(("player", None, False, r))

        result["total_targets"] = len(targets)

        player_oid = None
        entered_player = False

        for idx, (ctx, oid, allow_none, item) in enumerate(targets, 1):
            mid = item["m_id"]
            guid = item.get("guid") or ""
            panel = item.get("panel") or str(mid)
            rec = {
                "index": idx,
                "context": ctx,
                "m_id": mid,
                "guid": guid,
                "panel": panel,
                "label": item.get("label"),
                "list": item.get("list"),
                "opened": False,
                "timeout": False,
                "grids": [],
                "tree_measure": None,
                "screenshot": None,
                "error": None,
            }
            t_panel = time.time()
            try:
                if ctx == "player" and not entered_player:
                    entered_player = True
                    fm_nav_run.call("navigate", {"entry": "Squad", "timeoutMs": 12000}, 20.0)
                    fm_nav_run.wait_panel("SquadScreen", 8)
                    time.sleep(0.5)
                    try:
                        link_res = fm_nav_run.call(
                            "invoke-text-link",
                            {"panel": "SquadScreen", "element": "primary-text", "text": "Waldemar Anton", "linkId": 0},
                            20.0,
                        )
                        try:
                            fm_nav_run.wait_panel("PlayerReport", 6)
                        except Exception:
                            pass
                        time.sleep(0.5)
                        pids = fm_nav_run.call("current-ids", {}, 15.0)
                        player_oid = pids.get("m_currentSecondaryTabObjectUniqueID")
                        result["contexts"]["player_waldemar_anton"] = {"link": link_res, "current_ids": pids}
                    except Exception as pe:
                        result["contexts"]["player_waldemar_anton_error"] = f"{type(pe).__name__}: {pe}"
                if ctx == "player":
                    oid = player_oid

                if oid is None:
                    rec["error"] = "no valid player objectUniqueID from Waldemar Anton route"
                    result["results"].append(rec)
                    continue

                open_params = {"m_id": mid, "objectUniqueID": oid, "guid": guid, "allowNone": allow_none}
                open_res = fm_nav_run.call("open-subtab", open_params, 20.0)
                rec["open_res"] = open_res
                time.sleep(0.35)
                lo = fm_nav_run.call("list-open", {}, 20.0)
                rec["list_open"] = lo

                ap = (open_res or {}).get("activePanel") or panel
                tree_m = extract_grid_hosts(ap)
                rec["tree_measure"] = tree_m

                # Read every composition visible via grid-read (including nested ones reported by list-open)
                comps = []
                for pinfo in (lo.get("panels") or []):
                    for g in (pinfo.get("grids") or []):
                        cname = g.get("composition")
                        if cname and cname not in comps:
                            comps.append(cname)
                seen_grids = []
                tree_cache = {ap: tree_m}
                if comps:
                    for cname in comps:
                        if cname in result["compositions_read"]:
                            continue
                        gr = fm_nav_run.call("grid-read", {"composition": cname}, 20.0)
                        for gg in (gr.get("matches") or gr.get("grids") or []):
                            seen_grids.append(gg)
                            gn = ((gg.get("composition") or {}).get("name")) or cname
                            g_panel = gg.get("panel") or ap
                            if g_panel not in tree_cache:
                                tree_cache[g_panel] = extract_grid_hosts(g_panel)
                            pm_tree = tree_cache[g_panel]
                            if gn not in result["compositions_read"]:
                                result["compositions_read"][gn] = gg
                                result["panel_measurements"][gn] = {"panel": g_panel, "grid": gg, "tree": pm_tree}
                else:
                    gr = fm_nav_run.call("grid-read", {"panel": ap}, 20.0)
                    for gg in (gr.get("grids") or gr.get("matches") or []):
                        seen_grids.append(gg)
                        gn = ((gg.get("composition") or {}).get("name")) or ""
                        if gn and gn not in result["compositions_read"]:
                            result["compositions_read"][gn] = gg
                            result["panel_measurements"][gn] = {"panel": ap, "grid": gg, "tree": tree_m}

                rec["grids"] = seen_grids
                shot_name = f"fs1-{stamp}-{idx:03d}-{mid}-{panel}"[:120]
                sh = fm_nav_run.call("screenshot", {"file": shot_name}, 20.0)
                rec["screenshot"] = sh
                if isinstance(sh, dict) and sh.get("file"):
                    result["screenshots"].append(sh["file"])
                rec["opened"] = True
                result["opened_count"] += 1
            except Exception as exc:
                msg = f"{type(exc).__name__}: {exc}"
                rec["error"] = msg[:400]
                if "timeout" in msg.lower() or (time.time() - t_panel) >= 19.5:
                    rec["timeout"] = True
                    result["timeouts"] += 1
            result["results"].append(rec)
            if idx % 20 == 0:
                (out_dir / "sweep-partial.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")

    finally:
        clean, secs, leftover, stage, restored_after = fm_nav_run.quit_cleanly()
        result["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage, "restored_after": restored_after}
        fm_safety.post(out_dir / "safety-pre.json", out_dir / "safety-after.json", restore=True)
        inv_post = run_inventory(out_dir / "inventory-post.json", "fs1-post")
        inv_diffs = inventory_diff(inv_pre, inv_post)
        custom_after = cgc_snapshot()
        cfg_ok = True
        cfg_err = None
        try:
            fm_safety.cfg_guard()
        except SystemExit as ce:
            cfg_ok = False
            cfg_err = str(ce)
        fs1_shots_dir = SCREENS_DIR / "fs1"
        fs1_shots_dir.mkdir(parents=True, exist_ok=True)
        moved = []
        for sf in list(SCREENS_DIR.glob(f"fs1-{stamp}-*.png")):
            dest = fs1_shots_dir / sf.name
            shutil.move(str(sf), str(dest))
            moved.append(str(dest))
        result["screenshots_folder"] = str(fs1_shots_dir)
        result["screenshots_moved"] = moved
        result["custom_after"] = custom_after
        result["postflight"] = {
            "inventory_diffs": inv_diffs,
            "aa_files": inv_post.get("aa_files"),
            "controls": len(inv_post.get("control") or {}),
            "cfg_guard_pass": cfg_ok,
            "cfg_guard_error": cfg_err,
            "custom_unchanged": custom_after == result["custom_before"],
        }
        (out_dir / "sweep-results.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
        print("FS1 SWEEP DONE:", out_dir / "sweep-results.json")
        print("opened:", result["opened_count"], "/", result["total_targets"],
              "timeouts:", result["timeouts"],
              "compositions:", len(result["compositions_read"]),
              "cfg_guard:", cfg_ok, cfg_err,
              "inv_diffs:", inv_diffs)
    return 0 if result["mode_check"] and not result["postflight"]["inventory_diffs"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
