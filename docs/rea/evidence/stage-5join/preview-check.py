"""Stage 5F: the preview against the archived set C through the engine RPC on a temporary workspace.
Read-only on the game; the live workspace files are hashed before and after. Writes preview-check.json.

Checks end to end: the measured width->composition switch with the setting attached (a different setting at a
measured width is an ESTIMATE), the serialized breakpoint keys with the dump as a cross-check, the per-bundle
composition-set survey, the game-state-driven slots (ordinary career by default; inverse flags applied), the
side-by-side comparison, and determinism."""
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent / "preview-check.json"
LIVE_WS = Path(r"%USERPROFILE%\AppData\Local\FM27SkinEditor")


def guard_hashes():
    targets = [LIVE_WS / "config.json", LIVE_WS / "layout" / "current.json"]
    return {str(t): hashlib.sha256(t.read_bytes()).hexdigest() for t in targets if t.is_file()}


def main():
    before = guard_hashes()
    from skin_editor import config as config_mod, detect
    from skin_editor.engine import Engine
    from skin_editor.render import compositionset
    tmp = tempfile.TemporaryDirectory(prefix="fm27se-5f-", ignore_cleanup_errors=True)
    real_cfg = config_mod.load()
    os.environ["FM27SE_WORKSPACE"] = tmp.name
    try:
        eng = Engine()
    finally:
        os.environ.pop("FM27SE_WORKSPACE", None)
    real_ws = config_mod.workspace(real_cfg)
    eng.info = detect.describe(real_cfg["game_dir"])
    eng.ws.layout = real_ws.layout
    eng.ws.vanilla = real_ws.vanilla
    eng.ws.cache = Path(tmp.name) / "cache"          # the scratch cache, never the live one
    results = {}
    for w, h, setting, label in ((1024, 768, "Large UI", "1024_largeui"),
                                 (1440, 900, "Large UI", "1440_largeui"),
                                 (1440, 900, "Small UI", "1440_smallui"),
                                 (1920, 1080, "Large UI", "1920_largeui"),
                                 (1600, 900, "Large UI", "1600_largeui")):
        out = eng.render_preview({}, {"screen": "SquadComposition-Standard", "width": w, "height": h,
                                      "setting": setting, "states": [], "seed": "check"})
        results[label] = {"composition": out["composition"], "breakpoint": out["breakpoint"],
                          "selection": out["selection"]["label"][:160],
                          "evidence": out["selection"]["evidence"],
                          "source": out["selection"]["source"],
                          "cross_check": out["selection"]["cross_check"]["status"],
                          "gaps": out["selection"]["gaps"],
                          "info_locked": out["information_display"]["locked"],
                          "grid": out["grid"],
                          "hosts": len(out["hosts"]),
                          "slots": [{"id": s["id"], "element_id": s["element_id"], "conditions": s["conditions"],
                                     "default": s["default"], "visible": s["visible"]} for s in out["slots"]]}
    # review: the Team Instructions Large composition's conditional placement bindings, career vs draft
    ti_args = {"screen": "TacticalPlannerTeamInstructionsTabComposition-Large", "width": 1920, "height": 1080,
               "setting": "Large UI", "states": [], "seed": "check"}
    ti = eng.render_preview({}, ti_args)
    results["team_instructions_slots"] = [{"id": s["id"], "element_id": s["element_id"],
                                           "conditions": s["conditions"], "default": s["default"],
                                           "visible": s["visible"], "label": s["label"]} for s in ti["slots"]]
    results["team_instructions_game_states"] = ti["game_states"]
    draft = eng.render_preview({}, {**ti_args, "game_states": {"game.IsFantasyDraftGame": True}})
    results["team_instructions_draft"] = [{"element_id": s["element_id"], "visible": s["visible"]}
                                          for s in draft["slots"] if s["kind"] == "placement_binding"]
    # the default scenario and the in-match state on the Squad Large optional slices
    base = eng.render_preview({}, {"screen": "SquadComposition-Standard", "width": 1920, "height": 1080,
                                   "setting": "Large UI", "states": [], "seed": "check"})
    in_match = eng.render_preview({}, {"screen": "SquadComposition-Standard", "width": 1920, "height": 1080,
                                       "setting": "Large UI", "states": [], "seed": "check",
                                       "game_states": {"game.IsDuringMatch": True}})
    results["slot_hosts"] = {"default_scenario": base["game_states"]["scenario"],
                             "default_hosts": len(base["hosts"]), "in_match_hosts": len(in_match["hosts"]),
                             "slots": len(base["slots"])}
    cmp_ = eng.render_preview_compare({}, {"screen": "SquadComposition-Standard", "a_width": 1024, "a_height": 768,
                                           "b_width": 1920, "b_height": 1080, "setting": "Large UI", "seed": "check"})
    results["compare_small_vs_large"] = {"a": cmp_["a"], "b": cmp_["b"],
                                         "appear": len(cmp_["cells"]["appear"]),
                                         "disappear": len(cmp_["cells"]["disappear"]),
                                         "changed": len(cmp_["cells"]["changed"])}
    # determinism: the same seed twice, byte-identical summary
    p1 = eng.render_preview({}, {"screen": "SquadComposition-Standard", "width": 1440, "height": 900,
                                 "setting": "Large UI", "states": [], "seed": "det"})
    p2 = eng.render_preview({}, {"screen": "SquadComposition-Standard", "width": 1440, "height": 900,
                                 "setting": "Large UI", "states": [], "seed": "det"})
    results["determinism"] = {"identical": json.dumps(p1["cells"], sort_keys=True) == json.dumps(p2["cells"], sort_keys=True)}
    results["live_guard"] = {"before_equals_after": guard_hashes() == before}
    rd = eng._renderer()
    survey = compositionset.survey(rd.layouts, eng._preview_dump())
    results["compositionset_survey"] = {
        "totals": survey["totals"],
        "per_bundle": {b: v for b, v in survey["per_bundle"].items()
                       if v["sets"] or v["compositions"] or v["dump_compositions"]},
        "only_serialized_sets": survey["only_serialized_sets"],
        "only_dump_sets": survey["only_dump_sets"],
        "only_serialized_compositions": survey["only_serialized_compositions"],
        "only_dump_compositions": survey["only_dump_compositions"]}
    OUT.write_text(json.dumps(results, indent=1), encoding="utf-8")
    print(json.dumps({k: results[k] for k in ("team_instructions_slots", "team_instructions_draft",
                                              "slot_hosts", "compositionset_survey", "live_guard")}, indent=1)[:3000])


if __name__ == "__main__":
    main()
