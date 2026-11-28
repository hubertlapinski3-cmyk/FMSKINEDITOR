"""Structural-key matching between two bundle sets over the layouts whose shape changed, and the key's MISS RATE (docs/UIDOCUMENT-GATEB.md, "Structural-key matching over all layouts whose shape changed").

    python tools/uidoc_key_miss_rate.py --b <set B aa folder> --c <set C aa folder> --cache-b <scratch> --cache-c <scratch> [--out result.json]

Offline and read only: it reads two bundle folders you name (never the configured or live game) and writes only the renderer's cache in the two scratch folders and the optional result file.
Key = layout GUID + layout-local structural path (templates unexpanded), `m_Id` excluded. Per layout: matched = the key is held once by each build, ambiguous = held more than once by either, unmatched = held once by one build only.
Miss rate = of the unmatched B nodes (not ambiguous), the share that have a same-type, same-name partner (the last path segment) among the unmatched C nodes of the same layout, counted one to one."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skin_editor.render.service import Renderer        # noqa: E402
from skin_editor.uidoc.build import _seg               # noqa: E402


class Side:
    def __init__(self, aa, cache):
        self.R = Renderer(str(aa), str(cache), None)
        gm = self.R.layouts.guids.load()
        cat = {(r["bundle"], r["path_id"]) for r in self.R.layouts.catalog()}
        self.layouts = {}
        for g, ents in gm.items():
            hit = next(((b, p) for b, p in ents if (b, p) in cat), None)
            if hit:
                self.layouts[g] = hit

    def record(self, g):
        return self.R.layouts.parse(*self.layouts[g])

    def shape(self, g):
        rec, out, st = self.record(g), [], []
        st.append((rec["root"], 0))
        while st:
            n, d = st.pop()
            out.append((d, n["type"], n["name"], tuple(n["classes"]), json.dumps(n["inline"], sort_keys=True), n.get("template", "")))
            st.extend((c, d + 1) for c in reversed(n["children"]))
        return out

    def keys(self, g):
        """[structural key of every node]; siblings with the same segment share a key (that is what makes it ambiguous)."""
        rec, out = self.record(g), [g + "|UXML"]

        def walk(n, segs):
            for c in n["children"]:
                s = segs + [_seg(c)]
                out.append(g + "|" + "/".join(s))
                walk(c, s)
        walk(rec["root"], ["UXML"])
        return out, rec["name"]


def run(b, c):
    common = sorted(set(b.layouts) & set(c.layouts))
    changed = [g for g in common if b.shape(g) != c.shape(g)]
    tot, ex = Counter(), {"matched": [], "ambiguous": [], "unmatched_B": [], "unmatched_C": [], "moved": []}
    for g in changed:
        kb, name = b.keys(g)
        kc, _ = c.keys(g)
        cb, cc = Counter(kb), Counter(kc)
        amb = {k for k in set(cb) | set(cc) if cb.get(k, 0) > 1 or cc.get(k, 0) > 1}
        matched = {k for k in set(cb) & set(cc) if k not in amb}
        ub = [k for k in cb if k not in cc and k not in amb]
        uc = [k for k in cc if k not in cb and k not in amb]
        tot["layouts"] += 1
        tot["nodes_B"] += len(kb); tot["nodes_C"] += len(kc); tot["matched"] += len(matched)
        tot["ambiguous_keys"] += len(amb); tot["ambiguous_nodes_B"] += sum(cb.get(k, 0) for k in amb); tot["ambiguous_nodes_C"] += sum(cc.get(k, 0) for k in amb)
        tot["unmatched_B"] += len(ub); tot["unmatched_C"] += len(uc)
        last = lambda k: k.rsplit("/", 1)[-1]
        lb, lc = Counter(last(k) for k in ub), Counter(last(k) for k in uc)
        named = [s for s in lb if "#" in s]
        tot["unmatched_B_named"] += sum(lb[s] for s in named)
        tot["unmatched_B_with_partner"] += sum(min(v, lc.get(s, 0)) for s, v in lb.items())
        tot["unmatched_B_named_with_partner"] += sum(min(lb[s], lc.get(s, 0)) for s in named)
        for key, bucket in (("matched", matched), ("ambiguous", amb), ("unmatched_B", ub), ("unmatched_C", uc)):
            if bucket and len(ex[key]) < 3:
                ex[key].append((name, next(iter(bucket)).split("|", 1)[1][-100:]))
        for s in named:
            if lc.get(s) and len(ex["moved"]) < 4:
                ex["moved"].append((name, s, next(k for k in ub if last(k) == s).split("|", 1)[1][:80], next(k for k in uc if last(k) == s).split("|", 1)[1][:80]))
                break
    res = dict(tot)
    res["shape_changed_layouts"] = len(changed)
    res["matched_share_of_B_nodes"] = round(tot["matched"] / max(1, tot["nodes_B"]), 4)
    res["miss_rate_of_unmatched_B_all"] = round(tot["unmatched_B_with_partner"] / max(1, tot["unmatched_B"]), 4)
    res["miss_rate_of_unmatched_B_named"] = round(tot["unmatched_B_named_with_partner"] / max(1, tot["unmatched_B_named"]), 4)
    res["examples"] = ex
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--b", required=True); ap.add_argument("--c", required=True); ap.add_argument("--cache-b", required=True); ap.add_argument("--cache-c", required=True); ap.add_argument("--out")
    a = ap.parse_args()
    res = run(Side(a.b, a.cache_b), Side(a.c, a.cache_c))
    text = json.dumps(res, indent=1)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
