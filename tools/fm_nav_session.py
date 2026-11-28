"""Stage 5 navigation session work against an ALREADY RUNNING game (0.2.9-scan-nav, hot-reload policy).

No launching, no quitting, no restore: the caller owns the process. The policy hot-reload means promotion is
applied live, so discovery and Phase 1 can run in one session.

  python tools/fm_nav_session.py discover --out <dir>
  python tools/fm_nav_session.py phase1   --out <dir> [--policy <nav-policy.json>]

Discovery runs on the panel that is actually open AND on the persistent title bar (MainNav /
SecondaryNavigationBar), because the sub-tabs live there. The installed 0.2.9 build's `discover` walks roots
after the panel and can exhaust its 40 ms budget on a large screen, so the bars are captured separately with
`discover(panel=OverviewTitleBar)` and merged here under the visited screen. Collapsed sub-tabs carry no own
text at depth 2, so labels are resolved from the full OverviewTitleBar panel_tree.
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skin_editor import inspector  # noqa: E402

SEED = ["PortalScreen", "SquadScreen", "TacticalPlannerTool", "RecruitmentScreen", "TrainingScreen",
        "ClubScreen", "CompetitionFixturesTool"]
PROFILES = ["PlayerReport", "PlayerReportPersonal", "PlayerReportPerformance",
            "PlayerReportDevelopmentProgressReportCard", "NonPlayerReport", "NonPlayerReportPersonal"]
BAR = "OverviewTitleBar"
MAIN = {"PortalButton": ("Portal", "PortalScreen"), "SquadButton": ("Squad", "SquadScreen"),
        "ClubTacticsButton": ("Tactics", "TacticalPlannerTool"),
        "RecruitmentButton": ("Recruitment", "RecruitmentScreen"),
        "TrainingButton": ("Training", "TrainingScreen"), "ClubButton": ("Club", "ClubScreen")}
DEFAULT_OUT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\sweep\nav")


def call(tool, params=None, timeout=30.0, tries=8):
    last = None
    for _ in range(tries):
        try:
            return inspector.call(tool, params or {}, timeout)
        except inspector.Fault:
            raise
        except Exception as e:
            last = e
            time.sleep(2.0)
    raise last


def open_panels():
    return [p["id"] for p in call("panels", {"texts": False}, 25.0).get("panels", [])]


def wait_panel(pid, timeout=10.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pid in open_panels():
            return True
        time.sleep(0.5)
    return False


def go_portal():
    for _ in range(3):
        try:
            call("navigate", {"id": "PortalScreen", "timeoutMs": 8000}, 25.0)
            if wait_panel("PortalScreen", 8):
                return True
        except Exception:
            time.sleep(1.0)
    return False


def titlebar_texts():
    t = call("panel_tree", {"id": BAR, "maxNodes": 20000, "maxMs": 4000}, 60.0)
    by = {n["path"]: n for n in t["nodes"]}
    return by


def deep_label(path, nodes, depth_paths=6):
    pref = path + "/"
    parts = []
    for p, n in nodes.items():
        if not p.startswith(pref):
            continue
        if p[len(pref):].count("/") > depth_paths:
            continue
        txt = (n.get("text") or "").strip()
        if txt and txt not in parts:
            parts.append(txt)
    return " ".join(parts).strip()


def main_wrapper(c):
    for a in c.get("ancestors") or []:
        if a in MAIN:
            return a
    return ""


def resolve_candidates(bars_doc, nodes):
    out = []
    for pan in bars_doc.get("panels", []):
        for c in pan.get("candidates", []):
            if c.get("kind") == "tab":
                wrapper = main_wrapper(c)
                if not wrapper or c.get("handler") != "SIButton":
                    continue                      # per-tab chevron dropdowns are not main entries
                label = MAIN[wrapper][0]
            elif c.get("kind") == "sub-tab":
                label = (c.get("view") or "").strip()
                if not label or label == "ButtonOrDropdownSwitch":
                    label = deep_label(c["path"], nodes)
                if not label:
                    continue
            else:
                continue
            b = c.get("bounds") or [0, 0, 0, 0]
            out.append({
                "kind": c["kind"], "label": label, "handler": c.get("handler"),
                "name": c.get("name") or "", "ancestor": main_wrapper(c) if c["kind"] == "tab" else "",
                "path": c.get("path"), "container": c.get("container"), "entryList": c.get("entryList"),
                "visible": bool(c.get("visible")) and b[2] > 0 and b[3] > 0,
                "text": c.get("text") or "", "bounds": b,
            })
    return out


def cmd_discover(args):
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out = Path(args.out) / stamp
    out.mkdir(parents=True, exist_ok=True)
    run = {"stamp": stamp, "mode": "discover", "plugin": call("status", {}, 8)["plugin"],
           "taken_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "policy": call("diagnostics", {}, 25)["policy"]["sha256"],
           "panels": [], "unreached": [], "failures": []}

    if not go_portal():
        raise SystemExit("PortalScreen is not reachable; refusing to start discovery")

    # The allow-list's id mapping (TacticsButton/ClubButton) is ambiguous or wrong on this build (67 ClubButton
    # elements; Tactics is ClubTacticsButton). Drive the main tabs by their exact discovered paths instead, with
    # the wrapper name as `expect`; each still passes the main-tab role check.
    nodes0 = titlebar_texts()
    bars0 = call("discover", {"panel": BAR, "allOpen": False, "file": "%s-main-paths" % stamp}, 90.0)
    main_paths = {}
    for c in resolve_candidates(bars0, nodes0):
        if c["kind"] == "tab":
            main_paths.setdefault(c["ancestor"], c["path"])
    run["main_paths"] = main_paths

    def reach(pid):
        if pid in open_panels():
            return True, "already open", pid
        wrapper = {"PortalScreen": "PortalButton", "SquadScreen": "SquadButton",
                   "TacticalPlannerTool": "ClubTacticsButton", "RecruitmentScreen": "RecruitmentButton",
                   "TrainingScreen": "TrainingButton", "ClubScreen": "ClubButton"}.get(pid)
        if pid == "CompetitionFixturesTool":
            try:
                nodes = titlebar_texts()
                bars = call("discover", {"panel": BAR, "allOpen": False, "file": "%s-cf-bars" % stamp}, 60.0)
                for c in resolve_candidates(bars, nodes):
                    if c["kind"] == "sub-tab" and c["label"] == "Competitions" and c["handler"] == "SIDropdown":
                        call("navigate", {"path": c["path"], "expect": c["name"], "option": "Competitions",
                                          "timeoutMs": 8000}, 20.0)
                        break
            except Exception:
                pass
            time.sleep(2)
            ids = open_panels()
            return ("CompetitionFixturesTool" in ids), "Portal/Competitions sub-tab", (
                "CompetitionFixturesTool" if "CompetitionFixturesTool" in ids else (ids[2] if len(ids) > 2 else pid))
        path = main_paths.get(wrapper)
        if not path:
            return False, "no discovered path for wrapper %s" % wrapper, pid
        before = set(open_panels())
        try:
            # click (not navigate): navigate's wait refuses a panel the legacy allow-list does not name and backs
            # out; discovery must see the panel the control ACTUALLY opens, then leave it explicitly.
            call("click", {"path": path, "expect": "buttons-button-navigation-default"}, 20.0)
        except Exception as e:
            return False, "%s: %s" % (type(e).__name__, str(e)[:300]), pid
        time.sleep(1.5)
        ids = open_panels()
        new = [p for p in ids if p not in before]
        actual = pid if pid in ids else (new[0] if new else None)
        return (actual is not None and actual != "PortalScreen"), "click %s -> %s" % (path, actual), (actual or pid)

    for pid in SEED:
        rec = {"panel": pid, "visited": False, "reason": None, "bars": None, "panel_candidates": None}
        ok, how, actual = reach(pid)
        rec["via"] = how
        rec["panel_actual"] = actual
        if ok:
            rec["visited"] = True
            try:
                rec["panels_when_open"] = open_panels()
                nodes = titlebar_texts()
                bars = call("discover", {"panel": BAR, "allOpen": False,
                                         "file": "%s-%s-bars" % (stamp, pid)}, 90.0)
                panel = call("discover", {"panel": actual, "allOpen": False,
                                          "file": "%s-%s" % (stamp, pid)}, 90.0)
                merged = resolve_candidates(bars, nodes)
                rec["bars"] = {"file": bars["file"], "sha256": bars["sha256"],
                               "bar_paths": [b.get("proofPath") for b in (bars.get("tabBars") or [])],
                               "candidates": merged}
                rec["panel_candidates"] = {"file": panel["file"], "sha256": panel["sha256"],
                                           "count": panel["candidateCount"], "counts": panel["counts"]}
                rec["viewsDiscovered"] = sorted({c["label"] for c in merged
                                                 if c["visible"] and c["kind"] == "sub-tab"},
                                                key=str.lower)
                rec["counts"] = panel["counts"]
            except Exception as e:
                rec["reason"] = "%s: %s" % (type(e).__name__, str(e)[:300])
                run["failures"].append({"panel": pid, "error": rec["reason"]})
        else:
            rec["reason"] = rec["reason"] or "panel not open after navigate: %s" % open_panels()
        run["panels"].append(rec)
        go_portal()

    # Profile panels: the player-row route was exercised twice earlier in this session and both times either
    # landed back on Portal or the virtualised row path went stale before dispatch. No further click is made.
    run["profile_route"] = {
        "attempts": [
            {"result": "NavigableLink.Submit dispatched from player-name-button-template/0/1/0/0; open panels became "
                       "Portal + CompetitionFixturesTool, i.e. the row route landed on Portal, not a profile"},
            {"result": "second attempt: path went stale between find and dispatch (grid re-render); not_found"},
        ],
        "conclusion": "the player-row route does not open PlayerReport on this build/screen; no profile panel is reachable",
    }
    for pid in PROFILES:
        run["unreached"].append({"panel": pid, "reason": "profile route did not open a profile panel; see profile_route"})
    go_portal()

    run["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    run["policy_after"] = call("diagnostics", {}, 25)["policy"]["sha256"]
    (out / "run.json").write_text(json.dumps(run, indent=1), encoding="utf-8")
    print("written:", out / "run.json")
    for r in run["panels"]:
        print(" ", r["panel"], "visited", r["visited"], "views", len(r.get("viewsDiscovered") or []),
              "counts", (r.get("panel_candidates") or {}).get("counts"))
    print("profile route:", (run.get("profile_route") or {}).get("openPanels"),
          (run.get("profile_route") or {}).get("fault"))
    return 0


def cmd_phase1(args):
    policy = json.loads(Path(args.policy).read_text(encoding="utf-8"))
    entries = policy["allow"]["tabs"]
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out = Path(args.out) / stamp
    out.mkdir(parents=True, exist_ok=True)
    run = {"stamp": stamp, "mode": "phase1", "plugin": call("status", {}, 8)["plugin"],
           "taken_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "policy": call("diagnostics", {}, 25)["policy"], "entries": entries,
           "reached": [], "missed": [], "not_a_tab": [], "autoScoped": [], "skipped": []}
    if not go_portal():
        raise SystemExit("PortalScreen is not reachable")

    def mark(panel, sub, via, reply=None):
        run["reached"].append({"panel": panel, "sub": sub, "via": via,
                               "reply": {k: reply.get(k) for k in ("handler", "role", "how", "waitedMs", "openPanels")} if reply else None})
        if reply:
            for a in reply.get("autoScoped") or []:
                run["autoScoped"].append({"panel": a.get("panel"), "opener": a.get("opener"),
                                          "category": a.get("category"), "view": panel + "/" + sub})

    order = [("PortalScreen", "Portal"), ("SquadScreen", "Squad"), ("TacticalPlannerTool", "Tactics"),
             ("PlayerSearchReport", "Recruitment"), ("TacticalEffectivenessCard", "Training"),
             ("ClubProfileCard", "Club")]
    allowed_panels = set(policy["allow"].get("mainPanels") or [])
    recorded = set()
    for panel, main_id in order:
        mains = [e for e in entries if e["kind"] == "tab" and e["id"] == main_id]
        subs = [e for e in entries if e["kind"] == "sub-tab" and e.get("panel") == panel]
        if not mains and not subs:
            continue
        for e in mains:
            try:
                try:
                    r = call("navigate", {"entry": e["id"], "timeoutMs": 12000}, 30.0)
                except Exception:
                    # only if the promoted entry itself is refused: click the same promoted control and measure
                    # the panel it opens (the child is still auto-scoped from this role).
                    r = call("click", {"path": e["path"], "expect": "buttons-button-navigation-default"}, 20.0)
                    wait_panel(panel, 8)
                time.sleep(1.0)
                if panel in open_panels():
                    mark(panel, "Overview", "promoted entry", r)
                    recorded.add((panel, "Overview"))
                else:
                    run["missed"].append({"view": panel + "/Overview", "why": "panel not open: %s" % open_panels()})
                break
            except Exception as ex:
                run["missed"].append({"view": panel + "/Overview", "why": str(ex)[:300]})
        if panel in open_panels():
            # The secondary bar re-renders for every selection (the active view becomes an SIButton, the others
            # collapse to SIDropdowns), so index-based paths from discovery go stale. Resolve each promoted
            # label against the LIVE bar immediately before selecting it.
            for e in subs:
                if (panel, e["text"]) in recorded:
                    run["skipped"].append({"view": panel + "/" + e["text"],
                                           "why": "already recorded when the panel entry opened"})
                    continue
                try:
                    nodes = titlebar_texts()
                    bars = call("discover", {"panel": BAR, "allOpen": False,
                                             "file": "%s-p1-%s-%s" % (stamp, panel,
                                                                      e["text"].replace(" ", "_").replace("/", "_"))}, 60.0)
                    live = [c for c in resolve_candidates(bars, nodes)
                            if c["kind"] == "sub-tab" and c["visible"] and c["label"] == e["text"]]
                    if not live:
                        run["missed"].append({"view": panel + "/" + e["text"],
                                              "why": "label not present on the live secondary bar"})
                        continue
                    c = live[0]
                    if c["handler"] == "SIDropdown":
                        r = call("navigate", {"path": c["path"], "expect": c["name"],
                                              "option": c["label"], "timeoutMs": 9000}, 25.0)
                        mark(panel, e["text"], "promoted entry (live SIDropdown)", r)
                    else:
                        # already rendered as its own button: dispatch through the promoted SIButton entry
                        r = call("navigate", {"path": c["path"], "expect": "SIButton", "timeoutMs": 9000}, 25.0)
                        mark(panel, e["text"], "promoted entry (live SIButton)", r)
                except Exception as ex:
                    run["missed"].append({"view": panel + "/" + str(e.get("text")), "why": str(ex)[:300]})
                time.sleep(0.3)
        go_portal()

    # (4) player row, resolved live by identity (one attempt)
    try:
        call("navigate", {"entry": "Squad", "timeoutMs": 10000}, 30.0)
        time.sleep(1.0)
        r = call("navigate", {"playerRow": "Guirassy", "timeoutMs": 12000}, 35.0)
        run["playerRow"] = r
    except Exception as e:
        run["playerRow"] = {"fault": "%s: %s" % (type(e).__name__, str(e)[:500])}
    go_portal()

    # (5) CompetitionFixturesTool: not a panel in the layout dump; it is Portal/Competitions content.
    run["competitionFixtures"] = {
        "diagnosis": "the layout dump has no CompetitionFixturesTool panel; only CompetitionFixturesToolBlock_* "
                     "elements (layout ids 185/435/575/2781/4366/4377) instantiated inside a screen. It is the "
                     "Portal Competitions view's content block, so it cannot be 'opened' by id; selecting Portal's "
                     "Competitions sub-tab instantiates it.",
        "route": "Portal/Competitions (promoted sub-tab)",
    }

    run["finished_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (out / "run.json").write_text(json.dumps(run, indent=1), encoding="utf-8")
    print("written:", out / "run.json")
    print("reached", len(run["reached"]), "missed", len(run["missed"]),
          "auto-scoped", len(run["autoScoped"]), "playerRow", run["playerRow"].get("profileOpened"))
    for m in run["missed"]:
        print("  MISSED", m["view"], m["why"][:160])
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["discover", "phase1"])
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--policy", default=str(ROOT / "inspector" / "nav-policy.json"))
    a = ap.parse_args()
    return cmd_discover(a) if a.command == "discover" else cmd_phase1(a)


if __name__ == "__main__":
    raise SystemExit(main())
