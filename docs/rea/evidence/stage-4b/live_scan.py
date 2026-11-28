"""Stage 4B manual check: inventory the live installation READ ONLY into a scratch workspace and report. Usage: python live_scan.py <scratch workspace> [verify]"""
import sys, time, json
sys.path.insert(0, r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor")
from skin_editor import config, gameinstall, registry, inventory
G = r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27"
ws = config.Workspace(sys.argv[1])
prof = gameinstall.save(ws, gameinstall.describe_install(G, "installed", "27.1.0.2505117"))
print(json.dumps({k: prof[k] for k in ("install_id", "game_build", "steam_build_id", "unity_version", "unity_build_guid", "addressables_version", "catalog_sha256", "catalog_hash", "manifest_dat_sha256")}, indent=1))
reg = registry.Registry.for_install(ws, prof["install_id"])
t = time.time(); last = [0]
def prog(m, f):
    if time.time() - last[0] > 20: last[0] = time.time(); print("  %.0f%% %s" % (f * 100, m), flush=True)
s = inventory.scan(reg, prof["aa_roots"], verify=(len(sys.argv) > 2), progress=prog)
print("scan", json.dumps(s)); print("summary", json.dumps(reg.summary()["states"]), "assets", reg.summary()["assets"], "seconds", round(time.time() - t, 1))
