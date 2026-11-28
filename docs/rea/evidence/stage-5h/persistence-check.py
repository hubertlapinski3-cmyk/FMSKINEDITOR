"""Stage 5H evidence, part 2: project persistence and rebase.

Save-as, export (zip), import and duplicate a folder Playground project, reload each, and compare the session,
its history and the preview settings. Then rebase a session authored against a set-B build onto set C and show
matched / ambiguous / unresolved separately; unresolved operations are never applied, and the build refuses
them by name. Writes persistence-check.json."""
import json
import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
ARCHIVE = Path(os.environ.get("UIDOC_ARCHIVE", r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117"))
SETC = Path(os.environ.get("UIDOC_C_AA") or (next(iter(sorted(ARCHIVE.glob("set-C-*"))), Path("missing")) / "StandaloneWindows64"))
C_DUMP = Path(os.environ.get("UIDOC_C_DUMP", r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json"))
OUT = Path(__file__).resolve().parent / "persistence-check.json"
GAME_BUILD_C = "27.1.0.2505117"
GAME_BUILD_B = "27.0.1.2503222"


class WS:
    def __init__(self, root):
        self.root = Path(root)
        for a in ("projects", "images", "exports", "build", "backups", "logs", "cache", "vanilla"):
            setattr(self, a, Path(root) / a)
            getattr(self, a).mkdir(parents=True, exist_ok=True)


def make_project(ws, name, session):
    from skin_editor import project as project_mod, projfmt, playops
    p = project_mod.new(name, GAME_BUILD_C)
    p["token_overrides"] = [{"token": "--x-test", "value": "#112233"}]
    p["scoped_rules"] = [{"sheet": "AlwaysAppliedStyleSheet", "selector": ".x-test", "props": {"color": "#ff0000"}}]
    projfmt.write(ws, p)
    folder = projfmt.folder(ws, name)
    (folder / "edits").mkdir(exist_ok=True)
    session["preview"] = {"seed": "persist", "setting": "Large UI", "width": 1440, "height": 900, "state": "normal",
                          "sim_state": {"game.IsDuringMatch": False, "game.IsFantasyDraftGame": False}}
    playops.save(folder, session)
    return folder


def snapshots(ws, name):
    from skin_editor import project as project_mod, playops, projfmt
    p = project_mod.load(ws, name)
    folder = projfmt.folder(ws, name)
    s = playops.load(folder)
    return {"project": {"name": p.get("name"), "tokens": p.get("token_overrides"), "rules": p.get("scoped_rules")},
            "session": {"operations": [o["id"] for o in s["operations"]],
                        "history": [o.get("state") for o in s["operations"]],
                        "preview": s.get("preview")}}


def main():
    from skin_editor import build5g, playops
    from skin_editor.render import compositionset
    from skin_editor.render.service import Renderer
    tmp = tempfile.TemporaryDirectory(prefix="fm27se-5h-persist-", ignore_cleanup_errors=True)
    ws = WS(tmp.name)
    dump = json.loads(C_DUMP.read_text(encoding="utf-8-sig"))
    rd = Renderer(str(SETC), str(Path(tmp.name) / "cache"), None)
    comps = compositionset.index_full(rd.layouts)["compositions"]
    files = {b: (lambda p: __import__("hashlib").sha256(p.read_bytes()).hexdigest())(SETC / b)
             for b in ("ui-tileslayouts_assets_all.bundle", "ui-tactics_assets_all.bundle",
                       "ui-styles_assets_default.bundle")}
    identity_c = {"game_build": GAME_BUILD_C, "files": files, "source": str(SETC)}

    def op(comp, idx, to, build=GAME_BUILD_C):
        c = next(x for x in dump["cells"] if x["composition"] == comp and x["cell_index"] == idx)
        rec = comps[comp]
        target = {"screen": comp, "logical_id": "%s|host:%s@%d" % (comp, c["element_id"], idx),
                  "locator": {"bundle": rec["bundle"], "bundle_sha256": files.get(rec["bundle"]),
                              "path_id": rec["path_id"]},
                  "guard": {"type": "Host", "name": c["element_id"], "classes": []},
                  "cell": {"composition": comp, "cell_index": idx, "cell_element_id": c["element_id"],
                           "geometry": {"x": to["x"], "y": to["y"], "w": c["w"], "h": c["h"]}}}
        return playops.new_operation("MoveNode", target, {},
                                     original={"value": {"x": c["x"], "y": c["y"], "w": c["w"], "h": c["h"]},
                                               "evidence": "directly serialized"})

    session = playops.new_session("persist-demo", "SquadComposition-Standard", game_build=GAME_BUILD_C)
    session["operations"] = [op("SquadComposition-Standard", 0, {"x": 16, "y": 10})]
    base_folder = make_project(ws, "persist-demo", session)
    results = {"base": snapshots(ws, "persist-demo")}

    # save as
    from skin_editor import project as project_mod, projfmt
    p = project_mod.load(ws, "persist-demo")
    p["name"] = "persist-copy"
    projfmt.write(ws, p)
    src_folder = projfmt.folder(ws, "persist-demo")
    dst_folder = projfmt.folder(ws, "persist-copy")
    (dst_folder / "edits").mkdir(exist_ok=True)
    shutil.copyfile(src_folder / "edits" / "playground.json", dst_folder / "edits" / "playground.json")
    results["save_as"] = snapshots(ws, "persist-copy")

    # export (zip) and import as a new project
    export = Path(tmp.name) / "persist-demo.zip"
    with zipfile.ZipFile(export, "w", zipfile.ZIP_DEFLATED) as z:
        for f in src_folder.rglob("*"):
            if f.is_file():
                z.write(f, f.relative_to(src_folder))
    import_name = "persist-import"
    with zipfile.ZipFile(export) as z:
        target = projfmt.folder(ws, import_name)
        target.mkdir(parents=True, exist_ok=True)
        z.extractall(target)
    # the folder is named after the source project; rename the marker/name so it loads as its own project
    meta = target / "project.json"
    if meta.is_file():
        d = json.loads(meta.read_text(encoding="utf-8"))
        d["name"] = import_name
        meta.write_text(json.dumps(d, indent=1), encoding="utf-8")
    results["export_import"] = {"zip_sha256": __import__("hashlib").sha256(export.read_bytes()).hexdigest(),
                                **snapshots(ws, import_name)}

    # duplicate (folder copy)
    dup = projfmt.folder(ws, "persist-duplicate")
    shutil.copytree(src_folder, dup)
    meta = dup / "project.json"
    if meta.is_file():
        d = json.loads(meta.read_text(encoding="utf-8"))
        d["name"] = "persist-duplicate"
        meta.write_text(json.dumps(d, indent=1), encoding="utf-8")
    results["duplicate"] = snapshots(ws, "persist-duplicate")

    # rebase: a session authored against build B, resolved onto C (matched / ambiguous / unresolved)
    cells = {}
    for c in dump["cells"]:
        cells.setdefault((c["composition"], c["element_id"]), []).append(c)
    session_b = playops.new_session("rebase-demo", "SquadComposition-Standard", game_build=GAME_BUILD_B)
    matched = op("SquadComposition-Standard", 0, {"x": 16, "y": 10}, GAME_BUILD_B)
    ambiguous = op("TacticalPlannerTeamInstructionsTabComposition-Large", 2, {"x": 16, "y": 1}, GAME_BUILD_B)
    ambiguous["target"]["guard"]["name"] = "PhasesAndTeamInstructions"   # two cells share this element id
    missing = op("SquadComposition-Large", 0, {"x": 16, "y": 10}, GAME_BUILD_B)
    missing["target"]["guard"]["name"] = "NoLongerThere"
    missing["target"]["cell"]["cell_element_id"] = "NoLongerThere"
    session_b["operations"] = [matched, ambiguous, missing]

    def resolve(o):
        comp = (o.get("target") or {}).get("cell", {}).get("composition")
        eid = (o.get("target") or {}).get("cell", {}).get("cell_element_id")
        hits = cells.get((comp, eid)) or []
        if len(hits) == 1:
            return {"status": "matched", "tier": 1, "logical_id": o["target"]["logical_id"]}
        if len(hits) > 1:
            return {"status": "ambiguous", "tier": 2, "candidates": [str(h["cell_index"]) for h in hits]}
        return {"status": "unresolved"}

    report = playops.rebase(session_b, resolve, GAME_BUILD_C)
    results["rebase"] = {"matched": [o["id"] for o in report["matched"]],
                         "ambiguous": [o["id"] for o in report["ambiguous"]],
                         "unresolved": [o["id"] for o in report["unresolved"]]}
    plan = build5g.plan(session_b, identity=identity_c, compositions=comps, dump=dump)
    results["rebase_build_refusals"] = [{"id": r["id"], "reason": r["reason"]} for r in plan["refusals"]]
    results["rebase_applied"] = [o["id"] for o in playops.effective(session_b)]
    OUT.write_text(json.dumps(results, indent=1), encoding="utf-8")
    print(json.dumps(results, indent=1)[:4000])


if __name__ == "__main__":
    main()
