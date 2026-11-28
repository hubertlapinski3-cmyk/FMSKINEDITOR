"""Review point: run layout.reach over the FULL style index (every rule of every applied sheet) and record the
result as a STATIC LOWER BOUND.

Read only: the style-index cache from the workspace and the ui-visualtreeassets bundles from the game folder.
The result is written next to this script. Lower bound, because the visual trees are the serialized templates as
authored: includes are not expanded into them, table-factory rows and runtime-learned classes are absent, and
pseudo-class states are deliberately ignored - so a selector's true runtime reach can only be HIGHER, never lower.
Writes nothing to the game or the workspace cache.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from skin_editor import config as config_mod, index_styles, layout

OUT = Path(__file__).resolve().parent / "reach-full-index.json"


def main():
    ws = config_mod.workspace(config_mod.load())
    si = index_styles.load(ws)
    if si is None:
        raise SystemExit("no style-index cache; build the style index first")
    aa = config_mod.load()["aa_dir"]
    t0 = time.time()
    trees = layout.load_trees(aa, ws.cache)
    rules = []
    for sh in si.sheets:
        for r in sh["rules"]:
            selector = ", ".join(r["s"])
            if selector.strip() == ":root":          # the engine's own skip (a token-definition scope, not a target)
                continue
            rules.append({"selector": selector, "bundle": sh["bundle"], "sheet": sh["name"], "rule": r["i"]})
    res = layout.reach(rules, trees)
    rows = []
    for rec, row in zip(rules, res["rows"]):
        rows.append(dict(bundle=rec["bundle"], sheet=rec["sheet"], rule=rec["rule"], **row))
    hits = [r["hits"] for r in rows]
    summary = {
        "label": "STATIC LOWER BOUND - serialized visual trees only: includes not expanded, table-factory rows and "
                 "runtime classes absent, pseudo-class states ignored; the true runtime reach of a selector can only "
                 "be higher. Measured by the engine's layout.reach over the full style index.",
        "game_build": si.meta.get("game_build"),
        "sheets": len(si.sheets),
        "rules": len(rules),
        "branches": len(rows),
        "trees": res["trees"],
        "nodes": sum(len(ns) for _, ns in trees),
        "no_match": res["no_match"],
        "one_element": sum(1 for h in hits if h == 1),
        "multi_element": sum(1 for h in hits if h > 1),
        "max_hits": max(hits) if hits else 0,
        "branches_with_missing_parts": sum(1 for r in rows if r["missing"]),
        "seconds": round(time.time() - t0, 1),
    }
    OUT.write_text(json.dumps({"summary": summary, "rows": rows}, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
