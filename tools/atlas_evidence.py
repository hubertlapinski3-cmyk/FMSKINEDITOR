"""Reproduce the evidence block of a join record (docs/ATLAS-CONTRACT.md section 3). A second session runs the recorded command and compares.

  rule    --path-file P.json --property background-color [--inherit-levels N]      the winning rule among the measured root's sheets, with states from the path
  code    --path-file P.json --colour 20665a [--alpha 1]     (no '#': it starts a comment in a shell; one is accepted and stripped)      the recorded search over EVERY sheet of the index (and the inline sheets, counted)
  initial --path-file P.json --property background-color --value 00000000   no rule declares it on the path and the value is the initial value (amendment 1)
  inline  --guid GUID --element NAME --property P               the attribute as stored on the element in its layout
  markup  --guid GUID --element NAME --key text                 the string stored under the key and the colour tag in it

P.json is the join record's element.path, kept next to the record; run the command from the folder that holds it. It is: [{"type": "...", "name": "...", "classes": [...], "states": ["hover", ...]}, ...] root first.
Output is one JSON object on stdout (sorted keys). Exit 0 when the block is produced, 2 when the lookup finds nothing."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from skin_editor import atlas, config, index_styles  # noqa: E402
from skin_editor.render.layouts import LayoutStore  # noqa: E402


def load_sheets(workspace, aa_dir):
    ws = config.Workspace(workspace)
    dump = json.loads((ws.layout / "current.json").read_text(encoding="utf-8"))
    sheets, _ = atlas.collect_sheets(ws, aa_dir, dump["meta"]["source"])
    return ws, dump, sheets


def find_node(store, guid, name, nth=0):
    found = store.target(guid)
    if found is None:
        return None
    stack, hits = [store.parse(*found)["root"]], []
    while stack:
        n = stack.pop(0)
        if not n:
            continue
        if n["name"] == name:
            hits.append(n)
        stack = list(n.get("children") or []) + stack
    return hits[nth] if len(hits) > nth else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("kind", choices=["rule", "code", "inline", "markup", "initial"])
    ap.add_argument("--workspace", default=str(config.default_workspace()))
    ap.add_argument("--aa-dir", default=None)
    ap.add_argument("--path-file")
    ap.add_argument("--property")
    ap.add_argument("--colour")
    ap.add_argument("--alpha", type=float, default=1.0)
    ap.add_argument("--guid")
    ap.add_argument("--element")
    ap.add_argument("--nth", type=int, default=0)
    ap.add_argument("--key")
    ap.add_argument("--value", help="initial: the live value as #RRGGBBAA")
    ap.add_argument("--inherit-levels", type=int, default=0, help="rule: match the path cut by N nodes (an inherited property such as color is set by an ancestor)")
    a = ap.parse_args(argv)
    aa = a.aa_dir or json.loads((Path(a.workspace) / "config.json").read_text(encoding="utf-8"))["aa_dir"]
    if a.kind in ("rule", "code", "initial"):
        ws, dump, sheets = load_sheets(a.workspace, aa)
        path = json.loads(Path(a.path_file).read_text(encoding="utf-8"))
        ix = index_styles.StyleIndex(sheets)
        if a.kind == "initial":
            repro = "python tools/atlas_evidence.py initial --path-file %s --property=%s --value %s" % (a.path_file, a.property, a.value.lstrip("#").upper())
            out = atlas.initial_evidence(atlas.make_cascade(sheets), sheets, path, a.property, "#" + a.value.lstrip("#"), ix=ix, reproduce=repro)
        elif a.kind == "rule":
            repro = "python tools/atlas_evidence.py rule --path-file %s --property=%s%s" % (a.path_file, a.property, " --inherit-levels %d" % a.inherit_levels if a.inherit_levels else "")
            out = atlas.rule_evidence(atlas.make_cascade(sheets), sheets, path[:len(path) - a.inherit_levels], a.property, ix=ix, reproduce=repro)
        else:
            hexs = a.colour.lstrip("#").lower()
            forms = atlas.needle_forms(hexs, a.alpha, ix)
            inline = atlas.inline_sheets(aa, dump["meta"]["source"])
            cmd = "python tools/atlas_evidence.py code --path-file %s --colour %s --alpha %g" % (a.path_file, hexs, a.alpha)   # no '#': it starts a comment in a shell
            out = atlas.code_search(sheets, path, forms, cmd, inline_sheet_count=len(inline), target=(hexs, a.alpha))
            out["coincidental_hits"] += atlas.inline_hits(inline, forms)
            out["coincidental_hits"].sort(key=lambda h: (h["sheet"], h["line"]))
    else:
        store = LayoutStore(aa, None)
        node = find_node(store, a.guid, a.element, a.nth)
        if node is None:
            out = None
        elif a.kind == "inline":
            v = dict(node.get("inline") or []).get(a.property)
            out = None if v is None else {"attribute": a.property, "value": v, "layout": a.guid, "element": a.element,
                                          "reproduce": "python tools/atlas_evidence.py inline --guid %s --element %s --property=%s" % (a.guid, a.element, a.property)}
        else:
            out = atlas.markup_lookup(node.get("attrs") or {}, a.key, "python tools/atlas_evidence.py markup --guid %s --element %s --key %s" % (a.guid, a.element, a.key))
    print(json.dumps(out, sort_keys=True, indent=1, ensure_ascii=False))
    return 0 if out is not None else 2


if __name__ == "__main__":
    sys.exit(main())
