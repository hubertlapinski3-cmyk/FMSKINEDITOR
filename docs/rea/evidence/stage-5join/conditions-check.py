"""Stage 5F follow-up (review point 4, and the B->C verification): conditional slots on builds B and C, read
from the SERIALIZED compositions with the same reader.

  - C: prints TacticalPlannerTeamInstructionsTabComposition-Large and counts conditions across every
    composition in the C layout dump, reading the composition-level, per-binding and per-slice fields.
  - B: re-reads the same Team Instructions compositions from archived set B, to settle whether 27.1 dropped
    the game.IsDuringMatch condition or the Gate A audit misread the rip.

The Team Instructions compositions live in ui-tactics_assets_all.bundle, and conditions are per-entry dicts
({"m_path": {"m_path": ...}, "m_inverseCheck": ...}), not strings. Read only; writes conditions-check.json."""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
ARCHIVE = Path(os.environ.get("UIDOC_ARCHIVE", r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117"))
SETC = Path(os.environ.get("UIDOC_C_AA") or (next(iter(sorted(ARCHIVE.glob("set-C-*"))), Path("missing")) / "StandaloneWindows64"))
SETB = Path(os.environ.get("UIDOC_B_AA") or (next(iter(sorted(ARCHIVE.glob("set-B-*"))), Path("missing")) / "StandaloneWindows64"))
C_DUMP = Path(os.environ.get("UIDOC_C_DUMP", r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json"))
OUT = Path(__file__).resolve().parent / "conditions-check.json"
TARGET = "TacticalPlannerTeamInstructionsTabComposition-Large"
TI = ("TacticalPlannerTeamInstructionsTabComposition-Large",
      "TacticalPlannerTeamInstructionsTabComposition-Standard",
      "TacticalPlannerTeamInstructionsTabComposition-Large-InMatch")


def read_bindings(rd, bundle, path_id):
    from skin_editor.render import compositionset
    comp = compositionset.composition(rd.layouts, bundle, path_id)
    return [{"element_id": b.get("m_elementID"),
             "conditions": b.get("m_optionalConditions"),
             "config_conditions": b.get("m_optionalConfigConditions")}
            for b in (comp.get("m_placementBindings") or [])]


def scan_bundle(rd, bundle):
    """Every composition in one bundle, by type signature, with its conditional bindings and slices."""
    objs = rd.layouts._bundle_objs(bundle)
    out = []
    for pid, obj in objs.items():
        try:
            if obj.type.name != "MonoBehaviour":
                continue
            t = obj.read_typetree()
        except Exception:
            continue
        if not isinstance(t, dict) or "m_gridComponents" not in t:
            continue
        bindings = [{"element_id": b.get("m_elementID"), "conditions": b.get("m_optionalConditions"),
                     "config_conditions": b.get("m_optionalConfigConditions")}
                    for b in (t.get("m_placementBindings") or [])
                    if isinstance(b, dict) and (b.get("m_optionalConditions") or b.get("m_optionalConfigConditions"))]
        slices = []
        slices_obj = t.get("m_optionalSlices") or {}
        for direction, entries in slices_obj.items():
            if not isinstance(entries, list):
                continue
            for e in entries:
                if isinstance(e, dict) and (e.get("m_optionalConditions") or e.get("m_optionalConfigConditions")):
                    slices.append({"direction": direction, "element_id": e.get("m_elementID"),
                                   "conditions": e.get("m_optionalConditions")})
        out.append({"composition": t.get("m_Name"), "path_id": str(pid),
                    "composition_conditions": t.get("m_optionalConditions"),
                    "composition_config_conditions": t.get("m_optionalConfigConditions"),
                    "bindings": bindings, "slices": slices})
    return out


def main():
    from skin_editor.render.service import Renderer
    from skin_editor.render import compositionset
    tmpc = tempfile.TemporaryDirectory(prefix="fm27se-5fcond-c-", ignore_cleanup_errors=True)
    tmpb = tempfile.TemporaryDirectory(prefix="fm27se-5fcond-b-", ignore_cleanup_errors=True)
    rdc = Renderer(str(SETC), str(Path(tmpc.name) / "cache"), None)
    rdb = Renderer(str(SETB), str(Path(tmpb.name) / "cache"), None)
    dump = json.loads(C_DUMP.read_text(encoding="utf-8-sig"))
    rows = {c["name"]: c for c in dump["compositions"]}
    target = rows[TARGET]
    comp = compositionset.composition(rdc.layouts, target["bundle"], target["path_id"])
    out = {"composition": TARGET, "bundle": target["bundle"], "path_id": target["path_id"],
           "composition_level_conditions": comp.get("m_optionalConditions"),
           "composition_level_config_conditions": comp.get("m_optionalConfigConditions"),
           "placement_bindings": read_bindings(rdc, target["bundle"], target["path_id"])}
    counts = {"compositions": 0, "composition_level": 0, "placement_bindings": 0, "optional_slices": 0}
    examples = []
    for c in dump["compositions"]:
        tt = compositionset.composition(rdc.layouts, c["bundle"], c["path_id"])
        if not isinstance(tt, dict):
            continue
        counts["compositions"] += 1
        if tt.get("m_optionalConditions") or tt.get("m_optionalConfigConditions"):
            counts["composition_level"] += 1
            examples.append({"composition": c["name"], "where": "composition",
                             "conditions": tt.get("m_optionalConditions")})
        for b in tt.get("m_placementBindings") or []:
            if isinstance(b, dict) and (b.get("m_optionalConditions") or b.get("m_optionalConfigConditions")):
                counts["placement_bindings"] += 1
                examples.append({"composition": c["name"], "where": "binding:" + str(b.get("m_elementID")),
                                 "conditions": b.get("m_optionalConditions")})
        slices = tt.get("m_optionalSlices") or {}
        for direction, entries in slices.items():
            if not isinstance(entries, list):
                continue
            for e in entries:
                if isinstance(e, dict) and (e.get("m_optionalConditions") or e.get("m_optionalConfigConditions")):
                    counts["optional_slices"] += 1
                    examples.append({"composition": c["name"],
                                     "where": "slice:%s:%s" % (direction, e.get("m_elementID")),
                                     "conditions": e.get("m_optionalConditions")})
    out["c_counts"] = counts
    out["c_examples"] = examples
    # B vs C, the same three Team Instructions compositions
    b_rows = {c.get("composition"): c for c in scan_bundle(rdb, "ui-tactics_assets_all.bundle")}
    c_rows = {c.get("composition"): c for c in scan_bundle(rdc, "ui-tactics_assets_all.bundle")}
    out["team_instructions_b_vs_c"] = {}
    for name in TI:
        def conds(rec):
            return {b["element_id"]: b["conditions"] for b in (rec or {}).get("bindings") or []}
        out["team_instructions_b_vs_c"][name] = {"B": conds(b_rows.get(name)), "C": conds(c_rows.get(name))}
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({"composition": TARGET, "c_counts": counts,
                      "team_instructions_b_vs_c": out["team_instructions_b_vs_c"]}, indent=1)[:4000])


if __name__ == "__main__":
    main()
