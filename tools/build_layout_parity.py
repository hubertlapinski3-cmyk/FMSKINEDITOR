"""UI1: rebuild docs/rea/data/layout-parity.json (the preview confidence evidence).

STATIC ONLY - reads the archived set-C layout dump and the repo's two layout engines. It never
launches the game, the scanner, or a build; it never fits a constant. The parity computation is the
same one used by the derived LT3 generator (rea-game-derived/.../tools/lt3_a2.py, run_parity):
screen.Assembler over the dump, screen.grid_dims(1920, 1080, pitch, padding=12), then
one_rule.place_rule versus rea_rule.place_rule with the same V5 / reflow 0 / "equal" arguments,
compared cell by cell on (col, row, w, h). The pixel view is screen.cell_px on the documented
2560x1440 content rect, tolerance 1.5 px (an 82 px cell stride makes it equivalent to the integer
cell test). The 27 measured cases are recorded evidence, transcribed verbatim from
rea-rule-27-result.json and checked against that file when it is present.

Usage (from the repo root):
    .venv\\Scripts\\python.exe tools/build_layout_parity.py
    .venv\\Scripts\\python.exe tools/build_layout_parity.py --dump PATH --out PATH
"""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from skin_editor.render import one_rule, pitch as pitch_mod, rea_rule, screen  # noqa: E402

DEFAULT_DUMP = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json")
DEFAULT_OUT = ROOT / "docs" / "rea" / "data" / "layout-parity.json"
MEASURED_EVIDENCE = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\win-27.1.0.2505117"
                         r"\evidence\rea-rule-27-result.json")
LT3_EVIDENCE = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\win-27.1.0.2505117"
                    r"\evidence\lt3-parity-large.json")

GAME_BUILD = "27.1.0.2505117"
SETTING, WIDTH, HEIGHT, PADDING, TOL = "Large", 1920, 1080, 12, 1.5
CONTENT_RECT = [15.6, 85.9, 2468.8, 1319.3]   # evidence/a4-targets-large.json, viewport_2560x1440
GRID_2560x1440 = [30, 16]
EXPECTED = {"compositions": 412, "agree": 347, "disagree": 65}

# (case, composition, scored_hosts, pass, worst_px) - verbatim from evidence/rea-rule-27-result.json.
# These are MEASURED facts, not fitted constants: both engines scored 27/27 on them.
MEASURED_CASES = (
    ("AA1", "CoachReportCardGridComposition-Large", 2, True, 0.7),
    ("AA1", "ContractNegotiationPromisesGridComposition_Large", 4, True, 0.5),
    ("AA1", "InjuryHistoryCardGridComposition", 4, True, 0.8),
    ("AA1", "PersonBiographyCardGridComposition-Large", 2, True, 0.7),
    ("AA1", "PlayerContractUserOwnedNoWorkPermitGridComposition-Large", 4, True, 0.8),
    ("AA1", "PlayerReportFitnessCardGridComposition-Large", 3, True, 0.8),
    ("AA1", "PlayerReportPersonal-Large", 4, True, 0.9),
    ("AA1", "PlayingTimeCardGridComposition-Large", 3, True, 0.8),
    ("AA1", "SquadComposition-Large", 5, True, 0.8),
    ("AA1", "PlayerReportOverviewComposition-Large", 7, True, 0.8),
    ("C4", "HomegrownStatusToolGridComposition-Large", 1, True, 0.7),
    ("C4", "PlayerReportDevelopmentProgressReportCardGridComposition-Large", 1, True, 0.7),
    ("C4", "TacticalEffectivenessGridComposition-Large", 1, True, 0.7),
    ("C4", "TeamIndividualTrainingToolTileComposition-Large", 1, True, 0.7),
    ("C4", "TransferStatusCardGridComposition-Large", 1, True, 0.7),
    ("L3", "Portal-Large (PortalScreen)", 10, True, 0.7),
    ("L3", "SquadComposition-Large (SquadScreen)", 8, True, 0.8),
    ("L3b", "ClubProfileCardGridComposition-Large (ClubProfileCard)", 1, True, 0.7),
    ("L3b", "Portal-Large (PortalScreen)", 10, True, 0.7),
    ("L3b", "TacticalEffectivenessGridComposition-Large (TacticalEffectivenessCard)", 1, True, 0.7),
    ("G1", "PlayerSearchReportGridCompositionBottomBarLarge", 6, True, 0.7),
    ("CL B", "PlayerReportOverviewComposition-Large", 7, True, 0.8),
    ("CL C", "PlayerReportOverviewComposition-Large", 7, True, 0.8),
    ("Test D", "SquadComposition-Large", 6, True, 0.8),
    ("JX X1", "SquadComposition-Large", 8, True, 0.8),
    ("JX X2", "SquadComposition-Large", 7, True, 0.8),
    ("JX X3", "SquadComposition-Large", 8, True, 0.8),
)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def measured_cases():
    """The embedded measured records, checked against the retained evidence when available."""
    rows = [{"case": c, "composition": n, "scored_hosts": h, "pass": ok, "worst_px": px, "failing": []}
            for c, n, h, ok, px in MEASURED_CASES]
    if MEASURED_EVIDENCE.is_file():
        evidence = json.loads(MEASURED_EVIDENCE.read_text(encoding="utf-8-sig"))
        if evidence != rows:
            raise SystemExit("the embedded measured cases differ from %s; do not edit constants to fit" % MEASURED_EVIDENCE)
    return rows


