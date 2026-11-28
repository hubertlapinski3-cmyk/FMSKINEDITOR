"""M1: the first profile edit. Install the SC2 package (FItness m_maxSize 4x4 -> 6x4 on PlayerReportOverviewComposition-Large) transactionally, make ONE
launch, measure the PlayerReport grid and every host, quit with ForceQuitGame(0), roll back, and check 590 aa files + controls, the recovery scan and the safety diff.
Do not touch the mouse during the run (nothing is clicked; the profile opens through the allow-listed text link).
    python tools/fm_m1_run.py <run dir outside the repo> <evidence json>
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import fm_main_screens as ms  # noqa: E402
import fm_nav_run as nr  # noqa: E402
import fm_profile_tabs as pt  # noqa: E402
import fm_quit_only as q  # noqa: E402
import fm_safety  # noqa: E402
from skin_editor import config, gameinstall, installtx  # noqa: E402
from skin_editor.render import preview  # noqa: E402

PKG_DIR = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\m1\build-1")
PKG_SHA = "86763d1a94f170cb1c3839c13d04129087e1e02bad56bad6def41d463279b9d2"
STOCK_SHA = "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6"
PLUGIN_SHA = "0122246a773466f7c1dab1b03684711e5e2ef8a57c1b6187b39678d9cf2ca06a"
PLUGIN_VERSION = "0.2.39-scan-nav"
PRED_COMMIT = "c5a0bca"
BUNDLE = "ui-tileslayouts_assets_all.bundle"
PROFILE = "PlayerReportOverviewComposition-Large"
CONFIRM = ["catalog_crc_mismatch", "manifest_mismatch"]
INVENTORY = ROOT / "docs" / "rea" / "evidence" / "stage-3e" / "inventory.py"
TOLERANCE = 1.5


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def live_bundle():
    return Path(config.load()["game_dir"]) / "fm_Data" / "StreamingAssets" / "aa" / "StandaloneWindows64" / BUNDLE


def inventory(path, label):
    subprocess.run([sys.executable, str(INVENTORY), str(path), label], check=True, capture_output=True, text=True)
    return json.loads(Path(path).read_text(encoding="utf-8"))


def inv_diff(a, b):
    """Differences between two inventories: aa files (count, names, sha256) and the control files."""
    d = []
    if a["aa_files"] != b["aa_files"]:
        d.append("aa file count %d != %d" % (a["aa_files"], b["aa_files"]))
    for k in sorted(set(a["aa_inventory"]) | set(b["aa_inventory"])):
        x, y = a["aa_inventory"].get(k), b["aa_inventory"].get(k)
        if (x or {}).get("sha256") != (y or {}).get("sha256"):
            d.append("aa %s differs" % k)
    for k in sorted(set(a["control"]) | set(b["control"])):
        if (a["control"].get(k) or {}).get("sha256") != (b["control"].get(k) or {}).get("sha256"):
            d.append("control %s differs" % k)
    if a.get("cache_dir_listing") != b.get("cache_dir_listing"):
        d.append("addressables cache listing differs")
    return d


def predictions(dump):
    edit = [{"composition": PROFILE, "cell_element_id": "FItness", "max_size": {"x": 6, "y": 4}}]
    out = {}
    for name, ms_ in (("A", edit), ("B", None)):
        o = preview.profile_hosts(dump, max_sizes=ms_)
        out[name] = sorted(({"element_id": h["cell_element_id"], "rect": h["rect"], "col": h["col"], "row": h["row"]} for h in o["hosts"]),
                           key=lambda h: (h["row"], h["col"]))
    return out


def compare(measured, pred):
    """Per host (matched by position: rows then columns; the names can differ, e.g. TacticalEffectiveness for Happiness): the largest rect delta."""
    ms_sorted = sorted(measured, key=lambda h: (round(h["row"]), round(h["col"])))
    if len(ms_sorted) != len(pred):
        return {"pass": False, "reason": "%d measured hosts, %d predicted" % (len(ms_sorted), len(pred)), "hosts": []}
    rows = []
    for m, p in zip(ms_sorted, pred):
        delta = max(abs(a - b) for a, b in zip(m["rect"], p["rect"]))
        same_cell = (round(m["col"]), round(m["row"])) == (p["col"], p["row"])
        rows.append({"measured": m["element_id"], "predicted": p["element_id"], "delta_px": round(delta, 2), "col_row_equal": same_cell,
                     "pass": delta <= TOLERANCE and same_cell})
    return {"pass": all(r["pass"] for r in rows), "hosts": rows}


def game_view(reply):
    """What grid-read says about the grid that holds FItness: composition name/breakpoint/source/IsCustom, FItness's location/min/max, every cell's max."""
    for g in (reply or {}).get("grids") or []:
        comp = g.get("composition")
        comps = comp.get("components") if isinstance(comp, dict) else None
        if not isinstance(comps, list) or not any(isinstance(c, dict) and c.get("elementId") == "FItness" for c in comps):
            continue
        fit = next(c for c in comps if c.get("elementId") == "FItness")
        mx = fit.get("maxSize")
        sc = g.get("sourceComposition")
        scomps = sc.get("components") if isinstance(sc, dict) else None
        sfit = next((c for c in scomps if isinstance(c, dict) and c.get("elementId") == "FItness"), None) if isinstance(scomps, list) else None
        smx = (sfit or {}).get("maxSize")
        if mx == {"x": 6, "y": 4}:
            verdict = "loaded and applied"
        elif smx == {"x": 6, "y": 4} and mx == {"x": 4, "y": 4}:
            verdict = "bundle loaded, custom copy overrides it"
        elif smx == {"x": 4, "y": 4} and mx == {"x": 4, "y": 4}:
            verdict = "bundle not loaded"
        else:
            verdict = "unreadable"
        return {"composition": comp.get("name"), "breakpoint": comp.get("breakpoint"), "active_breakpoint": reply.get("activeBreakpoint"),
                "composition_set": g.get("compositionSet"), "source": comp.get("source"), "is_custom": comp.get("isCustom"),
                "assetPath": comp.get("assetPath"), "instanceId": comp.get("instanceId"), "reflowMode": comp.get("reflowMode"),
                "fitness": fit, "source_composition": ({k: sc.get(k) for k in ("name", "instanceId", "breakpoint", "isCustom", "reflowMode")} if isinstance(sc, dict) else sc),
                "source_fitness": sfit, "source_max_sizes": ({c.get("elementId"): c.get("maxSize") for c in scomps if isinstance(c, dict)} if isinstance(scomps, list) else None),
                "differences": g.get("differences"), "max_sizes": {c.get("elementId"): c.get("maxSize") for c in comps}, "verdict": verdict}
    return {"verdict": "unreadable", "note": "no grid with a FItness component in the grid-read reply"}


def player_log_lines():
    p = Path(os.environ["USERPROFILE"]) / "AppData" / "LocalLow" / "Sports Interactive" / "Football Manager 27" / "Player.log"
    if not p.is_file():
        return {"path": str(p), "lines": [], "note": "Player.log not found"}
    lines = [l.strip() for l in p.read_text(encoding="utf-8", errors="replace").splitlines() if BUNDLE in l and "crc" in l.lower()]
    return {"path": str(p), "lines": lines[:10]}


def measure(cap_dir):
    tree = json.loads((cap_dir / "tree-PlayerReport.json").read_text(encoding="utf-8"))
    grids = pt.measure_grids(tree)
    big = max(grids, key=lambda g: g["content_rect"][2] * g["content_rect"][3]) if grids else None
    return tree, big


def main(out_dir, evidence):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rec = {"started": time.strftime("%Y-%m-%d %H:%M:%S")}
    cfg = config.load()
    ws = config.workspace(cfg)
    prof = gameinstall.get(ws, None)
    # ---- Step 1
    plugin = Path(cfg["game_dir"]) / "BepInEx" / "plugins" / "FM27Inspector" / "FM27Inspector.dll"
    git = subprocess.run(["git", "cat-file", "-e", PRED_COMMIT + "^{commit}"], cwd=ROOT, capture_output=True)
    rec["step1"] = {"plugin_dll_sha256": sha(plugin), "cfg_guard": bool(fm_safety.cfg_guard()), "live_bundle_sha256": sha(live_bundle()),
                    "predictions_commit_exists": git.returncode == 0, "game_running": nr.game_pids()}
    s1 = rec["step1"]
    if s1["plugin_dll_sha256"] != PLUGIN_SHA or s1["live_bundle_sha256"] != STOCK_SHA or not s1["predictions_commit_exists"] or s1["game_running"] \
            or sha(PKG_DIR / BUNDLE) != PKG_SHA:
        rec["stopped"] = "a Step 1 check failed"
        Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        raise SystemExit("Step 1 failed: %s" % json.dumps(s1))
    baseline = inventory(out / "inventory-baseline.json", "m1 baseline")
    rec["step1"]["baseline"] = {"aa_files": baseline["aa_files"], "controls": sorted(baseline["control"])}
    # ---- Step 2
    reg = installtx._reg(ws, prof)
    tx_id = None
    try:
        tx = installtx.apply(ws, prof, PKG_DIR, confirmations=CONFIRM, running=lambda: bool(nr.game_pids()))
        tx_id = tx["tx_id"]
        rec["step2"] = {"tx_id": tx_id, "state": tx.get("state"), "installed_bundle_sha256": sha(live_bundle())}
        if rec["step2"]["installed_bundle_sha256"] != PKG_SHA:
            raise SystemExit("the installed bundle is not the package's")
        # ---- Step 3: one launch
        fm_safety.pre(out / "safety-pre.json")
        proc, status, before, restored, ready = nr.launch()
        rec["plugin"] = (status or {}).get("plugin")
        try:
            if rec["plugin"] != PLUGIN_VERSION:
                raise SystemExit("plugin %r, required %s" % (rec["plugin"], PLUGIN_VERSION))
            rec["client"] = nr.ensure_client(2560, 1440)
            load = nr.load_career("SQUAD")
            rec["jack_wicked"] = "Manager" in json.dumps(load, default=str)
            if not rec["jack_wicked"]:
                raise SystemExit("Manager not confirmed")
            nr.call("navigate", {"entry": "Squad", "timeoutMs": 12000}, 30.0)
            if not nr.wait_panel("SquadScreen", 15):
                raise SystemExit("SquadScreen did not open")
            time.sleep(2.0)
            rec["grid_read_squad"] = nr.call("grid-read", {"panel": "SquadScreen"}, 40.0)      # M1c: the Squad screen first
            (out / "grid-read-squad.json").write_text(json.dumps(rec["grid_read_squad"], indent=1), encoding="utf-8")
            nr.call("invoke-text-link", {"panel": "SquadScreen", "element": "primary-text", "text": "Waldemar Anton", "linkId": 0}, 20.0)
            if not nr.wait_panel("PlayerReport", 20):
                raise SystemExit("PlayerReport did not open")
            time.sleep(4.0)
            rec["panels_after_settle"] = ms.settle(nr.call)
            rec["grid_read_before"] = nr.call("grid-read", {"panel": "PlayerReport"}, 40.0)
            (out / "grid-read-before.json").write_text(json.dumps(rec["grid_read_before"], indent=1), encoding="utf-8")
            for attempt in range(3):                                   # the screen must have finished building: a whole tree and its hosts
                cap = ms.capture(nr.call, out / "profile", "m1 profile overview")
                tree, big = measure(out / "profile")
                info = (cap.get("trees") or {}).get("PlayerReport") or {}
                if big and not info.get("partial") and len(big["hosts"]) >= 7:
                    break
                time.sleep(3.0)
            rec["capture"] = cap
            rec["grid"] = {"content_rect": big["content_rect"], "grid": big["grid"], "inset": big["inset"]} if big else None
            rec["hosts"] = big["hosts"] if big else []
            rec["grid_read_after"] = nr.call("grid-read", {"panel": "PlayerReport"}, 40.0)
            (out / "grid-read-after.json").write_text(json.dumps(rec["grid_read_after"], indent=1), encoding="utf-8")
        finally:
            clean, secs, leftover, stage, restored_after = nr.quit_cleanly()
            rec["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage, "dialogs": nr.LAST_QUIT_DIALOGS,
                           "steps": nr.LAST_QUIT_STEPS}
            time.sleep(2.0)
            rec["bepinex_step_lines"] = q.bepinex_step_lines()
            rec["player_log"] = player_log_lines()                    # Step 4, read before the next launch overwrites it
            try:
                (out / "player-log-crc.txt").write_text("\n".join(rec["player_log"]["lines"]), encoding="utf-8")
            except OSError:
                pass
    finally:
        # ---- Step 5: roll back whatever was installed, always
        if tx_id:
            rb = installtx.rollback(ws, reg, prof, tx_id)
            rec["rollback"] = {"tx_id": tx_id, "state": (rb or {}).get("state") if isinstance(rb, dict) else str(rb),
                               "bundle_sha256": sha(live_bundle()), "is_stock": sha(live_bundle()) == STOCK_SHA}
            rec["recovery_scan"] = installtx.recovery_scan(ws, prof)
            post = inventory(out / "inventory-post.json", "m1 after rollback")
            rec["inventory_diff"] = inv_diff(baseline, post)
            rec["inventory_after"] = {"aa_files": post["aa_files"]}
        try:
            r = fm_safety.post(out / "safety-pre.json", out / "safety-after.json")
            rec["safety"] = {"returncode": r.returncode, "stdout_tail": r.stdout[-1500:]}
        except Exception as e:                                         # the diff tool exits non-zero on an unexpected change
            rec["safety"] = {"error": "%s: %s" % (type(e).__name__, str(e)[:600])}
        Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    # ---- Step 6 (only when the run is valid)
    grid = rec.get("grid") or {}
    valid = bool(grid) and tuple((grid.get("grid") or {}).values()) == (30, 13)
    rec["valid"] = valid
    rec["game_view"] = {k: game_view(rec.get("grid_read_" + k)) for k in ("before", "after")}
    rec["squad_view"] = [{"type": g.get("type"), "composition": (g.get("composition") or {}).get("name") if isinstance(g.get("composition"), dict) else g.get("composition"),
                          "is_custom": (g.get("composition") or {}).get("isCustom") if isinstance(g.get("composition"), dict) else None,
                          "instance_id": (g.get("composition") or {}).get("instanceId") if isinstance(g.get("composition"), dict) else None,
                          "source": (g.get("composition") or {}).get("source") if isinstance(g.get("composition"), dict) else None,
                          "differences": g.get("differences")} for g in (rec.get("grid_read_squad") or {}).get("grids") or []]
    if valid:
        dump = json.loads(Path(config.load().get("layout_dump", "") or r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json").read_text(encoding="utf-8-sig"))
        pred = predictions(dump)
        rec["compare"] = {k: compare(rec["hosts"], v) for k, v in pred.items()}
        a, b = rec["compare"]["A"]["pass"], rec["compare"]["B"]["pass"]
        rec["outcome"] = "A" if a and not b else ("B" if b and not a else ("C" if not a and not b else "A and B (indistinguishable)"))
    else:
        rec["outcome"] = "discarded: the grid is not 30 x 13 or the screen did not finish building"
    Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: rec.get(k) for k in ("step1", "step2", "grid", "outcome", "game_view", "squad_view", "rollback", "recovery_scan", "inventory_diff", "safety")}, indent=1, default=str)[:6000])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
