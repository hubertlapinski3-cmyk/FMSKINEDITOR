"""Stage 5H test B: apply package B to the LIVE installation (approved), verify, stop before rollback.
Records the pre-apply 590-file inventory + controls for the later verification."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent
OUT = HERE / "test-B-apply.json"
BASELINE = HERE / "test-B-baseline.json"
LIVE = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27")
PACKAGE = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\stage5h-packages\B-tactics-base-container")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    from skin_editor import config, gameinstall, installtx
    cfg = config.load()
    ws = config.workspace(cfg)
    profile = gameinstall.describe_install(str(LIVE), "installed", "27.1.0.2505117")
    aa = Path(profile["aa_dir"]).parent
    baseline = {str(p.relative_to(LIVE)): sha(p) for p in sorted(aa.rglob("*")) if p.is_file()}
    controls = {k: sha(LIVE / "fm_Data" / k if k == "manifest.dat" else LIVE / k)
                for k in ("manifest.dat", "GameAssembly.dll", "fm.exe")}
    BASELINE.write_text(json.dumps({"aa": baseline, "controls": controls}, indent=1), encoding="utf-8")
    pf = installtx.preflight(ws, profile, PACKAGE)
    summary = {"package": str(PACKAGE), "package_sha256": sha(PACKAGE / "package.json"),
               "bundle_sha256": sha(PACKAGE / "ui-styles_assets_default.bundle"),
               "preflight": {"ready": pf.get("ready"), "blocked": pf.get("blocked"),
                             "required_confirmations": pf.get("required_confirmations"),
                             "warnings": [w["code"] for w in pf.get("warnings") or []]},
               "inventory": {"aa_files": len(baseline), "controls": controls}}
    conf = pf.get("required_confirmations") or []
    if not pf.get("ready") or sorted(conf) != ["catalog_crc_mismatch", "manifest_mismatch"]:
        summary["stopped"] = "preflight not clean with exactly both confirmations"
        OUT.write_text(json.dumps(summary, indent=1), encoding="utf-8")
        print(json.dumps(summary, indent=1))
        raise SystemExit(2)
    tx = installtx.apply(ws, profile, PACKAGE, confirmations=conf, running=lambda: False)
    target = Path(profile["aa_dir"]) / "ui-styles_assets_default.bundle"
    summary["apply"] = {"tx_id": tx["tx_id"], "state": tx["state"],
                        "installed_sha256": sha(target),
                        "installed_matches_package": sha(target) == summary["bundle_sha256"]}
    summary["rollback_pending"] = True
    OUT.write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
