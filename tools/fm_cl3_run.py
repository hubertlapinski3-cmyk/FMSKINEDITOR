"""CL3 part B: game tests of the custom-layout writer. The game stays STOCK; the only writes are in CustomGridCompositions (backed up first, restored and verified after).
  predict B1|B2 <out.txt>          write the prediction before a launch
  B1 <run dir> <evidence json>     a GENERATED file for a screen with none: SquadComposition-Large from the bundle with Atmosphere 4x2 -> 4x4, max 4x4 (the test C edit)
  B2 <run dir> <evidence json>     a tile swap BY NAME in the profile file: cell 1 TacticalEffectiveness -> the bundle's Happiness cell (names only, instance ids 0)
Do not touch the mouse during a run (nothing is clicked).
"""
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import fm_cl_run as cr  # noqa: E402  (launch_and_measure for the profile, constants)
import fm_m1_run as m1  # noqa: E402
import fm_main_screens as ms  # noqa: E402
import fm_nav_run as nr  # noqa: E402
import fm_profile_tabs as pt  # noqa: E402
import fm_quit_only as q  # noqa: E402
import fm_safety  # noqa: E402
from skin_editor import config, custom_layouts as cl  # noqa: E402
from skin_editor.render import preview  # noqa: E402

PLUGIN_SHA, PLUGIN_VERSION = cr.PLUGIN_SHA, cr.PLUGIN_VERSION
FOLDER, BACKUPS = cl.folder(), cr.BACKUPS
SETC = next(iter(sorted(Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117").glob("set-C-*")))) / "StandaloneWindows64"
TILES = "ui-tileslayouts_assets_all.bundle"
SQUAD, PROFILE = "SquadComposition-Large", "PlayerReportOverviewComposition-Large"
TEST_C_TREE = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\stage-5i\test-c\tree-SquadScreen-test-c.json")
TOL = 1.5


def hosts_of(tree):
    return [h for g in pt.measure_grids(tree) for h in g["hosts"]]


def table(hosts):
    return "\n".join("%-30s col %5s row %6s  rect %s" % (h["element_id"], h["col"], h["row"], [round(v, 1) for v in h["rect"]])
                     for h in sorted(hosts, key=lambda h: (h["row"], h["col"], h["element_id"])))


def predict(which, out):
    if which == "B1":
        hosts = hosts_of(json.loads(TEST_C_TREE.read_text(encoding="utf-8")))
        text = ["CL3 B1 prediction (written before the launch). A GENERATED custom file for SquadComposition-Large (no file exists there today), made from the bundle composition with one edit: "
                "Atmosphere location 4x2 -> 4x4 and max 4x4, the same edit as test C. Game stock. Rects in UI units.", "",
                "Prediction (from test C, measured 2026-11-20 on the same edit): Atmosphere at 2160.2, 753.9, 311.5 x 311.5; Tactics, Training, HumanActionsControlPanelBlock and FirstTeamOverview unchanged; "
                "the bottom optional slots as in test C: SquadHierachy row 12, MedicalCentre row 14, Loans hidden (design bottom 12). Every host:", table(hosts), "",
                "Outcomes: 'generated file loaded' if the prediction holds within 1.5 px; 'ignored' if the stock layout shows (Atmosphere 311.5 x 147.5, Loans visible); 'other' for anything else.", ""]
    else:
        dump = json.loads(cr.DUMP.read_text(encoding="utf-8-sig"))
        o = preview.profile_hosts(dump, show_tactical_effectiveness=False)
        rows = "\n".join("%-26s col %2d row %2d  rect %s" % (h["cell_element_id"], h["col"], h["row"], [round(v, 1) for v in h["rect"]])
                         for h in sorted(o["hosts"], key=lambda h: (h["row"], h["col"])))
        text = ["CL3 B2 prediction (written before the launch). In the live profile file PlayerReportOverviewComposition-Large, cell 1 (TacticalEffectiveness) is replaced by the bundle's Happiness cell "
                "BY NAME ONLY (element id Happiness, name key Happiness, instance ids 0, the bundle's configuration and asset GUID). Game stock. Rects in UI units.", "",
                "Prediction: Happiness is in the first bottom slot and its title text reads 'HAPPINESS'; the layout is otherwise the stock one (columns 0, 4, 8, 12, 16, 24):", o["content_rect"].__repr__(), rows, "",
                "Outcomes: 'swap by name works' if 'HAPPINESS' shows in the first slot; 'ignored' if 'TACTICAL EFFECTIVENESS' still shows; 'broken' if the slot is empty or Player.log has errors about the file.", ""]
    Path(out).write_text("\n".join(text), encoding="utf-8")
    print("\n".join(text))


def player_log_lines():
    p = Path(os.environ["USERPROFILE"]) / "AppData" / "LocalLow" / "Sports Interactive" / "Football Manager 27" / "Player.log"
    if not p.is_file():
        return []
    pat = re.compile(r"CustomGrid|PlayerReportOverview|SquadComposition|JsonUtility|Exception|NullReference|custom layout|custom composition", re.I)
    return [l.strip()[:300] for l in p.read_text(encoding="utf-8", errors="replace").splitlines() if pat.search(l)][:25]


def squad_launch(out, rec):
    fm_safety.pre(out / "safety-pre.json")
    proc, status, before, restored, ready = nr.launch()
    rec["plugin"] = (status or {}).get("plugin")
    try:
        if rec["plugin"] != PLUGIN_VERSION:
            raise SystemExit("plugin %r, required %s" % (rec["plugin"], PLUGIN_VERSION))
        rec["client"] = nr.ensure_client(2560, 1440)
        load = nr.load_career("SQUAD")
        rec["jack_wicked"] = "Manager" in json.dumps(load, default=str)
        if not rec["jack_wicked"]:
            raise SystemExit("Manager not confirmed")
        nr.call("navigate", {"entry": "Squad", "timeoutMs": 12000}, 30.0)
        if not nr.wait_panel("SquadScreen", 15):
            raise SystemExit("SquadScreen did not open")
        time.sleep(4.0)
        rec["panels_after_settle"] = ms.settle(nr.call)
        rec["grid_read_before"] = nr.call("grid-read", {"panel": "SquadScreen"}, 40.0)
        (out / "grid-read-squad.json").write_text(json.dumps(rec["grid_read_before"], indent=1), encoding="utf-8")
        for attempt in range(3):
            cap = ms.capture(nr.call, out / "squad", "cl3 squad")
            tree = json.loads((out / "squad" / "tree-SquadScreen.json").read_text(encoding="utf-8"))
            hosts = hosts_of(tree)
            if not (cap.get("trees") or {}).get("SquadScreen", {}).get("partial") and len(hosts) >= 5:
                break
            time.sleep(3.0)
        rec["capture"], rec["hosts"] = cap, hosts
        grids = pt.measure_grids(tree)
        rec["grid"] = {"content_rect": grids[0]["content_rect"], "grid": grids[0]["grid"]} if grids else None
    finally:
        clean, secs, leftover, stage, restored_after = nr.quit_cleanly()
        rec["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage, "steps": nr.LAST_QUIT_STEPS}
        time.sleep(2.0)
        rec["bepinex_step_lines"] = q.bepinex_step_lines()


def compare_by_id(measured, predicted):
    pm = {h["element_id"]: h for h in predicted}
    mm = {h["element_id"]: h for h in measured}
    rows = [{"host": k, "delta_px": round(max(abs(a - b) for a, b in zip(mm[k]["rect"], pm[k]["rect"])), 2)} for k in sorted(set(pm) & set(mm))]
    return {"pass": set(pm) == set(mm) and all(r["delta_px"] <= TOL for r in rows), "only_measured": sorted(set(mm) - set(pm)), "only_predicted": sorted(set(pm) - set(mm)), "hosts": rows}


def slot_text(tree_path):
    t = json.loads(Path(tree_path).read_text(encoding="utf-8"))
    texts = [n["text"].strip() for n in t["nodes"] if 20 <= (n.get("rect") or [0, 0, 0, 0])[0] <= 345 and 1100 <= (n.get("rect") or [0, 0, 0, 0])[1] <= 1340
             and n.get("name") == "title-text" and n.get("text")]
    return texts


def main(which, out_dir, evidence):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rec = {"part": which, "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    cfg = config.load()
    plugin = Path(cfg["game_dir"]) / "BepInEx" / "plugins" / "FM27Inspector" / "FM27Inspector.dll"
    rec["step1"] = {"plugin_dll_sha256": m1.sha(plugin), "cfg_guard": bool(fm_safety.cfg_guard()), "live_bundle_is_stock": m1.sha(m1.live_bundle()) == m1.STOCK_SHA, "game_running": nr.game_pids()}
    s1 = rec["step1"]
    if s1["plugin_dll_sha256"] != PLUGIN_SHA or not s1["live_bundle_is_stock"] or s1["game_running"]:
        rec["stopped"] = "a Step 1 check failed"
        Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        raise SystemExit("Step 1 failed: %s" % json.dumps(s1))
    baseline = m1.inventory(out / "inventory-baseline.json", "cl3 %s baseline" % which)
    rec["baseline"] = {"aa_files": baseline["aa_files"], "controls": len(baseline["control"])}
    bk, hashes = cl.backup(FOLDER, BACKUPS)
    rec["backup"] = {"path": str(bk), "sha256": hashes}
    try:
        if which == "B1":
            tt, objs = cl.load_composition(SETC / TILES, SQUAD)
            obj = cl.generate(tt, objs)
            at = next(c for c in obj["m_gridComponents"] if c["m_elementID"] == "Atmosphere")
            assert (at["m_location"]["x"], at["m_location"]["y"], at["m_location"]["width"], at["m_location"]["height"]) == (16, 8, 4, 2), at["m_location"]
            cl.set_location(obj, "Atmosphere", 16, 8, 4, 4)
            cl.set_max_size(obj, "Atmosphere", 4, 4)
            assert not (FOLDER / SQUAD).exists()
            cl.write(FOLDER / SQUAD, obj)
            rec["file_written"] = {"name": SQUAD, "size": (FOLDER / SQUAD).stat().st_size, "sha256": cl.sha256(FOLDER / SQUAD)}
            squad_launch(out, rec)
        else:
            tt, objs = cl.load_composition(SETC / TILES, PROFILE)
            happiness = next(c for c in cl.generate(tt, objs)["m_gridComponents"] if c["m_elementID"] == "Happiness")
            real = cl.read(FOLDER / PROFILE)
            new = json.loads(json.dumps(real), object_pairs_hook=type(real))
            cl.swap_cell(new, "TacticalEffectiveness", happiness)
            old_bytes = (FOLDER / PROFILE).read_bytes()
            cl.write(FOLDER / PROFILE, new)
            new_bytes = (FOLDER / PROFILE).read_bytes()
            changed = [i for i in range(min(len(old_bytes), len(new_bytes))) if old_bytes[i] != new_bytes[i]]
            from tests.test_custom_layouts import paths
            rec["byte_diff"] = {"size": [len(old_bytes), len(new_bytes)], "changed_bytes_in_equal_prefix": len(changed), "first_offset": changed[0] if changed else None,
                                "changed_json_paths": paths(new, real), "sha256_before": hashes[PROFILE], "sha256_after": cl.sha256(FOLDER / PROFILE),
                                "swapped_in": {"element_id": happiness["m_elementID"], "keys": happiness["m_configDescriptionKeys"], "asset_guid": happiness["m_gridElementConfigs"][0]["AssetRef"]["m_AssetGUID"]}}
            cr.launch_and_measure(out, rec)
            rec["slot_text"] = slot_text(out / "profile" / "tree-PlayerReport.json")
    finally:
        rec["folder_after_launch_before_restore"] = cl.snapshot(FOLDER)
        rec["player_log_lines"] = player_log_lines()
        rec["restore"] = cl.restore(FOLDER, bk, hashes)
        post = m1.inventory(out / "inventory-post.json", "cl3 %s after" % which)
        rec["inventory_diff"] = m1.inv_diff(baseline, post)
        rec["inventory_after"] = {"aa_files": post["aa_files"]}
        try:
            r = fm_safety.post(out / "safety-pre.json", out / "safety-after.json")
            rec["safety"] = {"returncode": r.returncode, "stdout_tail": r.stdout[-1500:]}
        except Exception as e:
            rec["safety"] = {"error": "%s: %s" % (type(e).__name__, str(e)[:600])}
        Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    if which == "B1":
        pred = hosts_of(json.loads(TEST_C_TREE.read_text(encoding="utf-8")))
        stock = hosts_of(json.loads(Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\cl\run-c\profile\tree-SquadScreen.json").read_text(encoding="utf-8")))
        rec["compare"] = {"prediction": compare_by_id(rec.get("hosts") or [], pred), "stock": compare_by_id(rec.get("hosts") or [], stock)}
        rec["outcome"] = ("generated file loaded" if rec["compare"]["prediction"]["pass"] else "ignored" if rec["compare"]["stock"]["pass"] else "other")
    else:
        texts = rec.get("slot_text") or []
        grid = rec.get("grid") or {}
        rec["valid"] = bool(grid) and tuple((grid.get("grid") or {}).values()) == (30, 13)
        rec["outcome"] = ("swap by name works" if "HAPPINESS" in texts else "ignored" if "TACTICAL EFFECTIVENESS" in texts else "broken")
        if rec["valid"]:
            dump = json.loads(cr.DUMP.read_text(encoding="utf-8-sig"))
            pred = cr.predictions("C", dump)["C"]
            rec["compare"] = {"stock_columns": m1.compare(rec["hosts"], pred)}
        rec["game_view"] = {k: m1.game_view(rec.get("grid_read_" + k)) for k in ("before", "after")}
    Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: rec.get(k) for k in ("step1", "backup", "file_written", "byte_diff", "grid", "slot_text", "outcome", "player_log_lines", "restore", "inventory_diff", "safety")},
                     indent=1, default=str)[:6000])


if __name__ == "__main__":
    if sys.argv[1] == "predict":
        predict(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1], sys.argv[2], sys.argv[3])
