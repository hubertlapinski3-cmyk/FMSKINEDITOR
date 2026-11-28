"""E2E1: the whole custom-layout chain through the app's own engine RPCs (skin_editor.api.rpc.invoke), not the research scripts; one launch, game STOCK.
  prepare <project>                 create a scratch project (layout route custom_layout), record two MoveNodes through playground.build_operation (Atmosphere y4, Training y6:
                                    the JX X1 layout), read render.preview for the Squad screen at 2560x1440 Small and save its host rectangles as the PREDICTION (commit it before `run`)
  run <project> <run dir> <evidence> build.session, customlayout.preflight and apply, one launch (load, Squad, grid-read, measure, screenshot, ForceQuitGame(0)), customlayout.rollback,
                                    customlayout.recovery_scan, then verify the folder against an INDEPENDENT backup (file list and every sha256) and compare with the prediction.
Do not touch the mouse (nothing is clicked).
"""
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import fm_cl3_run as c3  # noqa: E402  (squad_launch, compare_by_id, constants)
import fm_m1_run as m1  # noqa: E402
import fm_nav_run as nr  # noqa: E402
import fm_safety  # noqa: E402
from skin_editor import config, custom_layouts as cl  # noqa: E402
from skin_editor.api import rpc  # noqa: E402
from skin_editor.engine import Engine  # noqa: E402

SQUAD = "SquadComposition-Large"
EVID = ROOT / "docs" / "rea" / "evidence"
PRED_JSON = EVID / "e2e1-prediction.json"
PRED_TXT = EVID / "stage-5nav" / "e2e1-prediction.txt"
BACKUPS = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\custom-layouts")
TOL = 1.5


def call(e, method, **params):
    return rpc.invoke(e, method, params)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def folder_state(fold):
    return {p.name: sha(p) for p in sorted(Path(fold).iterdir()) if p.is_file()} if Path(fold).is_dir() else {}


def prepare(project):
    e = Engine()
    out = {"project": project, "steps": []}
    try:
        call(e, "project.delete", project=project)          # a leftover scratch project of an earlier try (moved to the workspace trash, not erased)
    except Exception:
        pass
    call(e, "project.create_folder", name=project, target="bundles")     # a folder project: the Playground session lives in its edits folder
    routing = call(e, "project.set_routing", project=project, layout_route="custom_layout")
    out["routing"] = {k: routing.get(k) for k in ("layout_route", "layout_route_explicit", "layout_route_default")}
    screens = call(e, "playground.screens")
    squad = next(s for s in screens["screens"] if s["name"] == SQUAD)
    cells = {c["element_id"]: c for c in squad["cells"]}
    out["stock_cells"] = {k: {x: c[x] for x in ("cell_index", "x", "y", "w", "h")} for k, c in cells.items()}

    def record(eid, y):
        c = cells[eid]
        built = call(e, "playground.build_operation", kind="MoveNode", composition=SQUAD, cell_index=c["cell_index"], geometry={"x": c["x"], "y": y, "w": c["w"], "h": c["h"]}, project=project)
        step = {"cell": eid, "y": y, "refused": built.get("refused")}
        if built.get("operation"):
            call(e, "playground.add_operation", project=project, operation=built["operation"])
            step["recorded"] = built["operation"].get("id")
        out["steps"].append(step)
        return built

    # the JX X1 layout: Atmosphere y4 (rows 4-5), Training y6 (rows 6-9). Try the two moves directly; the overlap gate compares with the cells as they stand, so a refusal is reported
    # and the exchange is made through a free row (Atmosphere to y10, Training to y6, Atmosphere to y4): the newest move of a cell supersedes the older, two effective MoveNodes remain.
    first = record("Atmosphere", 4)
    if first.get("refused"):
        record("Atmosphere", 10)
        record("Training", 6)
        record("Atmosphere", 4)
    else:
        record("Training", 6)
    sess = call(e, "playground.session", project=project)
    eff = [o for o in sess["session"]["operations"] if o.get("state") == "applied" and not o.get("superseded_by")]
    out["effective_operations"] = [{"id": o["id"], "kind": o["kind"], "cell": o["target"]["cell"]["cell_element_id"], "geometry": o["target"]["cell"]["geometry"]} for o in eff]
    pv = call(e, "render.preview", screen="SquadTileCompositionSet", width=2560, height=1440, setting="Small UI", project=project)
    out["preview"] = {"composition": pv["composition"], "grid": pv["grid"], "selection": pv["selection"]["label"],
                      "hosts": [{"element_id": h["host"]["element_id"], "geometry": h["host"]["geometry"], "rect": h["host"].get("rect"), "flags": h["host"].get("flags")} for h in pv["hosts"]]}
    PRED_JSON.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    rows = "\n".join("%-30s col %2s row %2s w %s h %s  rect %s" % (h["element_id"], h["geometry"]["x"], h["geometry"]["y"], h["geometry"]["w"], h["geometry"]["h"], h["rect"])
                     for h in sorted(out["preview"]["hosts"], key=lambda h: (h["geometry"]["y"], h["geometry"]["x"], h["element_id"])))
    text = ["E2E1 prediction (written before the launch): render.preview (the app's engine RPC) for the Squad screen at 2560x1440 Small with the scratch project's session, %s" % project,
            "Session (effective operations): " + json.dumps(out["effective_operations"]), "Steps: " + json.dumps(out["steps"]),
            "Preview: %s, grid %sx%s, %s" % (out["preview"]["composition"], out["preview"]["grid"]["cols"], out["preview"]["grid"]["rows"], out["preview"]["selection"][:120]), "", "Every host (UI units):", rows, ""]
    PRED_TXT.write_text("\n".join(text), encoding="utf-8")
    print("\n".join(text))


