"""One running-game session: discovery across the seed panels, then Phase 1 through the promoted entries.

Never launches and never quits; the caller owns the process. Writes its evidence outside the repo.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from fm_nav_session import (call, open_panels, wait_panel, go_portal, titlebar_texts,  # noqa: E402
                            resolve_candidates, SEED, MAIN)
import fm_nav_run as run  # noqa: E402

OUT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\sweep\nav")


def discover(stamp, pid, suffix=""):
    bars = call("discover", {"panel": "OverviewTitleBar", "allOpen": False,
                             "file": "%s-%s-bars%s" % (stamp, pid, suffix)}, 90.0)
    panel = call("discover", {"panel": pid, "allOpen": False,
                              "file": "%s-%s%s" % (stamp, pid, suffix)}, 90.0)
    nodes = titlebar_texts()
    merged = resolve_candidates(bars, nodes)
    return {"panel": pid, "bars_file": bars["file"], "bars_sha256": bars["sha256"],
            "panel_file": panel["file"], "panel_sha256": panel["sha256"],
            "panel_count": panel["candidateCount"], "counts": panel["counts"],
            "candidates": merged,
            "viewsDiscovered": sorted({c["label"] for c in merged if c["visible"] and c["kind"] == "sub-tab"},
                                      key=str.lower)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out = Path(a.out) / stamp
    out.mkdir(parents=True, exist_ok=True)
    status = call("status", {}, 8)
    runrec = {"stamp": stamp, "plugin": status.get("plugin"), "pid": status.get("pid"),
              "client": run.resize(2560, 1440),
              "taken_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "panels": [], "autoScoped": [], "missed": [], "reached": [], "skipped": []}
    if not go_portal():
        raise SystemExit("PortalScreen is not reachable")
    policy = json.loads((ROOT / "inspector" / "nav-policy.json").read_text(encoding="utf-8"))
    entries = policy["allow"]["tabs"]

    # ---- discovery: main panels + CompetitionFixturesTool view -------------------------------
    nodes0 = titlebar_texts()
    bars0 = call("discover", {"panel": "OverviewTitleBar", "allOpen": False, "file": stamp + "-main-paths"}, 60.0)
    main_paths = {}
    for c in resolve_candidates(bars0, nodes0):
        if c["kind"] == "tab":
            main_paths.setdefault(c["ancestor"], c["path"])
    runrec["main_paths"] = main_paths

    for pid in SEED:
        rec = {"panel": pid, "visited": False}
        if pid in open_panels():
            rec["visited"] = True
        elif pid == "CompetitionFixturesTool":
            try:
                nodes = titlebar_texts()
                bars = call("discover", {"panel": "OverviewTitleBar", "allOpen": False,
                                         "file": stamp + "-cf-bars"}, 60.0)
                for c in resolve_candidates(bars, nodes):
                    if c["kind"] == "sub-tab" and c["label"] == "Competitions" and c["handler"] == "SIDropdown":
                        call("navigate", {"path": c["path"], "expect": c["name"], "option": "Competitions",
                                          "timeoutMs": 9000}, 25.0)
                        break
                time.sleep(1.5)
                rec["visited"] = "CompetitionFixturesTool" in open_panels()
            except Exception as e:
                rec["reason"] = str(e)[:300]
        else:
            wrapper = {"PortalScreen": "PortalButton", "SquadScreen": "SquadButton",
                       "TacticalPlannerTool": "ClubTacticsButton", "RecruitmentScreen": "RecruitmentButton",
                       "TrainingScreen": "TrainingButton", "ClubScreen": "ClubButton"}.get(pid)
            path = main_paths.get(wrapper)
            try:
                r = call("navigate", {"path": path, "expect": "buttons-button-navigation-default", "timeoutMs": 12000}, 30.0)
                for x in r.get("autoScoped") or []:
                    runrec["autoScoped"].append({"panel": x.get("panel"), "opener": x.get("opener"),
                                                 "view": pid})
                time.sleep(1.0)
                rec["visited"] = pid in open_panels()
            except Exception as e:
                rec["reason"] = str(e)[:300]
        if rec["visited"]:
            actual = pid if pid in open_panels() else next(
                (p for p in open_panels() if p not in ("GameWorldBackground", "OverviewTitleBar", "Watermark",
                                                       "GameVersion", "PortalScreen")), pid)
            rec["panel_actual"] = actual
            rec["discovery"] = discover(stamp, actual, "-disc")
            rec["viewsDiscovered"] = rec["discovery"]["viewsDiscovered"]
        runrec["panels"].append(rec)
        go_portal()

    # ---- player row: identity re-resolution, live submit --------------------------------------
    try:
        call("navigate", {"entry": "Squad", "timeoutMs": 12000}, 30.0)
        time.sleep(1.0)
        r = call("navigate", {"playerRow": "Guirassy", "timeoutMs": 12000}, 35.0)
        runrec["playerRow"] = r
        if r.get("profileOpened"):
            prof = (r.get("newPanels") or [None])[0]
            p = discover(stamp, prof, "-profile")
            runrec["profileDiscovery"] = p
            runrec["panels"].append({"panel": prof, "visited": True, "panel_actual": prof,
                                     "discovery": p, "viewsDiscovered": p["viewsDiscovered"],
                                     "via": "player-row-live"})
            # visit the profile's visible sub-tabs to discover their panels
            for c in p["candidates"]:
                if c["kind"] != "sub-tab" or not c["visible"] or c["handler"] != "SIDropdown":
                    continue
                try:
                    rr = call("navigate", {"path": c["path"], "expect": c["name"],
                                           "option": c["label"], "timeoutMs": 9000}, 25.0)
                    for x in rr.get("autoScoped") or []:
                        runrec["autoScoped"].append({"panel": x.get("panel"), "opener": x.get("opener"),
                                                     "view": prof + "/" + c["label"]})
                    for newp in rr.get("openPanels") or []:
                        if newp.startswith(("PlayerReport", "NonPlayer")) and newp != prof:
                            d2 = discover(stamp, newp, "-profile")
                            runrec["panels"].append({"panel": newp, "visited": True, "panel_actual": newp,
                                                     "discovery": d2, "viewsDiscovered": d2["viewsDiscovered"],
                                                     "via": "profile sub-tab " + c["label"]})
                except Exception as e:
                    runrec["missed"].append({"view": prof + "/" + c["label"], "why": str(e)[:200]})
    except Exception as e:
        runrec["playerRow"] = {"fault": "%s: %s" % (type(e).__name__, str(e)[:400])}
    go_portal()

    # ---- Phase 1 through the promoted entries -------------------------------------------------
    recorded = set()
    order = [("PortalScreen", "Portal"), ("SquadScreen", "Squad"), ("TacticalPlannerTool", "Tactics"),
             ("PlayerSearchReport", "Recruitment"), ("TacticalEffectivenessCard", "Training"),
             ("ClubProfileCard", "Club")]
    for panel, main_id in order:
        mains = [e for e in entries if e["kind"] == "tab" and e["id"] == main_id]
        subs = [e for e in entries if e["kind"] == "sub-tab" and e.get("panel") == panel]
        if not mains and not subs:
            continue
        for e in mains:
            try:
                r = call("navigate", {"entry": e["id"], "timeoutMs": 12000}, 30.0)
                for x in r.get("autoScoped") or []:
                    runrec["autoScoped"].append({"panel": x.get("panel"), "opener": x.get("opener"),
                                                 "view": panel + "/Overview"})
                time.sleep(1.0)
                if panel in open_panels():
                    runrec["reached"].append({"panel": panel, "sub": "Overview", "via": "promoted entry"})
                    recorded.add((panel, "Overview"))
                break
            except Exception as ex:
                runrec["missed"].append({"view": panel + "/Overview", "why": str(ex)[:300]})
        if panel in open_panels():
            for e in subs:
                if (panel, e["text"]) in recorded:
                    runrec["skipped"].append({"view": panel + "/" + e["text"],
                                              "why": "already recorded when the panel entry opened"})
                    continue
                try:
                    nodes = titlebar_texts()
                    bars = call("discover", {"panel": "OverviewTitleBar", "allOpen": False,
                                             "file": "%s-p1-%s-%s" % (stamp, panel,
                                                                      e["text"].replace(" ", "_").replace("/", "_"))}, 60.0)
                    live = [c for c in resolve_candidates(bars, nodes)
                            if c["kind"] == "sub-tab" and c["visible"] and c["label"] == e["text"]]
                    if not live:
                        runrec["missed"].append({"view": panel + "/" + e["text"],
                                                 "why": "label not present on the live secondary bar"})
                        continue
                    c = live[0]
                    if c["handler"] == "SIDropdown":
                        r = call("navigate", {"path": c["path"], "expect": c["name"],
                                              "option": c["label"], "timeoutMs": 9000}, 25.0)
                    else:
                        r = call("navigate", {"path": c["path"], "expect": "SIButton", "timeoutMs": 9000}, 25.0)
                    for x in r.get("autoScoped") or []:
                        runrec["autoScoped"].append({"panel": x.get("panel"), "opener": x.get("opener"),
                                                     "view": panel + "/" + e["text"]})
                    runrec["reached"].append({"panel": panel, "sub": e["text"], "via": "promoted entry"})
                    recorded.add((panel, e["text"]))
                except Exception as ex:
                    runrec["missed"].append({"view": panel + "/" + str(e["text"]), "why": str(ex)[:300]})
                time.sleep(0.3)
        go_portal()

    runrec["competitionFixtures"] = {
        "diagnosis": "no CompetitionFixturesTool panel exists in the layout dump; only CompetitionFixturesToolBlock_* "
                     "elements instantiated inside a screen. It is Portal's Competitions view content.",
        "visited_this_session": next((r["visited"] for r in runrec["panels"] if r["panel"] == "CompetitionFixturesTool"), None),
    }
    runrec["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    runrec["open_panels_at_end"] = open_panels()
    (out / "run.json").write_text(json.dumps(runrec, indent=1), encoding="utf-8")
    print("written:", out / "run.json")
    print("reached", len(runrec["reached"]), "missed", len(runrec["missed"]),
          "auto-scoped", len(runrec["autoScoped"]), "playerRow", (runrec.get("playerRow") or {}).get("profileOpened"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
