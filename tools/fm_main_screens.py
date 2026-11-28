"""L3: the main screens as an out-of-sample test of the frozen one-rule candidate (V5 rows + C2 columns, commit cdd1764).

    python tools/fm_main_screens.py predict1 <out-dir>     offline: predictions where a content rect is already measured
    python tools/fm_main_screens.py run <out-dir>          ONE launch: navigate every promoted entry, capture, quit
    python tools/fm_main_screens.py predict2 <out-dir>     offline: predictions from each measured content RECT only
    python tools/fm_main_screens.py compare <out-dir>      offline: predicted vs measured hosts (rule unchanged)

`run` uses promoted navigation entries only (navigate {entry[, option]}), never a button, action or dialog.
"""
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from skin_editor.render import screen  # noqa: E402
import fm_one_rule as one  # noqa: E402
import fm_panel_compositions as pcomp  # noqa: E402
import fm_rules_on_profile as z  # noqa: E402
from fm_profile_tabs import grid_content_rect  # noqa: E402

POLICY = ROOT / "inspector" / "nav-policy.json"
CHROME = {"GameVersion", "GameWorldBackground", "Watermark", "OverviewTitleBar"}
ORDER = ["PortalScreen", "SquadScreen", "TacticalPlannerTool", "RecruitmentScreen", "TrainingScreen", "ClubScreen"]
MAIN_TABS = ["Portal", "Squad", "Tactics", "Recruitment", "Training", "Club"]   # the six main-tab entry ids of nav-policy.json
KNOWN_RECTS = {"SquadScreen": [15.6, 85.9, 2468.8, 1319.3]}      # C3 measurement
ALREADY = {   # AA1's 10 and C4's 5
    "PlayerReportPersonal-Large", "PlayerContractUserOwnedNoWorkPermitGridComposition-Large",
    "ContractNegotiationPromisesGridComposition_Large", "InjuryHistoryCardGridComposition",
    "PlayerReportFitnessCardGridComposition-Large", "PlayingTimeCardGridComposition-Large",
    "CoachReportCardGridComposition-Large", "PersonBiographyCardGridComposition-Large", "SquadComposition-Large",
    "PlayerReportOverviewComposition-Large", "HomegrownStatusToolGridComposition-Large",
    "PlayerReportDevelopmentProgressReportCardGridComposition-Large", "TacticalEffectivenessGridComposition-Large",
    "TeamIndividualTrainingToolTileComposition-Large", "TransferStatusCardGridComposition-Large"}


def entries():
    return json.loads(POLICY.read_text(encoding="utf-8-sig"))["allow"]["tabs"]


def main_entry(allowed, tab_id):
    """L3b: a main tab is found by its own policy entry (kind "tab" and its id), never by a panel id: Recruitment,
    Training and Club open PlayerSearchReport, TacticalEffectivenessCard and ClubProfileCard, which ORDER does not list."""
    hits = [e for e in allowed if e["kind"] == "tab" and e["id"] == tab_id]
    if len(hits) != 1:
        raise SystemExit("main tab %r resolves to %d policy entries" % (tab_id, len(hits)))
    return hits[0]


def assembler():
    return screen.Assembler(json.loads(z.DUMP.read_text(encoding="utf-8-sig")))


def connect():
    return sqlite3.connect("file:%s?mode=ro" % z.SQLITE, uri=True)


def predict_rect(a, con, comp, rect):
    reflow = con.execute("select reflow_mode from compositions where name=?", (comp,)).fetchone()[0]
    grid, placed, pred = one.predict(a, comp, "V5", rect, reflow, one.tall_configs(con, comp), "equal")
    return {"grid": list(grid), "hosts": pred}


def candidates(con, panel):
    """Every (set, breakpoint-3 variant) the join names for a panel asset."""
    aid = con.execute("select id from assets where name=? and class='VisualTreeAsset'", (panel,)).fetchone()
    if not aid:
        return []
    sets = con.execute("select distinct s.path_id, s.name from screen_grids g join comp_sets s on s.path_id=g.set_path_id "
                       "where g.asset_id=?", (aid[0],)).fetchall()
    return [{"set": sn, "composition": cn} for sid, sn in sets for _, cn in pcomp.variants(con, sid)]


