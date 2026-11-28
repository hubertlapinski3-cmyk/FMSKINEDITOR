"""Stage 5H test A: apply package A to the LIVE installation (owner-approved), verify, and stop before rollback.

Read the baseline, re-run preflight, apply with exactly the catalog_crc_mismatch confirmation, verify the
installed bytes, and write test-A-apply.json (tx id + baseline) for the rollback after the owner's report.
Does NOT roll back and does not launch the game."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent / "test-A-apply.json"
LIVE = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27")
PACKAGE = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\stage5h-packages\A-squad-standard-swap-1440x900")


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
    summary = {"package": str(PACKAGE), "package_sha256": sha(PACKAGE / "package.json"),
               "bundle": sha(PACKAGE / "ui-tileslayouts_assets_all.bundle"),
               "profile": {k: profile.get(k) for k in ("install_id", "game_build", "catalog_sha256",
                                                       "catalog_hash_sha256", "manifest_dat_sha256")}}
    pf = installtx.preflight(ws, profile, PACKAGE)
    summary["preflight"] = {"ready": pf.get("ready"), "blocked": pf.get("blocked"),
                            "required_confirmations": pf.get("required_confirmations"),
                            "warnings": [w.get("code") for w in pf.get("warnings") or []]}
    confirm = pf.get("required_confirmations") or []
    if not pf.get("ready") or confirm != ["catalog_crc_mismatch"]:
        summary["stopped"] = "preflight was not clean with exactly the catalog_crc_mismatch confirmation"
        OUT.write_text(json.dumps(summary, indent=1), encoding="utf-8")
        print(json.dumps(summary, indent=1))
        raise SystemExit(2)
    tx = installtx.apply(ws, profile, PACKAGE, confirmations=confirm, running=lambda: False)
    target = Path(profile["aa_dir"]) / "ui-tileslayouts_assets_all.bundle"
    summary["apply"] = {"tx_id": tx.get("tx_id"), "state": tx.get("state"),
                        "installed_sha256": sha(target) if target.is_file() else None,
                        "installed_matches_package": target.is_file() and sha(target) == summary["bundle"]}
    summary["rollback_pending"] = True
    OUT.write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
