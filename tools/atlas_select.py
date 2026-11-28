"""Pick the 10 elements (plus 5 ordered reserves) for the plugin's correctness test (docs/ATLAS-CONTRACT.md section 5), mechanically, before any plugin code exists.

The criteria are fixed here, in this docstring, and the script applies them; nobody chooses an element by hand.

  C0  The element is a real element: its type is not a `Template:<alias>` placeholder (believed to be replaced by the included layout's root at run time; not observed).
  C1  The element has a non-empty name that occurs in exactly ONE layout of the whole dump, and that layout's guid is unique (so name -> layout is a function), and the name occurs once inside that layout (several same-named instances would carry different run-time classes).
  C2  Its layout belongs to a screen: it is an area layout (areas.map), a panel layout (panels), or is reached from one through `includes` or `tiles`
      (breadth-first from the roots in sorted order; the first root to reach it names its `screen`). Layouts reached from none are skipped.
  C3  One property per element, fixed by its type: SIText -> `color`; every other type -> `background-color`. (`color` is inherited, so the SIText
      criterion C4 is applied to the element's own compound only; the property stays well defined because exactly one rule declares it for the compound.)
  C4  Ancestor-independence: among the rules of the measured root sheets (render/sheets.py ROOT_SHEETS) whose LAST compound matches the element's own
      type/id/classes (pseudo-classes ignored, ancestors ignored), exactly ONE declares the property, and its selector is a single compound with no pseudo-class.
      So the winning rule does not depend on include ancestors, on the specificity tie-break, or on the hover state.
  C5  The layout's inline sheet has no value for that property on that element (read with the layout decoder), so the answer is not 'inline'.
  C6  Deterministic order and spread, no judgement: candidates are sorted by (layout name, element name) inside each layout bundle; the pick takes one from each
      bundle in turn (bundles in sorted order), skipping a candidate whose screen already has 2 picks or that fails C5, until 10 are scored and 5 more are recorded.
      The scored list must span at least 3 bundles; if it cannot, `finding` says so and the set is NOT widened.

  C7  Observed at run time (state coverage, not screen coverage). With --observed FILE, only an element listed there as `present` (seen with the inspector on the
      owner's save, on a screen in its default state, no mutation click needed) is eligible for the scored list. An element whose layout needs a state change to
      populate (a value edited, funds requested, a contract type) is `state-dependent`: it is recorded, never scored. The offline criteria C1 to C6 describe what is in
      the dump; C7 is what is instantiated at run time.

Reachability (test validity: a test must not fail for a reason unrelated to what it measures). A first run, with no --reachable file, is PROVISIONAL: its
reachability is "unverified". The owner navigates to screens in the game without creating or modifying a save and records them in a --reachable JSON file
({"verified_on": "YYYY-MM-DD", "reachable": [{"screen": ..., "how": ...}], "excluded": [{"screen": ..., "reason": ...}]}); a second run then restricts the
candidates to those screens. Only the `scored` list counts toward test 2 (threshold 8 of 10, denominator fixed at 10). Every other element the provisional run
picked goes to `recorded` with the reason it is not scored; it is not tested.

Output: atlas/contract-elements.json (criteria, counts at each filter, `scored`, `recorded`, `candidate_screens`, `reachability`).
Nothing here looks at the running game. The expected join is what the OFFLINE index says; the plugin's observation is compared to it, never the other way round.

  python tools/atlas_select.py [--workspace DIR] [--aa-dir DIR] [--out atlas/contract-elements.json] [--reachable FILE]"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from skin_editor import atlas, config, token_patch as tp  # noqa: E402
from skin_editor.render import cascade as rc, sheets as rsheets  # noqa: E402
from skin_editor.render.layouts import LayoutStore  # noqa: E402

PER_AREA, SCORED, RECORDED = 2, 10, 5
WANT = SCORED + RECORDED


def prop_of(etype):
    return "color" if etype == "SIText" else "background-color"


def own_compound_ok(node, parts):
    """Does the element's own type/id/classes satisfy a compound, ignoring pseudo-classes?"""
    for t, v in parts:
        if t == tp.P_ID and node["name"] != v:
            return False
        if t == tp.P_CLASS and v not in node["classes"]:
            return False
        if t == tp.P_ELEMENT and node["type"] != v:
            return False
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", default=str(config.default_workspace()))
    ap.add_argument("--aa-dir", default=None)
    ap.add_argument("--out", default=str(ROOT / "atlas" / "contract-elements.json"))
    ap.add_argument("--observed", default=None, help="atlas/reachability-observations.json: C7, score only elements observed present")
    ap.add_argument("--eligible", default=None, metavar="SCREEN", help="print the elements on SCREEN that pass C0 to C4 (names to check with the inspector) and exit")
    ap.add_argument("--reachable", default=None, help="owner-verified reachable screens (JSON); without it the list is provisional")
    a = ap.parse_args()
    ws = config.Workspace(a.workspace)
    aa = a.aa_dir or json.loads((Path(a.workspace) / "config.json").read_text(encoding="utf-8"))["aa_dir"]
    dump = json.loads((ws.layout / "current.json").read_text(encoding="utf-8"))
    sheets, _prov = atlas.collect_sheets(ws, aa, dump["meta"]["source"])
    by = {(s["bundle"], s["name"]): s for s in sheets}
    root = [by[(b, n)] for b, n, _w in atlas.ROOT_ORDER]
    layouts = {l["id"]: l for l in dump["layouts"]}
    name_layouts = {}
    for e in dump["elements"]:
        if e["name"]:
            name_layouts.setdefault(e["name"], set()).add(e["layout_id"])
    guid_count = {}
    for l in dump["layouts"]:
        guid_count[l["guid"]] = guid_count.get(l["guid"], 0) + 1
    counts = {"named_elements": sum(1 for e in dump["elements"] if e["name"])}
    in_layout = {}
    for e in dump["elements"]:
        if e["name"]:
            in_layout[(e["layout_id"], e["name"])] = in_layout.get((e["layout_id"], e["name"]), 0) + 1
    c1 = [e for e in dump["elements"] if in_layout.get((e["layout_id"], e["name"]), 0) == 1 and not e["type"].startswith("Template:") and e["name"] and len(name_layouts[e["name"]]) == 1 and guid_count[layouts[e["layout_id"]]["guid"]] == 1]
    counts["C1 name unique to one layout"] = len(c1)
    screen = {}
    roots = sorted([(l["name"], l["id"]) for l in dump["layouts"] if l["name"] in dump["areas"]["map"]] + [(layouts[p["layout_id"]]["name"], p["layout_id"]) for p in dump["panels"]])
    kids = {}
    for i in dump["includes"]:
        kids.setdefault(i["from_layout_id"], set()).add(i["to_layout_id"])
    for t in dump["tiles"]:
        kids.setdefault(t["panel_layout_id"], set()).add(t["tile_layout_id"])
    for name, lid in roots:
        if lid in screen:
            continue
        screen[lid], todo = name, [lid]
        while todo:
            for k in sorted(kids.get(todo.pop(), ())):
                if k not in screen:
                    screen[k] = name
                    todo.append(k)
    counts["layouts with a screen"] = len(screen)
    c2 = [e for e in c1 if e["layout_id"] in screen]
    counts["C2 layout belongs to a screen"] = len(c2)

    compiled = [(sh, r, [(ch, text) for text in r["s"] for ch in tp.parse_selector(text)]) for sh in root for r in sh["rules"]]
    c4 = []
    for e in c2:
        node = {"type": atlas.short_type(e["type"]), "name": e["name"], "classes": list(e["classes"])}
        prop = prop_of(node["type"])
        decl = []
        for sh, r, chains in compiled:
            hit = [(ch, text) for ch, text in chains if own_compound_ok(node, ch[-1][1])]
            if hit and atlas._declares(r, prop) is not None:
                decl.append((sh, r, hit))
        if len(decl) == 1:
            sh, r, hit = decl[0]
            if len(hit) == 1 and len(hit[0][0]) == 1 and not any(t == tp.P_PSEUDO for t, _v in hit[0][0][0][1]):
                c4.append((e, prop, sh, r, hit[0][1]))
    counts["C3+C4 exactly one declaring rule, single compound, no pseudo"] = len(c4)
    if a.eligible:
        rows = sorted((layouts[t[0]["layout_id"]]["name"], t[0]["name"], t[1]) for t in c4 if screen[t[0]["layout_id"]] == a.eligible)
        for lay, nm, pr in rows:
            print("%s\t%s\t%s" % (nm, lay, pr))
        print("%d eligible elements on screen %s" % (len(rows), a.eligible), file=sys.stderr)
        return 0
    obs = None
    if a.observed:
        obs = json.loads(Path(a.observed).read_text(encoding="utf-8"))
        present = {(o["screen"], o["element"]) for o in obs["present"]}
        counts["C7 observed present (input)"] = len(present)
        c4 = [t for t in c4 if (screen[t[0]["layout_id"]], t[0]["name"]) in present]
        counts["C7 candidates left after the observed filter"] = len(c4)

    store = LayoutStore(aa, None)
    skipped = {"no_target": 0, "inline": 0}

    def choose(cands, want):
        """Round-robin over bundles; each bundle's queue sorted by (layout name, element name); at most PER_AREA per screen; C5 checked lazily."""
        queues = {}
        for t in sorted(cands, key=lambda t: (layouts[t[0]["layout_id"]]["name"], t[0]["name"])):
            queues.setdefault(layouts[t[0]["layout_id"]]["bundle"], []).append(t)
        per_a, picks = {}, []
        while len(picks) < want and any(queues.values()):
            for b in sorted(queues):
                while queues[b]:
                    e, prop, sh, r, text = queues[b].pop(0)
                    l = layouts[e["layout_id"]]
                    area = screen[e["layout_id"]]
                    if per_a.get(area, 0) >= PER_AREA:
                        continue
                    found = store.target(l["guid"])
                    if found is None:
                        skipped["no_target"] += 1
                        continue
                    stack, inline = [store.parse(*found)["root"]], None
                    while stack:
                        n = stack.pop()
                        if n and n["name"] == e["name"] and atlas.short_type(n["type"]) == atlas.short_type(e["type"]):
                            inline = n.get("inline")
                            break
                        stack += list(n.get("children") or []) if n else []
                    if inline and any(k == prop for k, _v in inline):
                        skipped["inline"] += 1
                        continue
                    per_a[area] = per_a.get(area, 0) + 1
                    picks.append({"element": e["name"], "type": atlas.short_type(e["type"]), "classes": e["classes"], "property": prop, "screen": area,
                                  "layout": l["name"], "guid": l["guid"], "bundle": l["bundle"],
                                  "expected_rule": {"selector": text, "sheet": sh["name"], "sheet_bundle": sh["bundle"], "sheet_ordinal": sh["ordinal"],
                                                    "rule": r["i"], "line": atlas.rule_first_lines(sh)[r["i"]]}})
                    break
                if len(picks) == want:
                    break
        return picks

    provisional = choose(list(c4), WANT)
    screens = {}
    for e, prop, sh, r, text in c4:
        row = screens.setdefault(screen[e["layout_id"]], {"screen": screen[e["layout_id"]], "eligible_elements": 0, "bundles": set()})
        row["eligible_elements"] += 1
        row["bundles"].add(layouts[e["layout_id"]]["bundle"])
    candidate_screens = sorted(({"screen": v["screen"], "eligible_elements": v["eligible_elements"], "bundles": sorted(v["bundles"])} for v in screens.values()),
                               key=lambda v: (-v["eligible_elements"], v["screen"]))
    reach = None
    if a.reachable:
        reach = json.loads(Path(a.reachable).read_text(encoding="utf-8"))
        ok = {r["screen"] for r in reach["reachable"]}
        mine = choose([t for t in c4 if screen[t[0]["layout_id"]] in ok], WANT)
        scored, extra = mine[:SCORED], mine[SCORED:]
    else:
        scored, extra = provisional[:SCORED], provisional[SCORED:]
    excl = {r["screen"]: r["reason"] for r in (reach or {}).get("excluded", [])}
    ok = {r["screen"] for r in (reach or {}).get("reachable", [])}
    scored_keys = {(p["guid"], p["element"]) for p in scored}
    recorded = [dict(p, reason="not scored: extra pick, reachable screen") for p in extra]
    for p in (provisional if reach else []):
        if (p["guid"], p["element"]) in scored_keys:
            continue
        why = ("excluded by the owner: " + excl[p["screen"]]) if p["screen"] in excl else ("not tested; screen not verified reachable" if p["screen"] not in ok else "not scored: not among the first 10")
        recorded.append(dict(p, reason=why))
    spanned = sorted({p["bundle"] for p in scored})
    finding = None if len(spanned) >= 3 else "the scored list spans %d bundle(s), fewer than 3; the candidate set was not widened" % len(spanned)
    counts["skipped: layout guid not found by the layout decoder (while picking)"] = skipped["no_target"]
    counts["C5 rejected for an inline value of the property (while picking)"] = skipped["inline"]
    counts["scored"], counts["recorded"] = len(scored), len(recorded)
    picks = scored
    per_b = {b: sum(1 for p in scored if p["bundle"] == b) for b in spanned}
    crit = "  C0" + __doc__.split("\n  C0", 1)[1].split("\n\nOutput:")[0]
    doc = {"schema": "fm27-atlas-contract-elements/2", "criteria": crit, "dump_fingerprint": dump["meta"]["index_fingerprint"], "counts": counts,
           "reachability": {"state": "verified" if reach else "unverified", "verified_on": (reach or {}).get("verified_on"), "reachable": (reach or {}).get("reachable", []),
                            "excluded": (reach or {}).get("excluded", [])},
           "observed": None if not obs else {"observed_on": obs["observed_on"], "method": obs["method"],
                                             "state_dependent": [dict(o, class_="state-dependent") for o in obs.get("not_instantiated_on_the_screen_as_opened", [])]},
           "scored_threshold": {"required": 8, "of": SCORED}, "bundles_spanned": spanned, "finding": finding,
           "scored": scored, "recorded": recorded, "candidate_screens": candidate_screens[:60]}
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes((json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    if not reach:
        lines = ["# Reachability checklist (test validity)", "",
                 "Test 2 scores only elements on screens you verified as reachable **without creating or modifying a save** (no new game, no online state).",
                 "Open each screen below in the game, note how you reached it, then fill `atlas/reachable.json` (template: `atlas/reachable.template.json`) and re-run",
                 "`python tools/atlas_select.py --reachable atlas/reachable.json`. Screens are the dump's root layouts (area or panel names); the number is how many",
                 "elements on that screen pass C0 to C4.", "", "## Screens of the provisional scored list", ""]
        lines += ["- [ ] `%s` (%s)" % (s_, ", ".join(sorted({p_["layout"] for p_ in scored if p_["screen"] == s_}))) for s_ in sorted({p_["screen"] for p_ in scored})]
        lines += ["", "## Other candidate screens, most eligible elements first (first 40)", ""]
        lines += ["- [ ] `%s`: %d eligible, bundles %s" % (v["screen"], v["eligible_elements"], ", ".join(b.replace("ui-visualtreeassets_assets_", "").replace("visualtreeassetpreload.bundle", "") for b in v["bundles"]))
                  for v in candidate_screens[:40]]
        outp = Path(a.out).parent
        (outp / "reachability-checklist.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        (outp / "reachable.template.json").write_text(json.dumps({"verified_on": "YYYY-MM-DD", "reachable": [{"screen": "<screen name>", "how": "<how you reached it>"}],
                                                                    "excluded": [{"screen": "<screen name>", "reason": "needs a new game / online state / ..."}]}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(counts, indent=1))
    for p in picks:
        print("%-34s %-9s %-18s %-22s -> %s | %s | rule %d line %d" % (p["element"][:34], p["type"], p["property"], p["screen"][:22], p["layout"][:40],
              p["expected_rule"]["selector"], p["expected_rule"]["rule"], p["expected_rule"]["line"]))
    print("scored %d, recorded %d, reachability %s, finding: %s" % (len(scored), len(recorded), doc["reachability"]["state"], finding))
    print("per bundle: %s" % json.dumps(per_b, sort_keys=True))
    return 0 if len(scored) == SCORED else 1


if __name__ == "__main__":
    sys.exit(main())
