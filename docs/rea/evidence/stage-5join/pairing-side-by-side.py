"""Print the render tree and the doc subtree side by side around the diverging template
(states-templates-tile-content under the Tactics tile)."""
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
ROOT_POS = "0/0/0/3/0/0/0/0/0/0/2"


def show_render(n, depth, maxd=3):
    inc = n.get("include") or {}
    print("  ren %-12s %-30s %-34s id=%s inc=%s slot=%s" % (
        n["_pos"].rsplit("/", 1)[-1], n["type"], "#" + str(n.get("name")) if n.get("name") else "", n.get("id"),
        (inc.get("alias", "") + ">" + str(inc.get("layout", ""))) if inc else "",
        str(inc.get("slot", ""))[:40] if inc else ""))
    if depth < maxd:
        for c in n.get("children", []):
            show_render(c, depth + 1, maxd)


def show_doc(u, depth, maxd=3):
    loc = u.locator
    print("  doc %-12s %-30s %-34s m=%s kind=%s flags=%s" % (
        (u.render_pos or "None").rsplit("/", 1)[-1], u.type, "#" + u.name if u.name else "",
        loc.get("m_id"), u.kind, u.flags))
    if depth < maxd:
        for c in u.children:
            show_doc(c, depth + 1, maxd)


def main():
    with tempfile.TemporaryDirectory(prefix="fm27se-squad-diag3-") as tmp:
        dc, _raw = layout_dump.read_file(C_DUMP)
        rd = Renderer(str(C_AA), str(Path(tmp) / "c"), None)
        src = Source(rd.layouts)
        doc = build_document(src, dc, "SquadComposition-Standard", (1600, 900), renderer=rd,
                             label={"game_build": "27.1.0.2505117", "status": "provisional vanilla, verify pending"})
        screen = doc.root_node
        h = next(x for x in screen.children if x.kind == "host" and x.name == "Tactics")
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
        dnodes = {}
        stack3 = [h]
        while stack3:
            u = stack3.pop()
            dnodes[u.render_pos] = u
            stack3.extend(u.children)
        print("== RENDER at %s ==" % ROOT_POS)
        show_render(by_pos[ROOT_POS], 0, 3)
        print("== DOC at %s ==" % ROOT_POS)
        show_doc(dnodes[ROOT_POS], 0, 3)


if __name__ == "__main__":
    main()
