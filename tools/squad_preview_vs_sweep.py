"""Squad preview model vs the measured tree at 2560x1440 / Information Display Small / Text Scaling Larger.

The preview model is the design grid -> screen mapping verified against the tree:
  origin (28.3, 97.7); stride 82.0; cell 65.4; gap 16.6; design 20x10 -> screen 30x16;
  design column x -> screen column x+10 (x=16 -> 26); design row r -> screen row r; width scales by 30/20.
Measured rects are read from tree-SquadScreen.json (panel_tree), not pasted.
"""
import json
import time
from pathlib import Path

TREE = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\sweep\nav\20261120T093637Z\tree-SquadScreen.json")
OUT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\preview")
ORIGIN = (28.3, 97.7)
STRIDE, CELL, GAP = 82.0, 65.4, 16.6
DESIGN_COLS, DESIGN_ROWS = 20, 10
SCREEN_COLS, SCREEN_ROWS = 30, 16
COL_SHIFT = 10

# composition cell -> (design x, y, w, h). FirstTeamOverview stretches (max 100x100).
CELLS = {
    "Tactics": (16, 0, 4, 4),
    "Training": (16, 4, 4, 4),
    "Atmosphere": (16, 8, 4, 2),
    "HumanActionsControlPanelBlock": (0, 0, 16, 1),
    "FirstTeamOverview": (0, 1, 16, 9),
}
HOST = {
    "Tactics": "BindableVariableSizedGridElement#Tactics",
    "Training": "BindableVariableSizedGridElement#Training",
    "Atmosphere": "BindableVariableSizedGridElement#Atmosphere",
    "HumanActionsControlPanelBlock": "BindableVariableSizedGridElement#HumanActionsControlPanelBlock",
    "FirstTeamOverview": "BindableVariableSizedGridElement#FirstTeamOverview",
}


def span(n):
    return n * CELL + (n - 1) * GAP


def predicted(name, screen_w, screen_h):
    x, y, w, h = CELLS[name]
    if x >= 16:
        # fixed right column: design x=16 -> screen column 26 of 30; width stays 4 cells
        sx = ORIGIN[0] + (16 + COL_SHIFT) * STRIDE
        sw = span(4)
    else:
        # stretchy left cells (max 100x100) fill columns 0..25 (26 cells)
        sx = ORIGIN[0]
        sw = span(26)
    sy = ORIGIN[1] + y * STRIDE
    if name == "FirstTeamOverview":
        return [round(sx, 1), round(sy, 1), round(sw, 1), round(span(15), 1)]
    return [round(sx, 1), round(sy, 1), round(sw, 1), round(span(h), 1)]


def measured():
    d = json.loads(TREE.read_text(encoding="utf-8"))
    out = {}
    for name, label in HOST.items():
        hit = next(n for n in d["nodes"] if n["label"].startswith(label + ".") and n["label"].split(".")[0] == label)
        out[name] = [round(v, 1) for v in hit["rect"]]
    return out


def main():
    m = measured()
    model = {n: predicted(n, 2468.8, 1319.3) for n in CELLS}
    rows = []
    for n in CELLS:
        p, q = model[n], m[n]
        rows.append({"cell": n, "design": CELLS[n], "preview": p, "measured": q,
                     "delta": [round(p[i] - q[i], 1) for i in range(4)],
                     "match": all(abs(p[i] - q[i]) <= 1.0 for i in range(4))})
    rec = {"stamp": time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()),
           "setting": "2560x1440 / Information Display Small / Text Scaling Larger",
           "mapping": {"origin": ORIGIN, "stride": STRIDE, "cell": CELL, "gap": GAP,
                       "design_grid": [DESIGN_COLS, DESIGN_ROWS], "screen_grid": [SCREEN_COLS, SCREEN_ROWS],
                       "col_shift": COL_SHIFT, "row": "r -> r", "width_scale": "30/20",
                       "first_team_stretch": "26 x 15 cells (content stretch)"},
           "tree": str(TREE), "rows": rows,
           "all_match": all(r["match"] for r in rows)}
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / ("squad-preview-vs-sweep-%s.json" % rec["stamp"])
    p.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print("written", p)
    for r in rows:
        print("%-32s preview %s measured %s delta %s %s" % (r["cell"], r["preview"], r["measured"], r["delta"],
                                                           "MATCH" if r["match"] else "DIFF"))
    print("all match:", rec["all_match"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