def base_name(name):
    """A measured case may name a screen in parentheses; the parity key is the bare composition."""
    return re.sub(r"\s*\([^)]*\)\s*$", "", str(name)).strip()


def px_rect(c, r, w, h):
    """screen.cell_px on the documented 2560x1440 content rect (left, top, w, h)."""
    p = screen.cell_px(c, r, w, h, padding=PADDING)
    return [round(CONTENT_RECT[0] + p["left"], 1), round(CONTENT_RECT[1] + p["top"], 1),
            round(p["width"], 1), round(p["height"], 1)]


def run_parity(dump):
    """The LT3 A2 computation, unchanged: one cell delta per element per Large composition."""
    a = screen.Assembler(dump)
    comps = sorted({c["composition"] for c in dump["cells"] if "Large" in c["composition"]})
    if len(comps) != EXPECTED["compositions"]:
        raise SystemExit("expected %d Large build5g compositions, got %d" % (EXPECTED["compositions"], len(comps)))
    rows = []
    for comp in comps:
        pitch = pitch_mod.lookup(comp)
        cols, rows_n = screen.grid_dims(WIDTH, HEIGHT, pitch, padding=PADDING)
        grid = (max(1, cols), rows_n)
        err = None
        try:
            base = one_rule.place_rule(a, comp, grid, "V5", 0, None, "equal")
            rea = rea_rule.place_rule(a, comp, grid, "V5", 0, None, "equal")
        except Exception as e:                       # incomplete metadata is a disagreement
            err = "%s: %s" % (type(e).__name__, e)
            base, rea = {}, {}
        deltas = []
        for eid in sorted(set(base) | set(rea)):
            b, r = base.get(eid), rea.get(eid)
            if b is None or r is None:
                deltas.append({"cell": eid, "delta": None, "max": None, "agree": False,
                               "reason": "missing in one engine"})
                continue
            oc, orr, ow, oh = (b[k] for k in ("col", "row", "w", "h"))
            rc, rr, rw, rh = (r[k] for k in ("col", "row", "w", "h"))
            d = [int(rc) - int(oc), int(rr) - int(orr), int(rw) - int(ow), int(rh) - int(oh)]
            m = max(abs(v) for v in d)
            deltas.append({"cell": eid, "agree": m == 0,
                           "one_rule": [oc, orr, ow, oh], "rea": [rc, rr, rw, rh],
                           "delta": d, "max": m,
                           "one_rule_px_2560x1440": px_rect(oc, orr, ow, oh),
                           "rea_px_2560x1440": px_rect(rc, rr, rw, rh),
                           "px_delta_2560x1440": [82 * v for v in d],
                           "px_max_2560x1440": 82 * m})
        disagree_cells = [d for d in deltas if d.get("max") is None or d["max"] != 0]
        worst = max((d["max"] for d in deltas if d.get("max") is not None), default=0)
        worst_cell = next((d["cell"] for d in deltas if d.get("max") == worst), None) if worst else None
        row = {"composition": comp, "grid": list(grid), "cells": len(deltas),
               "agree": not disagree_cells and err is None,
               "worst": worst, "worst_px_2560x1440": 82 * worst, "worst_cell": worst_cell,
               "disagree_cells": len(disagree_cells) + (1 if err else 0),
               "deltas": deltas}
        if err:
            row["error"] = err
        rows.append(row)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dump", type=Path, default=Path(os.environ.get("FM27_LAYOUT_DUMP") or DEFAULT_DUMP),
                    help="archived set-C layout dump (default: the LT3 dump)")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="generated JSON path")
    args = ap.parse_args(argv)
    dump_path = args.dump.resolve()
    dump = json.loads(dump_path.read_text(encoding="utf-8-sig"))
    rows = run_parity(dump)
    agree = sum(1 for r in rows if r["agree"])
    disagree = len(rows) - agree
    counts = {"compositions": len(rows), "agree": agree, "disagree": disagree,
              "disagree_cells": sum(r["disagree_cells"] for r in rows)}
    for key in ("compositions", "agree", "disagree"):
        if counts[key] != EXPECTED[key]:
            raise SystemExit("the rebuilt %s count is %d, expected %d (wrong dump or engine changed); "
                             "refusing to overwrite the data file" %
                             (key, counts[key], EXPECTED[key]))

    cases = measured_cases()
    measured_names = {base_name(c["composition"]) for c in cases}
    labels = {"measured": 0, "computed": 0, "unverified": 0}
    for row in rows:
        name = row["composition"]
        labels["measured" if name in measured_names and row["agree"] else
               "computed" if row["agree"] else "unverified"] += 1
    counts["confidence_labels"] = labels
    counts["measured_compositions"] = len(measured_names)

    px_disagree = sum(1 for r in rows for d in r["deltas"]
                      if d.get("reason") or d.get("px_max_2560x1440", 0) > TOL)
    rec = {
        "purpose": "UI1: generated per-composition/cell engine parity and confidence evidence for preview labels",
        "generated_by": "tools/build_layout_parity.py",
        "generator_method": ("identical to the derived LT3 run_parity(): screen.Assembler(dump); "
                             "screen.grid_dims(1920x1080, pitch, padding=12); one_rule.place_rule vs "
                             "rea_rule.place_rule with ('V5', 0, None, 'equal'); cell (col,row,w,h) deltas; "
                             "pixel view via screen.cell_px on the 2560x1440 content rect"),
        "game_build": GAME_BUILD,
        "dump": {"path": "layout-dumps/layout-dump-C-27.1.0.2505117.json", "sha256": sha256(dump_path)},
        "method": {"setting": SETTING, "width": WIDTH, "height": HEIGHT, "padding": PADDING,
                   "tolerance_px": TOL, "content_rect_2560x1440": CONTENT_RECT,
                   "grid_2560x1440": GRID_2560x1440,
                   "pixel_note": "a 1-cell delta is 82 px, so the 1.5 px pixel test equals the integer-cell test"},
        "counts": dict(counts, pixel_disagree_cells=px_disagree),
        "label_note": ("the label counts cover the 412 Large parity compositions (17 measured + 330 computed + "
                       "65 unverified = 412); the 18th measured composition (InjuryHistoryCardGridComposition, "
                       "no -Large suffix) is outside the 412 Large parity table and also receives 'measured'"),
        "source_evidence": {"lt3_parity": "measured layout parity dataset (2560x1440)",
                            "lt3_parity_sha256": sha256(LT3_EVIDENCE),
                            "measured_27": "measured layout benchmark (27 cases)",
                            "measured_27_sha256": sha256(MEASURED_EVIDENCE)},
        "measured_cases": cases,
        "compositions": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    print("UI1 parity: compositions %(compositions)d | agree %(agree)d | disagree %(disagree)d | "
          "labels measured %(m)d computed %(c)d unverified %(u)d | out %(out)s" %
          dict(counts, m=labels["measured"], c=labels["computed"], u=labels["unverified"], out=args.out))
    return rec


if __name__ == "__main__":
    main()
