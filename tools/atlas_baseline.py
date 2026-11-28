"""Record the test 8 baseline (or the end state): saves folder listing with sha256 of every file (.fm and config.xml separately counted), verify-stock, the FM27Inspector
DLL and config hashes against the contract. Writes JSON; never writes into the saves folder.   python tools/atlas_baseline.py LABEL OUT.json"""
import hashlib, json, subprocess, sys, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from skin_editor import config  # noqa: E402
SAVES = Path(r"%USERPROFILE%\Documents\Sports Interactive\Football Manager 27\games")
GAME = Path(config.load()["game_dir"]) / "BepInEx"                # the configured game folder
def sha(p):
    if not Path(p).is_file():
        return "absent (file not found)"
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()
files = {p.name: {"sha256": sha(p), "bytes": p.stat().st_size, "mtime_utc": datetime.datetime.fromtimestamp(p.stat().st_mtime, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
         for p in sorted(SAVES.iterdir()) if p.is_file()}
vs = subprocess.run([sys.executable, "-m", "skin_editor", "verify-stock"], capture_output=True, text=True, cwd=Path(__file__).resolve().parent.parent)
out = {"label": sys.argv[1], "at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "saves_folder": str(SAVES) + "\\",
       "fm_file_count": sum(1 for n in files if n.endswith(".fm")), "other_file_count": sum(1 for n in files if not n.endswith(".fm")), "files": files,
       "verify_stock": vs.stdout.strip().splitlines()[-1] if vs.stdout.strip() else vs.stderr.strip()[-200:],
       "inspector_dll_sha256": sha(GAME / "plugins" / "FM27Inspector" / "FM27Inspector.dll"), "inspector_cfg_sha256": sha(GAME / "config" / "app.hubert.fm27inspector.cfg")}
Path(sys.argv[2]).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
print(json.dumps({k: v for k, v in out.items() if k != "files"}, indent=1))
