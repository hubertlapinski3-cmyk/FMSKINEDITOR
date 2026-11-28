"""Promote discovered tab/sub-tab candidates into nav-policy.json (repo + installed copy).

Only candidates that the container-context classifier called `tab` or `sub-tab` are eligible: they are already
inside a listed tab bar and its entry list and carry an own SIButton/NavigableLink/SIDropdown handler. Navigation
links, dropdowns outside a tab bar, generic buttons and unknown kinds are never promoted.

Usage:
  python tools/fm_nav_promote.py --run <rea-game-derived/sweep/nav/STAMP/run.json> [--write]
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from skin_editor import config as se_config  # noqa: E402

POLICY = ROOT / "inspector" / "nav-policy.json"
INSTALLED = Path(se_config.load()["game_dir"]) / "BepInEx" / "plugins" / "FM27Inspector" / "nav-policy.json"

MAIN = {
    "PortalButton": ("Portal", "PortalScreen"),
    "SquadButton": ("Squad", "SquadScreen"),
    "ClubTacticsButton": ("Tactics", "TacticalPlannerTool"),
    "RecruitmentButton": ("Recruitment", "RecruitmentScreen"),
    "TrainingButton": ("Training", "TrainingScreen"),
    "ClubButton": ("Club", "ClubScreen"),
}
ALLOWED_HANDLERS = {"SIButton", "NavigableLink", "SIDropdown"}


def candidates(run):
    for rec in run.get("panels", []):
        disc = rec.get("discover")
        if not disc:
            continue
        if disc.get("candidateCount", 0) == 0:
            continue
        data = json.loads(Path(disc["file"]).read_text(encoding="utf-8"))
        for panel in data.get("panels", []):
            name = panel.get("panel")
            if not str(name).startswith("root:"):
                yield name, panel.get("candidates", [])


def build(run):
    mains, subs = {}, {}
    for panel, cands in candidates(run):
        for c in cands:
            kind = c.get("kind")
            handler = c.get("handler") or ""
            if handler not in ALLOWED_HANDLERS:
                continue
            if kind == "tab" and c.get("container") == "MainNav":
                anc = c.get("ancestor") or ""
                if anc in MAIN and anc not in mains:
                    ident, panel_id = MAIN[anc]
                    mains[anc] = {
                        "id": ident, "kind": "tab", "container": "MainNav", "handler": handler,
                        "elementName": c.get("name") or "", "ancestor": anc, "text": "",
                        "panel": panel_id, "path": c.get("path"),
                        "notes": "main navigation entry; measured inside MainNavigationBar > MenuBar > ButtonGroup#ManagingClubButtons",
                    }
            elif kind == "sub-tab" and c.get("container") == "SecondaryNavigationBar" and c.get("visible"):
                view = (c.get("view") or "").strip()
                if not view:
                    continue
                key = (panel, view.lower())
                if key in subs:
                    continue
                subs[key] = {
                    "id": "%s/%s" % (panel, view), "kind": "sub-tab",
                    "container": "SecondaryNavigationBar", "handler": handler,
                    "elementName": c.get("name") or "", "ancestor": c.get("ancestor") or "",
                    "text": view, "panel": panel, "path": c.get("path"),
                    "notes": "sub-tab in SecondaryTabsList; handler %s" % handler,
                }
    tabs = list(mains.values()) + sorted(subs.values(), key=lambda t: (t["panel"], t["text"].lower()))
    return tabs


def _tabs_span(text):
    key = '"tabs": ['
    i = text.index(key) + len(key) - 1   # at '['
    depth, j, in_str, esc = 0, i, False, False
    while j < len(text):
        ch = text[j]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return i, j
        j += 1
    raise ValueError("unterminated tabs array")


def replace_tabs(text, tabs):
    """Replace only the allow.tabs array, leaving every other byte of the policy untouched."""
    if not tabs:
        body = "[]"
    else:
        body = "[\n" + ",\n".join(
            "    " + json.dumps(t, indent=2, ensure_ascii=False).replace("\n", "\n    ") for t in tabs) + "\n  ]"
    a, b = _tabs_span(text)
    return text[:a] + body + text[b + 1:]


def append_entry(path, entry):
    text = Path(path).read_text(encoding="utf-8")
    tabs = json.loads(text)["allow"]["tabs"]
    tabs.append(entry)
    Path(path).write_text(replace_tabs(text, tabs), encoding="utf-8")
    shutil.copyfile(path, INSTALLED)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    run = json.loads(Path(a.run).read_text(encoding="utf-8"))
    tabs = build(run)
    print("promotable entries: %d (%d tabs, %d sub-tabs)" % (
        len(tabs), sum(1 for t in tabs if t["kind"] == "tab"), sum(1 for t in tabs if t["kind"] == "sub-tab")))
    for t in tabs:
        print("  %-8s %-40s %-10s %-22s %s" % (t["kind"], t["id"], t["handler"], t["ancestor"] or "-", t["panel"]))
    if not a.write:
        print("(dry run: pass --write to update both policy files)")
        return 0
    text = POLICY.read_text(encoding="utf-8")
    POLICY.write_text(replace_tabs(text, tabs), encoding="utf-8")
    shutil.copyfile(POLICY, INSTALLED)
    print("wrote", POLICY, "and", INSTALLED)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
