"""How colour tags are stored in the layouts (shape census for docs/ATLAS-CONTRACT.md; it does not decide any property's source).

Walks every VisualTreeAsset with the layout decoder and counts stored attribute strings that contain a rich-text colour tag (`<color=...>`), by attribute key,
and how many of them are one complete tag. Prints JSON; writes nothing into the game or the workspace.

  python tools/atlas_markup_census.py [--workspace DIR] [--aa-dir DIR] [--out FILE]"""
import argparse
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from skin_editor import atlas, config, uxml  # noqa: E402
from skin_editor.render.layouts import LayoutStore  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", default=str(config.default_workspace()))
    ap.add_argument("--aa-dir", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    aa = a.aa_dir or json.loads((Path(a.workspace) / "config.json").read_text(encoding="utf-8"))["aa_dir"]
    store = LayoutStore(aa, None)
    cat = uxml.Layouts(aa, None).list()
    by_key, layouts_with, partial_strings, total_strings, layouts = collections.Counter(), set(), 0, 0, 0
    for row in cat:
        layouts += 1
        rec = store.parse(row["bundle"], row["path_id"])
        stack = [rec["root"]]
        while stack:
            n = stack.pop()
            if not n:
                continue
            stack += list(n.get("children") or [])
            for k, v in (n.get("attrs") or {}).items():
                if isinstance(v, str) and "<color" in v.lower():
                    total_strings += 1
                    by_key[k] += 1
                    layouts_with.add((row["bundle"], row["name"], row["path_id"]))
                    if not atlas.COLOUR_TAG.search(v):
                        partial_strings += 1
    out = {"layouts_walked": layouts, "strings_with_color_tag": total_strings, "by_attribute_key": dict(by_key), "layouts_with_such_strings": len(layouts_with),
           "strings_without_a_complete_tag": partial_strings, "decoded_attributes": "scalar attrs of each element (render/layouts.py _scalar_attrs); bindings are not decoded"}
    text = json.dumps(out, sort_keys=True, indent=1)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
