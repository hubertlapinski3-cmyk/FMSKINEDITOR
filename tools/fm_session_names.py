"""Y1 (offline): name the tab and sub-page of every capture in a click session from what was on screen.

    python tools/fm_session_names.py <session-folder>

Tab: the title-bar strip tab whose node carries a `...portal-default-active-true` class in click-NNN-tree-OverviewTitleBar.json
     ("read from text": strip label text + active class). Sub-page: the clicked item's own text when it is not a tab label,
     else the content panel's first tile/heading text; "inferred" only when neither exists (then the panel asset name).
Writes session-names.json.
"""
import json
import re
import sys
from pathlib import Path

CHROME = {"GameVersion", "GameWorldBackground", "OverviewTitleBar", "SquadScreen", "Watermark"}
TAB_CLASS = "tab-portal-default-active-true"
HEADING = re.compile(r"(title-text|heading-md|thematic-sm)")


def _j(folder, name):
    f = Path(folder) / name
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def strip_tabs(texts):
    """[(label, path)] of the title-bar tab strip, in order."""
    bar = next((p for p in (texts or {}).get("panels", []) if p["id"] == "OverviewTitleBar"), None)
    return [(x["text"], x["path"]) for x in (bar or {}).get("texts", []) if "secondary-navigation-tab-text" in (x.get("label") or "")]


def active_tab(texts, tree):
    """The one strip label whose tab node is active-true, or None (zero or several matches)."""
    active = [n["path"] for n in (tree or {}).get("nodes", []) if any(c.endswith(TAB_CLASS) for c in n.get("classes") or [])]
    hits = []
    for label, path in strip_tabs(texts):
        prefix = path.rsplit("/", 2)[0] + "/"
        if label != "More" and any(a.startswith(prefix) for a in active):
            hits.append(label)
    return hits[0] if len(hits) == 1 else None


def heading(texts, panel):
    p = next((p for p in (texts or {}).get("panels", []) if p["id"] == panel), None)
    for x in (p or {}).get("texts", []):
        t = re.sub(r"<[^>]*>", "", x.get("text") or "").strip()
        if t and HEADING.search(x.get("label") or ""):
            return t
    return None


def name_capture(click, texts, tree):
    tabs = [l for l, _ in strip_tabs(texts)]
    panels = [p for p in (click.get("panelsAfter") or []) if p not in CHROME]
    panel = panels[0] if panels else None
    tab = active_tab(texts, tree)
    ctext = re.sub(r"<[^>]*>", "", click.get("text") or "").strip()
    if ctext and "NavEntry" in (click.get("label") or ""):
        sub, how = ctext, "read from text (clicked list item)"
    else:   # shortcut: an untexted list item cannot be named from the screen; the panel heading is only a hint
        sub, how = panel, "inferred (panel asset name; the clicked item carried no text)"
    return {"n": click.get("captureN"), "click": ctext or click.get("label"), "tab": tab,
            "tab_how": "read from text (active tab)" if tab else "inferred", "subpage": sub, "subpage_how": how,
            "panel": panel, "heading_hint": heading(texts, panel)}


EXPECTED = {"Personal": 3, "Contract": 7, "Transfer": 4, "Development": 8, "Performance": 7, "Career": 3}


def coverage(rows):
    """Per dropdown tab: expected count, distinct content panels captured (with their names), missing count."""
    out = {}
    for tab, exp in EXPECTED.items():
        got = {}
        for r in rows:
            if r["tab"] == tab and r["panel"] and r["subpage_how"].startswith(("read", "inferred")):
                got.setdefault(r["panel"], r["subpage"] if r["subpage_how"].startswith("read") else None)
        out[tab] = {"expected": exp, "captured": len(got), "missing": max(exp - len(got), 0),
                    "sub_pages": [{"panel": p, "name": n} for p, n in got.items()]}
    return out


def main(argv):
    folder = Path(argv[1])
    clicks = []
    for f in sorted(folder.glob("clicks-*.jsonl")):
        clicks += [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = []
    for c in clicks:
        n = c.get("captureN")
        if n is None or c.get("captureState") != "settled":
            continue
        rows.append(name_capture(c, _j(folder, "click-%03d-texts.json" % n), _j(folder, "click-%03d-tree-OverviewTitleBar.json" % n)))
    (folder / "session-names.json").write_text(json.dumps({"captures": rows, "coverage": coverage(rows)}, indent=1), encoding="utf-8")
    print("written:", folder / "session-names.json", len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
