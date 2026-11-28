"""Test 2 (docs/ATLAS-CONTRACT.md section 7): compare joins to the contract's scored list. A scored element counts as present when an observation exists for it, and
correct when layout name+guid, bundle, and the winning rule (sheet, bundle, ordinal, rule, selector, line) for the committed property equal the contract's, with source 'rule'.
  python tools/atlas_test2.py JOINS.jsonl   -> JSON on stdout, exit 0"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sel = json.loads((ROOT / "atlas" / "contract-elements.json").read_text(encoding="utf-8"))
joins = [json.loads(l) for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines()]
rows, present, correct = [], 0, 0
for e in sel["scored"]:
    hits = [d for d in joins if d["record"]["element"]["name"] == e["element"]]
    if not hits:
        rows.append({"element": e["element"], "present": False})
        continue
    present += 1
    rec = hits[0]["record"]
    j = next((x for x in rec["joins"] if x["property"] == e["property"]), None)
    exp = e["expected_rule"]
    got = None if j is None else {"layout": j["layout"], "bundle": j["bundle"], "source": j["source"], "rule": j["rule"]}
    ok = bool(j and j["layout"] and j["layout"]["name"] == e["layout"] and j["layout"]["guid"] == e["guid"] and j["bundle"] == e["bundle"] and j["source"] == "rule" and j["rule"]
              and (j["rule"]["selector"], j["rule"]["sheet"], j["rule"]["sheet_bundle"], j["rule"]["sheet_ordinal"], j["rule"]["rule"], j["rule"]["line"]) ==
              (exp["selector"], exp["sheet"], exp["sheet_bundle"], exp["sheet_ordinal"], exp["rule"], exp["line"]))
    correct += ok
    rows.append({"element": e["element"], "present": True, "correct": ok, "returned": got, "expected": {"layout": e["layout"], "guid": e["guid"], "bundle": e["bundle"], "property": e["property"], "rule": exp}})
print(json.dumps({"scored_in_contract": len(sel["scored"]), "denominator": sel["scored_threshold"]["of"], "threshold": sel["scored_threshold"]["required"],
                  "present": present, "correct": correct, "state_dependent_or_excluded": sel["scored_threshold"]["of"] - present, "rows": rows}, indent=1))
