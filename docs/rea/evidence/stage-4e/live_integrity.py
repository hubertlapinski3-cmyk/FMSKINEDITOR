"""Stage 4E manual check: the catalog reader, the manifest.dat lookup and the integrity statuses on the LIVE
installation. READ ONLY on the game (every write goes to the scratch workspace). The game is never launched, nothing
is installed, no catalog or manifest.dat byte is changed (verified by hashes taken before and after). Usage:
python live_integrity.py <scratch workspace>"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor")
from skin_editor import bundles, catalog, config, fmmanifest, gameinstall, inventory, registry

GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27"
AA = Path(GAME) / "fm_Data" / "StreamingAssets" / "aa"
CAT = AA / "catalog.bin"
MAN = Path(GAME) / "fm_Data" / "manifest.dat"
TILES = "ui-tileslayouts_assets_all.bundle"

h0 = (bundles.sha256(CAT), bundles.sha256(MAN), bundles.sha256(AA / "StandaloneWindows64" / TILES))
out = {}
ws = config.Workspace(sys.argv[1])
prof = gameinstall.save(ws, gameinstall.describe_install(GAME, "installed", "27.1.0.2505117"))
reg = registry.Registry.for_install(ws, prof["install_id"])
t = time.time()
last = [0]


def prog(m, f):
    if time.time() - last[0] > 20:
        last[0] = time.time()
        print("  %.0f%% %s" % (f * 100, m), flush=True)


scan = inventory.scan(reg, prof["aa_roots"], progress=prog)
out["scan"] = scan

t = time.time()
ann = catalog.annotate(reg, prof["aa_roots"], prof, progress=prog)
out["annotate"] = ann
out["annotate_seconds"] = round(time.time() - t, 1)

idx = catalog.read(CAT)
tiles_rec = next(r for r in idx["records"] if r["file"] == TILES)
out["catalog_reference"] = {
    "sha256": idx["sha256"], "size": idx["size"], "status": idx["status"], "records": len(idx["records"]),
    "rejected_anchor_hits": idx["rejected"], "header": idx["header"],
    "tiles_record": {k: tiles_rec[k] for k in ("offset", "file", "crc_hex", "size", "bundle_name32", "primary_key")}}
man = fmmanifest.read(MAN)
out["manifest_reference"] = {"sha256": man["sha256"], "size": man["size"], "status": man["status"], "note": man["note"]}
look = fmmanifest.lookup(man["data"], (AA / "StandaloneWindows64" / TILES).read_bytes())
out["manifest_tiles_lookup"] = look

out["integrity_bundle"] = catalog.integrity_bundle(reg, TILES, prof, prof["aa_roots"])

h1 = (bundles.sha256(CAT), bundles.sha256(MAN), bundles.sha256(AA / "StandaloneWindows64" / TILES))
out["game_files_unchanged"] = {"catalog_bin": h0[0] == h1[0], "manifest_dat": h0[1] == h1[1], "tiles_bundle": h0[2] == h1[2],
                               "tiles_sha256": h1[2]}
print(json.dumps(out, indent=1, default=str))
