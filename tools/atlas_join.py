"""Compute fm27-atlas-join/1 records (docs/ATLAS-CONTRACT.md) from the plugin's observations (fm27-atlas-observation/1, JSON lines).

The plugin (FM27Atlas) is a sensor: it records what it read and runs no matcher. This tool is the single implementation of the join: it calls
skin_editor.render.cascade.Cascade through skin_editor.atlas for the rule match (ancestors, ids, types, classes, pseudo-classes at rest and with the recorded
states), the index for the layout, and the layout decoder for inline values. The decision order per property is the contract's:
  1 inline   the property is stored in the element's own layout inline rule
  2 rule     Cascade finds a winner among the measured root's sheets whose value equals the live value (8-bit); otherwise it falls through
  3 markup   the live colour equals the colour of one complete colour tag stored in one string of the element's text
  4 code     none of those, and the search over EVERY sheet of the index found matching_selector_hits == 0
If that search finds a matching hit the rule path missed, the record says "discrepancy": "rule-missed" and the source is "rule" with that hit, never "code".

Output (JSON lines): {"record": <the contract record, exactly its keys>, "diagnostics": {...}} per observation, and one <seq>.path.json per record so every
evidence command can be re-run: python tools/atlas_evidence.py ... --path-file <seq>.path.json (run from the folder that holds it).

  python tools/atlas_join.py OBS.jsonl --out DIR [--seq N ...] [--names A,B] [--properties color,background-color]"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from skin_editor import atlas, config, index_styles  # noqa: E402
from skin_editor.render.layouts import LayoutStore  # noqa: E402
import atlas_evidence  # noqa: E402

CSS = {"color": "color", "backgroundColor": "background-color", "borderTopColor": "border-top-color", "borderRightColor": "border-right-color",
       "borderBottomColor": "border-bottom-color", "borderLeftColor": "border-left-color", "unityBackgroundImageTintColor": "-unity-background-image-tint-color"}
INITIAL_CAM = {"backgroundColor": "#00000000", "borderTopColor": "#00000000", "borderRightColor": "#00000000", "borderBottomColor": "#00000000", "borderLeftColor": "#00000000",
           "unityBackgroundImageTintColor": "#FFFFFFFF"}     # USS initial values (hypothesis: read from the live game, not from the engine source); attributed only through a rule
INHERITED = {"color"}    # USS inherited properties among the ones attributed; the contract does not name inheritance (finding in the Session B report)
JOIN_KEYS = {"schema", "element", "resolvedStyle", "joins"}
ENTRY_KEYS = {"property", "layout", "bundle", "rule", "source", "active_pseudo_states", "evidence"}   # + "discrepancy" and "candidates" where the contract names them


def parse_hex8(h):
    h = h.lstrip("#")
    return h[:6].upper(), int(h[6:8], 16) / 255.0 if len(h) >= 8 else 1.0


def same_colour(rgb_a, alpha_a, winner):
    """Equality at 8-bit precision: a value read mid-transition must not fall through for a rounding difference."""
    return winner is not None and winner["rgb"].lstrip("#").upper() == rgb_a and abs(winner["a"] - alpha_a) <= 0.5 / 255 + 1e-6


class Joiner:
    def __init__(self, workspace, aa_dir, index_path):
        self.ws = config.Workspace(workspace)
        self.aa = aa_dir
        self.dump = json.loads((self.ws.layout / "current.json").read_text(encoding="utf-8"))
        self.sheets, _ = atlas.collect_sheets(self.ws, aa_dir, self.dump["meta"]["source"])
        self.idx = json.loads(Path(index_path).read_text(encoding="utf-8"))
        if self.idx["meta"]["sheet_count"] != len(self.sheets):
            raise SystemExit("index sheet count %d != %d sheets decoded" % (self.idx["meta"]["sheet_count"], len(self.sheets)))
        self.casc = atlas.make_cascade(self.sheets)
        self.ix = index_styles.StyleIndex(self.sheets)
        self.inline = atlas.inline_sheets(aa_dir, self.dump["meta"]["source"])
        self.store = LayoutStore(aa_dir, None)

    def layout_of(self, name):
        refs = self.idx["elements"].get(name) if name else None
        if not refs:
            return None, None, [], "no name" if not name else "name not in the index"
        if len(refs) == 1:
            r = refs[0]
            return {"name": r["layout"], "guid": r["guid"]}, r["bundle"], [], None
        return None, None, [{"name": r["layout"], "guid": r["guid"], "bundle": r["bundle"]} for r in refs], "several layouts carry this name"

    def join(self, obs, outdir, props=None):
        el = obs["element"]
        path = [{"type": n["type"], "name": n["name"], "classes": n["classes"], "states": n["states"]} for n in el["path"]]
        seq = obs["seq"]
        pfile = Path(outdir) / ("%d.path.json" % seq)
        pfile.write_text(json.dumps(path, indent=1) + "\n", encoding="utf-8", newline="\n")
        rel = pfile.name
        layout, bundle, cands, why = self.layout_of(el["name"])
        diag = {"seq": seq, "layout_note": why, "partial_observation": obs.get("partial"), "unread_states": obs.get("unread_states"),
                "text": obs.get("text"), "gradient": obs.get("gradient"), "source_hint": obs.get("source"), "per_property": {}}
        states = sorted({s for n in path for s in n["states"]})
        joins = []
        items = [(cam, css, obs["resolvedStyle"].get(cam)) for cam, css in CSS.items()]
        g = obs.get("gradient")
        if g:      # SIGradient: its colours are not in resolvedStyle; the plugin reads them from the component (Accessors/SiGradient.cs)
            items += [(None, "--start-colour", g["start"]), (None, "--end-colour", g["end"])]
        txt0 = obs.get("text") or ""
        tags0 = [t for t in atlas.COLOUR_TAG.finditer(txt0)]
        if len(tags0) == 1:
            tc = tags0[0].group(0).split("=", 1)[1].strip('>"')
            if tc.startswith("#") and len(tc) in (7, 9):
                items.append((None, "rich-text-colour", (tc + ("FF" if len(tc) == 7 else "")).upper()))
        for cam, css, live in items:
            if props and css not in props:
                continue
            if live is None:
                continue
            rgb, alpha = parse_hex8(live)
            initial = cam is not None and INITIAL_CAM.get(cam, "").upper() == live.upper()
            entry = {"property": css, "layout": layout, "bundle": bundle, "rule": None, "source": None, "active_pseudo_states": states, "evidence": None}
            if cands:
                entry["candidates"] = cands
            note = []
            # 1 inline
            stored = None
            if cam is not None and cam in (obs.get("inline") or {}) and layout:
                node = atlas_evidence.find_node(self.store, layout["guid"], el["name"], 0)
                stored = dict(node.get("inline") or []).get(css) if node else None
                if stored is not None:
                    entry["source"] = "inline"
                    entry["evidence"] = {"attribute": css, "value": stored, "layout": layout["guid"], "element": el["name"],
                                         "reproduce": "python tools/atlas_evidence.py inline --guid %s --element %s --property=%s" % (layout["guid"], el["name"], css)}
            elif cam is not None and cam in (obs.get("inline") or {}):
                note.append("inline value present on the live element; layout unknown, so whether the layout stored it was not checked")
            if cam is not None and cam in (obs.get("inline") or {}) and stored is None:
                note.append("live inline value %s is not stored in the layout's inline rule: set by game code, so it is not 'inline' in the contract's sense" % obs["inline"][cam])
            # 2 rule
            win = atlas.rule_evidence(self.casc, self.sheets, path, css, ix=self.ix, reproduce="python tools/atlas_evidence.py rule --path-file %s --property=%s" % (rel, css)) \
                if entry["source"] is None else None
            if win is not None and same_colour(rgb, alpha, win["value_rgba"]):
                entry["source"] = "rule"
                entry["rule"] = {k: win[k] for k in ("selector", "sheet", "sheet_bundle", "sheet_ordinal", "rule", "line")}
                entry["evidence"] = win
                if win["hover_only"]:
                    diag.setdefault("hover_only", []).append({"property": css, "selector": win["selector"], "resting_winner": win["resting_winner"]})
            elif win is not None:
                note.append("rule winner %s sets %s but the live value is %s: it is not the source, the property falls through" % (win["selector"], win["value_rgba"], live))
            if entry["source"] is None and css in INHERITED and not (cam is not None and cam in (obs.get("inline") or {})):
                # an inherited property (USS: color) is set by the nearest ancestor whose own rule gives the live value; the evidence command carries --inherit-levels N
                for k in range(len(path) - 1, 0, -1):
                    up = atlas.rule_evidence(self.casc, self.sheets, path[:k], css, ix=self.ix,
                                             reproduce="python tools/atlas_evidence.py rule --path-file %s --property=%s --inherit-levels %d" % (rel, css, len(path) - k))
                    if up is not None and same_colour(rgb, alpha, up["value_rgba"]):
                        entry["source"] = "inherited"
                        entry["rule"] = {k2: up[k2] for k2 in ("selector", "sheet", "sheet_bundle", "sheet_ordinal", "rule", "line")}
                        entry["evidence"] = up
                        note.append("inherited: the winning rule is on the ancestor %d level(s) up" % (len(path) - k))
                        break
            if entry["source"] is None and initial:
                ie = atlas.initial_evidence(self.casc, self.sheets, path, css, live, ix=self.ix,
                                            reproduce="python tools/atlas_evidence.py initial --path-file %s --property=%s --value %s" % (rel, css, live.lstrip("#").upper()))
                if ie is not None:
                    entry["source"] = "initial"
                    entry["evidence"] = ie
                    diag["per_property"][css] = note or "ok"
                    joins.append(entry)
                    continue
            # 3 markup
            if entry["source"] is None:
                txt = obs.get("text")
                m = atlas.COLOUR_TAG.findall(txt or "") if txt else []
                tags = [t for t in atlas.COLOUR_TAG.finditer(txt or "")] if txt else []
                if css in ("color", "rich-text-colour") and len(tags) == 1:
                    tag = tags[0].group(0)
                    tcol = tag.split("=", 1)[1].strip('>"')
                    if tcol.startswith("#") and same_colour(rgb, alpha, {"rgb": parse_hex8(tcol + ("FF" if len(tcol) == 7 else ""))[0], "a": parse_hex8(tcol + ("FF" if len(tcol) == 7 else ""))[1]}):
                        entry["source"] = "markup"
                        entry["evidence"] = {"key": "text", "stored": txt, "tag": tag, "complete_tag": True,
                                             "reproduce": "runtime: fm_describe on the element (field text) while hovering it"}
                elif tags:
                    note.append("text holds %d colour tag(s) but the property is %s" % (len(tags), css))
                if entry["source"] is None and txt and "<color" in txt.lower():
                    note.append("a colour tag is present in the text (%s) but its colour differs from the live %s: resolvedStyle.color is the style's colour, not the tag's" % ([t.group(0) for t in tags] or "incomplete", live))
            # 4 code (or a rule the rule path missed)
            if entry["source"] is None:
                cmd = "python tools/atlas_evidence.py code --path-file %s --colour %s --alpha %g" % (rel, rgb.lower(), round(alpha, 3))
                forms = atlas.needle_forms(rgb.lower(), round(alpha, 3), self.ix)
                ev = atlas.code_search(self.sheets, path, forms, cmd, inline_sheet_count=len(self.inline), target=(rgb.lower(), round(alpha, 3)))
                ev["coincidental_hits"] += atlas.inline_hits(self.inline, forms)
                ev["coincidental_hits"].sort(key=lambda h: (h["sheet"], h["line"]))
                if ev["matching_selector_hits"] > 0:
                    h = ev["matching_hits"][0]
                    entry["source"] = "rule"
                    entry["discrepancy"] = "rule-missed"
                    entry["rule"] = {"selector": h["selector"], "sheet": h["sheet"], "sheet_bundle": None, "sheet_ordinal": None, "rule": None, "line": h["line"]}
                    entry["evidence"] = ev
                else:
                    entry["source"] = "code"
                    entry["evidence"] = ev
            diag["per_property"][css] = note or "ok"
            joins.append(entry)
        record = {"schema": atlas.JOIN_SCHEMA, "element": {"name": el["name"], "type": atlas.short_type(el["type"]), "classes": el["classes"], "path": path},
                  "resolvedStyle": obs["resolvedStyle"], "joins": joins}
        assert set(record) == JOIN_KEYS, set(record) ^ JOIN_KEYS
        for j in joins:
            assert j["source"] in atlas.SOURCES and ENTRY_KEYS <= set(j) <= ENTRY_KEYS | {"discrepancy", "candidates"}, j
        return record, diag


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("observations")
    ap.add_argument("--out", required=True)
    ap.add_argument("--seq", type=int, action="append")
    ap.add_argument("--names")
    ap.add_argument("--properties")
    ap.add_argument("--workspace", default=str(config.default_workspace()))
    ap.add_argument("--index", default=str(ROOT / "atlas" / "index.json"))
    a = ap.parse_args(argv)
    aa = json.loads((Path(a.workspace) / "config.json").read_text(encoding="utf-8"))["aa_dir"]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    names = set(a.names.split(",")) if a.names else None
    props = set(a.properties.split(",")) if a.properties else None
    joiner = Joiner(a.workspace, aa, a.index)
    n = 0
    with open(out / "joins.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for line in Path(a.observations).read_text(encoding="utf-8").splitlines():
            obs = json.loads(line)
            if obs.get("schema") != "fm27-atlas-observation/1":
                continue
            if a.seq and obs["seq"] not in a.seq:
                continue
            if names and obs["element"]["name"] not in names:
                continue
            rec, diag = joiner.join(obs, out, props)
            f.write(json.dumps({"record": rec, "diagnostics": diag}, sort_keys=True) + "\n")
            n += 1
    print("joined %d observation(s) -> %s" % (n, out / "joins.jsonl"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
