"""Stage 5I evidence: Bundesliga reach warnings against archived set C (read only).

Writes a JSON record OUTSIDE the repository (game-derived selectors): pass the output path as argv[1].
The project's own rule/count analysis stays in the repo; the selectors/property rows are game-derived."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from skin_editor import bundles, competition, playops  # noqa: E402
from skin_editor.index_styles import StyleIndex  # noqa: E402

SETC = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-C-ccf4d25f\StandaloneWindows64")
STYLE_BUNDLES = ("ui-styles_assets_default.bundle", "ui-styles_assets_common.bundle")


def op(kind, selector, props, target_selector=None):
    target = {"screen": "SquadScreen", "logical_id": "evidence/%s" % selector,
              "locator": {"bundle": "ui-styles_assets_default.bundle", "path_id": "1"},
              "guard": {"type": "VisualElement", "name": "evidence", "classes": []}}
    return playops.new_operation(kind, target, {"rule": {
        "sheet": {"bundle": "ui-styles_assets_default.bundle", "name": "Bundesliga"},
        "selector": target_selector or selector, "props": props,
        "reach": {"elements": 1, "layouts": 1, "screens": 1, "measured_by": "layout.reach"}}})


def token_op(token):
    target = {"screen": "SquadScreen", "logical_id": "token", "locator": {"bundle": "ui-styles_assets_default.bundle",
                                                                          "path_id": "1"},
              "guard": {"type": "VisualElement", "name": "x", "classes": []}}
    return playops.new_operation("ReplaceToken", target, {"token": token, "value": "#112233",
                                                          "route": {"chosen": "token", "reason": "evidence"}})


def main(out_path):
    sheets = []
    per_bundle = {}
    for bundle in STYLE_BUNDLES:
        rows = []
        for _pid, name, tree in bundles.sheets(SETC / bundle):
            from skin_editor import index_styles
            rows.append(index_styles.sheet_entry(bundle, tree))
        per_bundle[bundle] = len(rows)
        sheets.extend(rows)
    index = StyleIndex(sheets)
    bund = next(s for s in index.sheets if s["name"] == "Bundesliga")
    four = [r for r in bund["rules"] if r.get("t")]
    ops = [
        op("SetColor", ".prematch-table-bundesliga", {"background-color": "#112233"}),
        op("SetSpacing", ".bundesliga-table-text-large", {"padding": "8px"}),
        token_op("--bundesliga-size-card"),
    ]
    out = {"set": "C", "game_build": "27.1.0.2505117",
           "style_bundles": per_bundle,
           "bundesliga": {"bundle": bund["bundle"], "rules": len(bund["rules"]),
                          "token_definitions": len(four),
                          "properties": sorted({p[0] for r in bund["rules"] for p in r["p"]})},
           "warnings": competition.warnings(index, ops),
           "note": "game-derived selectors/property rows: kept outside the repository; the script stays in it"}
    Path(out_path).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("bundesliga rules:", len(bund["rules"]))
    print("warnings:", len(out["warnings"]["bundesliga_rules"]),
          "token rows:", len(out["warnings"]["token_competition_sheets"]))
    print("wrote", out_path)


if __name__ == "__main__":
    main(sys.argv[1])