def screens_in_policy():
    return sorted({e["panel"] for e in entries() if e.get("panel")} | set(ORDER))


def predict1(out):
    a, con = assembler(), connect()
    res = []
    for panel in screens_in_policy():
        cands = candidates(con, panel)
        rec = {"panel": panel, "candidates": [c["composition"] for c in cands]}
        rect = KNOWN_RECTS.get(panel)
        if not cands:
            rec["status"] = "composition not named by the join (no screen_grids row for this panel)"
        elif rect is None:
            rec["status"] = "content rect unknown, predict after measuring the rect only"
        else:
            rec["status"] = "predicted"
            rec["rect"] = rect
            rec["predictions"] = {c["composition"]: predict_rect(a, con, c["composition"], rect) for c in cands}
        res.append(rec)
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "predictions1.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    for r in res:
        print(r["panel"], "|", r["status"], "|", len(r["candidates"]), "candidates")


def settle(call, min_s=2.0, max_s=12.0):
    t0, prev, stable = time.time(), None, 0
    while time.time() - t0 < max_s:
        try:
            ids = sorted(p["id"] for p in call("panels", {"texts": False}, 25.0).get("panels", []))
        except Exception:
            ids = None
        stable = stable + 1 if ids == prev and ids else 0
        prev = ids
        if stable >= 2 and time.time() - t0 >= min_s:
            return ids
        time.sleep(1.0)
    return prev


def capture(call, folder, label):
    folder.mkdir(parents=True, exist_ok=True)
    rec = {"label": label}
    try:
        rec["screenshot"] = call("screenshot", {"file": "l3-" + re.sub(r"[^A-Za-z0-9]+", "-", label)}, 30.0)
    except Exception as e:
        rec["screenshot_error"] = "%s: %s" % (type(e).__name__, e)
    try:
        t = call("panels", {"texts": True, "maxTexts": 8000}, 40.0)
        (folder / "texts.json").write_text(json.dumps(t), encoding="utf-8")
        ids = [p["id"] for p in t.get("panels", []) if p["id"] not in CHROME]
    except Exception as e:
        rec["texts_error"] = "%s: %s" % (type(e).__name__, e)
        ids = []
    rec["trees"] = {}
    for pid in ids:
        try:
            tree = call("panel_tree", {"id": pid, "maxNodes": 20000, "maxMs": 4000}, 60.0)
            (folder / ("tree-%s.json" % pid)).write_text(json.dumps(tree), encoding="utf-8")
            rec["trees"][pid] = {"nodes": tree.get("count"), "partial": tree.get("partial"), "grid": grid_content_rect(tree) is not None}
        except Exception as e:
            rec["trees"][pid] = {"error": "%s: %s" % (type(e).__name__, str(e)[:200])}
    return rec


def run(out, tabs=None):
    import fm_nav_run as nr
    import fm_safety
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    call = nr.call
    fm_safety.pre(out / "safety-pre.json")
    proc, status, before, restored, ready = nr.launch()
    run_rec = {"plugin": (status or {}).get("plugin"), "client": nr.ensure_client(2560, 1440), "visits": [], "faults": []}
    try:
        load = nr.load_career("SQUAD")
        run_rec["jack_wicked"] = "Manager" in json.dumps(load, default=str)
        if not run_rec["jack_wicked"]:
            raise SystemExit("Manager not confirmed")
        allowed = entries()
        n = 0
        for tab_id in (tabs or MAIN_TABS):          # main tabs only: no sub-tab entry is attempted
            e = main_entry(allowed, tab_id)
            n += 1
            label = "%02d %s" % (n, e["id"])
            try:
                reply = call("navigate", {"entry": e["id"], "timeoutMs": 10000}, 25.0)
            except Exception as ex:
                run_rec["faults"].append({"entry": e["id"], "error": "%s: %s" % (type(ex).__name__, str(ex)[:300])})
                continue
            ids = settle(call)
            rec = capture(call, out / ("v%02d" % n), label)
            rec.update(entry=e["id"], kind=e["kind"], panels=ids,
                       reply={k: reply.get(k) for k in ("handler", "role", "how", "waitedMs", "openPanels")})
            run_rec["visits"].append(rec)
    finally:
        clean, secs, leftover, stage, restored_after = nr.quit_cleanly()
        fm_safety.post(out / "safety-pre.json", out / "safety-after.json")
        run_rec["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage,
                           "restored_after": restored_after, "dialogs": nr.LAST_QUIT_DIALOGS, "raw_reply": nr.LAST_QUIT_REPLY, "steps": nr.LAST_QUIT_STEPS,
                           "log_lines": quit_log_lines()}
        (out / "run.json").write_text(json.dumps(run_rec, indent=1, default=str), encoding="utf-8")
        print("written:", out / "run.json")


