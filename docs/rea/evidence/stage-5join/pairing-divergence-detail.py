"""Exact divergence view: for the first few parents where the doc subtree and the render tree disagree, print both
sides' children in order (type, name, non-visual flag, authored index, positions)."""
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


def rchildren(res, pos):
    out = {}
    stack = list(res["tree"])
    while stack:
        n = stack.pop()
        out[n["_pos"]] = n
        stack.extend(n.get("children", []))
    return [out[p] for p in sorted(out, key=lambda s: (len(s), s)) if p.rsplit("/", 1)[0] == pos or (pos == "" and "/" not in p)]


def main():
    with tempfile.TemporaryDirectory(prefix="fm27se-squad-diag2-") as tmp:
        dc, _raw = layout_dump.read_file(C_DUMP)
        rd = Renderer(str(C_AA), str(Path(tmp) / "c"), None)
        src = Source(rd.layouts)
        doc = build_document(src, dc, "SquadComposition-Standard", (1600, 900), renderer=rd,
                             label={"game_build": "27.1.0.2505117", "status": "provisional vanilla, verify pending"})
        screen = doc.root_node
        hosts = [h for h in screen.children if h.kind == "host"]
        h = next(x for x in hosts if x.name == "Tactics")
        layout_guid = None
        stack = [h]
        while stack:
            u = stack.pop()
            if u.locator.get("layout_guid"):
                layout_guid = u.locator["layout_guid"]
                break
            stack.extend(u.children)
        tgt = src.target(layout_guid)
        res = rd.layout(tgt[0], tgt[1], DEPTH)
        by_pos = {}
        stack2 = list(res["tree"])
        while stack2:
            n = stack2.pop()
            by_pos[n["_pos"]] = n
            stack2.extend(n.get("children", []))
        # doc nodes of this host subtree by render_pos
        dnodes = {}
        stack3 = [h]
        while stack3:
            u = stack3.pop()
            dnodes[u.render_pos] = u
            stack3.extend(u.children)
        # find divergent parents: positions where doc has children the render lacks
        kids = lambda p: sorted([q for q in dnodes if q is not None and (q.rsplit("/", 1)[0] == p or (p == "" and "/" not in q))],
                                key=lambda s: (len(s), s))
        rkids = lambda p: sorted([q for q in by_pos if q.rsplit("/", 1)[0] == p or (p == "" and "/" not in q)],
                                 key=lambda s: (len(s), s))
        shown = 0
        for p in sorted([q for q in dnodes if q is not None], key=lambda s: (len(s), s)):
            if shown >= 3:
                break
            dk, rk = kids(p), rkids(p)
            if [q.rsplit("/", 1)[-1] for q in dk] != [q.rsplit("/", 1)[-1] for q in rk]:
                print("=== parent %s (doc node: %s)" % (p or "(root)", dnodes[p].logical_id[-90:] if p else "(layout root)"))
                for q in dk:
                    u = dnodes[q]
                    rn = by_pos.get(q)
                    print("  doc %s %-38s %-24s flags=%s render=%s" % (
                        q.rsplit('/', 1)[-1], u.type + ("#" + u.name if u.name else ""), u.kind, u.flags,
                        (rn["type"] + "#" + str(rn.get("name"))) if rn else "-"))
                for q in rk:
                    if q not in dnodes:
                        n = by_pos[q]
                        print("  ren %s %-38s (no doc node at this position)" % (q.rsplit('/', 1)[-1], n["type"] + "#" + str(n.get("name"))))
                shown += 1


if __name__ == "__main__":
    main()
