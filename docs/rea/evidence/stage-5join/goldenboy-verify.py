"""Verify the owner's five facts against the freshly produced goldenboy-diff.json, independently recomputing the
aggregates. Prints PASS/FAIL per fact and the per-sheet breakdown. Read only."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

D = Path(__file__).resolve().parent / "goldenboy-diff.json"
TILES = "ui-tileslayouts_assets_all.bundle"
STYLES = ("ui-styles_assets_common.bundle", "ui-styles_assets_default.bundle")
VT = [n for n in D and [b for b in json.loads(D.read_text(encoding="utf-8"))["bundles"] if "visualtree" in b]]


def main():
    d = json.loads(D.read_text(encoding="utf-8"))
    results = []

    def fact(n, ok, detail=""):
        results.append((n, ok, detail))
        print("FACT %d: %s %s" % (n, "PASS" if ok else "FAIL", detail))

    tiles = d["bundles"][TILES]
    # fact 1
    comp = next(o for o in tiles["objects"] if o.get("label") == "PlayerReportOverviewComposition-Large")
    kits = [a for a in comp["added_cells"] if a["element_id"] == "KitsBlock"]
    stats = [x for x in comp["changed_m_location"] if x["element_id"] == "PlayerSeasonStats"]
    stats_max = [x for x in comp["changed_m_maxSize"] if x["element_id"] == "PlayerSeasonStats"]
    fact(1, kits and tuple(kits[0]["location"]) == (16, 0, 2, 2) and stats and tuple(stats[0]["to"][:3]) == (4, 0, 6) and stats_max and tuple(stats_max[0]["to"]) == (6, 2),
         "KitsBlock added at %s; PlayerSeasonStats moved to %s, m_maxSize -> %s" % (
             kits[0]["location"] if kits else None, stats[0]["to"] if stats else None, stats_max[0]["to"] if stats_max else None))
    # fact 2
    dc = tiles.get("description_configurations", {}).get("changed", [])
    kits_desc = next((x for x in dc if x["description"] == "KitsBlockDescription"), None)
    ok2 = kits_desc and kits_desc["added"] and tuple(kits_desc["added"][0]["size"]) == (2, 2) and kits_desc["added"][0]["layout_name"] == "PlayerHierarchyTile_2x2"
    fact(2, bool(ok2), ("KitsBlockDescription added %s" % kits_desc["added"] if kits_desc else "KitsBlockDescription change not found"))
    # fact 3
    hit = next((o for rec in d["bundles"].values() for o in rec.get("objects", []) if o.get("label") == "PlayerHierarchyTile_2x2"), None)
    maps = sorted((m["to"] for r in (hit or {}).get("binding_mappings_goldenboy", []) for m in r["maps"]))
    ok3 = hit is not None and hit.get("shape_vanilla_equal") is False and "player.team" in maps and "player.ReportTeam.Club" in maps
    fact(3, ok3, "rewritten (shape %d->%d), remapper mappings: %s" % (hit["layout_shape_vanilla"], hit["layout_shape_goldenboy"], maps) if hit else "layout not found")
    # fact 4: per-sheet rule breakdown (SUM over the objects of one (bundle, sheet): the inline sheets share a name)
    per_sheet = {}
    for name, rec in d["bundles"].items():
        for o in rec.get("objects", []):
            if "sheet" in o:
                key = "%s/%s" % (name, o["sheet"])
                agg = per_sheet.setdefault(key, {"vanilla": 0, "goldenboy": 0, "delta": 0, "objects": 0})
                agg["vanilla"] += o["rules_vanilla"]
                agg["goldenboy"] += o["rules_goldenboy"]
                agg["delta"] += o["appended_or_removed"]
                agg["objects"] += 1
    total_delta = sum(v["delta"] for v in per_sheet.values())
    aaa = next((v for k, v in per_sheet.items() if k.endswith("/AlwaysAppliedStyleSheet")), None)
    fact(4, aaa is not None and aaa["delta"] == 111 and aaa["goldenboy"] == 5731 and aaa["vanilla"] == 5620 and total_delta == 638,
         "AlwaysAppliedStyleSheet %d -> %d (+%d); total across all changed sheet objects %+d" % (
             aaa["vanilla"], aaa["goldenboy"], aaa["delta"], total_delta) if aaa else "AlwaysAppliedStyleSheet not found")
    # fact 5
    ok5 = all(rec["object"]["object_set_equal"] and not rec["object"]["missing_path_ids"] and not rec["object"]["extra_path_ids"]
              for rec in d["bundles"].values() if "object" in rec)
    fact(5, ok5, "every bundle: object set equal, no missing or extra path ids")
    print("\nper-sheet breakdown (summed over the changed sheet objects of each sheet; the layouts' inline sheets share the name 'inlineStyle'):")
    for k in sorted(per_sheet):
        v = per_sheet[k]
        if v["delta"]:
            print("  %-90s %5d -> %5d (%+d) in %d object(s)" % (k, v["vanilla"], v["goldenboy"], v["delta"], v["objects"]))
    print("\nALL FIVE FACTS:", "REPRODUCED" if all(r[1] for r in results) else "MISMATCH")


if __name__ == "__main__":
    main()