def quit_log_lines():
    """The plugin's own '[Inspector] quit' lines from this launch's BepInEx log: which path actually closed the game."""
    log = Path(se_config_game()) / "BepInEx" / "LogOutput.log"
    try:
        return [l.strip() for l in log.read_text(encoding="utf-8", errors="replace").splitlines() if "quit" in l.lower() and "Inspector" in l]
    except OSError as e:
        return ["log not readable: %s" % e]


def se_config_game():
    from skin_editor import config
    return config.load()["game_dir"]


def measured_screens(out):
    """{panel: {rect, hosts{name: rect}, visits[]}} from the saved trees (first visit that holds a grid wins)."""
    res = {}
    for f in sorted(Path(out).glob("v*/tree-*.json")):
        t = json.loads(f.read_text(encoding="utf-8"))
        rect = grid_content_rect(t)
        if not rect:
            continue
        panel = f.name[len("tree-"):-len(".json")]
        hosts = {n["name"]: n["rect"] for n in t["nodes"] if n.get("type") == "BindableVariableSizedGridElement" and n.get("visible")}
        e = res.setdefault(panel, {"rect": rect, "hosts": hosts, "visits": []})
        e["visits"].append(f.parent.name)
    return res


def predict2(out):
    a, con = assembler(), connect()
    res = []
    for panel, m in sorted(measured_screens(out).items()):
        r = pcomp.resolve(con, panel, list(m["hosts"]))     # composition by element ids only, never by geometry
        rec = {"panel": panel, "status": r["status"], "composition": r.get("composition"), "rect": m["rect"],
               "hosts": len(m["hosts"]), "visits": m["visits"]}
        if r.get("composition"):
            rec["prediction"] = predict_rect(a, con, r["composition"], m["rect"])
        res.append(rec)
    (Path(out) / "predictions2.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(len(res), "screens predicted from the measured rect only")


def compare(out):
    res = []
    meas = measured_screens(out)
    for p in json.loads((Path(out) / "predictions2.json").read_text(encoding="utf-8")):
        comp = p.get("composition")
        m = meas[p["panel"]]
        rec = {"panel": p["panel"], "composition": comp, "status": p["status"], "hosts": len(m["hosts"]),
               "grid": p.get("prediction", {}).get("grid"), "already_measured": comp in ALREADY}
        if comp and "prediction" in p:
            rows, _ = z.compare(m["hosts"], p["prediction"]["hosts"])
            # hosts without a cell in the composition are run-time-added slots (as the Squad's SquadHierachy/MedicalCentre/Loans
            # in AA1): reported, not scored
            extra = [r["host"] for r in rows if r["predicted"] is None]
            rows = [r for r in rows if r["predicted"] is not None]
            rec.update(passed=all(r["max"] <= z.TOL for r in rows), worst=max((r["max"] for r in rows), default=0), rows=rows,
                       scored_hosts=len(rows), runtime_added_hosts=extra,
                       failing=[r["host"] for r in rows if r["max"] > z.TOL])
        res.append(rec)
    (Path(out) / "compare.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(len(res), "screens compared")


if __name__ == "__main__":
    {"predict1": predict1, "run": run, "predict2": predict2, "compare": compare}[sys.argv[1]](*sys.argv[2:3], *([sys.argv[3:]] if sys.argv[1] == "run" and len(sys.argv) > 3 else []))
