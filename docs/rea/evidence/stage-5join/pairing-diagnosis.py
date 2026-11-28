"""Diagnose the cascade pairing misses on SquadComposition-Standard: which uidoc nodes never paired with the
render tree, per host, and at which position the two trees diverge."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from skin_editor import layout_dump
from skin_editor.uidoc import Source, build_document
from skin_editor.render.service import Renderer

C_AA = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-C-ccf4d25f\StandaloneWindows64")
C_DUMP = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json")
DEPTH = 64


def walk(n, out, prefix=""):
    out.append((n.get("_pos"), n.get("type"), (n.get("name") or ""), n.get("layout")))
    for c in n.get("children", []):
        walk(c, out)


def main():
    with tempfile.TemporaryDirectory(prefix="fm27se-squad-diag-") as tmp:
        dc, _raw = layout_dump.read_file(C_DUMP)
        rd = Renderer(str(C_AA), str(Path(tmp) / "c"), None)
        src = Source(rd.layouts)
        doc = build_document(src, dc, "SquadComposition-Standard", (1600, 900), renderer=rd,
                             label={"game_build": "27.1.0.2505117", "status": "provisional vanilla, verify pending"})
        lay = {l["id"]: l for l in dc["layouts"]}
        tiles = [t for t in dc["tiles"] if t["composition"] == "SquadComposition-Standard"]
        for t in sorted(tiles, key=lambda t: t["cell_index"]):
            guid = lay[t["tile_layout_id"]]["guid"]
            res = rd.layout(guid, None, DEPTH) if False else None
        # find the hosts' tile layouts as the builder did: from the doc's host children
        screen = doc.root_node
        hosts = [h for h in screen.children if h.kind == "host"]
        for h in hosts:
            layout_guid = None
            stack = [h]
            while stack:
                u = stack.pop()
                if u.locator.get("layout_guid"):
                    layout_guid = u.locator["layout_guid"]
                    break
                stack.extend(u.children)
            if not layout_guid:
                continue
            tgt = src.target(layout_guid)
            res = rd.layout(tgt[0], tgt[1], DEPTH)
            rpos = set()
            stack2 = list(res["tree"])
            while stack2:
                n = stack2.pop()
                rpos.add(n["_pos"])
                stack2.extend(n.get("children", []))
            upos = set()
            stack3 = [h]
            while stack3:
                u = stack3.pop()
                if u.render_pos is not None:
                    upos.add(u.render_pos)
                stack3.extend(u.children)
            # the host's own children carry positions relative to the layout instance
            missing_in_render = sorted(upos - rpos)[:20]
            missing_in_doc = sorted(rpos - upos)[:20]
            unpaired = [u for u in doc.all_nodes() if u.render_pos in upos and u.render_pos not in rpos]
            depth_limited = [inc for inc in (res.get("includes") or []) if inc.get("problem")]
            print("host %s (cell %s, layout %s): doc positions %d, render positions %d" % (
                h.name, h.locator.get("cell_index"), layout_guid[:8], len(upos), len(rpos)))
            if missing_in_render:
                print("  doc-only positions:", missing_in_render)
            if missing_in_doc:
                print("  render-only positions:", missing_in_doc)
            if depth_limited:
                print("  includes not expanded:", len(depth_limited), depth_limited[:2])


if __name__ == "__main__":
    main()
