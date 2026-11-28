"""Score ALL1 2560x1440 fullscreen Small (M1), Medium (M2), and Large (M3) captures against REA.

Reads sweep-results.json from rea-game-derived/all1-sweep (and optional match-results.json)
and writes docs/rea/data/all1-m1.json, all1-m2.json, and all1-m3.json.
Does not modify the REA engine.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skin_editor import custom_layouts as cl, engine as engine_mod  # noqa: E402
from skin_editor.render import preview as preview_mod, screen as screen_mod  # noqa: E402
from tools import score_fs1_fullscreen as fs1  # noqa: E402

ENTRY_META = {
    "M1": {
        "profile": "2560x1440 fullscreen, Small, Larger",
        "information_display": "Small",
        "default_content_rect": [15.6, 85.9, 2468.8, 1319.3],
        "default_grid": [30, 16],
        "out": ROOT / "docs" / "rea" / "data" / "all1-m1.json",
    },
    "M2": {
        "profile": "2560x1440 fullscreen, Medium, Larger",
        "information_display": "Medium",
        "default_content_rect": [13.1, 71.8, 2063.9, 1102.9],
        "default_grid": [25, 13],
        "out": ROOT / "docs" / "rea" / "data" / "all1-m2.json",
    },
    "M3": {
        "profile": "2560x1440 fullscreen, Large, Larger",
        "information_display": "Large",
        "default_content_rect": [10.5, 57.7, 1659.0, 886.6],
        "default_grid": [20, 11],
        "out": ROOT / "docs" / "rea" / "data" / "all1-m3.json",
    },
}


def score_entry(entry: str, sweep_path: Path, out_path: Path, build_tag: str, match_path: Path | None = None, ws_dir: Path | None = None) -> dict:
    meta = ENTRY_META[entry]
    sweep = json.loads(sweep_path.read_text(encoding="utf-8"))
    eng = engine_mod.Engine()
    if ws_dir:
        from skin_editor import config as config_mod, index_styles
        eng.cfg["workspace_dir"] = str(ws_dir)
        eng.ws = config_mod.Workspace(ws_dir)
        eng.index = index_styles.load(eng.ws)
    dump = eng._preview_dump()
    dump_comps = {c["name"]: c for c in (dump.get("compositions") or [])}
    reflow_map = {"VerticalFirst": 1, "HorizontalFirst": 0}

    best = {}

    def consider(cname: str, panel: str, grid: dict, tree: dict):
        if (grid.get("rect") or {}).get("width", 0) <= 0:
            return
        crect, hosts = fs1._extract_grid_and_hosts(grid, tree or {})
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

    pm = sweep.get("panel_measurements") or {}
    for cn, entry_m in pm.items():
        consider(cn, entry_m.get("panel") or "", entry_m.get("grid") or {}, entry_m.get("tree") or {})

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

    # Optionally fold in S2 match captures for this entry
    match_pm = {}
    if match_path and match_path.is_file():
        mdata = json.loads(match_path.read_text(encoding="utf-8"))
        me = (mdata.get("entries") or {}).get(entry) or {}
        match_pm = me.get("panel_measurements") or {}
        for cn, entry_m in match_pm.items():
            consider(cn, entry_m.get("panel") or "", entry_m.get("grid") or {}, entry_m.get("tree") or {})

    all_pm = dict(pm)
    all_pm.update(match_pm)

    rows = []
    unmeasurable = []
    for cn in sorted(all_pm):
        norm = cn[:-7] if cn.endswith("(Clone)") else cn
        if norm not in best:
            unmeasurable.append({"composition": norm, "panel": all_pm[cn].get("panel"), "reason": "hidden or 0 visible hosts at capture"})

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
            if max_px > fs1.TOLERANCE_PX:
                mismatches.append({
                    "cell": eid,
                    "predicted": prect,
                    "game": grect,
                    "delta": delta,
                    "max_px": max_px,
                    "cause": fs1.KNOWN_CAUSES.get(cname, "Inferred: measured host rect differs from rea prediction beyond 1.5 px"),
                })

        if scored == 0:
            unmeasurable.append({"composition": cname, "panel": item["panel"], "reason": "0 matching hosts in placement"})
            continue
        rows.append({
            "composition": cname,
            "game_composition": item["raw_name"],
            "panel": item["panel"],
            "build": build_tag,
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
    disp_v = sweep.get("display_verified") or {}
    payload = {
        "schema": "fm-fs1-measurements/1",
        "entry": entry,
        "build": build_tag,
        "profile": meta["profile"],
        "window_mode": "fullscreen",
        "resolution": [2560, 1440],
        "information_display": meta["information_display"],
        "text_scaling": "Larger",
        "scale": disp_v.get("panelScale") or (sweep.get("mode_check") or {}).get("scale"),
        "tolerance_px": fs1.TOLERANCE_PX,
        "sweep_stamp": sweep.get("stamp"),
        "default_content_rect": meta["default_content_rect"],
        "default_grid": meta["default_grid"],
        "counts": {
            "compositions_seen": len(all_pm),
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--sweep-root", type=Path, default=Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\all1-sweep"))
    ap.add_argument("--build", default="27.1.0.2505117")
    ap.add_argument("--match", type=Path, default=None)
    ap.add_argument("--ws", type=Path, default=None)
    args = ap.parse_args()

    for entry in ("M1", "M2", "M3"):
        dirs = sorted(args.sweep_root.glob(f"*-{entry}"))
        if not dirs:
            print(f"{entry}: no sweep found")
            continue
        sp = dirs[-1] / "sweep-results.json"
        out = ENTRY_META[entry]["out"]
        res = score_entry(entry, sp, out, args.build, args.match, args.ws)
        print(f"{entry} ({sp.parent.name}): {res['counts']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
