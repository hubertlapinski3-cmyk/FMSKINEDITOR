"""Verify the uidoc.join engine RPC: read-only calls against the configured workspace (the composition named, and
resolved from a layout's bundle + path_id). Nothing is written."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from skin_editor.engine import Engine


def main():
    eng = Engine()
    out = eng.uidoc_join({}, {"composition": "SquadComposition-Standard"})
    print("composition:", out["composition"], "| breakpoint:", out["breakpoint"], out["breakpoint_status"])
    print("counts:", json.dumps(out["counts"]))
    print("instances:", len(out["instances"]))
    for i in out["instances"][:2]:
        print("  top", i["top"]["name"], "cell", i["cell_index"], "joined rows:", len(i["rows"]), "not drawn:", len(i["not_drawn"]))
    # resolved from a layout: the Tactics tile layout of the Squad screen (its path id comes from the render catalog)
    import json as j
    d = j.load(open(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json", encoding="utf-8-sig"))
    tiles = [t for t in d["tiles"] if t["composition"] == "SquadComposition-Standard"]
    tile_row = next(l for l in d["layouts"] if l["id"] == next(t for t in tiles if t["cell_index"] == 2)["tile_layout_id"])
    cat = [r for r in eng._renderer().layouts.catalog() if r["name"] == tile_row["name"]]
    print("catalog rows for", tile_row["name"], ":", [(r["bundle"], r["path_id"]) for r in cat])
    out2 = eng.uidoc_join({}, {"bundle": cat[0]["bundle"], "path_id": cat[0]["path_id"]})
    print("resolved:", out2["composition"], "| layout:", out2["layout"].get("guid", "")[:8],
          "| joinable:", out2.get("joinable"), "| instances:", len(out2.get("instances", [])),
          "| shared_by_cells:", out2.get("shared_by_cells"))
    # an INCLUDED layout stays on render-path addressing
    inc = next(r for r in d["includes"])
    inc_row = next(l for l in d["layouts"] if l["id"] == inc["to_layout_id"])
    inc_cat = [r for r in eng._renderer().layouts.catalog() if r["name"] == inc_row["name"]]
    out3 = eng.uidoc_join({}, {"bundle": inc_cat[0]["bundle"], "path_id": inc_cat[0]["path_id"]})
    print("included layout:", inc_row["name"], "| joinable:", out3.get("joinable"), "| included_by_the_screen:", out3.get("included_by_the_screen"))
    # and a layout no composition reaches
    lone_cat = [r for r in eng._renderer().layouts.catalog() if r["name"] == "AboutClubTile_2x2"]
    out4 = eng.uidoc_join({}, {"bundle": lone_cat[0]["bundle"], "path_id": lone_cat[0]["path_id"]})
    print("unrelated layout:", lone_cat[0]["name"], "| composition:", out4["composition"], "| joinable:", out4.get("joinable"))


if __name__ == "__main__":
    main()
