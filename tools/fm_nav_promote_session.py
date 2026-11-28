"""Promote the discovered tab entries from one session run.json into nav-policy.json (repo + installed copy).

One commit per entry. The installed 0.2.9 build hot-reloads the policy, so no restart is needed.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from skin_editor import config as se_config  # noqa: E402

POLICY = ROOT / "inspector" / "nav-policy.json"
INSTALLED = Path(se_config.load()["game_dir"]) / "BepInEx" / "plugins" / "FM27Inspector" / "nav-policy.json"

PANEL_FOR = {"Portal": "PortalScreen", "Squad": "SquadScreen", "Tactics": "TacticalPlannerTool",
             "Recruitment": "PlayerSearchReport", "Training": "TacticalEffectivenessCard",
             "Club": "ClubProfileCard"}


def tabs_span(text):
    key = '"tabs": ['
    i = text.index(key) + len(key) - 1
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
    raise ValueError("unterminated tabs")


def write_tabs(tabs):
    text = POLICY.read_text(encoding="utf-8")
    body = "[\n" + ",\n".join(
        "    " + json.dumps(t, indent=2, ensure_ascii=False).replace("\n", "\n    ") for t in tabs) + "\n  ]"
    a, b = tabs_span(text)
    POLICY.write_text(text[:a] + body + text[b + 1:], encoding="utf-8")
    shutil.copyfile(POLICY, INSTALLED)


def build(run):
    entries = []
    seen = set()
    for rec in run["panels"]:
        if not rec.get("visited"):
            continue
        panel = rec.get("panel_actual") or rec["panel"]
        cands = (rec.get("bars") or {}).get("candidates", [])
        for c in cands:
            if not c.get("visible"):
                continue
            if c["kind"] == "tab":
                eid = c["label"]
                e = {"id": eid, "kind": "tab", "container": "MainNav", "handler": c["handler"],
                     "elementName": c["name"], "ancestor": c["ancestor"], "text": "",
                     "panel": PANEL_FOR.get(c["label"], panel), "path": c["path"],
                     "notes": "main navigation entry inside ButtonGroup#ManagingClubButtons; opens the panel this session measured"}
            elif c["kind"] == "sub-tab":
                eid = "%s/%s" % (panel, c["label"])
                e = {"id": eid, "kind": "sub-tab", "container": "SecondaryNavigationBar",
                     "handler": c["handler"], "elementName": c["name"], "ancestor": "",
                     "text": c["label"], "panel": panel, "path": c["path"],
                     "notes": "sub-tab in SecondaryTabsList on %s" % panel}
            else:
                continue
            if eid in seen:
                continue
            seen.add(eid)
            entries.append(e)
    return entries


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    run = json.loads(Path(a.run).read_text(encoding="utf-8"))
    entries = build(run)
    print("entries", len(entries), "(tabs", sum(1 for e in entries if e["kind"] == "tab"),
          "sub-tabs", sum(1 for e in entries if e["kind"] == "sub-tab"), ")")
    for e in entries:
        print("  %-8s %-46s %-10s %-24s %s" % (e["kind"], e["id"], e["handler"], e["ancestor"] or "-", e["panel"]))
    if a.dry:
        return 0
    policy = json.loads(POLICY.read_text(encoding="utf-8"))
    tabs = policy["allow"]["tabs"]
    for e in entries:
        if any(t["id"] == e["id"] for t in tabs):
            print("skip existing", e["id"])
            continue
        tabs.append(e)
        write_tabs(tabs)
        subprocess.run(["git", "add", "inspector/nav-policy.json"], cwd=str(ROOT), check=True)
        msg = "nav policy: promote %s %s (%s in %s)" % (e["kind"], e["id"], e["handler"], e["container"])
        subprocess.run(["git", "commit", "-q", "-m", msg], cwd=str(ROOT), check=True)
        print("committed", msg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
