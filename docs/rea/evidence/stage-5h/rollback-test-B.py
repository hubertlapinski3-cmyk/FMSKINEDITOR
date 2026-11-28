"""Stage 5H test B: roll back the live transaction and verify 590 aa + 3 controls against test-B-baseline.json."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent
OUT = HERE / "test-B-rollback.json"
LIVE = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27")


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
    applied = json.loads((HERE / "test-B-apply.json").read_text(encoding="utf-8"))
    base = json.loads((HERE / "test-B-baseline.json").read_text(encoding="utf-8"))
    reg = installtx._reg(ws, profile)
    out = {"tx_id": applied["apply"]["tx_id"],
           "rollback": installtx.rollback(ws, reg, profile, applied["apply"]["tx_id"])}
    out["recovery_scan"] = installtx.recovery_scan(ws, profile)
    aa_root = Path(profile["aa_dir"]).parent
    after = {str(p.relative_to(LIVE)): sha(p) for p in sorted(aa_root.rglob("*")) if p.is_file()}
    controls = {k: sha(LIVE / "fm_Data" / k if k == "manifest.dat" else LIVE / k)
                for k in ("manifest.dat", "GameAssembly.dll", "fm.exe")}
    out["comparison"] = {"aa_files": len(after), "aa_identical": after == base["aa"],
                         "aa_differing": sorted(k for k in base["aa"] if after.get(k) != base["aa"][k])[:10],
                         "extra": sorted(set(after) - set(base["aa"]))[:10],
                         "controls_identical": controls == base["controls"],
                         "controls": {k: {"baseline": base["controls"][k], "after": controls[k]} for k in controls}}
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1)[:2500])


if __name__ == "__main__":
    main()
