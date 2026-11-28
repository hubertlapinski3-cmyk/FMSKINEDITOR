"""Score FS1 2560x1440 fullscreen Small/Larger sweep measurements against the REA engine.

Reads the sweep JSON from `rea-game-derived` (read-only) and compares each visible
composition's measured BindableVariableSizedGridElement host rects against `rea`
using that panel's measured GridLayoutElementContent rect (no constant is ever fitted
or tuned). Writes `docs/rea/data/fullscreen-2k-measurements.json`.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skin_editor import custom_layouts as cl, engine as engine_mod  # noqa: E402
from skin_editor.render import preview as preview_mod, screen as screen_mod  # noqa: E402

DEFAULT_SWEEP = Path(
    r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\fs1-sweep\20261123T123035Z\sweep-results.json"
)
DEFAULT_OUT = ROOT / "docs" / "rea" / "data" / "fullscreen-2k-measurements.json"
TOLERANCE_PX = 1.5

KNOWN_CAUSES = {
    "3_Tiles_8x4-Expandable_2x4x2": (
        "nested subgrid uses 0 px padding (x-offset fixed at 0.0 px); game grew top tile to 5 rows "
        "instead of 8 via FitHeightToContent (y shifted +245.8 px)"
    ),
}


def _strip_panel_prefix(path: str) -> str:
    parts = (path or "").split("/", 1)
    return parts[1] if len(parts) > 1 and parts[0].startswith("P") else (path or "")


def _extract_grid_and_hosts(grid: dict, tree: dict):
    gpath = grid.get("path") or ""
    crs = []
    for c in (tree.get("content_rects") or []):
        if c.get("name") == "GridLayoutElementContent" and c.get("visible") and (c.get("rect") or [0, 0, 0, 0])[2] > 0:
            sp = _strip_panel_prefix(c.get("path"))
            if not gpath or sp.startswith(gpath + "/"):
                crs.append((len(sp), sp, c["rect"]))
    if not crs:
        return None, {}
    crs.sort(key=lambda x: x[0])
    cr_path, crect = crs[0][1], crs[0][2]
    man_count = len((grid.get("composition") or {}).get("components") or [])
    hosts = {}
    idx_seen = 0
    for h in (tree.get("hosts") or []):
        if h.get("type") != "BindableVariableSizedGridElement" or not h.get("visible"):
            continue
        sp = _strip_panel_prefix(h.get("path"))
        if not sp.startswith(cr_path + "/"):
            continue
        rel = sp[len(cr_path) + 1:]
        if "/" in rel:
            continue
        eid = h.get("element_id")
        is_mandatory = (man_count == 0) or (idx_seen < man_count)
        idx_seen += 1
        if eid and h.get("rect") and h["rect"][2] > 0 and h["rect"][3] > 0:
            if is_mandatory or eid not in hosts:
                hosts[eid] = [round(float(v), 1) for v in h["rect"]]
    return [round(float(v), 1) for v in crect], hosts


def score(sweep_path: Path, out_path: Path) -> dict:
    sweep = json.loads(sweep_path.read_text(encoding="utf-8"))
    eng = engine_mod.Engine()
    dump = eng._preview_dump()
    dump_comps = {c["name"]: c for c in (dump.get("compositions") or [])}
    reflow_map = {"VerticalFirst": 1, "HorizontalFirst": 0}

    best = {}

    def consider(cname: str, panel: str, grid: dict, tree: dict):
        if (grid.get("rect") or {}).get("width", 0) <= 0:
            return
        crect, hosts = _extract_grid_and_hosts(grid, tree or {})
        if not crect or not hosts:
            return
        norm = cname[:-7] if cname.endswith("(Clone)") else cname
        prev = best.get(norm)
        if prev is None or len(hosts) > len(prev["hosts"]):
            best[norm] = {
                "raw_name": cname,
                "panel": panel,
                "grid": grid,
                "content_rect": crect,
                "hosts": hosts,
            }

    sb = sweep.get("squad_baseline") or {}
    if sb.get("grid_read"):
        for g in (sb["grid_read"].get("grids") or []):
            cn = (g.get("composition") or {}).get("name")
            if cn:
                consider(cn, "SquadScreen", g, sb.get("tree_measure") or {})

    for cn, entry in (sweep.get("panel_measurements") or {}).items():
        consider(cn, entry.get("panel") or "", entry.get("grid") or {}, entry.get("tree") or {})

    # Re-scan per-panel captures so compositions whose first encounter happened to be on an
    # inactive tab (e.g. FeedbackCardPerformance on FeedbackCard #96 vs RecruitmentFeedbackCard #38)
    # still use their visible capture.
    pm = sweep.get("panel_measurements") or {}
    for r in (sweep.get("results") or []):
        tm = r.get("tree_measure")
        if not tm:
            continue
        for pinfo in ((r.get("list_open") or {}).get("panels") or []):
            if pinfo.get("panel") != r.get("panel"):
                continue
            for lg in (pinfo.get("grids") or []):
                cn = lg.get("composition")
                if not cn or (lg.get("rect") or {}).get("width", 0) <= 0:
                    continue
                gdata = (pm.get(cn) or {}).get("grid")
                if gdata:
                    gcopy = dict(gdata, rect=lg["rect"], path=lg["path"])
                    consider(cn, r.get("panel") or "", gcopy, tm)

    rows = []
    unmeasurable = []
    for cn in sorted(pm):
        norm = cn[:-7] if cn.endswith("(Clone)") else cn
        if norm not in best:
            unmeasurable.append({"composition": norm, "panel": pm[cn].get("panel"), "reason": "hidden or 0 visible hosts at capture"})

    for cname in sorted(best):
        item = best[cname]
        if cname not in dump_comps:
            unmeasurable.append({"composition": cname, "panel": item["panel"], "reason": "not in bundle dump"})
            continue
        f = cl.folder() / cname
        custom = cl.read(f) if f.is_file() else None
        gcomp = item["grid"].get("composition") or {}
        bundle_info = eng._cached_composition_bundle(cname)
        reflow = reflow_map.get(gcomp.get("reflowMode"), bundle_info["reflow"])
        a = screen_mod.Assembler(dump)
        if custom is not None:
            preview_mod.apply_custom(a, cname, custom)
        obj = custom if custom is not None else bundle_info["object"]
        a.optional_slices = preview_mod._optional_slices_from_custom(obj)
        a.layout_modes = {cname: int(obj.get("m_layoutMode") or 0)}
        crect = item["content_rect"]
        pad = preview_mod.composition_padding(
            eng, cname, content_rect=crect, nested=bool(item["grid"].get("nested"))
        )
        cols, rows_n = screen_mod.grid_dims_content(crect[2], crect[3], padding=pad)
        placed = preview_mod.rule_place(a, cname, cols, rows_n, reflow, engine="rea")

        worst = 0.0
        scored = 0
        mismatches = []
        for eid, grect in sorted(item["hosts"].items()):
            if eid not in placed:
                continue
            info = placed[eid]
            px = screen_mod.cell_px(info["col"], info["row"], info["w"], info["h"], padding=pad)
            prect = [
                round(crect[0] + px["left"], 1),
                round(crect[1] + px["top"], 1),
                round(px["width"], 1),
                round(px["height"], 1),
            ]
            delta = [round(prect[k] - grect[k], 1) for k in range(4)]
            max_px = round(max(abs(v) for v in delta), 1)
            scored += 1
            if max_px > worst:
                worst = max_px
            if max_px > TOLERANCE_PX:
                mismatches.append({
                    "cell": eid,
                    "predicted": prect,
                    "game": grect,
                    "delta": delta,
                    "max_px": max_px,
                    "cause": KNOWN_CAUSES.get(cname, "measured host rect differs from rea prediction beyond 1.5 px"),
                })

        if scored == 0:
            unmeasurable.append({"composition": cname, "panel": item["panel"], "reason": "0 matching hosts in placement"})
            continue
        rows.append({
            "composition": cname,
            "game_composition": item["raw_name"],
            "panel": item["panel"],
            "is_custom": bool(gcomp.get("isCustom")),
            "content_rect": crect,
            "grid": [cols, rows_n],
            "grid_size_uncertain": screen_mod.grid_size_uncertain(crect[2], crect[3], padding=pad),
            "scored_hosts": scored,
            "pass": len(mismatches) == 0,
            "worst_px": round(worst, 1),
            "mismatches": mismatches,
        })

    passed_n = sum(1 for r in rows if r["pass"])
    mismatch_n = sum(1 for r in rows if not r["pass"])
    payload = {
        "schema": "fm-fs1-measurements/1",
        "profile": "2560x1440 fullscreen, Small, Larger",
        "window_mode": "fullscreen",
        "resolution": [2560, 1440],
        "information_display": "Small",
        "text_scaling": "Larger",
        "scale": (sweep.get("mode_check") or {}).get("scale"),
        "tolerance_px": TOLERANCE_PX,
        "sweep_stamp": sweep.get("stamp"),
        "default_content_rect": [15.6, 85.9, 2468.8, 1319.3],
        "default_grid": [30, 16],
        "counts": {
            "compositions_seen": len(pm),
            "scored": len(rows),
            "measured": passed_n,
            "measured_mismatch": mismatch_n,
            "unmeasurable": len(unmeasurable),
        },
        "compositions": rows,
        "unmeasurable": unmeasurable,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def main() -> int:
    ap = argparse.ArgumentParser(description="Score FS1 fullscreen measurements against REA.")
    ap.add_argument("--sweep", type=Path, default=DEFAULT_SWEEP)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()
    res = score(args.sweep, args.out)
    print("WROTE:", args.out)
    print("COUNTS:", res["counts"])
    for r in res["compositions"]:
        if not r["pass"]:
            worst_m = max(r["mismatches"], key=lambda m: m["max_px"])
            print(f"  MISMATCH {r['composition']} | {worst_m['cell']} | max={worst_m['max_px']}px delta={worst_m['delta']} | {worst_m['cause']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
