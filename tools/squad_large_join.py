"""Offline join record for SquadComposition-Large at the owner's 2560x1440 setting.

Reads the layout dump (composition cells + SquadTileCompositionSet tiles + cell configs) and, if a sweep with a
SquadScreen panel exists, the measured grid rectangles. Writes the record OUTSIDE the repo.
"""
import glob
import json
import time
from pathlib import Path

DUMP = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json")
OUT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\joins")
SWEEPS = r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\sweep\2026*\panels-2560x1440.json"


def main():
    d = json.loads(DUMP.read_text(encoding="utf-8"))
    comp = next(c for c in d["compositions"] if c["name"] == "SquadComposition-Large")
    cells = [c for c in d["cells"] if c["composition"] == "SquadComposition-Large"]
    tiles = [t for t in d["tiles"] if t["composition"] == "SquadComposition-Large"]
    cfgs = [c for c in d["cell_configs"] if c["composition"] == "SquadComposition-Large"]
    measured = None
    sweep_used = None
    for p in sorted(glob.glob(SWEEPS)):
        s = json.loads(Path(p).read_text(encoding="utf-8"))
        pan = next((x for x in s.get("panels", []) if x.get("panel_id") == "SquadScreen"), None)
        if pan:
            measured = pan
            sweep_used = p
            break
    rec = {
        "stamp": time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()),
        "setting": "2560x1440 / Information Display Small / Text Scaling Larger",
        "composition": comp,
        "cells": sorted(cells, key=lambda c: c["cell_index"]),
        "tiles": sorted(tiles, key=lambda t: (t["breakpoint"], t["cell_index"])),
        "cell_configs": sorted(cfgs, key=lambda c: (c["cell_index"], c["cfg_index"])),
        "grid_model": "16 columns x 10 rows (HumanActions 16x1 + FirstTeamOverview 16x9)",
        "measured_sweep": sweep_used,
        "measured_squad_grids": None if not measured else [
            {"path": g["path"], "rect": g["rect"],
             "cells": [{"x": c["x"], "y": c["y"], "w": c["w"], "h": c["h"], "label": c.get("label")}
                       for c in g.get("cells", [])]}
            for g in measured.get("grids", [])],
        "note": "The join is complete on the dump side (cells/tiles/configs). No sweep in rea-game-derived/sweep "
                "contains a SquadScreen panel at 2560x1440, so the measured side is absent; capturing it needs the "
                "owner's game (no launch). The Large tile config at breakpoint 3 says FirstTeamOverview 12x5 while "
                "the composition cell says 16x9 (min 12x8): a real discrepancy to resolve at the same setting.",
    }
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / ("squad-large-join-%s.json" % rec["stamp"])
    p.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print("written", p)
    for c in rec["cells"]:
        print(" cell", c["cell_index"], c["element_id"], c["x"], c["y"], c["w"], c["h"], "min", c["min_w"], c["min_h"])
    for t in rec["tiles"]:
        print(" tile bp", t["breakpoint"], "cell", t["cell_index"], t["size"], "id", t["tile_layout_id"])
    print("measured:", sweep_used, "grids", None if not measured else len(measured.get("grids", [])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
