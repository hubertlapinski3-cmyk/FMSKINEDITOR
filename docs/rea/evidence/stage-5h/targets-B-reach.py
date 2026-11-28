"""Stage 5H test B: the two targets, with ELEMENT reach from EXPANDED render trees (includes resolved), and the
token reach kept separate. Read only."""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
ARCHIVE = Path(os.environ.get("UIDOC_ARCHIVE", r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117"))
SETC = Path(os.environ.get("UIDOC_C_AA") or (next(iter(sorted(ARCHIVE.glob("set-C-*"))), Path("missing")) / "StandaloneWindows64"))
C_DUMP = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json")
OUT = Path(__file__).resolve().parent / "targets-B-reach.json"
TOKEN = "--pitch-tile-default-background"


def main():
    from skin_editor import layout_dump
    from skin_editor.render.service import Renderer
    tmp = tempfile.TemporaryDirectory(prefix="fm27se-B-reach-", ignore_cleanup_errors=True)
    rd = Renderer(str(SETC), str(Path(tmp.name) / "cache"), None)
    dump, _ = layout_dump.read_file(C_DUMP)
    lay = {l["id"]: l for l in dump["layouts"]}
    tactics_layouts = sorted({e["layout_id"] for e in dump.get("elements") or []
                              if "layout-tile-tactics" in (e.get("classes") or [])})
    per = {}
    for lid in tactics_layouts:
        rec = lay.get(lid)
        if not rec:
            continue
        name, guid = rec.get("name"), rec.get("guid")
        tgt = rd.layouts.target(guid) if guid else None
        if not tgt:
            per[name] = {"error": "layout target unresolved"}
            continue
        res = rd.layout(tgt[0], tgt[1], 64, max_nodes=3000)
        counts = {"overlay": 0, "base_container": 0}
        def walk(node, tactics=False):
            cls = node.get("classes") or []
            here = tactics or "layout-tile-tactics" in cls
            if here:
                if "tactics-overlay-bkg" in cls or node.get("name") == "tactics-overlay-bkg":
                    counts["overlay"] += 1
                if node.get("name") == "layout-tile-base-container" or "layout-tile-base-container" in cls:
                    counts["base_container"] += 1
            for c in node.get("children") or []:
                walk(c, here)
        walk(res["tree"][0])
        per[name] = counts
    token_refs = []
    token_defs = []
    for sh in rd.bank.ordered():
        for rule in sh.rules:
            selector = rule.get("chains", [[None, None, ""]])[0][2] if rule.get("chains") else ""
            for p in rule.get("props") or []:
                if f"var({TOKEN})" in str(p[1]):
                    token_refs.append({"sheet": sh.name, "bundle": sh.bundle, "selector": selector,
                                       "property": p[0], "value": p[1]})
                if selector == ":root" and p[0] == TOKEN:
                    token_defs.append({"sheet": sh.name, "bundle": sh.bundle, "selector": selector,
                                       "property": p[0], "value": p[1]})
    data = {"targets": {
        "literal_overlay": {"declaration": {"sheet": "AlwaysAppliedStyleSheet", "bundle": "ui-styles_assets_default.bundle",
                                            "selector": ".tactics-overlay-bkg", "property": "background-color",
                                            "old": "#00000033", "occurrence": 0, "value_kind": "literal"},
                            "element_reach_expanded": {k: v.get("overlay", 0) for k, v in per.items()},
                            "total_elements": sum(v.get("overlay", 0) for v in per.values()),
                            "screens": len(per)},
        "token_base_container": {"declaration": {"sheet": "AlwaysAppliedStyleSheet", "bundle": "ui-styles_assets_default.bundle",
                                                 "selector": ".layout-tile-tactics .layout-tile-base-container",
                                                 "property": "background-color",
                                                 "old": f"var({TOKEN})", "occurrence": 0, "value_kind": "var->literal"},
                                  "token": TOKEN,
                                  "token_definitions": token_defs,
                                  "token_reach_declarations": token_refs,
                                  "element_reach_expanded": {k: v.get("base_container", 0) for k, v in per.items()},
                                  "total_elements": sum(v.get("base_container", 0) for v in per.values()),
                                  "screens": len(per)}},
        "note": "element reach walks the EXPANDED render trees (includes resolved) of every layout that authors "
                "layout-tile-tactics; token reach is separate and lists every declaration referencing the token",
        "supports": {"var_to_literal": True, "whole_value_list": True}}
    OUT.write_text(json.dumps(data, indent=1), encoding="utf-8")
    print(json.dumps(data, indent=1)[:5000])


if __name__ == "__main__":
    main()
