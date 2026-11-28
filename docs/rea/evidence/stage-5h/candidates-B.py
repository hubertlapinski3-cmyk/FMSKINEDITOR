"""Stage 5H test B, part 1: choose a literal colour that occurs in exactly one declaration in the game's
stylesheets, visible on Squad Standard at 1440x900 Large UI, from the joined UiDocument.

Read only. Writes candidates-B.json and prints the top three (ranked by area on screen, then smallest reach)."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
ARCHIVE = Path(os.environ.get("UIDOC_ARCHIVE", r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117")) if (os := __import__("os")) else Path()
SETC = Path(os.environ.get("UIDOC_C_AA") or (next(iter(sorted(ARCHIVE.glob("set-C-*"))), Path("missing")) / "StandaloneWindows64"))
C_DUMP = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json")
OUT = Path(__file__).resolve().parent / "candidates-B.json"
COLOUR_PROPS = ("background-color", "color", "border-color", "border-top-color", "border-right-color",
                "border-bottom-color", "border-left-color")


def main():
    from skin_editor import colour, layout as layout_mod, layout_dump
    from skin_editor.render.service import Renderer
    from skin_editor.render import values
    from skin_editor.uidoc import Source, build_document
    tmp = tempfile.TemporaryDirectory(prefix="fm27se-B-cand-", ignore_cleanup_errors=True)
    rd = Renderer(str(SETC), str(Path(tmp.name) / "cache"), None)
    dump, _ = layout_dump.read_file(C_DUMP)
    doc = build_document(Source(rd.layouts), dump, "SquadComposition-Standard", (1440, 900), renderer=rd)
    doc_ids = set()
    def collect(n):
        if isinstance(n, dict):
            if n.get("m_id"):
                doc_ids.add(str(n["m_id"]))
            for c in n.get("children") or []:
                collect(c)
    collect(doc.root_node if isinstance(doc.root_node, dict) else {})

    # every literal declaration in every non-skipped sheet: canonical colour -> count and places
    sheets = rd.bank.ordered()
    counts, places = {}, {}
    for sh in sheets:
        for rule in sh.rules:
            for prop in rule.get("props") or []:
                name, value = prop[0], prop[1]
                try:
                    cname, _ = values.canonical(name)
                except Exception:
                    cname = name
                if cname not in COLOUR_PROPS:
                    continue
                try:
                    lit = colour.parse(str(value))
                except Exception:
                    continue
                if lit is None:
                    continue
                key = colour.key(lit) if hasattr(colour, "key") else str(lit)
                counts[key] = counts.get(key, 0) + 1
                places.setdefault(key, []).append({"sheet": sh.name, "bundle": sh.bundle, "rule": rule.get("i"),
                                                   "selector": rule["chains"][0][2] if rule.get("chains") else "",
                                                   "property": cname, "value": value})
    tree_cache = Path(tmp.name) / "trees"
    tree_cache.mkdir(parents=True, exist_ok=True)
    trees = layout_mod.load_trees(str(SETC), str(tree_cache))
    reach_cache = {}

    def reach(selector):
        if selector not in reach_cache:
            res = layout_mod.reach([{"selector": selector}], trees)
            rows = res["rows"]
            reach_cache[selector] = {
                "elements": sum(r["hits"] for r in rows), "layouts": len({t for r in rows for t in r["templates"]}),
                "templates": sorted({t for r in rows for t in r["templates"]})[:5],
                "no_match": res["no_match"] > 0}
        return reach_cache[selector]

    stats_counter = {}
    lay = {l["id"]: l for l in dump["layouts"]}
    hosts = [t for t in dump["tiles"] if t["composition"] == "SquadComposition-Standard"]
    candidates = {}
    targets = []
    # the screen layout from the joined document (full chrome), then every host tile layout
    try:
        screen_guid = doc.root_node.children[0].locator.get("layout_guid")
        if screen_guid:
            targets.append(("screen", rd.layouts.target(screen_guid)))
    except Exception:
        pass
    for host in hosts:
        if host.get("tile_layout_id") in lay:
            targets.append((host["cell_element_id"], rd.layouts.target(lay[host["tile_layout_id"]]["guid"])))
    for host_name, tgt in targets:
        if not tgt:
            continue
        res = rd.layout(tgt[0], tgt[1], 64, max_nodes=3000)
        def walk(node, hidden=False, gradient=False):
            comp = node.get("computed") or {}
            display = (comp.get("display") or {}).get("value")
            opacity = (comp.get("opacity") or {}).get("value")
            vis = not hidden and display != "none" and str(opacity) not in ("0", "0.0")
            is_grad = gradient or node.get("type") == "SIGradient" or "gradient" in (node.get("name") or "").lower()
            if vis and not is_grad and not node.get("runtime_classes"):
                mid = str(node.get("m_id") or "")
                if not mid or mid in doc_ids:
                    for prop in COLOUR_PROPS:
                        c = comp.get(prop)
                        if not c or not c.get("source"):
                            continue
                        stats_counter["visible_colour_nodes"] = stats_counter.get("visible_colour_nodes", 0) + 1
                        src = c["source"]
                        if src.get("sheet") != "AlwaysAppliedStyleSheet":
                            continue
                        if c.get("tokens"):
                            continue
                        stats_counter["non_token"] = stats_counter.get("non_token", 0) + 1
                        raw = str(c.get("value") or "")
                        if "var(" in raw or "url(" in raw:
                            continue
                        try:
                            lit = colour.parse(raw)
                        except Exception:
                            continue
                        if lit is None:
                            continue
                        key = colour.key(lit) if hasattr(colour, "key") else str(lit)
                        if counts.get(key) == 1:
                            stats_counter["once_visible"] = stats_counter.get("once_visible", 0) + 1
                        else:
                            continue
                        rule = src.get("rule")
                        selector = src.get("selector") or ""
                        ck = (src.get("sheet"), rule, selector, prop, str(c.get("value")))
                        rec = candidates.setdefault(ck, {
                            "selector": selector, "property": prop, "value": str(c.get("value")),
                            "rule": rule, "elements": [], "area": 0, "reach": reach(selector),
                            "sheet": src.get("sheet")})
                        rec["elements"].append({"element": node.get("name"), "type": node.get("type"),
                                                "m_id": mid, "area": int(node.get("w") or 0) * int(node.get("h") or 0),
                                                "visible_at": "1440x900 Large UI (%s)" % host_name})
                        rec["area"] += int(node.get("w") or 0) * int(node.get("h") or 0)
            for c in node.get("children") or []:
                walk(c, hidden=not vis, gradient=is_grad)
        walk(res["tree"][0])
    ranked = sorted(candidates.values(), key=lambda r: (-r["area"], r["reach"]["elements"]))
    stats = {
        "visible_colour_nodes": stats_counter.get("visible_colour_nodes", 0),
        "non_token_sources": stats_counter.get("non_token", 0),
        "literal_occurrence_once_among_visible": stats_counter.get("once_visible", 0),
        "candidates": len(ranked),
        "note": "a declaration is a candidate only when its computed source is a literal rule in "
                "AlwaysAppliedStyleSheet with no token chain, the node has no runtime classes and is not a "
                "SIGradient child, and the literal occurs in exactly one declaration across all non-skipped sheets",
    }
    out = {"composition": "SquadComposition-Standard", "size": [1440, 900], "setting": "Large UI", "stats": stats,
           "literal_occurrences": {k: {"count": v, "places": places.get(k)} for k, v in counts.items()
                                   if v == 1 and any(r["value"] == next((p["value"] for p in places.get(k) or []), None) for r in ranked)},
           "candidates": ranked[:10], "note": "only declarations whose literal colour occurs ONCE across all "
           "non-skipped sheets; a literal swap then has exactly one hit"}
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out["candidates"][:3], indent=1)[:5000])


if __name__ == "__main__":
    main()
