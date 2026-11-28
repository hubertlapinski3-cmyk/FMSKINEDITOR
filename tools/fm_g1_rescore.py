"""G1 (offline): re-measure the L3b Recruitment capture per grid and re-score the bottom-bar composition against the
frozen V5+C2 (one_rule.py, cdd1764; unchanged). Label: "re-scored after a measurement-tool fix; rule unchanged".
    python tools/fm_g1_rescore.py <tree-PlayerSearchReport.json> <out.json>"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from skin_editor.render import screen  # noqa: E402
from skin_editor.render.one_rule import place_rule  # noqa: E402
import fm_one_rule as one  # noqa: E402
import fm_profile_tabs as pt  # noqa: E402
import fm_rules_on_profile as z  # noqa: E402

COMPOSITION = "PlayerSearchReportGridCompositionBottomBarLarge"


def slices(con, comp):
    """{region: [{element_id, offset (x, y), size (w, h)}]} of the composition's optional slices."""
    raw = con.execute("select optional_slices_json from compositions where name=?", (comp,)).fetchone()[0]
    out = {}
    for k, v in json.loads(raw).items():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            out[k] = [{"element_id": e["m_elementID"], "offset": [e["m_location"]["x"], e["m_location"]["y"]],
                       "size": [e["m_location"]["width"], e["m_location"]["height"]]} for e in v]
    return out


def rescore(tree, a, con):
    grids = pt.measure_grids(tree)
    bar = min(grids, key=lambda g: g["content_rect"][2] * g["content_rect"][3])      # the bottom-bar grid
    cells = {c["element_id"] for c in a.cells[COMPOSITION]}
    rect, inset = bar["content_rect"], bar["inset"]
    cols, rows = bar["grid"]["columns"], bar["grid"]["rows"]
    reflow = con.execute("select reflow_mode from compositions where name=?", (COMPOSITION,)).fetchone()[0]
    placed = place_rule(a, COMPOSITION, (cols, rows), "V5", reflow, one.tall_configs(con, COMPOSITION), "equal")
    pred = {}
    for eid, g in placed.items():
        px = screen.cell_px(g["col"], g["row"], g["w"], g["h"], padding=inset)
        pred[eid] = [round(rect[0] + px["left"], 1), round(rect[1] + px["top"], 1), round(px["width"], 1), round(px["height"], 1)]
    measured = {h["element_id"]: h["rect"] for h in bar["hosts"] if h["element_id"] in cells}
    rows_, ok = z.compare(measured, pred)
    sl = slices(con, COMPOSITION)
    design_right = max(c["x"] + c["w"] for c in a.cells[COMPOSITION])
    mright = [{"host": h["element_id"], "rect": h["rect"], "col": h["col"], "row": h["row"],
               "slice": next((dict(s, region=k) for k, v in sl.items() for s in v if s["element_id"] == h["element_id"]), None)}
              for h in bar["hosts"] if h["element_id"] not in cells]
    return {"label": "re-scored after a measurement-tool fix; rule unchanged", "grids": grids, "bar_grid": bar["grid"],
            "bar_inset": inset, "composition": COMPOSITION, "pass": ok, "rows": rows_, "predicted": pred,
            "design_right_edge": design_right, "m_right_record": mright, "slices": sl}


def main(argv):
    a = screen.Assembler(json.loads(z.DUMP.read_text(encoding="utf-8-sig")))
    con = sqlite3.connect("file:%s?mode=ro" % z.SQLITE, uri=True)
    res = rescore(json.loads(Path(argv[1]).read_text(encoding="utf-8")), a, con)
    Path(argv[2]).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("written:", argv[2])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
