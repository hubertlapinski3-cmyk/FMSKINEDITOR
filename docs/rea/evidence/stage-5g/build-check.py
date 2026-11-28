"""Stage 5G evidence: a mixed session built from the archived set C through the 5G build, twice (determinism),
plus install.preflight against a scratch copy of set C. Read only on the archive and the live workspace; all
outputs go to a temporary folder. Writes build-check.json here."""
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
ARCHIVE = Path(os.environ.get("UIDOC_ARCHIVE", r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117"))
SETC = Path(os.environ.get("UIDOC_C_AA") or (next(iter(sorted(ARCHIVE.glob("set-C-*"))), Path("missing")) / "StandaloneWindows64"))
C_DUMP = Path(os.environ.get("UIDOC_C_DUMP", r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json"))
LIVE_WS = Path(r"%USERPROFILE%\AppData\Local\FM27SkinEditor")
OUT = Path(__file__).resolve().parent / "build-check.json"
GAME_BUILD = "27.1.0.2505117"
SQUAD = "SquadComposition-Large"
TACTICS = "TacticalPlannerTeamInstructionsTabComposition-Large"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def guard():
    return {str(p): sha(p) for p in (LIVE_WS / "config.json", LIVE_WS / "layout" / "current.json",
                                     SETC / "ui-tileslayouts_assets_all.bundle") if p.is_file()}


class WS:
    def __init__(self, root):
        self.root = Path(root)
        for a in ("build", "projects", "images", "exports", "logs"):
            setattr(self, a, Path(root) / a)
            getattr(self, a).mkdir(parents=True, exist_ok=True)


def main():
    from skin_editor import build5g, installtx, playops
    from skin_editor.render import compositionset
    from skin_editor.render.service import Renderer
    before = guard()
    tmp = tempfile.TemporaryDirectory(prefix="fm27se-5g-ev-", ignore_cleanup_errors=True)
    rd = Renderer(str(SETC), str(Path(tmp.name) / "cache"), None)
    full = compositionset.index_full(rd.layouts)
    dump = json.loads(C_DUMP.read_text(encoding="utf-8-sig"))
    files = {b: sha(SETC / b) for b in
             ("ui-tileslayouts_assets_all.bundle", "ui-tactics_assets_all.bundle", "ui-styles_assets_default.bundle")}
    identity = {"game_build": GAME_BUILD, "files": files, "source": str(SETC)}

    def cell(comp, idx):
        return next(c for c in dump["cells"] if c["composition"] == comp and c["cell_index"] == idx)

    def move(comp, idx, to):
        c = cell(comp, idx)
        rec = full["compositions"][comp]
        target = {"screen": comp, "logical_id": "%s|host:%s@%d" % (comp, c["element_id"], idx),
                  "locator": {"bundle": rec["bundle"], "bundle_sha256": files.get(rec["bundle"]),
                              "path_id": rec["path_id"]},
                  "guard": {"type": "Host", "name": c["element_id"], "classes": []},
                  "cell": {"composition": comp, "cell_index": idx, "cell_element_id": c["element_id"],
                           "geometry": {"x": to["x"], "y": to["y"], "w": c["w"], "h": c["h"]}}}
        return playops.new_operation("MoveNode", target, {},
                                     original={"value": {"x": c["x"], "y": c["y"], "w": c["w"], "h": c["h"]},
                                               "evidence": "directly serialized"})

    token = playops.new_operation("ReplaceToken", {
        "screen": None, "logical_id": "style:ReplaceToken",
        "locator": {"bundle": "ui-styles_assets_default.bundle", "bundle_sha256": files["ui-styles_assets_default.bundle"],
                    "path_id": "1"},
        "guard": {"type": "Label", "name": "x", "classes": []}}, {"token": "--x-test", "value": "#112233"})
    candidate = move(SQUAD, 2, {"x": 12, "y": 10})
    candidate["kind"] = "ResizeNode"
    session = playops.new_session("evidence-5g", SQUAD, game_build=GAME_BUILD)
    session["operations"] = [move(SQUAD, 0, {"x": 16, "y": 10}),
                             move(TACTICS, 0, {"x": 0, "y": 1}),
                             token]
    # a separate planning pass shows the candidate and the no-writer kinds refused with their reasons
    refused_session = playops.new_session("evidence-5g-refusals", SQUAD, game_build=GAME_BUILD)
    refused_session["operations"] = [candidate, token]
    refused_plan = build5g.plan(refused_session, identity=identity, compositions=full["compositions"], dump=dump)
    ws = WS(tmp.name)
    reports = []
    for i in (1, 2):
        dest = Path(tmp.name) / ("build-%d" % i)
        reports.append(build5g.build(session, ws=ws, source=SETC, identity=identity, dump=dump,
                                     compositions=full["compositions"], dest=dest, ts="20261118T000000Z",
                                     index=None, aa_dir=SETC))
    det = build5g.determinism(reports[0], reports[1])
    # install.preflight against a scratch copy of set C
    scratch = Path(tmp.name) / "install"
    aa_scratch = scratch / "StreamingAssets" / "aa" / "StandaloneWindows64"
    aa_scratch.mkdir(parents=True)
    for name in files:
        shutil.copyfile(SETC / name, aa_scratch / name)
    prof = {"install_id": "scratch-set-c", "game_build": GAME_BUILD, "game_dir": str(scratch),
            "aa_roots": [str(aa_scratch)], "steam_build_id": None, "unity_version": None,
            "catalog_sha256": None, "manifest_dat_sha256": None}
    pf = installtx.preflight(ws, prof, reports[0]["outputs"]["built_dir"])
    out = {"project": "evidence-5g", "game_build": GAME_BUILD,
           "routes": [{"kind": o["kind"], "route": o["route"], "reason": o["reason"],
                       "target_bundle": o.get("target_bundle")} for o in reports[0]["operations"]],
           "refusals": reports[0]["refusals"], "conflicts": reports[0]["conflicts"],
           "refused_plan": [{"kind": o["kind"], "route": o["route"], "reason": o["reason"]}
                            for o in refused_plan["operations"]],
           "targets": reports[0]["targets"], "referrers": reports[0]["referrers"],
           "cell_check": {"ok": reports[0]["cell_check"]["ok"] if reports[0].get("cell_check") else None,
                          "differences": reports[0].get("cell_check", {}).get("differences") if reports[0].get("cell_check") else None,
                          "by_bundle": {b: {"built_cell_changes": v["built_cell_changes"]}
                                        for b, v in (reports[0].get("cell_check") or {}).get("by_bundle", {}).items()}},
           "outputs": reports[0]["outputs"], "buildability": reports[0].get("buildability"),
           "installation_ready": reports[0].get("installation_ready"),
           "skin": {k: v for k, v in (reports[0].get("skin") or {}).items() if k != "report"},
           "integrity": reports[0].get("integrity"),
           "determinism": det,
           "preflight": {"ready": pf.get("ready"), "blocked": pf.get("blocked"), "warnings": pf.get("warnings")},
           "live_guard": {"before_equals_after": guard() == before}}
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1)[:4000])


if __name__ == "__main__":
    main()
