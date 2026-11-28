"""Write docs/ATLAS-CONTRACT.md. Every number and hash in it is read from a file or a listing at the moment this runs; none is typed.

  python tools/make_atlas_contract.py [--out docs/ATLAS-CONTRACT.md]

Reads: atlas/index.json, atlas/contract-elements.json, atlas/markup-census.json, the saves folder (listing only), FM27Inspector.dll and its config (sha256 only).
The prose is fixed text; the tables and the values in braces below come from those files."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from skin_editor import atlas, config  # noqa: E402

GAME = Path(config.load()["game_dir"])                           # the configured game folder
SAVES = Path(r"%USERPROFILE%\Documents\Sports Interactive\Football Manager 27\games")
DLL = GAME / "BepInEx" / "plugins" / "FM27Inspector" / "FM27Inspector.dll"
CFG = GAME / "BepInEx" / "config" / "app.hubert.fm27inspector.cfg"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "ATLAS-CONTRACT.md"))
    a = ap.parse_args()
    idx = json.loads((ROOT / "atlas" / "index.json").read_text(encoding="utf-8"))
    sel = json.loads((ROOT / "atlas" / "contract-elements.json").read_text(encoding="utf-8"))
    cen = json.loads((ROOT / "atlas" / "markup-census.json").read_text(encoding="utf-8"))
    m = idx["meta"]
    fm = sorted(p for p in SAVES.glob("*.fm"))
    stock_roots = [(b, n) for b, n, _w in atlas.ROOT_ORDER]
    def row(k, e):
        r = e["expected_rule"]
        return "| %s | `%s` | %s | `%s` (`%s…`) | %s | `%s` | %s `%s` ordinal %d line %d |" % (
            k, e["element"], e["type"], e["layout"], e["guid"][:8], e["bundle"].replace("ui-visualtreeassets_assets_", "").replace("visualtreeassetpreload.bundle", ""),
            e["property"], r["sheet"], r["selector"], r["rule"], r["line"])
    rows = [row(k, e) for k, e in enumerate(sel["scored"], 1)]
    rec = ["| `%s` | `%s` | %s | %s |" % (e["element"], e["layout"], e["screen"], e["reason"]) for e in sel["recorded"]]
    for o in (sel.get("observed") or {}).get("state_dependent", []):
        rec.append("| `%s` | (layout of `%s`) | %s | state-dependent: not instantiated when observed (%s) |" % (o["element"], o["screen"], o["screen"], o["seen"]))
    rec = rec or ["| (none) | | | |"]
    nsc = len(sel["scored"])
    partial = ("**Test 2 status when this list was committed: PARTIAL, %d of %d scored elements exist.** The threshold stays %d of %d and the denominator stays %d: Session B reports "
               "`PARTIAL: <present> of %d present, <correct> correct, %d state-dependent` and does not lower it. The gate for Layer 2 is unmet while test 2 is partial."
               % (nsc, sel["scored_threshold"]["of"], sel["scored_threshold"]["required"], sel["scored_threshold"]["of"], sel["scored_threshold"]["of"], sel["scored_threshold"]["of"], sel["scored_threshold"]["of"] - nsc)) if nsc < sel["scored_threshold"]["of"] else ""
    rch = sel["reachability"]
    if rch["state"] == "verified":
        reach_line = "The owner navigated to each screen on %s without creating or modifying a save. Reachable: %s. Excluded: %s." % (
            rch["verified_on"], "; ".join("`%s` (%s)" % (r["screen"], r["how"]) for r in rch["reachable"]),
            "; ".join("`%s` (%s)" % (r["screen"], r["reason"]) for r in rch["excluded"]) or "none")
    else:
        reach_line = "**This list is PROVISIONAL.** No screen has been verified as reachable yet. Session B must not start until the owner supplies the verified screens (`atlas/reachability-checklist.md`) and the list is re-picked and re-committed."
    saves = "\n".join("- `%s` (%d bytes)" % (p.name, p.stat().st_size) for p in fm)
    names = {}
    for sh in idx["sheets"]:
        names.setdefault(sh["name"], []).append(sh["bundle"])
    dups = sorted((n, b) for n, b in names.items() if len(b) > 1)
    ps = {}
    for sel_text in idx["selectors"]:
        for chain in sel_text.split(","):
            for st in re.findall(r":([\w-]+)", chain):
                ps[st] = ps.get(st, 0) + 1
    vals = dict(
        dupnames="; ".join("`%s` in %s" % (n, " and ".join("`%s`" % x for x in b)) for n, b in dups) or "none",
        pseudos=", ".join("`:%s` %d" % (k, v) for k, v in sorted(ps.items(), key=lambda kv: -kv[1])),
        index_sha=sha(ROOT / "atlas" / "index.json"), dump_fp=m["source"]["dump_fingerprint"], catalog=m["source"]["catalog_hash"], build=m["source"]["game_build_label"],
        sheets=m["sheet_count"], inline=m["inline_sheet_count"], layouts=m["counts"]["layouts"], named=m["counts"]["named_elements"], names=m["counts"]["distinct_element_names"],
        selectors=m["counts"]["selectors"], assets=m["counts"]["assets"], gradients=m["counts"]["gradients"], dump_sha=m["inputs"]["layout_dump_sha256"], imap_sha=m["inputs"]["image_map_sha256"],
        prov="\n".join("  - `%s`: %s" % (b, w) for b, w in sorted(m["sheet_provenance"].items())),
        roots="\n".join("  %d. `%s` / `%s`" % (i, b, n) for i, (b, n) in enumerate(stock_roots, 1)),
        thr_req=sel["scored_threshold"]["required"], thr_of=sel["scored_threshold"]["of"], reach_state=rch["state"].upper(), reach_line=reach_line,
        n_present=len(sel["scored"]), n_absent=len((sel.get("observed") or {}).get("state_dependent", [])), partial=partial, recorded="\n".join(rec), bundles=", ".join("`%s`" % b.replace("ui-visualtreeassets_assets_", "") for b in sel["bundles_spanned"]), finding=sel["finding"] or "none",
        criteria=sel["criteria"],
        selcounts="\n".join("  - %s: %d" % (k, v) for k, v in sel["counts"].items()), table="\n".join(rows),
        census_strings=cen["strings_with_color_tag"], census_layouts=cen["layouts_with_such_strings"], census_walked=cen["layouts_walked"],
        census_keys=json.dumps(cen["by_attribute_key"], sort_keys=True), census_partial=cen["strings_without_a_complete_tag"],
        saves=saves, nsaves=len(fm), savepath=str(SAVES) + "\\", dll_sha=sha(DLL), cfg_sha=sha(CFG))
    text = TEMPLATE
    for k, v in vals.items():
        text = text.replace("@@%s@@" % k, str(v))
    left = sorted(set(re.findall(r"@@(\w+)@@", text)))
    if left:
        raise SystemExit("unfilled placeholders: %s" % left)
    Path(a.out).write_bytes(text.encode("utf-8"))
    print("wrote", a.out, len(text), "chars")


TEMPLATE = Path(__file__).with_name("atlas_contract_template.md").read_text(encoding="utf-8")

if __name__ == "__main__":
    main()
