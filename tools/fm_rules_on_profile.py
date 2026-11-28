"""Z1 (offline): the preview's three placement rules against the multi-tile profile compositions measured in C3.

    python tools/fm_rules_on_profile.py <session-folder>

Rules: current preview = Assembler.place (packing), expanding = Assembler.place_expanding, growth = Assembler.place_growth.
Measured = the host rects in the session's panel trees; predicted = content rect + cell_px (12 px padding), PASS within 1.5 px.
Writes rules-on-profile.json in the session folder. Does not change any preview code.
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from skin_editor.render import screen  # noqa: E402
from fm_profile_tabs import grid_content_rect  # noqa: E402

DUMP = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json")
SQLITE = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-C-27.1.0.2505117.sqlite")
TOL = 1.5
RULES = ("current", "expanding", "growth")


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def measured_for(folder, panel):
    """(content rect, {host name: rect}) from the first capture that holds this panel's tree."""
    for f in sorted(Path(folder).glob("click-*-tree-%s.json" % panel)):
        t = json.loads(f.read_text(encoding="utf-8"))
        rect = grid_content_rect(t)
        hosts = {n["name"]: n["rect"] for n in t["nodes"]
                 if n.get("type") == "BindableVariableSizedGridElement" and n.get("visible")}
        if rect and hosts:
            return rect, hosts
    return None, {}


def predict(a, comp, rule, rect):
    cols, rows = screen.grid_dims_content(rect[2], rect[3])
    placed = {"current": a.place, "expanding": a.place_expanding, "growth": a.place_growth}[rule](comp, cols, rows)
    out = {}
    for eid, g in placed.items():
        px = screen.cell_px(g["col"], g["row"], g["w"], g["h"])
        out[eid] = [round(rect[0] + px["left"], 1), round(rect[1] + px["top"], 1), round(px["width"], 1), round(px["height"], 1)]
    return (cols, rows), out


def compare(measured, predicted):
    rows, ok = [], True
    pn = {norm(k): (k, v) for k, v in predicted.items()}
    for host, m in measured.items():
        k, p = pn.get(norm(host), (None, None))
        if p is None:
            rows.append({"host": host, "measured": m, "predicted": None, "delta": None, "dir": "no predicted cell"})
            ok = False
            continue
        d = [round(b - a, 1) for a, b in zip(m, p)]           # predicted - measured: x, y, w, h
        worst = max(abs(x) for x in d)
        rows.append({"host": host, "measured": m, "predicted": p, "delta": d, "max": worst})
        ok = ok and worst <= TOL
    return rows, ok


def direction(row):
    if row["predicted"] is None:
        return "no predicted cell"
    names = ("x", "y", "w", "h")
    bits = ["%s %+.1f px (%s)" % (n, v, "predicted larger/right/below" if v > 0 else "predicted smaller/left/above")
            for n, v in zip(names, row["delta"]) if abs(v) > TOL]
    return ", ".join(bits)


def main(argv):
    folder = Path(argv[1])
    dump = json.loads(DUMP.read_text(encoding="utf-8-sig"))
    a = screen.Assembler(dump)
    con = sqlite3.connect("file:%s?mode=ro" % SQLITE, uri=True)
    pcs = json.loads((folder / "panel-compositions.json").read_text(encoding="utf-8"))
    out = []
    for pc in pcs:
        if pc["hosts"] < 2 or not pc.get("composition"):
            continue
        comp = pc["composition"]
        rect, measured = measured_for(folder, pc["panel"])
        reflow = con.execute("select reflow_mode from compositions where name=?", (comp,)).fetchone()
        rec = {"panel": pc["panel"], "composition": comp, "status": pc["status"], "reflow": reflow[0] if reflow else None,
               "design_grid": list(a.design_size(comp)), "measured_grid": [pc["grid"]["columns"], pc["grid"]["rows"]],
               "content_rect": rect,
               "cells": [{k: c[k] for k in ("element_id", "x", "y", "w", "h", "min_w", "min_h", "max_w", "max_h")} for c in a.cells[comp]],
               "rules": {}}
        for rule in RULES:
            grid, pred = predict(a, comp, rule, rect)
            rows, ok = compare(measured, pred)
            rec["rules"][rule] = {"grid": list(grid), "pass": ok, "hosts": rows}
        out.append(rec)
    (folder / "rules-on-profile.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("written:", folder / "rules-on-profile.json", len(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
