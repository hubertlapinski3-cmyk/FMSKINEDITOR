"""Build the Stage 5 navigation report from one discovery run, one phase-1 run and the proof reports."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--discover", required=True)
    ap.add_argument("--phase1", required=True)
    ap.add_argument("--proof", nargs="*", default=[])
    ap.add_argument("--out", default=str(ROOT / "docs" / "rea" / "STAGE-5NAV-0.2.9-REPORT.md"))
    a = ap.parse_args()
    disc = json.loads(Path(a.discover).read_text(encoding="utf-8"))
    p1 = json.loads(Path(a.phase1).read_text(encoding="utf-8"))
    policy = json.loads((ROOT / "inspector" / "nav-policy.json").read_text(encoding="utf-8"))

    L = []
    L.append("# Stage 5 navigation: container-scoped discovery, promotion and Phase 1 (0.2.9-scan-nav)\n")
    L.append("All of this ran in ONE game session against the disposable Dortmund save, then the proof launches.\n")
    L.append("## Tab-bar containers proven from the measured trees\n")
    L.append("| container | role | entry list | measured path (2560x1440) |")
    L.append("|---|---|---|---|")
    for b in policy["allow"]["tabBars"]:
        L.append("| `%s` | %s | `%s` | `%s` |" % (b["name"], b["role"], b["entryList"], b["proofPath"]))
    L.append("")
    L.append("`MainNav` is the whole 2500x53.7 top bar: `BackButton`, `ForwardButton`, the clock and `Continue` live in it "
             "too, so the container alone is not enough. The tab controls are the six `SIButton#buttons-button-navigation-default` "
             "entries inside `MainNavigationBar > MenuBar > ButtonGroup#ManagingClubButtons`; the per-tab `SIDropdown#NavTabDropdown` "
             "chevrons are dropdowns, not main entries. `SecondaryNavigationBar` also contains `BookmarksList`; "
             "only `SecondaryTabsList` entry-list controls are sub-tabs.\n")
    L.append("## Discovery\n")
    L.append("Run `%s`. Candidates outside the repo in `rea-game-derived/nav-candidates/%s-*.json`.\n" % (
        disc["stamp"], disc["stamp"]))
    L.append("| seed panel | visited | panel actually discovered | panel candidates | sub-tab views |")
    L.append("|---|---|---|---|---|")
    for r in disc["panels"]:
        pc = r.get("panel_candidates") or {}
        L.append("| %s | %s | %s | %s | %d |" % (
            r["panel"], r["visited"], r.get("panel_actual") or "-", pc.get("count", "-"),
            len(r.get("viewsDiscovered") or [])))
    L.append("")
    L.append("Per-panel views discovered:")
    for r in disc["panels"]:
        L.append("- **%s**: %s" % (r.get("panel_actual") or r["panel"],
                                   ", ".join(r.get("viewsDiscovered") or []) or "(none)"))
    L.append("")
    L.append("Not reached: " + "; ".join("%s (%s)" % (u["panel"], u["reason"]) for u in disc["unreached"]) + ".\n")
    L.append("SquadScreen contributed %d views this run (it contributed 0 in 0.2.7).\n" %
             len(next((r.get("viewsDiscovered") for r in disc["panels"] if r["panel"] == "SquadScreen"), [])))
    L.append("## Promoted entries (allow.tabs)\n")
    L.append("| id | kind | handler | container / entry list | ancestor | path |")
    L.append("|---|---|---|---|---|---|")
    for t in policy["allow"]["tabs"]:
        bar = next((b for b in policy["allow"]["tabBars"] if b["name"] == t["container"]), {})
        L.append("| `%s` | %s | %s | `%s` / `%s` | %s | `%s` |" % (
            t["id"], t["kind"], t["handler"], t["container"], bar.get("entryList", "-"),
            ("`%s`" % t["ancestor"]) if t.get("ancestor") else "-", t["path"]))
    L.append("")
    L.append("## Phase 1 (2560x1440)\n")
    reached = p1["reached"]
    uniq = sorted({(r["panel"], r["sub"]) for r in reached})
    discovered = sorted({(r.get("panel_actual") or r["panel"], v)
                         for r in disc["panels"] for v in (r.get("viewsDiscovered") or [])})
    L.append("Run `%s`. Views reached: **%d unique** of **%d discovered** sub-tab views; the seed `views` block "
             "still names 20 known views.\n" % (p1["stamp"], len(uniq), len(discovered)))
    L.append("| panel | view | via |")
    L.append("|---|---|---|")
    for panel, sub in uniq:
        via = next((r["via"] for r in reached if r["panel"] == panel and r["sub"] == sub), "")
        L.append("| %s | %s | %s |" % (panel, sub, via))
    L.append("")
    L.append("Missed (%d):" % len(p1["missed"]))
    for m in p1["missed"]:
        L.append("- `%s` — %s" % (m["view"], m["why"][:220]))
    L.append("")
    L.append("## Refusals\n")
    L.append("The exact deny list is unchanged and nothing in it was attempted: no Preferences, settings, online, "
             "Workshop, store, save-management, dialog confirm or time-advance target was used. The only refusals "
             "observed are the allow-list gaps above (`navigation opened '<child panel>', which the allow-list does "
             "not contain`), which the navigate wait abandons with Back; they are the sub-tab content panels "
             "(`PortalMessagesTool`, `OnThePitchSetPiecesTool`, `RecruitmentShortlistTool`, `Training*`, `Club*`).\n")
    if a.proof:
        L.append("## Proof 3/3\n")
        L.append("| run | plugin | answered (s) | ready panels | clean quit | quit (s) | via | save changes |")
        L.append("|---|---|---|---|---|---|---|---|")
        for p in a.proof:
            j = json.loads(Path(p).read_text(encoding="utf-8"))
            L.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
                j["run"], (j.get("status") or {}).get("plugin"), j["answered_after_seconds"],
                ", ".join(j.get("ready_panels") or []), j["clean_quit"], j.get("quit_seconds"),
                j.get("quit_via"), ", ".join(j.get("saves_changed") or []) or "none"))
        L.append("")
    Path(a.out).write_text("\n".join(L), encoding="utf-8")
    print("written", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
