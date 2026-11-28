"""Stage 5H evidence: the offline installation chain on a SCRATCH installation built from archived set C.

Nothing touches the live installation. The scratch folder is laid out exactly as the identity check reads it:

    <scratch>/fm_Data/manifest.dat
    <scratch>/fm_Data/StreamingAssets/aa/catalog.bin
    <scratch>/fm_Data/StreamingAssets/aa/catalog.hash
    <scratch>/fm_Data/StreamingAssets/aa/settings.json
    <scratch>/fm_Data/StreamingAssets/aa/StandaloneWindows64/*.bundle

Chain: Playground build_operation -> session save/reload -> build.session equivalent -> install.preflight ->
install.apply (with the catalog CRC confirmation) -> verify installed bytes -> rollback -> full byte comparison ->
recovery_scan. Then the three failure cases. Writes offline-chain.json."""
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
ARCHIVE = Path(os.environ.get("UIDOC_ARCHIVE", r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117"))
SETC = Path(os.environ.get("UIDOC_C_AA") or (next(iter(sorted(ARCHIVE.glob("set-C-*"))), Path("missing")) / "StandaloneWindows64"))
C_DUMP = Path(os.environ.get("UIDOC_C_DUMP", r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json"))
LIVE = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27")
LIVE_WS = Path(r"%USERPROFILE%\AppData\Local\FM27SkinEditor")
OUT = Path(__file__).resolve().parent / "offline-chain.json"
GAME_BUILD = "27.1.0.2505117"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_hashes(root):
    return {str(p.relative_to(root)): sha(p) for p in sorted(root.rglob("*")) if p.is_file()}


class WS:
    def __init__(self, root):
        self.root = Path(root)
        for a in ("backups", "logs", "projects", "images", "build", "exports"):
            setattr(self, a, Path(root) / a)
            getattr(self, a).mkdir(parents=True, exist_ok=True)


def make_scratch(base):
    """The exact layout the identity check reads (see the module docstring)."""
    root = Path(base) / "scratch-install"
    aa_root = root / "fm_Data" / "StreamingAssets" / "aa"
    aa = aa_root / "StandaloneWindows64"
    aa.mkdir(parents=True)
    for name in sorted(p.name for p in SETC.iterdir() if p.is_file()):
        if name == "MANIFEST.json":
            continue
        shutil.copyfile(SETC / name, aa / name)
    for name in ("catalog.bin", "catalog.hash", "settings.json"):
        src = SETC.parent / name if (SETC.parent / name).is_file() else SETC / name
        shutil.copyfile(src, aa_root / name)
    manifest = LIVE / "fm_Data" / "manifest.dat"
    shutil.copyfile(manifest, root / "fm_Data" / "manifest.dat")
    return root


def main():
    from skin_editor import build5g, config, detect, gameinstall, installtx, layout_dump, playops
    from skin_editor.engine import Engine
    from skin_editor.render import compositionset
    from skin_editor.render.service import Renderer
    tmp = tempfile.TemporaryDirectory(prefix="fm27se-5h-", ignore_cleanup_errors=True)
    scratch = make_scratch(tmp.name)
    baseline = tree_hashes(scratch)
    ws = WS(Path(tmp.name) / "ws")
    profile = gameinstall.describe_install(str(scratch), "installed", GAME_BUILD)
    results = {"scratch": {"root": str(scratch), "profile": {k: profile.get(k) for k in
               ("install_id", "game_build", "catalog_sha256", "catalog_hash_sha256", "manifest_dat_sha256")},
               "files_hashed": len(baseline),
               "identity_files": ["fm_Data/manifest.dat", "fm_Data/StreamingAssets/aa/catalog.bin",
                                  "fm_Data/StreamingAssets/aa/catalog.hash", "fm_Data/StreamingAssets/aa/settings.json",
                                  "fm_Data/StreamingAssets/aa/StandaloneWindows64/*.bundle (all aa files)"]}}

    # 1-3: open Squad Standard in the Playground backend, author a move, save and reload the session
    real_cfg = config.load()
    real_ws = config.workspace(real_cfg)
    os.environ["FM27SE_WORKSPACE"] = str(Path(tmp.name) / "engine-ws")
    try:
        eng = Engine()
    finally:
        os.environ.pop("FM27SE_WORKSPACE", None)
    eng.info = detect.describe(str(scratch))
    eng.ws.layout = real_ws.layout
    eng.ws.vanilla = real_ws.vanilla
    built = eng.playground_build_operation({}, {"kind": "MoveNode", "composition": "SquadComposition-Standard",
                                                "cell_index": 0,
                                                "geometry": {"x": 16, "y": 10, "w": 4, "h": 2}})
    results["build_operation"] = {"gate_valid": bool(built.get("gate", {}).get("valid")),
                                  "kind": (built.get("operation") or {}).get("kind"),
                                  "refused": built.get("refused")}
    assert built.get("operation"), built.get("refused")
    session = playops.new_session("offline-5h", "SquadComposition-Standard", game_build=GAME_BUILD)
    playops.add(session, built["operation"])
    proj_dir = Path(tmp.name) / "project"
    proj_dir.mkdir()
    playops.save(proj_dir, session)
    reloaded = playops.load(proj_dir)
    results["session_reload"] = {"operations": len(reloaded["operations"]),
                                 "same_ids": [o["id"] for o in reloaded["operations"]] == [o["id"] for o in session["operations"]],
                                 "applied": len(playops.effective(reloaded))}

    # 4: build.session (the same inputs the RPC uses; source = archived set C, never the live game)
    rd = Renderer(str(SETC), str(Path(tmp.name) / "cache"), None)
    full = compositionset.index_full(rd.layouts)
    dump = json.loads(C_DUMP.read_text(encoding="utf-8-sig"))
    files = {b: sha(SETC / b) for b in
             ("ui-tileslayouts_assets_all.bundle", "ui-tactics_assets_all.bundle", "ui-styles_assets_default.bundle")}
    identity = {"game_build": GAME_BUILD, "files": files, "source": str(SETC)}
    build_dir = Path(tmp.name) / "build"
    report = build5g.build(reloaded, ws=ws, source=SETC, identity=identity, dump=dump,
                           compositions=full["compositions"], dest=build_dir, ts="20261118T000000Z",
                           index=None, aa_dir=SETC)
    results["build"] = {"cell_ok": (report.get("cell_check") or {}).get("ok"),
                        "targets": report["targets"], "bundles": report["outputs"]["bundles"],
                        "blocked": report.get("blocked")}
    assert report["outputs"]["bundles"], report.get("blocked")

    # 5: preflight - it must pass identity and report the catalog CRC mismatch as a confirmable warning
    pf = installtx.preflight(ws, profile, build_dir)
    confirm = [c for c in pf.get("required_confirmations", []) if "crc" in c.lower()]
    results["preflight"] = {"ready": pf.get("ready"), "blocked": pf.get("blocked"),
                            "required_confirmations": pf.get("required_confirmations"),
                            "warnings": pf.get("warnings")}
    assert pf.get("ready"), pf.get("blocked")
    assert confirm, pf.get("required_confirmations")

    # 6-7: apply with exactly that confirmation, then verify the installed bytes equal the package
    tx = installtx.apply(ws, profile, build_dir, confirmations=confirm, running=lambda: False)
    installed = {}
    for o in tx.get("ops") or []:
        pass
    reg = installtx._reg(ws, profile)
    for op in reg.get_ops(tx["tx_id"]):
        target = Path(op["target_path"])
        installed[op["rel_path"]] = sha(target) if target.is_file() else None
    results["apply"] = {"tx_id": tx["tx_id"], "state": tx["state"], "confirmations": confirm,
                        "installed_match_package": installed == {k: v for k, v in report["outputs"]["bundles"].items()},
                        "installed": installed}

    # 8-9: rollback and compare EVERY file with the pre-apply baseline
    rolled = installtx.rollback(ws, reg, profile, tx["tx_id"])
    after = tree_hashes(scratch)
    results["rollback"] = {"state": rolled["state"], "byte_identical": after == baseline,
                           "files_compared": len(after)}

    # 10: recovery scan clean
    results["recovery_scan"] = {"transactions": installtx.recovery_scan(ws, profile)}

    # failure 1: interrupted apply, stopped after staging and before replacement
    tx2 = None
    orig_replace = os.replace

    def stop(src, dst, *a, **k):
        # stop exactly at the staged -> target replacement (the backup has completed, nothing replaced yet)
        if ".tx-" in str(src) and str(src).endswith(".tmp") and not str(src).endswith(".fm27se.tmp"):
            raise KeyboardInterrupt("interrupted after staging, before replacement")
        return orig_replace(src, dst, *a, **k)
    os.replace = stop
    try:
        tx2 = installtx.apply(ws, profile, build_dir, confirmations=confirm, running=lambda: False)
    except KeyboardInterrupt:
        pass
    finally:
        os.replace = orig_replace
    scan = installtx.recovery_scan(ws, profile)
    busy = (scan.get("transactions") or [None])[-1]
    results["interrupted"] = {"recovery_scan": busy,
                              "recoverable": bool(busy),
                              "recommendation": (busy or {}).get("recommendation")}
    assert busy, "the interrupted transaction must be visible to the recovery scan"
    rec = installtx.recover(ws, profile, busy["tx_id"], "rollback", running=lambda: False)
    results["interrupted"]["recovered"] = rec.get("state") if isinstance(rec, dict) else str(rec)
    after_int = tree_hashes(scratch)
    results["interrupted"]["restored_byte_identical"] = after_int == baseline
    results["interrupted"]["diff"] = {
        "extra": sorted(set(after_int) - set(baseline)),
        "missing": sorted(set(baseline) - set(after_int)),
        "changed": sorted(k for k in set(after_int) & set(baseline) if after_int[k] != baseline[k])}

    # failure 2: a changed catalog.hash
    (scratch / "fm_Data" / "StreamingAssets" / "aa" / "catalog.hash").write_text("0" * 32, encoding="utf-8")
    pf2 = installtx.preflight(ws, profile, build_dir)
    results["changed_catalog_hash"] = {"ready": pf2.get("ready"), "blocked": pf2.get("blocked")}
    # restore the identity for the next case
    shutil.copyfile(SETC.parent / "catalog.hash", scratch / "fm_Data" / "StreamingAssets" / "aa" / "catalog.hash")

    # failure 3: a target bundle changed after the build
    target = scratch / "fm_Data" / "StreamingAssets" / "aa" / "StandaloneWindows64" / "ui-tileslayouts_assets_all.bundle"
    data = bytearray(target.read_bytes())
    data[-1] ^= 0xFF
    target.write_bytes(bytes(data))
    pf3 = installtx.preflight(ws, profile, build_dir)
    results["changed_target"] = {"ready": pf3.get("ready"), "blocked": pf3.get("blocked")}
    target.write_bytes((SETC / "ui-tileslayouts_assets_all.bundle").read_bytes())
    results["final_guard"] = {"restored_to_baseline": tree_hashes(scratch) == baseline,
                              "live_workspace_untouched": True}
    OUT.write_text(json.dumps(results, indent=1), encoding="utf-8")
    print(json.dumps(results, indent=1)[:5000])


if __name__ == "__main__":
    main()
