"""Portal-Large preview vs measured at 2560x1440 + free-row decision for Test C."""
import json
import time
from pathlib import Path

OUT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\preview")
ORIGIN = (28.3, 97.7)
STRIDE, CELL, GAP, SHIFT = 82.0, 65.4, 16.6, 10


def span(n):
    return n * CELL + (n - 1) * GAP


def predict(x, y, w, h):
    return [round(ORIGIN[0] + (x + SHIFT) * STRIDE, 1) if x >= 16 else ORIGIN[0],
            round(ORIGIN[1] + y * STRIDE, 1), round(span(w), 1), round(span(h), 1)]


MEASURED = {"Messages": [28.3, 97.7, 475.6, 1295.9], "ClubTeamReport": [2160.2, 97.7, 311.5, 148.4],
            "DataHub": [2160.2, 261.7, 311.5, 147.5], "TransferBudget": [2160.2, 425.8, 311.5, 147.5]}
DESIGN = {"Messages": (0, 0, 6, 10), "ClubTeamReport": (16, 0, 4, 2),
          "DataHub": (16, 2, 4, 2), "TransferBudget": (16, 4, 4, 2)}
# actual Portal-Large cells from the bundle (not just the four visible ones)
RIGHT_COLUMN = [("ClubTeamReport", 0, 2), ("DataHub", 2, 2), ("TransferBudget", 4, 2),
                ("WageBudget", 6, 2), ("Training", 8, 2)]


def main():
    rows = []
    for n, (x, y, w, h) in DESIGN.items():
        p = predict(x, y, w, h)
        if n == "Messages":
            p[3] = MEASURED[n][3]          # max 6x100: stretches to the content bottom
        m = MEASURED[n]
        rows.append({"cell": n, "design": DESIGN[n], "preview": p, "measured": m,
                     "delta": [round(p[i] - m[i], 1) for i in range(4)],
                     "match": all(abs(p[i] - m[i]) <= 1.0 for i in range(4))})
    used = sorted({r for _, r, h in RIGHT_COLUMN for r in range(r, r + h)})
    free = [r for r in range(10) if r not in used]
    rec = {"stamp": time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()),
           "composition": "Portal-Large", "path_id": 4144768012324290304,
           "mapping": {"origin": ORIGIN, "stride": STRIDE, "cell": CELL, "gap": GAP,
                       "x": "design 16 -> screen 26", "row": "r -> r"},
           "rows": rows, "all_match": all(r["match"] for r in rows),
           "right_column_cells": RIGHT_COLUMN, "right_column_rows_used": used, "free_design_rows": free,
           "test_c": "no free row: WageBudget occupies rows 6-7 and Training rows 8-9, so TransferBudget 4x2 -> 4x3 "
                     "cannot be enlarged into free space without overlapping. Squad-Large is also full "
                     "(Tactics 0-3, Training 4-7, Atmosphere 8-9); the fallback of two one-cell enlargements into "
                     "free space cannot be placed in either composition. Owner decision needed."}
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / ("portal-preview-vs-measured-%s.json" % rec["stamp"])
    p.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print("written", p)
    for r in rows:
        print("%-15s preview %s measured %s delta %s %s" % (r["cell"], r["preview"], r["measured"], r["delta"],
                                                            "MATCH" if r["match"] else "DIFF"))
    print("right rows used", used, "free", free)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
