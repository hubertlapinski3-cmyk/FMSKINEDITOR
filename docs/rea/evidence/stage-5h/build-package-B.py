"""Stage 5H test B: build package B through the Stage 4 path and run the full offline checks.

One per-declaration edit: AlwaysAppliedStyleSheet / .layout-tile-tactics .layout-tile-base-container /
background-color / occurrence 0 / var(--pitch-tile-default-background) -> #FF00FF.

Read only on the archives and the live installation (preflight/inventory); applies/rolls back on a SCRATCH
installation only. Writes build-B.json and predictions-B.json."""
import copy
import hashlib
import json
import os
import shutil
import struct
import sys
import tempfile
import time
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
ARCHIVE = Path(os.environ.get("UIDOC_ARCHIVE", r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117"))
SETC = Path(os.environ.get("UIDOC_C_AA") or (next(iter(sorted(ARCHIVE.glob("set-C-*"))), Path("missing")) / "StandaloneWindows64"))
C_DUMP = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json")
LIVE = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27")
HERE = Path(__file__).resolve().parent
OUT = HERE / "build-B.json"
PRED = HERE / "predictions-B.json"
GAME_BUILD = "27.1.0.2505117"
BUNDLE = "ui-styles_assets_default.bundle"
SHEET = "AlwaysAppliedStyleSheet"
SELECTOR = ".layout-tile-tactics .layout-tile-base-container"
PROP = "background-color"
OLD = "var(--pitch-tile-default-background)"
NEW = "#FF00FF"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class WS:
    def __init__(self, root):
        from skin_editor import config
        self.w = config.Workspace(Path(root) / "ws")


def make_vanilla(ws):
    from skin_editor import bundles as bmod
    ws.vanilla.mkdir(parents=True, exist_ok=True)
    files = {}
    for name in ("ui-styles_assets_default.bundle", "ui-styles_assets_common.bundle"):
        shutil.copyfile(SETC / name, ws.vanilla / name)
        files[name] = {"sha256": sha(SETC / name)}
    (ws.vanilla / "manifest.json").write_text(json.dumps(
        {"game_build": GAME_BUILD, "files": files, "image_files": {}, "reference": {"bundles": {}}}, indent=1), encoding="utf-8")


class _Index:
    failures = []
    sheets = []


def build_once(ws, project, tag):
    from skin_editor import patcher
    time.sleep(1.05)
    rep = patcher.build(project, ws, _Index(), None, keep=5, progress=None, reg=None, profile=None)
    return rep


def tree_of(path, name=SHEET):
    import UnityPy
    for o in UnityPy.load(str(path)).objects:
        try:
            if o.type.name != "MonoBehaviour":
                continue
            t = o.read_typetree()
        except Exception:
            continue
        if isinstance(t, dict) and t.get("m_Name") == name:
            return t
    return None


def main():
    from skin_editor import build5g, gameinstall, index_styles, installtx, project as project_mod, patcher
    from skin_editor.render.service import Renderer
    tmp = tempfile.TemporaryDirectory(prefix="fm27se-B-", ignore_cleanup_errors=True)
    ws = WS(tmp.name).w
    make_vanilla(ws)
    project = project_mod.new("runtime-B", GAME_BUILD)
    project["options"]["raise_specificity"] = False
    project["declaration_edits"] = [{"bundle": BUNDLE, "sheet": SHEET, "selector": SELECTOR,
                                     "occurrence": 0, "property": PROP, "old": OLD, "new": NEW,
                                     "note": "TEST-ONLY override: Stage 5H test B (stylesheet bundle load)"}]
    project_mod.validate(project)

    rep1 = build_once(ws, project, "a")
    out1 = ws.build / "runtime-B" / rep1["built_utc"] if "built_utc" in rep1 else Path(rep1.get("out") or "")
    # patcher.build returns the report; locate the output folder from it or from the build tree
    built_dirs = sorted((ws.build / "runtime-B").glob("*"), key=lambda p: p.stat().st_mtime)
    out1 = built_dirs[-1]
    rep2 = build_once(ws, project, "b")
    built_dirs = sorted((ws.build / "runtime-B").glob("*"), key=lambda p: p.stat().st_mtime)
    out2 = built_dirs[-1]
    b1, b2 = out1 / BUNDLE, out2 / BUNDLE
    durable = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\stage5h-packages\B-tactics-base-container")
    if durable.exists():
        shutil.rmtree(durable)
    shutil.copytree(out1, durable)
    result = {"package": str(durable), "bundle_sha256": {"build1": sha(b1), "build2": sha(b2)},
              "deterministic_bundles": sha(b1) == sha(b2)}

    from skin_editor import bundlediff
    stock = SETC / BUNDLE
    cmp_ = bundlediff.compare(stock, b1)
    changed = (cmp_.get("object") or {}).get("changed_objects") or []
    result["diff"] = {"object_set_equal": (cmp_.get("object") or {}).get("object_set_equal"),
                      "changed_objects": changed}

    e_stock = index_styles.sheet_entry(BUNDLE, tree_of(stock))
    e_built = index_styles.sheet_entry(BUNDLE, tree_of(b1))
    result["rule_count"] = {"stock": len(e_stock["rules"]), "built": len(e_built["rules"]),
                            "unchanged": len(e_stock["rules"]) == len(e_built["rules"])}
    diffs = []
    for ra, rb in zip(e_stock["rules"], e_built["rules"]):
        if ra != rb:
            diffs.append({"rule": ra["i"], "selector": ra["s"], "stock": ra["p"], "built": rb["p"]})
    result["declaration_diffs"] = diffs

    # offline render diff: Squad Standard + every tactics layout, stock vs built (hardlinked game folder)
    game2 = Path(tmp.name) / "game2"
    game2.mkdir()
    for p in SETC.glob("*.bundle"):
        if p.name == BUNDLE:
            shutil.copyfile(p, game2 / p.name)          # NEVER hardlink the bundle we overwrite
            continue
        try:
            os.link(p, game2 / p.name)
        except OSError:
            shutil.copyfile(p, game2 / p.name)
    shutil.copyfile(b1, game2 / BUNDLE)
    rd_stock = Renderer(str(SETC), str(Path(tmp.name) / "cache-s"), None)
    rd_built = Renderer(str(game2), str(Path(tmp.name) / "cache-b"), None)

    def render_diff(guid):
        a = rd_stock.layout(*rd_stock.layouts.target(guid), 64, max_nodes=3000)["tree"][0]
        b = rd_built.layout(*rd_built.layouts.target(guid), 64, max_nodes=3000)["tree"][0]
        changed_nodes = []

        def walk(x, y, path=""):
            ca = (x.get("computed") or {}).get(PROP) or {}
            cb = (y.get("computed") or {}).get(PROP) or {}
            va, vb = ca.get("value"), cb.get("value")
            if va != vb:
                changed_nodes.append({"path": path, "type": x.get("type"), "name": x.get("name"),
                                      "stock": va, "built": vb,
                                      "selector": (cb.get("source") or {}).get("selector")})
            for i, (xa, xb) in enumerate(zip(x.get("children") or [], y.get("children") or [])):
                walk(xa, xb, path + "/%d" % i)
        walk(a, b)
        return changed_nodes

    dump = json.loads(C_DUMP.read_text(encoding="utf-8-sig"))
    lay = {l["id"]: l for l in dump["layouts"]}
    squad_tile = next(t for t in dump["tiles"] if t["composition"] == "SquadComposition-Standard" and t["cell_element_id"] == "Tactics")
    squad_changes = render_diff(lay[squad_tile["tile_layout_id"]]["guid"])
    tactics_layouts = sorted({e["layout_id"] for e in dump.get("elements") or []
                              if "layout-tile-tactics" in (e.get("classes") or [])})
    per_layout = {}
    for lid in tactics_layouts:
        rec = lay.get(lid)
        if not rec:
            continue
        per_layout[rec["name"]] = render_diff(rec["guid"])
    result["render_diff"] = {"squad_standard_tactics": squad_changes,
                             "per_layout": {k: len(v) for k, v in per_layout.items()},
                             "elements": {k: v for k, v in per_layout.items() if v}}

    # scratch installation chain
    scratch = Path(tmp.name) / "scratch"
    aa_root = scratch / "fm_Data" / "StreamingAssets" / "aa"
    aa = aa_root / "StandaloneWindows64"
    aa.mkdir(parents=True)
    for p in SETC.iterdir():
        if p.is_file() and p.name != "MANIFEST.json":
            shutil.copyfile(p, aa / p.name)
    for name in ("catalog.bin", "catalog.hash", "settings.json"):
        shutil.copyfile(SETC.parent / name, aa_root / name)
    shutil.copyfile(LIVE / "fm_Data" / "manifest.dat", scratch / "fm_Data" / "manifest.dat")
    baseline = {str(p.relative_to(scratch)): sha(p) for p in scratch.rglob("*") if p.is_file()}
    prof = gameinstall.describe_install(str(scratch), "installed", GAME_BUILD)
    pf = installtx.preflight(ws, prof, out1)
    result["scratch_preflight"] = {"ready": pf.get("ready"), "blocked": pf.get("blocked"),
                                   "required_confirmations": pf.get("required_confirmations"),
                                   "warnings": [w["code"] for w in pf.get("warnings") or []]}
    tx = installtx.apply(ws, prof, out1, confirmations=pf["required_confirmations"], running=lambda: False)
    installed = aa / BUNDLE
    result["scratch_apply"] = {"tx": tx["tx_id"], "state": tx["state"],
                               "installed_matches": sha(installed) == sha(b1)}
    reg = installtx._reg(ws, prof)
    roll = installtx.rollback(ws, reg, prof, tx["tx_id"])
    result["scratch_rollback"] = {"state": roll["state"],
                                  "byte_identical": {str(p.relative_to(scratch)): sha(p) for p in scratch.rglob("*") if p.is_file()} == baseline,
                                  "recovery": installtx.recovery_scan(ws, prof)}

    # live read-only preflight + inventory
    live = gameinstall.describe_install(str(LIVE), "installed", GAME_BUILD)
    lpf = installtx.preflight(ws, live, out1)
    inv = {}
    for p in sorted((Path(live["aa_dir"]).parent).rglob("*")):
        if p.is_file():
            inv[str(p.relative_to(LIVE))] = sha(p)
    controls = {k: sha(LIVE / "fm_Data" / k if k == "manifest.dat" else LIVE / k)
                for k in ("manifest.dat", "GameAssembly.dll", "fm.exe")}
    result["live_preflight"] = {"ready": lpf.get("ready"), "blocked": lpf.get("blocked"),
                                "required_confirmations": lpf.get("required_confirmations"),
                                "warnings": [w["code"] for w in lpf.get("warnings") or []]}
    result["inventory"] = {"aa_files": len(inv), "controls": controls}
    result["prediction"] = {
        "element": "Tactics tile base container on Squad Standard at 1440x900 Large UI",
        "change": "%s -> %s" % (OLD, NEW),
        "decisive": "the inspector's resolved background-color of the Tactics base container",
        "squad_screen": "only that element changes; nothing else on Squad Standard",
        "other_layouts": {k: "same element turns #FF00FF" for k, v in per_layout.items() if v},
        "expected_log": "CRC Mismatch for %s" % BUNDLE,
        "preflight": ["catalog_crc_mismatch", "manifest_mismatch"],
    }
    OUT.write_text(json.dumps(result, indent=1), encoding="utf-8")
    PRED.write_text(json.dumps(result["prediction"], indent=1), encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("deterministic_bundles", "diff", "rule_count", "declaration_diffs",
                                              "render_diff", "scratch_preflight", "scratch_apply",
                                              "scratch_rollback", "live_preflight", "inventory")}, indent=1)[:6000])


if __name__ == "__main__":
    main()
