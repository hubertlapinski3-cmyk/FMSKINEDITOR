"""Stage 5H, part 3: runtime test preparation (A, B, C). Nothing is installed into the live game.

For test A a real package is built from a Playground session on the archived set C and preflighted READ ONLY
against the live installation. Test B (sheet edit through the bundle route) and test C (a resize through
m_maxSize) are prepared as plans with their blockers, predictions and checklists: 5G refuses the bundle sheet
route until test B passes, and the resize is a candidate until test C passes, so their packages cannot be built
through the approved route yet.

Writes prepare-runtime.json here and the A package outside the repository."""
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
ARCHIVE = Path(os.environ.get("UIDOC_ARCHIVE", r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117"))
SETC = Path(os.environ.get("UIDOC_C_AA") or (next(iter(sorted(ARCHIVE.glob("set-C-*"))), Path("missing")) / "StandaloneWindows64"))
C_DUMP = Path(os.environ.get("UIDOC_C_DUMP", r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json"))
LIVE = Path(os.environ.get("FM27_GAME_DIR", r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27"))
OUT = Path(__file__).resolve().parent / "prepare-runtime.json"
PACKAGES = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\stage5h-packages")
GAME_BUILD = "27.1.0.2505117"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class WS:
    def __init__(self, root):
        self.root = Path(root)
        for a in ("build", "projects", "images", "exports", "backups", "logs"):
            setattr(self, a, Path(root) / a)
            getattr(self, a).mkdir(parents=True, exist_ok=True)


def inventory(root, aa):
    aa_root = aa.parent                                  # the Stage 3E inventory walks the WHOLE aa tree
    files = {str(p.relative_to(root)): sha(p) for p in sorted(aa_root.rglob("*")) if p.is_file()}
    extra = {}
    fm_data = aa.parent.parent.parent                          # <game>/fm_Data
    game_root = fm_data.parent
    for p in (fm_data / "manifest.dat", game_root / "GameAssembly.dll", game_root / "fm.exe"):
        if p.is_file():
            extra[str(p.relative_to(root))] = sha(p)
    return {"aa_files": len(files), "aa_hashes": files, "identity_files": extra}


def main():
    from skin_editor import build5g, gameinstall, installtx, playops
    from skin_editor.render import compositionset
    from skin_editor.render.service import Renderer
    tmp = tempfile.TemporaryDirectory(prefix="fm27se-5h-prep-", ignore_cleanup_errors=True)
    ws = WS(tmp.name)
    dump = json.loads(C_DUMP.read_text(encoding="utf-8-sig"))
    rd = Renderer(str(SETC), str(Path(tmp.name) / "cache"), None)
    comps = compositionset.index_full(rd.layouts)["compositions"]
    files = {b: sha(SETC / b) for b in
             ("ui-tileslayouts_assets_all.bundle", "ui-tactics_assets_all.bundle", "ui-styles_assets_default.bundle")}
    identity = {"game_build": GAME_BUILD, "files": files, "source": str(SETC)}
    results = {"game_build": GAME_BUILD}

    # ---- test A: the Stage 3G Training <-> Atmosphere swap (TWO MoveNode operations, one session) at 1440x900
    # windowed Large UI. Each move alone overlaps the other tile; together they are valid - this also exercises
    # the combined-session overlap gate. The expected screen is the one Stage 3G already observed.
    rec = comps["SquadComposition-Standard"]
    session = playops.new_session("runtime-A", "SquadComposition-Standard", game_build=GAME_BUILD)
    operations = []
    for idx, new_y in ((0, 6), (1, 4)):                 # Training 12,4 -> 12,6 ; Atmosphere 12,6 -> 12,4
        c = next(x for x in dump["cells"] if x["composition"] == "SquadComposition-Standard" and x["cell_index"] == idx)
        target = {"screen": "SquadComposition-Standard",
                  "logical_id": "SquadComposition-Standard|host:%s@%d" % (c["element_id"], idx),
                  "locator": {"bundle": rec["bundle"], "bundle_sha256": files[rec["bundle"]], "path_id": rec["path_id"]},
                  "guard": {"type": "Host", "name": c["element_id"], "classes": []},
                  "cell": {"composition": "SquadComposition-Standard", "cell_index": idx,
                           "cell_element_id": c["element_id"],
                           "geometry": {"x": 12, "y": new_y, "w": c["w"], "h": c["h"]}}}
        operations.append(playops.new_operation("MoveNode", target, {},
                                                original={"value": {"x": c["x"], "y": c["y"], "w": c["w"], "h": c["h"]},
                                                          "evidence": "directly serialized"}))
    session["operations"] = operations
    package_dir = PACKAGES / "A-squad-standard-swap-1440x900"
    report = build5g.build(session, ws=ws, source=SETC, identity=identity, dump=dump,
                           compositions=comps, dest=package_dir, ts="20261118T000000Z", index=None, aa_dir=SETC)
    results["A"] = {
        "name": "Squad Standard: Training and Atmosphere swapped (Stage 3G replay)",
        "route": report["operations"][0]["route"], "target_bundle": report["operations"][0].get("target_bundle"),
        "operations": len(report["operations"]),
        "cell_check_ok": (report.get("cell_check") or {}).get("ok"),
        "package_dir": str(package_dir), "package_sha256": sha(package_dir / "package.json"),
        "bundle_sha256": report["outputs"]["bundles"],
        "selects": {"screen": "Squad overview", "composition": "SquadComposition-Standard",
                    "window": "windowed", "resolution": "1440x900", "ui_setting": "Large UI",
                    "why": "Stage 3E measured Standard only at 1440x900 windowed with Large UI"},
        "expected_visible": ("In grid terms: at 1440x900 windowed Large UI the Training and Atmosphere tiles "
                             "SWAP rows. Atmosphere starts at row 4 directly under Tactics (rows 0-3), Training "
                             "starts at row 6 directly under Atmosphere; no gap between them, no overlap. Both "
                             "tiles are visible; Tactics, the Human Actions panel and the First Team Overview "
                             "are unchanged. PIXELS FROM THE STAGE 3G SCREENSHOT (not a pitch calculation): "
                             "Atmosphere y about 436 and Training y about 600, each 148 high - these fit the 82 "
                             "stride Stage 3G recorded, which conflicts with the 67.1/14.4 pitch this build "
                             "reports at 1440 (see pitch_open_issue)."),
        "expected_log": "CRC Mismatch. Provided 3949995c, calculated <new>, ... ui-tileslayouts_assets_all.bundle",
        "prior_observation": "docs/rea/STAGE-3G-NONOVERLAP-RUNTIME-TEST.md (same swap, SUCCESS, y 436.4/600.5)",
        "owner_checklist": [
            "Close Football Manager before the install step (the assistant will say when).",
            "Open the Squad screen (Squad > Overview).",
            "Screenshot the whole right-hand column, including the Atmosphere and Training tiles.",
            "Copy from Player.log: every line containing 'CRC Mismatch' (there should be one for "
            "ui-tileslayouts_assets_all.bundle), every line containing 'Addressables' or 'catalog', and the last "
            "30 lines after the screen finished loading.",
        ],
        "prediction_committed_before_screenshot": True,
    }
    # preflight READ ONLY against the live installation
    live = gameinstall.describe_install(str(LIVE), "installed", GAME_BUILD)
    pf = installtx.preflight(ws, live, package_dir)
    results["A"]["preflight_live"] = {"ready": pf.get("ready"), "blocked": pf.get("blocked"),
                                      "required_confirmations": pf.get("required_confirmations"),
                                      "warnings": pf.get("warnings")}
    results["baseline_inventory"] = inventory(LIVE, Path(live["aa_dir"]))
    results["backup_plan"] = {
        "engine": "installtx verified per-file backups under the workspace, plus a full folder copy before test A",
        "copy": "copy the whole aa folder, catalog.bin, catalog.hash and manifest.dat to a dated backup folder; "
                "verify their sha256 against the baseline above before installing",
        "scope": "%d aa files + 3 identity files" % results["baseline_inventory"]["aa_files"],
    }

    # ---- test B: one sheet edit through the bundle route (blocked until test B passes)
    results["B"] = {
        "name": "One scoped rule / token edit on a visible element, through the BUNDLE route",
        "status": "PREPARATION BLOCKED: 5G refuses the bundle route for sheet operations until this very test "
                  "passes. The package must be produced by the approved Stage 4 bundle build (the route this "
                  "test exists to prove), not by 5G.",
        "planned_edit": "SetColor on a visible Squad tile element (a rule whose selector has measured reach), "
                        "translated to a scoped rule with raised specificity in the sheet's bundle",
        "selects": {"screen": "Squad overview", "composition": "SquadComposition-Standard", "window": "windowed",
                    "resolution": "1440x900", "ui_setting": "Large UI"},
        "expected_visible": "The chosen element paints the new colour; every other element is unchanged.",
        "owner_checklist": ["Open the Squad screen and screenshot the edited element.",
                            "Copy the 'CRC Mismatch' line for the edited stylesheet bundle and the last 30 log lines."],
        "needs": "the Stage 4 build path for sheets (runtime test B itself), then preflight + inventory re-run",
    }
    # ---- test C: one resize through m_maxSize
    results["C"] = {
        "name": "One ResizeNode (m_maxSize) on a single Squad tile",
        "status": "PREPARATION BLOCKED: ResizeNode is a CANDIDATE; it stays preview-only until this test passes. "
                  "The package must come from the approved resize writer path.",
        "selects": {"screen": "Squad overview", "composition": "SquadComposition-Large", "window": "windowed",
                    "resolution": "1920x1080", "ui_setting": "Large UI"},
        "expected_visible": "The chosen tile grows/shrinks by the requested cells; its neighbours and the grid "
                            "are unchanged.",
        "owner_checklist": ["Open the Squad screen at 1920x1080 Large UI and screenshot the resized tile.",
                            "Copy the 'CRC Mismatch' line and the last 30 log lines."],
        "needs": "the resize writer package (test C), preflight + inventory re-run",
    }
    results["cell_facts"] = {
        "cells_standard_C": [{"cell_index": c["cell_index"], "element_id": c["element_id"], "x": c["x"], "y": c["y"],
                              "w": c["w"], "h": c["h"], "max": [c.get("max_w"), c.get("max_h")]}
                             for c in dump["cells"] if c["composition"] == "SquadComposition-Standard"],
        "grid_1440x900_largeui": list(__import__("skin_editor.render.screen", fromlist=["grid_dims"]).grid_dims(
            1440, 900, __import__("skin_editor.render.pitch", fromlist=["lookup"]).lookup("SquadComposition-Standard"), padding=12)),
        "stage4d_explanation": "The Stage 4D live review's overlap was SquadComposition-Large, cell 0 Atmosphere "
                               "(16,8) moved to (12,8): there FirstTeamOverview spans x=0..16 and y=1..10, so the "
                               "region x=12..16, y=8..10 overlaps. It was not the Standard composition; the "
                               "Standard cell list has no cell at x=12..16, y=8..10 (FirstTeamOverview ends at x=12).",
        "withdrawn_target": "Atmosphere 12,6 -> 12,8 was withdrawn: the prediction's gap was wrong (rows 6 and 7 "
                            "would be empty, a two-row gap) and at 1440 the flexible FirstTeamOverview grows in the "
                            "renderer, so the target is not clearly free at the rendered size.",
    }
    stage3g_bundle = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\stage3f-test-bundles\composition-swap\ui-tileslayouts_assets_all.bundle")
    package_bundle = package_dir / "ui-tileslayouts_assets_all.bundle"
    results["A"]["package_vs_3g"] = {
        "package_sha256": sha(package_bundle),
        "stage3g_sha256": sha(stage3g_bundle) if stage3g_bundle.is_file() else None,
        "byte_identical": stage3g_bundle.is_file() and sha(package_bundle) == sha(stage3g_bundle),
        "meaning": "EQUAL: the Playground build reproduced the Stage 3F/3G test bundle byte for byte, so this "
                   "runtime test can only confirm what Stage 3G already observed; it does not independently "
                   "exercise a new bundle content. A negative result would point at the install/display path, "
                   "not at unknown composition behaviour." if stage3g_bundle.is_file() and sha(package_bundle) == sha(stage3g_bundle)
                   else "DIFFERENT: run the three-layer diff before installing; only the composition object's "
                        "serialization may differ."}
    results["pitch_open_issue"] = {
        "conflict": "Stage 3G's screenshot fits an 82-unit stride (rows two apart 164; a 2-row tile 148 high); "
                    "the renderer reports the measured Standard pitch 67.1 with 14.4 gap at 1440, which would "
                    "give a 2-row tile about 120 and rows two apart about 134. Both cannot describe 1440x900.",
        "status": "OPEN: settle from the Stage 3G screenshot before the 5F preview's MEASURED pitch label is "
                  "trusted. The swap is defined by rows/order and is unaffected.",
        "note": "the 18x11 grid row count in cell_facts is derived from that same pitch, so it is provisional.",
    }
    results["rollback_protection"] = {
        "behaviour": "installtx.rollback refuses to overwrite a target that changed after installation; it "
                     "reports rollback_failed with a changed_target conflict and leaves the user's file alone.",
        "tests": ["tests/test_installtx.py::TestRollback::test_an_independently_changed_target_is_never_overwritten "
                  "(asserts rollback_failed, the changed bytes preserved, the clean file restored)",
                  "tests/test_installtx.py::TestRecovery::test_an_independently_changed_target_refuses_resume_and_conflicts_on_rollback"],
    }
    results["order"] = ["A: the tile move", "B: the sheet edit", "C: the resize",
                        "AddCell would be a FOURTH runtime test, only after C"]
    results["live_installations"] = {"installed": False, "note": "nothing was installed; preflight was read-only"}
    OUT.write_text(json.dumps(results, indent=1), encoding="utf-8")
    print(json.dumps({k: results[k] for k in ("A", "baseline_inventory", "order")}, indent=1)[:4500])


if __name__ == "__main__":
    main()
