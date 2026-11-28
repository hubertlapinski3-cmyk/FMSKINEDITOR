"""Test C design writer (data-only): move/resize two SquadComposition-Large cells inside the 20x10 design grid.

Design (right column x=16..19, rows 0..9, no overlap):
  Tactics    4x4 rows 0-3 (unchanged)
  Training   4x3 rows 4-6 (down from 4x4)
  Atmosphere 4x3 rows 7-9 (up one row, down from 4x2)

Writes a patch plan and, with --apply-dump, a patched copy of the layout dump. It does NOT write the binary
tiles bundle (that is the next piece); the plan names the tile/cfg records that must change.
"""
import argparse
import copy
import json
import time
from pathlib import Path

DUMP = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json")
OUT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\joins")
DESIGN = {"Tactics": (16, 0, 4, 4), "Training": (16, 4, 4, 3), "Atmosphere": (16, 7, 4, 3)}
ORIGIN = (28.3, 97.7)
STRIDE, CELL, GAP, COL_SHIFT = 82.0, 65.4, 16.6, 10


def span(n):
    return n * CELL + (n - 1) * GAP


def predict(x, y, w, h):
    return [round(ORIGIN[0] + (x + COL_SHIFT) * STRIDE, 1), round(ORIGIN[1] + y * STRIDE, 1),
            round(span(w), 1), round(span(h), 1)]


def validate(cells):
    rects = {n: (v[0], v[1], v[2], v[3]) for n, v in cells.items()}
    for n, (x, y, w, h) in rects.items():
        if x < 16 or x + w > 20 or y < 0 or y + h > 10:
            return "%s outside the 20x10 design grid" % n
    names = list(rects)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            ax, ay, aw, ah = rects[names[i]]
            bx, by, bw, bh = rects[names[j]]
            if ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
                return "%s overlaps %s" % (names[i], names[j])
    return None


def build(dump, apply_dump=False):
    cells = {c["element_id"]: dict(c) for c in dump["cells"] if c["composition"] == "SquadComposition-Large"}
    before = {n: [cells[n]["x"], cells[n]["y"], cells[n]["w"], cells[n]["h"]] for n in DESIGN}
    for name, (x, y, w, h) in DESIGN.items():
        cells[name].update({"x": x, "y": y, "w": w, "h": h, "max_w": w, "max_h": h})
    design = {n: [cells[n]["x"], cells[n]["y"], cells[n]["w"], cells[n]["h"]] for n in DESIGN}
    why = validate(design)
    if why:
        raise SystemExit("invalid design: " + why)
    tiles = [t for t in dump["tiles"] if t["composition"] == "SquadComposition-Large" and t["breakpoint"] == 3
             and t["cell_element_id"] in DESIGN]
    plan = {
        "stamp": time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()),
        "composition": "SquadComposition-Large", "breakpoint": 3, "grid": [20, 10],
        "before": before, "design": design,
        "max": {n: [DESIGN[n][2], DESIGN[n][3]] for n in DESIGN},
        "predicted_2560x1440": {n: predict(*DESIGN[n]) for n in DESIGN},
        "tile_records_to_change": [{"cell_element_id": t["cell_element_id"], "tile_layout_id": t["tile_layout_id"],
                                    "old_size": t["size"], "new_size": {"w": DESIGN[t["cell_element_id"]][2],
                                                                        "h": DESIGN[t["cell_element_id"]][3]}}
                                   for t in tiles],
        "next_binary_step": "patch ui-tileslayouts_assets_all.bundle: m_location + m_maxSize for these cells and "
                            "their cell configs; a 4x3 tile config may need a new cfg record (tile 7248 is 4x4).",
        "large_min_width": None,          # needs the live width measurement (Test C)
        "narrow_composition": "SquadComposition-Standard",
    }
    if apply_dump:
        patched = copy.deepcopy(dump)
        for c in patched["cells"]:
            if c["composition"] == "SquadComposition-Large" and c["element_id"] in DESIGN:
                x, y, w, h = DESIGN[c["element_id"]]
                c.update({"x": x, "y": y, "w": w, "h": h, "max_w": w, "max_h": h})
        for t in patched["tiles"]:
            if (t["composition"] == "SquadComposition-Large" and t["breakpoint"] == 3
                    and t["cell_element_id"] in DESIGN):
                t["size"] = {"w": DESIGN[t["cell_element_id"]][2], "h": DESIGN[t["cell_element_id"]][3]}
        plan["patched_dump"] = "written"
        return plan, patched
    return plan, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--apply-dump", action="store_true")
    a = ap.parse_args()
    dump = json.loads(DUMP.read_text(encoding="utf-8"))
    plan, patched = build(dump, a.apply_dump)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    p = Path(a.out) / ("squad-test-c-plan-%s.json" % plan["stamp"])
    p.write_text(json.dumps(plan, indent=1), encoding="utf-8")
    print("written", p)
    for n in DESIGN:
        print(" %-12s design %s -> predicted %s" % (n, plan["design"][n], plan["predicted_2560x1440"][n]))
    if patched is not None:
        q = Path(a.out) / ("layout-dump-squad-test-c-%s.json" % plan["stamp"])
        q.write_text(json.dumps(patched), encoding="utf-8")
        print("patched dump", q)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
