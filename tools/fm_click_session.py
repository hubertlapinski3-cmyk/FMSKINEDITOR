"""X1: offline measurement of a click-capture session folder (written by the plugin's capture-after-click mode).

    python tools/fm_click_session.py <session-folder>

Reads clicks-*.jsonl and, for every click with captureFiles, the click-NNN-tree-<panel>.json captures (panel_tree data)
and click-NNN-texts.json. Runs measure_all_hosts on every panel that has a GridLayoutElementContent and writes
session-measure.json and session-measure.md into the folder. Nothing here talks to the game.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fm_profile_tabs import measure_all_hosts, no_change  # noqa: E402

COMPOSITION = re.compile(r"[A-Za-z0-9_]+Composition-(?:Large|Standard|Small)")


def read_composition(tree):
    """The composition name carried by a node label/name/class of the panel tree, or None (reported 'not read')."""
    for n in (tree or {}).get("nodes") or []:
        for s in [n.get("label"), n.get("name")] + list(n.get("classes") or []):
            m = COMPOSITION.search(s or "")
            if m:
                return m.group(0)
    return None


def _load(folder, name):
    f = Path(folder) / name
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def _texts_by_panel(texts):
    return {p.get("id"): [t.get("text") for t in (p.get("texts") or [])] for p in (texts or {}).get("panels") or []}


def _plain(t):
    return re.sub(r"<[^>]*>", "", t or "").strip()


def floating_texts(folder, n):
    """F1: the entry texts of click n's floating list (click-NNN-floating.json), in tree order, with absolute-ready paths."""
    f = _load(folder, "click-%03d-floating.json" % n)
    if not f:
        return None
    return {"rootPath": f.get("rootPath") or "", "texts": [dict(t, text=_plain(t.get("text"))) for t in f.get("texts") or [] if _plain(t.get("text"))]}


def entry_for_click(click_path, floating):
    """The list entry a click landed on: the entry whose element path is the clicked element, inside it, or contains it."""
    root = (floating or {}).get("rootPath") or ""
    best = None
    for t in (floating or {}).get("texts") or []:
        p = root + ("/" + t["path"] if t.get("path") else "")
        if not click_path:
            continue
        if p == click_path:
            return t["text"]
        if p.startswith(click_path + "/") or click_path.startswith(p + "/"):
            best = best or t["text"]
    return best


def measure_click(folder, click):
    """One click -> {label, panels, state, settleMs, compositions{panel: measurement}, hosts, texts}."""
    files = click.get("captureFiles") or []
    out = {"n": click.get("captureN"), "label": click.get("label"), "text": click.get("textPlain") or click.get("text"),
           "panels": click.get("panelsAfter"), "state": click.get("captureState"), "settleMs": click.get("settleMs"),
           "compositions": {}, "hosts": {}, "texts": {}}
    for name in files:
        m = re.match(r"click-\d+-tree-(.+)\.json$", name)
        if not m:
            continue
        tree = _load(folder, name)
        meas = measure_all_hosts(tree, read_composition(tree))
        if meas.get("grid") is None:
            continue                                   # not a content panel (no GridLayoutElementContent)
        out["compositions"][m.group(1)] = {"composition": meas["composition"], "grid": meas["grid"], "hosts": meas["hosts"]}
        out["hosts"][m.group(1)] = meas["hosts"]
    fl = floating_texts(folder, click["captureN"]) if click.get("captureN") is not None else None
    out["floating"] = [t["text"] for t in fl["texts"]] if fl else []
    out["_floating_raw"] = fl
    texts = next((n for n in files if n.endswith("-texts.json")), None)
    if texts:
        out["texts"] = _texts_by_panel(_load(folder, texts))
    return out


def measure_session(folder):
    folder = Path(folder)
    clicks = []
    for f in sorted(folder.glob("clicks-*.jsonl")):
        clicks += [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    rows, prev, last_list = [], None, None
    for c in clicks:
        if c.get("captureN") is None:
            continue
        r = measure_click(folder, c)
        # F1: a click on an entry of the list captured after an earlier click is named from that list.
        r["subpage"] = entry_for_click(c.get("path"), last_list) if last_list else None
        r["subpage_how"] = "read from list" if r["subpage"] else None
        raw = r.pop("_floating_raw")
        if raw and raw["texts"]:
            last_list = raw              # this click left a list open
        elif r["subpage"]:
            last_list = None             # the click picked an entry: the list is closed
        r["no_change"] = prev is not None and no_change(prev, r)
        rows.append(r)
        prev = r
    return {"folder": str(folder), "clicks": len(clicks), "captures": rows}


def to_markdown(result):
    lines = ["# Click session %s" % result["folder"], "", "| # | click | state | settle ms | panels | composition / grid / hosts |",
             "|---|---|---|---|---|---|"]
    for r in result["captures"]:
        if r["no_change"]:
            cell = "no change"
        else:
            cell = "; ".join("%s: %s, %sx%s, %d hosts" % (
                p, (m["composition"] or {}).get("composition", "not read") if isinstance(m["composition"], dict) else m["composition"],
                m["grid"]["columns"], m["grid"]["rows"], len(m["hosts"])) for p, m in r["compositions"].items()) or "no content grid"
        lines.append("| %s | %s | %s | %s | %s | %s |" % (r["n"], r["text"] or r["label"], r["state"], r["settleMs"],
                                                        ", ".join(r["panels"] or []), cell))
    return "\n".join(lines) + "\n"


def main(argv):
    folder = Path(argv[1])
    result = measure_session(folder)
    (folder / "session-measure.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    (folder / "session-measure.md").write_text(to_markdown(result), encoding="utf-8")
    print("written:", folder / "session-measure.json", folder / "session-measure.md")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
