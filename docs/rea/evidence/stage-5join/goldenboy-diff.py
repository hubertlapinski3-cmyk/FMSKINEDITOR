"""ADDENDUM step 1, read-only: diff the Golden Boy 1.0.6 skin's 10 game bundles against the archived stock set C
(set-C-ccf4d25f) with the Stage 4 three-layer bundlediff, and collect the STRUCTURE the stage 5 plan needs.

THE SKIN'S FILES ARE THIRD-PARTY WORK: they stay in %USERPROFILE%\\Downloads\\1 Game Files (outside the
repository), are never committed, never copied into tests or fixtures, and none of their visual content
(colours, text, art) is written into FM Skin Studio output. This script and its report record STRUCTURE:
identifiers (element ids, layout GUIDs and names, path ids, counts), field names, binding-remapper paths and
per-sheet rule counts - never colours, text or art.

    .\\.venv\\Scripts\\python.exe docs/rea/evidence/stage-5join/goldenboy-diff.py [--out docs/rea/evidence/stage-5join/goldenboy-diff.json]
"""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from skin_editor import bundlediff, bundles
from skin_editor import celldiff

GAME_FILES = Path(os.environ["FM27SE_GOLDENBOY"]) if os.environ.get("FM27SE_GOLDENBOY") else Path(r"%USERPROFILE%\Downloads\1 Game Files")
SETC = Path(os.environ.get("FM27SE_SETC", r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-C-ccf4d25f\StandaloneWindows64"))
BUNDLES = ["ui-backgrounds_assets_.bundle", "ui-mainmenu-assets_assets_all.bundle", "ui-styles_assets_common.bundle",
           "ui-styles_assets_default.bundle", "ui-textures_assets_all.bundle", "ui-tileslayouts_assets_all.bundle",
           "ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle", "ui-visualtreeassets_assets_globalvisualtreeassetpreload.bundle",
           "ui-visualtreeassets_assets_introvisualtreeassetpreload.bundle", "ui-visualtreeassets_assets_matchvisualtreeassetpreload.bundle"]


def layout_shape(tree):
    """The preorder (type, name, kind, template) list of one layout tree: structure only."""
    out, stack = [], [tree]
    while stack:
        n = stack.pop()
        out.append((n.get("type"), n.get("name") or "", n.get("kind"), n.get("template") or ""))
        stack.extend(reversed(n.get("children") or []))
    return out


def rules_of(sheet_tree):
    return len(sheet_tree.get("m_Rules") or [])


def remappers(root):
    """The BindingRemapper elements with their mapping strings (the binding PATHS are structure, not content)."""
    out, stack = [], [root]
    while stack:
        n = stack.pop()
        if "BindingRemapper" in (n.get("type") or ""):
            attrs = n.get("attrs") or {}
            out.append({"name": str(n.get("name") if not isinstance(n.get("name"), int) else n.get("id")),
                        "maps_to": str(attrs.get("dataSourcePathString") or ""),
                        "maps_type": str(attrs.get("dataSourceTypeString") or "")})
        stack.extend(n.get("children") or [])
    return sorted(out, key=lambda r: (r["name"], r["maps_to"]))


_ENVS = {}


def raw_remappers(bundle_path, pid):
    """The BindingRemapper elements' MAPPINGS from the RAW element tree, via mappings_from_attrs."""
    from skin_editor import uxml, bundles as bundles_mod
    if bundle_path not in _ENVS:
        _ENVS[bundle_path] = bundles_mod.open_readonly(bundle_path)
    env = _ENVS[bundle_path]
    obj = next((o for o in env.objects if str(o.path_id) == str(pid)), None)
    if obj is None:
        return None
    try:
        t = obj.read_typetree()
        refs = uxml.registry(t)
    except Exception as e:
        return "unreadable: %s" % str(e)[:60]
    out, stack = [], [t["m_VisualTree"]["rid"]]
    while stack:
        rid = stack.pop()
        e = uxml.element(t, refs, rid)
        if e is None:
            continue
        if "BindingRemapper" in (e.get("type") or ""):
            out.append({"name": e.get("name") or "", "maps": celldiff.mappings_from_attrs(e.get("attrs"))})
        stack.extend(reversed(e.get("children") or []))
    return sorted(out, key=lambda r: (r["name"], json.dumps(r["maps"], sort_keys=True)))


def sheet_name_of(tree, fallback):
    return tree.get("m_Name") or fallback


def descriptions_of(env):
    """Every tile-description asset: name/id -> [(size, asset guid)]."""
    out = {}
    for o in env.objects:
        if o.type.name != "MonoBehaviour":
            continue
        try:
            t = o.read_typetree()
        except Exception:
            continue
        cfg = t.get("<Configurations>k__BackingField")
        if cfg is None:
            continue
        name = t.get("m_Name") or t.get("<ID>k__BackingField") or str(o.path_id)
        out[name] = [((c["Size"]["x"], c["Size"]["y"]), (c.get("AssetRef") or {}).get("m_AssetGUID")) for c in cfg]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent / "goldenboy-diff.json"))
    a = ap.parse_args()
    import UnityPy
    from skin_editor.render.layouts import LayoutStore
    vstore = LayoutStore(SETC, Path(__file__).resolve().parent / "_gb-cache-v")
    report = {"set_c": str(SETC), "goldenboy_files": str(GAME_FILES), "bundles": {}}
    for name in BUNDLES:
        v, g = SETC / name, GAME_FILES / name
        if not g.is_file():
            report["bundles"][name] = {"golden_boy_file": "absent"}
            continue
        d = bundlediff.compare(v, g)
        rec = {"byte": {"identical": d["byte"]["identical"],
                        "source_sha256": d["byte"]["source_sha256"], "output_sha256": d["byte"]["output_sha256"]},
               "object": {"object_set_equal": d["object"]["object_set_equal"],
                          "missing_path_ids": d["object"]["missing_path_ids"],
                          "extra_path_ids": d["object"]["extra_path_ids"],
                          "changed_count": len(d["object"]["changed_objects"]),
                          "changed_labels": [{"path_id": c["path_id"], "kind": c["kind"], "field_path": c["first_difference"]} for c in d["object"]["changed_objects"]]},
               "structure": {"type_counts_equal": d["structure"]["type_counts_equal"],
                             "deserialisation_errors": d["structure"]["deserialisation_errors_output"]}}
        changed_ids = [int(c["path_id"]) for c in rec["object"]["changed_labels"] if c["path_id"].lstrip("-").isdigit()]
        _, gtrees = bundles.object_digests(g, set(changed_ids))
        _, vtrees = bundles.object_digests(v, set(changed_ids))
        vstore_g = LayoutStore(GAME_FILES, Path(__file__).resolve().parent / "_gb-cache-g")
        for pid in changed_ids:
            gt, vt = gtrees.get(pid), vtrees.get(pid)
            if not isinstance(gt, dict) or not isinstance(vt, dict):
                continue
            label = gt.get("m_Name") or gt.get("name") or str(pid)
            detail = {"label": label, "path_id": str(pid)}
            if "m_gridComponents" in gt:
                detail.update(celldiff.cells_diff(vt, gt))
            elif "m_Rules" in gt:
                detail.update({"sheet": sheet_name_of(gt, str(pid)), "rules_vanilla": rules_of(vt), "rules_goldenboy": rules_of(gt),
                               "appended_or_removed": rules_of(gt) - rules_of(vt)})
            rec.setdefault("objects", []).append(detail)
        # layouts: the render store's own decode for both sides (shape, BindingRemapper mappings)
        for detail in rec.get("objects", []):
            if "layout_shape_goldenboy" in detail or "cells_goldenboy" in detail or "sheet" in detail:
                continue
            pid = int(detail["path_id"])
            try:
                pv, pg = vstore.parse(v.name, pid), vstore_g.parse(g.name, pid)
                sv, sg = layout_shape(pv["root"]), layout_shape(pg["root"])
                detail.update({"layout_shape_vanilla": len(sv), "layout_shape_goldenboy": len(sg),
                               "shape_vanilla_equal": sv == sg,
                               "shared_prefix": next((i for i, (x, y) in enumerate(zip(sv, sg)) if x != y), min(len(sv), len(sg))),
                               "binding_remappers_vanilla": remappers(pv["root"]), "binding_remappers_goldenboy": remappers(pg["root"]),
                               "binding_mappings_vanilla": raw_remappers(v, pid), "binding_mappings_goldenboy": raw_remappers(g, pid)})
            except Exception as e:
                detail["layout_decode"] = "%s: %s" % (type(e).__name__, str(e)[:80])
        # the descriptions: every tile-description asset's configuration list, stock vs skin
        if name == "ui-tileslayouts_assets_all.bundle":
            vd, gd = descriptions_of(UnityPy.load(str(v))), descriptions_of(UnityPy.load(str(g)))
            desc_changes = []
            for dn in sorted(set(vd) | set(gd)):
                vset, gset = set(vd.get(dn, [])), set(gd.get(dn, []))
                if vset == gset:
                    continue

                def with_names(entries):
                    rows = []
                    for size, guid in sorted(entries):
                        resolved = None
                        if guid:
                            for lg, ents in vstore.guids.load().items():
                                if lg == guid:
                                    try:
                                        resolved = vstore.parse(*next((b, p) for b, p in ents if (SETC / b).is_file()))["name"]
                                    except Exception:
                                        resolved = "(in a bundle the stock set does not hold)"
                                    break
                        rows.append({"size": size, "guid": guid, "layout_name": resolved})
                    return rows
                desc_changes.append({"description": dn, "vanilla": with_names(vset), "goldenboy": with_names(gset),
                                     "added": with_names(gset - vset), "removed": with_names(vset - gset)})
            rec["description_configurations"] = {"descriptions_stock": len(vd), "descriptions_goldenboy": len(gd),
                                                 "changed": desc_changes}
        report["bundles"][name] = rec
        print("%s: %d changed objects" % (name, rec["object"]["changed_count"]), flush=True)
    for cache in (Path(__file__).resolve().parent / "_gb-cache-v", Path(__file__).resolve().parent / "_gb-cache-g"):
        if cache.is_dir():
            import shutil
            shutil.rmtree(cache, ignore_errors=True)
    _ENVS.clear()
    Path(a.out).write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("written:", a.out)


if __name__ == "__main__":
    main()
