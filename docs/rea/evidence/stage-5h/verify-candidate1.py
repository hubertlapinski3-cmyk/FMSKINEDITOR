"""Stage 5H test B, candidate 1 verification (owner's conditions a/b/c).

(a) every declaration in every sheet that references --pitch-tile-default-background: must be exactly one
(b) where the ancestor class layout-tile-tactics is authored (layout + element) vs learned runtime classes
(c) the selector's reach a second way: every layout-tile-base-container under a layout-tile-tactics ancestor,
    counted per layout asset - correcting the static layout.reach 0 from "not larger" to "unresolved".

Read only. Writes candidate1-verify.json."""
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
OUT = Path(__file__).resolve().parent / "candidate1-verify.json"
TOKEN = "--pitch-tile-default-background"
REF = re.compile(r"var\(\s*%s\s*(?:,[^)]*)?\)" % re.escape(TOKEN))


def main():
    from skin_editor import layout as layout_mod, layout_dump
    from skin_editor.render.service import Renderer
    tmp = tempfile.TemporaryDirectory(prefix="fm27se-B-verify-", ignore_cleanup_errors=True)
    rd = Renderer(str(SETC), str(Path(tmp.name) / "cache"), None)
    dump, _ = layout_dump.read_file(C_DUMP)

    # (a) every declaration referencing the token
    refs, defs = [], []
    for sh in rd.bank.ordered():
        for rule in sh.rules:
            selector = rule.get("chains", [[None, None, ""]])[0][2] if rule.get("chains") else ""
            for prop in rule.get("props") or []:
                name, value = str(prop[0]), str(prop[1])
                if name == TOKEN and selector == ":root":
                    defs.append({"sheet": sh.name, "bundle": sh.bundle, "rule": rule.get("i"),
                                 "selector": selector, "value": value})
                if REF.search(value):
                    refs.append({"sheet": sh.name, "bundle": sh.bundle, "rule": rule.get("i"),
                                 "selector": selector, "property": name, "value": value,
                                 "is_definition": name == TOKEN and selector == ":root"})

    # (b) the class's authoring place
    lay = {l["id"]: l for l in dump["layouts"]}
    authored = []
    for el in dump.get("elements") or []:
        if "layout-tile-tactics" in (el.get("classes") or []):
            authored.append({"layout_id": el.get("layout_id"), "layout": lay.get(el.get("layout_id"), {}).get("name"),
                             "element": el.get("name"), "type": el.get("type"), "local_id": el.get("local_id"),
                             "parent_local_id": el.get("parent_local_id")})
    tactics = [a for a in authored if a["layout"] == "TacticsTile_4x4"]
    runtime_classes_file = ROOT / "data" / "render" / "runtime-classes.json"
    runtime_has = False
    if runtime_classes_file.is_file():
        runtime_has = "layout-tile-tactics" in runtime_classes_file.read_text(encoding="utf-8")

    # (c) second reach: base containers under a layout-tile-tactics ancestor, per layout asset
    tree_cache = Path(tmp.name) / "trees"
    tree_cache.mkdir(parents=True, exist_ok=True)
    trees = layout_mod.load_trees(str(SETC), str(tree_cache))
    per_asset = {}
    for asset, nodes in trees:
        ancestors = []
        hits = 0
        for typ, name, classes, parent in nodes:
            cls = classes or []
            if name == "layout-tile-base-container" or "layout-tile-base-container" in cls:
                p = parent
                seen = set()
                under = False
                while isinstance(p, int) and p >= 0 and p < len(nodes) and p not in seen:
                    seen.add(p)
                    if "layout-tile-tactics" in (nodes[p][2] or []):
                        under = True
                        break
                    p = nodes[p][3]
                if under:
                    hits += 1
        if hits:
            per_asset[asset] = hits
    out = {"token": TOKEN,
           "a_references": {"count": len(refs), "exactly_one": len(refs) == 1,
                            "declarations": refs, "definitions_count": len(defs), "definitions": defs},
           "b_class_authoring": {"authored_count": len(authored),
                                 "tactics_tile_authoring": tactics,
                                 "learned_runtime_classes_contains_class": runtime_has,
                                 "verdict": "AUTHORED" if tactics else "NOT FOUND"},
           "c_reach_second_way": {"per_layout_asset": per_asset,
                                  "total_elements": sum(per_asset.values()),
                                  "assets": len(per_asset),
                                  "note": "counted directly from the layout trees by walking each element's ancestor "
                                          "chain to a layout-tile-tactics node; layout.reach's 0 for the compound "
                                          "selector means unresolved, not 'no other use'"},
           "passes": {"a": len(refs) == 1, "b": bool(tactics), "c_total": sum(per_asset.values())}}
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1)[:5000])


if __name__ == "__main__":
    main()
