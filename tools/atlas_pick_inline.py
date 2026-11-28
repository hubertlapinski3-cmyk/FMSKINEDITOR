"""Test 4 property 5 (committed in atlas/session-b/test4-targets.json before any observation existed): of the observations, the FIRST in capture order whose
captured inline style holds a property that the element's own layout also stores inline. Prints that seq and the layout's stored value.
  python tools/atlas_pick_inline.py OBS.jsonl"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import atlas_join  # noqa: E402
import atlas_evidence  # noqa: E402
from skin_editor import config  # noqa: E402


def main():
    aa = json.loads((Path(config.default_workspace()) / "config.json").read_text(encoding="utf-8"))["aa_dir"]
    j = atlas_join.Joiner(str(config.default_workspace()), aa, str(ROOT / "atlas" / "index.json"))
    scanned = 0
    for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
        o = json.loads(line)
        if o.get("schema") != "fm27-atlas-observation/1" or not o.get("inline"):
            continue
        layout, _b, _c, _w = j.layout_of(o["element"]["name"])
        if not layout:
            continue
        scanned += 1
        node = atlas_evidence.find_node(j.store, layout["guid"], o["element"]["name"], 0)
        stored = dict(node.get("inline") or []) if node else {}
        for cam, val in o["inline"].items():
            css = atlas_join.CSS.get(cam) or (cam if cam in ("opacity", "display", "visibility") else None)
            if css and css in stored:
                print(json.dumps({"seq": o["seq"], "element": o["element"]["name"], "layout": layout, "property": css, "live_inline": val, "layout_stored": stored[css],
                                  "candidates_checked_before_it": scanned - 1}))
                return 0
    print("none found among %d inline-bearing observations with a named, indexed element" % scanned)
    return 2


if __name__ == "__main__":
    sys.exit(main())
