"""CL3 C3 (offline): every measured case from AA1, C4, L3, G1 and CL Part B/C rerun against the WIRED PREVIEW (skin_editor.render.preview.rule_place / rule_rects / profile_hosts),
not against the research harnesses' own predictor. PASS = every scored host within 1.5 px on x, y, w, h.
    python tools/fm_preview_rerun.py <out json>
"""
import copy
import glob
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from skin_editor import custom_layouts as cl  # noqa: E402
from skin_editor.render import preview, screen  # noqa: E402
import fm_g1_rescore as g1  # noqa: E402
import fm_main_screens as ms  # noqa: E402
import fm_one_rule as one  # noqa: E402
import fm_profile_tabs as pt  # noqa: E402
import fm_rules_on_profile as z  # noqa: E402
from fm_one_rule_oos import AA1_TEN  # noqa: E402

CLICKS = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\clicks")
STAGE = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\stage-5i")
COPIES = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\custom-layouts\2026-11-21")
EVID = ROOT / "docs" / "rea" / "evidence"


def score(case, composition, measured, predicted):
    rows, _ok = z.compare(measured, predicted)
    scored = [r for r in rows if r["predicted"] is not None]
    worst = max((r["max"] for r in scored), default=0)
    failing = [r["host"] for r in scored if r["max"] > z.TOL]
    return {"case": case, "composition": composition, "scored_hosts": len(scored), "pass": bool(scored) and not failing, "worst_px": round(worst, 2), "failing": failing}


def main(out):
    a = screen.Assembler(json.loads(z.DUMP.read_text(encoding="utf-8-sig")))
    con = sqlite3.connect("file:%s?mode=ro" % z.SQLITE, uri=True)
    res = []

    def reflow_of(comp):
        return con.execute("select reflow_mode from compositions where name=?", (comp,)).fetchone()[0]

    # AA1: the 10 screens (C3 session folder)
    c3 = CLICKS / "20261121-111659"
    for s in one.screens(c3, a):
        _grid, pred = preview.rule_rects(a, s["name"], s["rect"], reflow_of(s["name"]))
        res.append(score("AA1", s["name"], s["hosts"], pred))
    # C4: the out-of-sample compositions of the C4 session
    c4 = CLICKS / "20261121-120433"
    for pc in json.loads((c4 / "panel-compositions.json").read_text(encoding="utf-8")):
        comp = pc.get("composition")
        if not comp or comp in AA1_TEN:
            continue
        rect, hosts = z.measured_for(c4, pc["panel"])
        if hosts:
            _grid, pred = preview.rule_rects(a, comp, rect, reflow_of(comp))
            res.append(score("C4", comp, hosts, pred))
    # L3 / L3b: the main-screen visits (composition resolved by element ids only, as in L3)
    for folder, label in ((STAGE / "test-main-screens", "L3"), (STAGE / "test-main-screens-b", "L3b")):
        if not (folder / "predictions2.json").is_file():
            continue
        for panel, m in sorted(ms.measured_screens(folder).items()):
            if panel == "PlayerSearchReport":          # two grids on one panel: the L3b single-grid score was a tool defect (G1); it is scored per grid below
                continue
            r = ms.pcomp.resolve(con, panel, list(m["hosts"]))
            comp = r.get("composition")
            if comp:
                _grid, pred = preview.rule_rects(a, comp, m["rect"], reflow_of(comp))
                res.append(score(label, "%s (%s)" % (comp, panel), m["hosts"], pred))
    # G1: the Recruitment bottom bar (the smaller grid of PlayerSearchReport), measured per grid
    trees = sorted(glob.glob(str(STAGE / "test-main-screens-b" / "v*" / "tree-PlayerSearchReport.json")))
    if trees:
        tree = json.loads(Path(trees[0]).read_text(encoding="utf-8"))
        grids = pt.measure_grids(tree)
        bar = min(grids, key=lambda g: g["content_rect"][2] * g["content_rect"][3])
        comp = g1.COMPOSITION
        cells = {c["element_id"] for c in a.cells[comp]}
        rect, inset = bar["content_rect"], bar["inset"]
        placed = preview.rule_place(a, comp, bar["grid"]["columns"], bar["grid"]["rows"], reflow_of(comp))
        pred = {}
        for eid, g in placed.items():
            px = screen.cell_px(g["col"], g["row"], g["w"], g["h"], padding=inset)
            pred[eid] = [round(rect[0] + px["left"], 1), round(rect[1] + px["top"], 1), round(px["width"], 1), round(px["height"], 1)]
        res.append(score("G1", comp, {h["element_id"]: h["rect"] for h in bar["hosts"] if h["element_id"] in cells}, pred))
    # CL Part B (profile file edited, 6x4) and Part C (file absent: bundle layout), through profile_hosts
    dump = a.d
    real = cl.read(COPIES / "PlayerReportOverviewComposition-Large")
    edited = copy.deepcopy(real)
    cl.set_max_size(edited, "FItness", 6, 4)
    for label, run, custom in (("CL B", "cl-b-run.json", edited), ("CL C", "cl-c-run.json", None)):
        meas = json.loads((EVID / run).read_text(encoding="utf-8"))["hosts"]
        got = preview.profile_hosts(dump, show_tactical_effectiveness=(custom is not None), custom=custom)
        # match by position (rows, then columns): the names differ only in the first slot (Happiness / TacticalEffectiveness)
        mm = sorted(meas, key=lambda h: (round(h["row"]), round(h["col"])))
        pp = sorted(got["hosts"], key=lambda h: (h["row"], h["col"]))
        measured = {"%d:%s" % (i, h["element_id"]): h["rect"] for i, h in enumerate(mm)}
        predicted = {"%d:%s" % (i, h["element_id"]): p["rect"] for i, (h, p) in enumerate(zip(mm, pp))}
        res.append(score(label, "PlayerReportOverviewComposition-Large", measured, predicted))
    # ST1 part 0: the added-tile cases through the wired preview (Test D, JX X1 to X3); the file is the one the run wrote, the hosts are the game's
    import fm_jx_run as jx
    base = jx.squad_object()
    d_file = cl.add_cell(copy.deepcopy(base), "Happiness", jx.happiness((4, 4)), (16, 12, 4, 4))
    test_d = [h for g in pt.measure_grids(json.loads((STAGE / "test-d" / "tree-SquadScreen-test-d.json").read_text(encoding="utf-8"))) for h in g["hosts"]]
    cases = [("Test D", d_file, test_d)]
    for n, label in ((1, "JX X1"), (2, "JX X2"), (3, "JX X3")):
        cases.append((label, jx.build("X%d" % n), json.loads((EVID / ("jx-x%d-run.json" % n)).read_text(encoding="utf-8"))["hosts"]))
    for label, obj, meas in cases:
        got = preview.screen_hosts(dump, jx.SQUAD, jx.RECT, 1, custom=obj)
        res.append(score(label, jx.SQUAD, {h["element_id"]: h["rect"] for h in meas}, {h["element_id"]: h["rect"] for h in got}))
    Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("%-6s %-62s %6s %5s %8s" % ("case", "composition", "hosts", "pass", "worst px"))
    for r in res:
        print("%-6s %-62s %6d %5s %8s %s" % (r["case"], r["composition"][:62], r["scored_hosts"], "PASS" if r["pass"] else "FAIL", r["worst_px"], r["failing"] or ""))
    print("total %d, failing %d" % (len(res), sum(1 for r in res if not r["pass"])))


if __name__ == "__main__":
    main(sys.argv[1])
