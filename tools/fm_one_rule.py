"""AA1 (offline): the one-rule candidate (V1..V4) against the 10 measured screens.

    python tools/fm_one_rule.py <session-folder>

Measured: the 8 multi-tile profile compositions (C3 session trees + Y1 compositions), SquadComposition-Large (the C3
SquadScreen tree; the 3 runtime-added hosts SquadHierachy/MedicalCentre/Loans are not cells and are excluded) and
PlayerReportOverviewComposition-Large (H2/I2). PASS = every host within 1.5 px on x, y, w, h. Writes one-rule.json.
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from skin_editor.render import screen  # noqa: E402
from skin_editor.render.one_rule import EXTRA_VARIANTS, VARIANTS, place_rule  # noqa: E402
import fm_rules_on_profile as z  # noqa: E402

OVERVIEW = {  # H2/I2 (tests/test_preview_profile.py); the Happiness cell shows the TacticalEffectiveness tile
    "PlayerAttributesBlock": [28.3, 286.1, 2443.4, 803.7], "TacticalEffectiveness": [28.3, 1105.5, 311.5, 230.5],
    "FItness": [356.4, 1105.5, 311.5, 230.5], "PlayerForm": [683.6, 1105.5, 312.5, 230.5],
    "PlayerTrainingOverview": [1011.7, 1105.5, 312.5, 230.5], "PlayerSeasonStats": [1339.8, 1105.5, 640.6, 230.5],
    "CareerStats": [1996.1, 1105.5, 311.5, 230.5]}
RENAMED = {"TacticalEffectiveness": "Happiness"}


def screens(folder, a):
    pcs = {p["panel"]: p for p in json.loads((folder / "panel-compositions.json").read_text(encoding="utf-8"))}
    out = []
    for p, pc in sorted(pcs.items()):
        if pc["hosts"] >= 2 and pc.get("composition"):
            rect, hosts = z.measured_for(folder, p)
            out.append({"name": pc["composition"], "rect": rect, "hosts": hosts})
    rect, hosts = z.measured_for(folder, "SquadScreen")
    cells = {c["element_id"] for c in a.cells["SquadComposition-Large"]}
    out.append({"name": "SquadComposition-Large", "rect": rect, "hosts": {k: v for k, v in hosts.items() if k in cells},
                "excluded": sorted(k for k in hosts if k not in cells)})
    out.append({"name": "PlayerReportOverviewComposition-Large", "rect": list(screen.PANEL_CONTENT_RECTS["PlayerReport"]),
                "hosts": {RENAMED.get(k, k): v for k, v in OVERVIEW.items()}})
    return out


def tall_configs(con, comp):
    """{cell element id: tallest configuration its tile description(s) offer} from the layout map."""
    out = {}
    q = ("select k.element_id, max(t.size_h) from cell_configs cc join compositions p on p.path_id=cc.composition_path_id "
         "join composition_cells k on k.composition_path_id=cc.composition_path_id and k.cell_index=cc.cell_index "
         "join tile_description_configs t on t.desc_path_id=cc.description_path_id where p.name=? group by k.element_id")
    for eid, h in con.execute(q, (comp,)):
        out[eid] = h
    return out


def predict(a, comp, variant, rect, reflow, tall=None, col_mode="seq"):
    cols, rows = screen.grid_dims_content(rect[2], rect[3])
    placed = place_rule(a, comp, (cols, rows), variant, reflow, tall, col_mode)
    out = {}
    for eid, g in placed.items():
        px = screen.cell_px(g["col"], g["row"], g["w"], g["h"])
        out[eid] = [round(rect[0] + px["left"], 1), round(rect[1] + px["top"], 1), round(px["width"], 1), round(px["height"], 1)]
    return (cols, rows), placed, out


def main(argv):
    folder = Path(argv[1])
    a = screen.Assembler(json.loads(z.DUMP.read_text(encoding="utf-8-sig")))
    con = sqlite3.connect("file:%s?mode=ro" % z.SQLITE, uri=True)
    result = []
    for s in screens(folder, a):
        reflow = con.execute("select reflow_mode from compositions where name=?", (s["name"],)).fetchone()[0]
        rec = {"composition": s["name"], "reflow": reflow, "excluded_hosts": s.get("excluded", []), "variants": {}}
        tall = tall_configs(con, s["name"])
        for v in VARIANTS + EXTRA_VARIANTS + tuple(x + "+C2" for x in VARIANTS + EXTRA_VARIANTS):
            grid, placed, pred = predict(a, s["name"], v[:2], s["rect"], reflow, tall, "equal" if v.endswith("+C2") else "seq")
            rows, ok = z.compare(s["hosts"], pred)
            rec["variants"][v] = {"grid": list(grid), "pass": ok, "failing": sum(1 for r in rows if r.get("max", 99) > z.TOL or r["predicted"] is None),
                                  "hosts": rows,
                                  "off_grid": [e for e, g in placed.items() if g["col"] < 0 or g["col"] + g["w"] > grid[0] or g["row"] < 0]}
        result.append(rec)
    (folder / "one-rule.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print("written:", folder / "one-rule.json", len(result))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
