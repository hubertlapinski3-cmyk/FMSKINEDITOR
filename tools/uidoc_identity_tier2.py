"""Second identity tier, measured: a named element keyed by (layout GUID, type, name), wherever it sits in the layout.

    python tools/uidoc_identity_tier2.py --b <set B aa> --c <set C aa> --cache-b <scratch> --cache-c <scratch> [--workspace <dir>] [--out result.json]

Offline and read only: reads the two bundle folders you name (never the configured or live game) and, with --workspace, the project files of that workspace. Writes only the renderer caches in the scratch folders and the optional result file.
Per scope (the Team Instructions layouts; the layouts whose shape changed between B and C; every common layout) it counts, over NAMED elements (name not empty, root excluded):
  unique      the key is held once in the layout, on B and on C;
  resolved    the key is held once on B and once on C (the element can be found on C by the key);
  ambiguous   the key is held more than once on B or on C;
  unresolved  the key is held once on B and not at all on C (and the reverse, `new_on_C`).
With --workspace it also tests which existing skin intent would resolve on C: layout patches (addressed by layout name and m_Id with a type and name guard) by the old rule and by the tier, and token overrides by token name."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import uidoc_key_miss_rate as k          # noqa: E402

TI = ["TacticalPlannerTeamInstructions", "TacticalPlannerTeamInstructionsBlock", "TacticalPlannerTeamInstructionsPitchBlock", "TacticalPlannerPhasesPitches",
      "TacticalPlannerTeamInstructionsPitchHeader", "buttons-button-base-default", "mapped-key", "TacticalPlannerTeamInstructionsHeaderSimplified"]


def named(side, g):
    """[(type, name, m_id)] of the named non-root elements of one layout."""
    rec, out = side.record(g), []

    def walk(n):
        for c in n["children"]:
            if c.get("name"):
                out.append((("Template:%s" % c.get("template", "")) if c["kind"] == "template" else c["type"], c["name"], c["id"]))
            walk(c)
    walk(rec["root"])
    return out, rec["name"]


def measure(b, c, guids):
    tot, ex = Counter(), {"resolved": [], "ambiguous": [], "unresolved": [], "new_on_C": []}
    for g in guids:
        nb, name = named(b, g)
        nc, _ = named(c, g)
        cb, cc = Counter((t, n) for t, n, _ in nb), Counter((t, n) for t, n, _ in nc)
        tot["layouts"] += 1
        tot["named_B"] += len(nb); tot["named_C"] += len(nc)
        tot["unique_B"] += sum(1 for t, n, _ in nb if cb[(t, n)] == 1)
        tot["unique_C"] += sum(1 for t, n, _ in nc if cc[(t, n)] == 1)
        for t, n, _ in nb:
            key = (t, n)
            if cb[key] == 1 and cc.get(key, 0) == 1:
                tot["resolved"] += 1
                bucket = "resolved"
            elif cb[key] > 1 or cc.get(key, 0) > 1:
                tot["ambiguous"] += 1
                bucket = "ambiguous"
            else:
                tot["unresolved"] += 1
                bucket = "unresolved"
            if len(ex[bucket]) < 4:
                ex[bucket].append((name, t, n))
        for t, n, _ in nc:
            if cc[(t, n)] == 1 and cb.get((t, n), 0) == 0:
                tot["new_on_C"] += 1
                if len(ex["new_on_C"]) < 4:
                    ex["new_on_C"].append((name, t, n))
    res = dict(tot)
    res["resolved_share_of_B_named"] = round(tot["resolved"] / max(1, tot["named_B"]), 4)
    res["unique_share_of_B_named"] = round(tot["unique_B"] / max(1, tot["named_B"]), 4)
    res["examples"] = ex
    return res


def patches(b, c, workspace):
    """Existing intent that depends on identity, tested against C."""
    from skin_editor import config, project as pm
    ws = config.Workspace(Path(workspace))
    by_name_b = {}
    for g in b.layouts:
        by_name_b.setdefault(b.record(g)["name"], []).append(g)
    c_tokens = set()
    from skin_editor import bundles as bundles_mod, index_styles
    for bf in sorted(Path(c.R.layouts.folder).glob("ui-styles_*.bundle")):
        for tree in bundles_mod.read_sheets(bf):
            for r in index_styles.sheet_entry(bf.name, tree)["rules"]:
                if r["t"]:
                    c_tokens.update(p[0] for p in r["p"] if p[0].startswith("--"))
    out = {"projects": {}}
    for d in sorted(p for p in (Path(workspace) / "projects").iterdir() if p.is_dir()):
        try:
            p = pm.load(ws, d.name)
        except Exception as ex:                                   # a project that cannot be loaded is said, not skipped
            out["projects"][d.name] = {"load_failed": str(ex)[:120]}
            continue
        ops = [(doc["layout"]["name"], o) for doc in (p.get("layout_patches") or []) for o in doc["ops"]]
        rec = {"layout_patch_ops": len(ops), "token_overrides": len(p.get("token_overrides") or []), "scoped_rules": len(p.get("scoped_rules") or []), "image_swaps": len(p.get("image_swaps") or [])}
        rec["token_overrides_present_on_C"] = sum(1 for e in (p.get("token_overrides") or []) if e["token"] in c_tokens)
        res_old = res_tier = 0
        for lname, o in ops:
            gs = by_name_b.get(lname, [])
            if len(gs) != 1:
                continue
            g = gs[0]
            nb, _ = named(b, g)
            hit = next(((t, n) for t, n, i in nb if i == o["id"]), None)
            nc, _ = named(c, g) if g in c.layouts else ([], None)
            if any(i == o["id"] and (t, n) == hit for t, n, i in nc):
                res_old += 1
            if hit and sum(1 for t, n, _ in nb if (t, n) == hit) == 1 and sum(1 for t, n, _ in nc if (t, n) == hit) == 1:
                res_tier += 1
        rec["layout_patch_ops_resolving_on_C_by_m_id_and_guard"] = res_old
        rec["layout_patch_ops_resolving_on_C_by_the_tier"] = res_tier
        out["projects"][d.name] = rec
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--b", required=True); ap.add_argument("--c", required=True); ap.add_argument("--cache-b", required=True); ap.add_argument("--cache-c", required=True)
    ap.add_argument("--workspace"); ap.add_argument("--out")
    a = ap.parse_args()
    b, c = k.Side(a.b, a.cache_b), k.Side(a.c, a.cache_c)
    common = sorted(set(b.layouts) & set(c.layouts))
    ti = [g for g in common if b.record(g)["name"] in TI]
    changed = [g for g in common if b.shape(g) != c.shape(g)]
    res = {"team_instructions": measure(b, c, ti), "shape_changed_layouts": measure(b, c, changed), "all_common_layouts": measure(b, c, common)}
    if a.workspace:
        res["intent"] = patches(b, c, a.workspace)
    text = json.dumps(res, indent=1)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
