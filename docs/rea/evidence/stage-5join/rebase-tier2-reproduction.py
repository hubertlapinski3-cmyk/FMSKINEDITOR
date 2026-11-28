"""Review point: reproduce the MEASURED tier-2 figures (identity-tier2-B-to-C-20261117.json) through
`playops.rebase` on the archived bundle sets B and C.

The resolver is the tier-2 rule the measurement used: a named element keyed by (layout GUID, type, name);
matched when the key is unique on BOTH sides, ambiguous when it repeats on either side, unresolved when B holds
it once and C not at all. One operation per named B element of the scope; the rebase report is compared with the
stored measurement. Offline and read only: reads the two archived bundle folders; writes only scratch caches and
this script's own result file.

    .\\.venv\\Scripts\\python.exe docs/rea/evidence/stage-5join/rebase-tier2-reproduction.py [--scope team_instructions|shape_changed|all_common] [--limit N]
"""
import argparse
import json
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from skin_editor import playops
from tools import uidoc_identity_tier2 as tier2
from tools.uidoc_key_miss_rate import Side

MEASURED = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\uidoc-outputs\identity-tier2-B-to-C-20261117.json")
OUT = Path(__file__).resolve().parent / "rebase-tier2-reproduction.json"


def side(aa, cache):
    return Side(str(aa), str(cache))


def resolver_of(c_side):
    """The measured tier-2 rule as a rebase resolver: per layout, the (type, name) counters on C."""
    counts = {}
    for g in c_side.layouts:
        nc, _ = tier2.named(c_side, g)
        counts[g] = Counter((t, n) for t, n, _ in nc)

    def resolve(op):
        g = op["target"]["logical_id"].split("|", 1)[0]
        guard = op["target"]["guard"]
        key = (guard["type"], guard["name"])
        cb = op["target"].get("_b_count", 1)
        cc = counts.get(g, {}).get(key, 0)
        if cb == 1 and cc == 1:
            return {"status": "matched", "tier": 2}
        if cb > 1 or cc > 1:
            return {"status": "ambiguous", "tier": 2, "candidates": ["%s %s" % key]}
        return {"status": "unresolved"}
    return resolve


def scope_ops(b_side, c_side, guids):
    """One ReplaceToken operation per named B element of the scope; counts keyed per layout on B."""
    ops, b_counts = [], {}
    for g in guids:
        nb, name = tier2.named(b_side, g)
        cb = Counter((t, n) for t, n, _ in nb)
        b_counts[g] = cb
        bundle, pid = b_side.layouts[g]
        for t, n, m_id in nb:
            op = playops.new_operation(
                "ReplaceToken",
                {"screen": name, "logical_id": "%s|named:%s#%s" % (g, t, n),
                 "structural_key": "%s|named:%s#%s" % (g, t, n),
                 "locator": {"bundle": bundle, "bundle_sha256": "measured-offline", "cab": None,
                             "path_id": str(pid), "m_id": str(m_id)},
                 "guard": {"type": t, "name": n, "classes": []},
                 "render_pos": None},
                {"token": "--tier2-probe", "value": {"rgb": "#010203", "a": 1.0},
                 "route": {"chosen": "token", "reason": "the tier-2 reproduction probe measures identity, not colour"}},
                original := {"value": "unmeasured", "evidence": "identity probe, not a real edit", "provenance": {}})
            playops.validate(op)
            op["target"]["_b_count"] = cb[(t, n)]
            ops.append(op)
    session = playops.new_session("tier2-reproduction", "Tier2Probe", game_build="27.0.1.2503222")
    session["operations"] = ops                    # bulk-built: one probe operation per measured element
    for op in ops:
        op["validation"] = playops.validate(op)
    return session, b_counts


def run_scope(tag, b_side, c_side, guids, measured):
    t0 = time.time()
    session, b_counts = scope_ops(b_side, c_side, guids)
    rep = playops.rebase(session, resolver_of(c_side), "27.1.0.2505117")
    named_b = sum(sum(1 for _t, _n, _m in tier2.named(b_side, g)[0]) for g in guids)
    got = {"layouts": len(guids), "named_B": named_b,
           "resolved": len(rep["matched"]), "ambiguous": len(rep["ambiguous"]), "unresolved": len(rep["unresolved"])}
    got["resolved_share_of_B_named"] = round(got["resolved"] / max(1, named_b), 4)
    exp = {k: measured.get(k, 0) for k in ("layouts", "named_B", "resolved", "ambiguous", "unresolved", "resolved_share_of_B_named")}
    exp["resolved_share_of_B_named"] = measured.get("resolved_share_of_B_named", exp["resolved_share_of_B_named"])
    return {"scope": tag, "rebase_report": got, "measured": exp,
            "match": got == exp, "seconds": round(time.time() - t0, 1),
            "matched_tiers": dict(Counter(m["tier"] for m in rep["matched"]))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--b", default=r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-B-dfa1892e\StandaloneWindows64")
    ap.add_argument("--c", default=r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-C-ccf4d25f\StandaloneWindows64")
    ap.add_argument("--limit", type=int, default=0, help="cap the number of layouts per scope (0 = the full scope)")
    a = ap.parse_args()
    measured = json.loads(MEASURED.read_text(encoding="utf-8-sig"))
    with tempfile.TemporaryDirectory(prefix="fm27se-rebase-") as tmp:
        t0 = time.time()
        b, c = side(Path(a.b), Path(tmp) / "cb"), side(Path(a.c), Path(tmp) / "cc")
        common = sorted(set(b.layouts) & set(c.layouts))
        ti = [g for g in common if b.record(g)["name"] in tier2.TI]
        changed = [g for g in common if b.shape(g) != c.shape(g)]
        print("sides ready: B %d layouts, C %d layouts, common %d, TI %d, shape-changed %d (%.1fs)"
              % (len(b.layouts), len(c.layouts), len(common), len(ti), len(changed), time.time() - t0), flush=True)
        scopes = {"team_instructions": ti, "shape_changed_layouts": changed, "all_common_layouts": common}
        out = []
        for tag, guids in scopes.items():
            if a.limit:
                guids = guids[:a.limit]
            r = run_scope(tag, b, c, guids, measured.get(tag, {}))
            out.append(r)
            print(json.dumps(r), flush=True)
    OUT.write_text(json.dumps({"measured_source": str(MEASURED), "results": out}, indent=1), encoding="utf-8")
    ok = all(r["match"] for r in out)
    print("ALL SCOPES MATCH THE MEASURED FIGURES" if ok else "MISMATCH - see the results above")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
