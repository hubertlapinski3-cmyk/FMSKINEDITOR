"""Stage 5H test B2 candidates: tokens whose definitions INCLUDE ui-styles_assets_common.bundle and that a
visible joined Squad Standard node references directly via var(). Read only; no build."""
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
OUT = Path(__file__).resolve().parent / "candidates-B2.json"
COMMON = "ui-styles_assets_common.bundle"
VAR_RE = re.compile(r"^var\(\s*(--[A-Za-z0-9_-]+)\s*\)$")
COLOUR_PROPS = ("background-color", "color", "border-color", "border-top-color", "border-right-color",
                "border-bottom-color", "border-left-color")


def main():
    from skin_editor import layout as layout_mod, layout_dump
    from skin_editor.render.service import Renderer
    from skin_editor.render import values
    from skin_editor.uidoc import Source, build_document
    tmp = tempfile.TemporaryDirectory(prefix="fm27se-B2-", ignore_cleanup_errors=True)
    rd = Renderer(str(SETC), str(Path(tmp.name) / "cache"), None)
    dump, _ = layout_dump.read_file(C_DUMP)
    doc = build_document(Source(rd.layouts), dump, "SquadComposition-Standard", (1440, 900), renderer=rd)
    sheets = rd.bank.ordered()
    by_name = {s.name: s for s in sheets}
    defs = {}
    from skin_editor import bundles as bundles_mod, index_styles
    for sh in sheets:
        for rule in sh.rules:
            sel = rule.get("chains", [[None, None, ""]])[0][2] if rule.get("chains") else ""
            for p in rule.get("props") or []:
                if sel == ":root" and str(p[0]).startswith("--"):
                    defs.setdefault(p[0], []).append({"sheet": sh.name, "bundle": sh.bundle, "value": p[1]})
    # the render bank applies only the root sheets; the common bundle's other sheets (FigmaStyleVariables,
    # SIStyles, ...) still define tokens - include every sheet of ui-styles_assets_common.bundle
    for tree in bundles_mod.read_sheets(SETC / COMMON):
        e = index_styles.sheet_entry(COMMON, tree)
        for rule in e["rules"]:
            if rule["s"] != [":root"]:
                continue
            for p in rule["p"]:
                if str(p[0]).startswith("--"):
                    defs.setdefault(p[0], []).append({"sheet": e["name"], "bundle": COMMON, "value": p[1]})
    tree_cache = Path(tmp.name) / "trees"
    tree_cache.mkdir(parents=True, exist_ok=True)
    trees = layout_mod.load_trees(str(SETC), str(tree_cache))

    def reach(selector):
        res = layout_mod.reach([{"selector": selector}], trees)
        rows = res["rows"]
        return {"elements": sum(r["hits"] for r in rows),
                "layouts": sorted({t for r in rows for t in r["templates"]}), "static_lower_bound": True}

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
    for where, tgt in targets:
        if not tgt:
            continue
        res = rd.layout(tgt[0], tgt[1], 64, max_nodes=3000)
        def walk(node, hidden=False):
            comp = node.get("computed") or {}
            vis = not hidden and (comp.get("display") or {}).get("value") != "none"
            if vis and not node.get("runtime_classes"):
                for prop in COLOUR_PROPS:
                    c = comp.get(prop)
                    if not c or not c.get("source") or c["source"].get("sheet") != "AlwaysAppliedStyleSheet":
                        continue
                    sh = by_name.get("AlwaysAppliedStyleSheet")
                    rule = next((r for r in sh.rules if r.get("i") == c["source"].get("rule")), None) if sh else None
                    if not rule:
                        continue
                    decl = next((p for p in rule.get("props") or [] if values.canonical(p[0])[0] == prop), None)
                    if not decl:
                        continue
                    m = VAR_RE.match(str(decl[1]).strip())
                    if not m:
                        continue
                    tok = m.group(1)
                    rec = cands.setdefault(tok, {"token": tok, "definitions": defs.get(tok, []), "referencing": {},
                                                 "elements": []})
                    rec["referencing"].setdefault(str((c["source"].get("rule"), prop)),
                                                  {"sheet": "AlwaysAppliedStyleSheet", "rule": c["source"].get("rule"),
                                                   "selector": c["source"].get("selector"), "property": prop,
                                                   "value": decl[1]})
                    rec["elements"].append({"where": where, "element": node.get("name"), "type": node.get("type"),
                                            "property": prop, "area": int(node.get("w") or 0) * int(node.get("h") or 0)})
            for ch in node.get("children") or []:
                walk(ch, hidden=not vis)
        walk(res["tree"][0])
    out = []
    for tok, rec in cands.items():
        bundles = {d["bundle"] for d in rec["definitions"]}
        if COMMON not in bundles:
            continue
        rec["referencing"] = list(rec["referencing"].values())
        rows = [dict(reach(r["selector"]), selector=r["selector"]) for r in rec["referencing"]]
        rec["reach"] = {"selectors": rows,
                        "layouts": sorted({t for r in rows for t in r["layouts"]}),
                        "elements": sum(r["elements"] for r in rows)}
        rec["area"] = sum(e["area"] for e in rec["elements"])
        out.append(rec)
    out.sort(key=lambda r: (r["reach"]["elements"], -r["area"]))
    data = {"composition": "SquadComposition-Standard", "size": [1440, 900], "setting": "Large UI",
            "rule": "token has a definition in ui-styles_assets_common.bundle; referenced directly via var() by "
                    "the winning declaration of a visible node; ranked by static reach",
            "candidates": out[:3]}
    OUT.write_text(json.dumps(data, indent=1), encoding="utf-8")
    print(json.dumps(data, indent=1)[:6000])


if __name__ == "__main__":
    main()
