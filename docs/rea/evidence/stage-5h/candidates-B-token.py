"""Stage 5H test B: token candidates whose every definition is in ui-styles_assets_default.bundle and that a
visible joined Squad Standard node references DIRECTLY through var() in the winning declaration.

Read only. Writes candidates-B-token.json and prints the top three (smallest recorded reach), for the owner's
choice. No package is built here."""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
ARCHIVE = Path(os.environ.get("UIDOC_ARCHIVE", r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117"))
SETC = Path(os.environ.get("UIDOC_C_AA") or (next(iter(sorted(ARCHIVE.glob("set-C-*"))), Path("missing")) / "StandaloneWindows64"))
C_DUMP = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json")
OUT = Path(__file__).resolve().parent / "candidates-B-token.json"
DEFAULT_BUNDLE = "ui-styles_assets_default.bundle"
COLOUR_PROPS = ("background-color", "color", "border-color", "border-top-color", "border-right-color",
                "border-bottom-color", "border-left-color")
VAR_RE = re.compile(r"^var\(\s*(--[A-Za-z0-9_-]+)\s*\)$")
COLOUR_TOKEN_RE = re.compile(r"^--.*(colour|color)", re.I)


def main():
    from skin_editor import layout as layout_mod, layout_dump
    from skin_editor.render.service import Renderer
    from skin_editor.render import values
    from skin_editor.uidoc import Source, build_document
    tmp = tempfile.TemporaryDirectory(prefix="fm27se-B-token-", ignore_cleanup_errors=True)
    rd = Renderer(str(SETC), str(Path(tmp.name) / "cache"), None)
    dump, _ = layout_dump.read_file(C_DUMP)
    doc = build_document(Source(rd.layouts), dump, "SquadComposition-Standard", (1440, 900), renderer=rd)
    sheets = rd.bank.ordered()
    by_name = {sh.name: sh for sh in sheets}

    # every token definition, with its sheet/bundle and value
    defs = {}
    for sh in sheets:
        for rule in sh.rules:
            selector = rule.get("chains", [[None, None, ""]])[0][2] if rule.get("chains") else ""
            for prop in rule.get("props") or []:
                name, value = prop[0], prop[1]
                if selector == ":root" and str(name).startswith("--"):
                    defs.setdefault(name, []).append({"sheet": sh.name, "bundle": sh.bundle, "rule": rule.get("i"),
                                                      "value": value})

    # visible joined nodes on the screen + hosts, with no runtime classes, whose winning declaration uses var(token)
    tree_cache = Path(tmp.name) / "trees"
    tree_cache.mkdir(parents=True, exist_ok=True)
    trees = layout_mod.load_trees(str(SETC), str(tree_cache))
    reach_cache = {}

    def reach(selector):
        if selector not in reach_cache:
            res = layout_mod.reach([{"selector": selector}], trees)
            rows = res["rows"]
            reach_cache[selector] = {
                "elements": sum(r["hits"] for r in rows),
                "layouts": sorted({t for r in rows for t in r["templates"]}),
                "static_lower_bound": True,
                "no_match": res["no_match"] > 0}
        return reach_cache[selector]

    lay = {l["id"]: l for l in dump["layouts"]}
    targets = []
    try:
        guid = doc.root_node.children[0].locator.get("layout_guid")
        if guid:
            targets.append(("screen", rd.layouts.target(guid)))
    except Exception:
        pass
    for host in [t for t in dump["tiles"] if t["composition"] == "SquadComposition-Standard"]:
        if host.get("tile_layout_id") in lay:
            targets.append((host["cell_element_id"], rd.layouts.target(lay[host["tile_layout_id"]]["guid"])))

    cands = {}
    visible_nodes = 0
    for where, tgt in targets:
        if not tgt:
            continue
        res = rd.layout(tgt[0], tgt[1], 64, max_nodes=3000)

        def walk(node, hidden=False):
            nonlocal visible_nodes
            comp = node.get("computed") or {}
            display = (comp.get("display") or {}).get("value")
            vis = not hidden and display != "none"
            ok = vis and not node.get("runtime_classes")
            if ok:
                for prop in COLOUR_PROPS:
                    c = comp.get(prop)
                    if not c or not c.get("source"):
                        continue
                    src = c["source"]
                    if src.get("sheet") != "AlwaysAppliedStyleSheet":
                        continue
                    sh = by_name.get(src["sheet"])
                    rule = next((r for r in (sh.rules if sh else []) if r.get("i") == src.get("rule")), None)
                    if not rule:
                        continue
                    decl = next((p for p in rule.get("props") or [] if values.canonical(p[0])[0] == prop), None)
                    if not decl:
                        continue
                    m = VAR_RE.match(str(decl[1]).strip())
                    if not m:
                        continue                                    # not a DIRECT var() reference
                    token = m.group(1)
                    visible_nodes += 1
                    rec = cands.setdefault(token, {"token": token, "definitions": defs.get(token, []),
                                                   "referencing": {}, "elements": [], "reach": {}})
                    key = (src.get("sheet"), src.get("rule"), src.get("selector"), prop)
                    rec["referencing"].setdefault(str(key), {"sheet": src.get("sheet"), "rule": src.get("rule"),
                                                             "selector": src.get("selector"), "property": prop,
                                                             "value": decl[1]})
                    rec["elements"].append({"where": where, "element": node.get("name"), "type": node.get("type"),
                                            "property": prop,
                                            "area": int(node.get("w") or 0) * int(node.get("h") or 0)})
            for ch in node.get("children") or []:
                walk(ch, hidden=not vis)

        walk(res["tree"][0])

    out = []
    for token, rec in cands.items():
        definitions = rec["definitions"]
        if not definitions or any(d["bundle"] != DEFAULT_BUNDLE for d in definitions):
            continue
        selectors = sorted({r["selector"] for r in rec["referencing"].values()})
        reaches = [dict(reach(s), selector=s) for s in selectors]
        rec["reach"] = {"selectors": reaches,
                        "elements": sum(r["elements"] for r in reaches),
                        "layouts": sorted({t for r in reaches for t in r["layouts"]})}
        rec["area"] = sum(e["area"] for e in rec["elements"])
        rec["referencing"] = list(rec["referencing"].values())
        out.append(rec)
    out.sort(key=lambda r: (r["reach"]["elements"], -r["area"]))
    data = {"composition": "SquadComposition-Standard", "size": [1440, 900], "setting": "Large UI",
            "rule": "every token definition lies in ui-styles_assets_default.bundle; the token is referenced "
                    "directly by var(--token) in the winning declaration of a visible node with no runtime "
                    "classes; ranked by recorded reach (static lower bound)", "candidates": out[:3],
            "checked": {"visible_direct_var_nodes": visible_nodes, "tokens_with_direct_var_refs": len(cands),
                        "tokens_all_defs_in_default": len(out)}}
    OUT.write_text(json.dumps(data, indent=1), encoding="utf-8")
    print(json.dumps(data, indent=1)[:6000])


if __name__ == "__main__":
    main()
