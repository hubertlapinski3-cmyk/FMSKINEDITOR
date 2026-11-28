"""B2 redesign: a token defined ONLY in ui-styles_assets_common.bundle (its every definition lies there), referenced
directly by the winning declaration of a visible node. A token override then changes ONLY the common bundle, so
magenta proves that bundle loaded. Read only."""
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
OUT = Path(__file__).resolve().parent / "candidates-B2-common-only.json"
COMMON = "ui-styles_assets_common.bundle"
VAR_RE = re.compile(r"^var\(\s*(--[A-Za-z0-9_-]+)\s*\)$")
PROPS = ("background-color", "color", "border-color", "border-top-color", "border-right-color",
         "border-bottom-color", "border-left-color")


def main():
    from skin_editor import bundles as bundles_mod, index_styles, layout as layout_mod, layout_dump
    from skin_editor.render.service import Renderer
    from skin_editor.render import values
    from skin_editor.uidoc import Source, build_document
    tmp = tempfile.TemporaryDirectory(prefix="fm27se-B2c-", ignore_cleanup_errors=True)
    rd = Renderer(str(SETC), str(Path(tmp.name) / "cache"), None)
    dump, _ = layout_dump.read_file(C_DUMP)
    doc = build_document(Source(rd.layouts), dump, "SquadComposition-Standard", (1440, 900), renderer=rd)
    by_name = {s.name: s for s in rd.bank.ordered()}
    defs = {}
    default_defs = set()
    for tree in bundles_mod.read_sheets(SETC / "ui-styles_assets_default.bundle"):
        e = index_styles.sheet_entry("ui-styles_assets_default.bundle", tree)
        for rule in e["rules"]:
            if rule["s"] == [":root"]:
                for p in rule["p"]:
                    if str(p[0]).startswith("--"):
                        default_defs.add(p[0])
    # EVERY sheet of the common bundle, not only the root sheets the renderer applies
    for tree in bundles_mod.read_sheets(SETC / COMMON):
        e = index_styles.sheet_entry(COMMON, tree)
        for rule in e["rules"]:
            if rule["s"] != [":root"]:
                continue
            for p in rule["p"]:
                if str(p[0]).startswith("--"):
                    defs.setdefault(p[0], []).append({"sheet": e["name"], "value": p[1]})
    lay = {l["id"]: l for l in dump["layouts"]}
    targets = []
    try:
        g = doc.root_node.children[0].locator.get("layout_guid")
        if g:
            targets.append(("screen", rd.layouts.target(g)))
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
        def walk(n, hidden=False):
            comp = n.get("computed") or {}
            vis = not hidden and (comp.get("display") or {}).get("value") != "none"
            if vis and not n.get("runtime_classes"):
                for prop in PROPS:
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
                    d = defs.get(tok) or []
                    if not d or tok in default_defs:            # must be common-only
                        continue
                    rec = cands.setdefault(tok, {"token": tok, "definitions": d, "referencing": {}, "elements": []})
                    rec["referencing"].setdefault(str((c["source"].get("rule"), prop)),
                                                  {"sheet": "AlwaysAppliedStyleSheet", "selector": c["source"].get("selector"),
                                                   "property": prop, "value": decl[1]})
                    rec["elements"].append({"where": where, "element": n.get("name"), "type": n.get("type"),
                                            "property": prop, "area": int(n.get("w") or 0) * int(n.get("h") or 0)})
            for ch in n.get("children") or []:
                walk(ch, hidden=not vis)
        walk(res["tree"][0])
    out = []
    for tok, rec in cands.items():
        rec["referencing"] = list(rec["referencing"].values())
        rec["area"] = sum(e["area"] for e in rec["elements"])
        out.append(rec)
    out.sort(key=lambda r: -r["area"])
    data = {"rule": "token defined ONLY in ui-styles_assets_common.bundle sheets, referenced directly via var() by "
                    "the winning declaration of a visible node; a change to it touches only the common bundle",
            "candidates": out[:5], "checked_common_tokens": len(defs)}
    OUT.write_text(json.dumps(data, indent=1), encoding="utf-8")
    print(json.dumps(data, indent=1)[:5000])


if __name__ == "__main__":
    main()
