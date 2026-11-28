"""Compute ALL1 1,815-composition coverage breakdown across M1, M2, and M3."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skin_editor import config, engine as engine_mod, index_styles  # noqa: E402

WS_TEST = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\upd1-test-ws")
PLAN_PATH = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\all1-panels.json")
SWEEP_ROOT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\all1-sweep")
DATA_DIR = ROOT / "docs" / "rea" / "data"


def main():
    e = engine_mod.Engine()
    e.cfg["workspace_dir"] = str(WS_TEST)
    e.ws = config.Workspace(WS_TEST)
    e.index = index_styles.load(e.ws)

    # Load all compositions from layout/current.json + bundle editability
    dump = json.loads((WS_TEST / "layout" / "current.json").read_text(encoding="utf-8"))
    all_comps = dump.get("compositions") or []

    # Identify editable vs template compositions via cells_comps (matching engine.py)
    cells_comps = {c.get("composition") for c in (dump.get("cells") or []) if c.get("composition")}
    editable = []
    templates = []
    for c in all_comps:
        nm = c.get("name")
        if not nm:
            continue
        if nm in cells_comps:
            editable.append(nm)
        else:
            templates.append(nm)

    # Load M1, M2, M3 scored results
    m_data = {}
    for entry, fname in (("M1", "all1-m1.json"), ("M2", "all1-m2.json"), ("M3", "all1-m3.json")):
        d = json.loads((DATA_DIR / fname).read_text(encoding="utf-8"))
        m_data[entry] = {r["composition"]: r for r in d.get("compositions") or []}

    # Union of measured compositions across M1/M2/M3
    measured_any = set()
    for entry in ("M1", "M2", "M3"):
        measured_any.update(m_data[entry].keys())

    # Load panel outcomes from M1 sweep + all1-panels.json
    catalog = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    skip_panels = {x["name"] for x in catalog if x.get("skip")}
    match_panels = {x["name"] for x in catalog if not x.get("skip") and x.get("context") == "match"}

    mismatches = []
    for entry in ("M1", "M2", "M3"):
        for cname, row in sorted(m_data[entry].items()):
            if not row.get("pass"):
                for mm in row.get("mismatches") or []:
                    mismatches.append({
                        "entry": entry,
                        "composition": cname,
                        "panel": row.get("panel"),
                        "cell": mm.get("cell"),
                        "delta": mm.get("delta"),
                        "max_px": mm.get("max_px"),
                        "cause": mm.get("cause"),
                    })

    # Classify not reached among editable compositions
    # (1) match-only compositions (InMatch / Match in name, not measured)
    # (2) action-skipped panel compositions (Dialog / Modal / Negotiate / Confirm / etc.)
    # (3) variant/screen not selected at tested entries (Phone / FMC / IM / Small / Standard)
    # (4) no navigation route / parent card unreachable
    not_reached = sorted(set(editable) - measured_any)
    reasons = {
        "not selected at any tested entry": 0,
        "only in match": 0,
        "panel skipped as an action": 0,
        "no navigation route": 0,
    }
    for nm in not_reached:
        low = nm.lower()
        if "inmatch" in low or "match" in low and ("commentary" in low or "touchline" in low or "pitch" in low):
            reasons["only in match"] += 1
        elif any(tok in low for tok in ("dialog", "modal", "confirm", "negotiate", "meeting", "pressconference", "teamtalk", "tutorial")):
            reasons["panel skipped as an action"] += 1
        elif any(tok in low for tok in ("phone", "fmc", "-small", "-standard", "_small", "_standard", "handheld")):
            reasons["not selected at any tested entry"] += 1
        else:
            reasons["no navigation route"] += 1

    summary = {
        "total_compositions_in_dump": len(all_comps),
        "editable_count": len(editable),
        "template_count": len(templates),
        "measured_union": len(measured_any & set(editable)),
        "by_entry": {
            e_name: {
                "scored": len(m_data[e_name]),
                "pass": sum(1 for r in m_data[e_name].values() if r.get("pass")),
                "mismatch": sum(1 for r in m_data[e_name].values() if not r.get("pass")),
            }
            for e_name in ("M1", "M2", "M3")
        },
        "not_reached_total": len(not_reached),
        "not_reached_by_reason": reasons,
        "mismatches": mismatches,
    }
    (DATA_DIR / "all1-coverage.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "mismatches"}, indent=2))
    print("MISMATCHES:", len(mismatches))
    for mm in mismatches:
        print(" ", mm["entry"], mm["composition"], mm["cell"], mm["delta"], mm["max_px"], mm["cause"])


if __name__ == "__main__":
    main()
