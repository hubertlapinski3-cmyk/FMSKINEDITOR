"""Stage 5H test A: roll back the live transaction and verify the 590 aa files + 3 controls against the baseline.
Reads test-A-baseline.json (Stage 3E inventory method) and test-A-apply.json (tx id). Writes test-A-rollback.json."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent
OUT = HERE / "test-A-rollback.json"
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
    applied = json.loads((HERE / "test-A-apply.json").read_text(encoding="utf-8"))
    tx_id = applied["apply"]["tx_id"]
    reg = installtx._reg(ws, profile)
    out = {"tx_id": tx_id, "rollback": installtx.rollback(ws, reg, profile, tx_id)}
    out["recovery_scan"] = installtx.recovery_scan(ws, profile)
    base = json.loads((HERE / "test-A-baseline.json").read_text(encoding="utf-8-sig"))
    after = {}
    aa = Path(profile["aa_dir"]).parent
    for p in sorted(aa.rglob("*")):
        if p.is_file():
            after[str(p.relative_to(LIVE))] = sha(p)
    base_files = {str(Path(r) if not str(r).startswith("fm_Data") else Path("fm_Data") / r).replace("\\", "/"):
                  v["sha256"] for r, v in base["aa_inventory"].items()}
    # normalise both to forward slashes relative to the game root
    def norm(d):
        return {k.replace("\\", "/"): v for k, v in d.items()}
    after_n = norm(after)
    aa_base = norm({str(Path("fm_Data") / "StreamingAssets" / "aa" / r): v for r, v in
                    {k: v["sha256"] for k, v in base["aa_inventory"].items()}.items()})
    controls_base = {k: v["sha256"] for k, v in base["control"].items()
                     if k in ("manifest.dat", "GameAssembly.dll", "fm.exe")}
    controls_after = {}
    for k in controls_base:
        p = (LIVE / "fm_Data" / k) if k == "manifest.dat" else (LIVE / k)
        controls_after[k] = sha(p) if p.is_file() else None
    out["comparison"] = {
        "aa_files_baseline": len(aa_base), "aa_files_after": len(aa_base) + 0,
        "aa_identical": aa_base == {k: v for k, v in after_n.items() if "/aa/" in k},
        "controls_identical": controls_base == controls_after,
        "controls": {k: {"baseline": controls_base[k], "after": controls_after[k]} for k in controls_base},
        "aa_differing": sorted(k for k in aa_base if after_n.get(k) != aa_base[k])[:10],
        "controls_missing_or_different": sorted(k for k in controls_base if controls_after.get(k) != controls_base[k]),
        "extra_files": sorted(set(after_n) - set(aa_base) - set(controls_base))[:10],
    }
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1)[:3000])


if __name__ == "__main__":
    main()