def run(project, out_dir, evidence):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rec = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "project": project}
    pred = json.loads(PRED_JSON.read_text(encoding="utf-8"))
    cfg = config.load()
    fold = cl.folder()
    e = Engine()
    plugin = Path(cfg["game_dir"]) / "BepInEx" / "plugins" / "FM27Inspector" / "FM27Inspector.dll"
    rec["step1"] = {"plugin_dll_sha256": m1.sha(plugin), "cfg_guard": bool(fm_safety.cfg_guard()), "live_bundle_is_stock": m1.sha(m1.live_bundle()) == m1.STOCK_SHA, "game_running": nr.game_pids()}
    s1 = rec["step1"]
    if s1["plugin_dll_sha256"] != c3.PLUGIN_SHA or not s1["live_bundle_is_stock"] or s1["game_running"]:
        rec["stopped"] = "a Step 1 check failed"
        Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        raise SystemExit("Step 1 failed: %s" % json.dumps(s1))
    baseline = m1.inventory(out / "inventory-baseline.json", "e2e1 baseline")
    rec["baseline"] = {"aa_files": baseline["aa_files"], "controls": len(baseline["control"])}
    # the INDEPENDENT backup: a plain copy and our own hashes, not the app's journal backup
    indep = BACKUPS / ("e2e1-independent-backup-" + time.strftime("%Y%m%dT%H%M%S"))
    shutil.copytree(fold, indep)
    before = folder_state(fold)
    rec["independent_backup"] = {"path": str(indep), "sha256": before}
    if folder_state(indep) != before:
        raise SystemExit("the independent backup does not match the folder")
    tx_id = None
    try:
        # ---- B2: build.session, preflight, apply (through the engine)
        rep = call(e, "build.session", project=project)
        built = Path(rep["outputs"]["built_dir"])
        files = sorted(p.name for p in (built / "custom-layouts").iterdir()) if (built / "custom-layouts").is_dir() else []
        rec["build"] = {"built_dir": str(built), "custom_layout_files": files, "bundles": rep["outputs"]["bundles"], "bundle_files_in_build_dir": sorted(p.name for p in built.glob("*.bundle")),
                        "layout_route": rep.get("layout_route"), "blocked": rep.get("blocked"), "operations": [(o["kind"], o["route"]) for o in rep["operations"]],
                        "file_sha256": {n: sha(built / "custom-layouts" / n) for n in files}, "package_custom_layouts": json.loads((built / "package.json").read_text(encoding="utf-8")).get("custom_layouts")}
        pf = call(e, "customlayout.preflight", project=project)
        rec["preflight"] = {"ready": pf["ready"], "blocked": pf["blocked"], "warnings": pf["warnings"], "required_confirmations": pf["required_confirmations"],
                            "files": [{"name": o["name"], "state": o["state"], "size": o["size"]} for o in pf["file_operations"]], "folder": pf["folder"]}
        if not pf["ready"] or pf["required_confirmations"]:
            raise SystemExit("preflight is not ready or needs a confirmation: %s" % json.dumps(rec["preflight"]))
        tx = call(e, "customlayout.apply", project=project)
        rec["apply"] = {k: tx.get(k) for k in ("tx_id", "state", "refused", "blocked")}
        tx_id = tx.get("tx_id")
        if tx.get("state") != "completed":
            raise SystemExit("apply did not complete: %s" % json.dumps(rec["apply"]))
        rec["folder_after_apply"] = folder_state(fold)
        # ---- B3: one launch
        c3.squad_launch(out, rec)
    finally:
        rec["folder_after_launch_before_rollback"] = folder_state(fold)
        # ---- B4: rollback and recovery scan through the engine
        if tx_id:
            rb = call(e, "customlayout.rollback", tx_id=tx_id)
            rec["rollback"] = {"tx_id": tx_id, "state": rb.get("state"), "exact": (rb.get("rollback") or {}).get("exact"), "conflicts": (rb.get("rollback") or {}).get("conflicts")}
        rec["recovery_scan"] = call(e, "customlayout.recovery_scan")
        after = folder_state(fold)
        rec["independent_backup_verification"] = {"before": before, "after": after, "file_list_equal": sorted(before) == sorted(after), "every_sha256_equal": before == after,
                                                  "per_file": {n: {"before": before.get(n), "after": after.get(n), "equal": before.get(n) == after.get(n)} for n in sorted(set(before) | set(after))}}
        post = m1.inventory(out / "inventory-post.json", "e2e1 after")
        rec["inventory_diff"] = m1.inv_diff(baseline, post)
        rec["inventory_after"] = {"aa_files": post["aa_files"]}
        try:
            r = fm_safety.post(out / "safety-pre.json", out / "safety-after.json")
            rec["safety"] = {"returncode": r.returncode, "stdout_tail": r.stdout[-1500:]}
        except Exception as ex:
            rec["safety"] = {"error": "%s: %s" % (type(ex).__name__, str(ex)[:600])}
        Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    predicted = [{"element_id": h["element_id"], "rect": h["rect"]} for h in pred["preview"]["hosts"]]
    rec["compare"] = c3.compare_by_id(rec.get("hosts") or [], predicted)
    rec["outcome"] = "PASS" if rec["compare"]["pass"] and rec["independent_backup_verification"]["every_sha256_equal"] else "FAIL"
    Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: rec.get(k) for k in ("step1", "independent_backup", "build", "preflight", "apply", "grid", "outcome", "rollback", "recovery_scan", "independent_backup_verification",
                                              "inventory_diff", "safety")}, indent=1, default=str)[:7000])


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare(sys.argv[2])
    else:
        run(sys.argv[2], sys.argv[3], sys.argv[4])
