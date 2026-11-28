"""Stage 3E: read-only inventory of the control files and the aa tree. Usage: python inventory.py <out.json> [label]"""
import os, sys, json, hashlib, time
G = r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27"
AA = os.path.join(G, "fm_Data", "StreamingAssets", "aa")
CACHE = r"%USERPROFILE%\AppData\LocalLow\Sports Interactive\Football Manager 27\com.unity.addressables"
CONTROL = {"manifest.dat": os.path.join(G, "fm_Data", "manifest.dat"), "catalog.bin": os.path.join(AA, "catalog.bin"), "catalog.hash": os.path.join(AA, "catalog.hash"),
           "settings.json": os.path.join(AA, "settings.json"), "GameAssembly.dll": os.path.join(G, "GameAssembly.dll"), "fm.exe": os.path.join(G, "fm.exe"),
           "cache -1323679235.bin": os.path.join(CACHE, "-1323679235.bin"), "cache -1323679235.hash": os.path.join(CACHE, "-1323679235.hash"),
           "target bundle": os.path.join(AA, "StandaloneWindows64", "ui-tileslayouts_assets_all.bundle")}
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 22), b""): h.update(c)
    return h.hexdigest()
def rec(p):
    st = os.stat(p); return {"size": st.st_size, "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)), "sha256": sha(p)}
out = {"label": sys.argv[2] if len(sys.argv) > 2 else "", "taken": time.strftime("%Y-%m-%d %H:%M:%S"), "control": {k: dict(path=v, **rec(v)) for k, v in CONTROL.items() if os.path.isfile(v)}, "cache_dir_listing": sorted(os.listdir(CACHE)) if os.path.isdir(CACHE) else None}
inv = {}
for dp, _, fs in os.walk(AA):
    for f in fs:
        p = os.path.join(dp, f); inv[os.path.relpath(p, AA)] = rec(p)
out["aa_files"] = len(inv); out["aa_inventory"] = inv
json.dump(out, open(sys.argv[1], "w"), indent=1)
print(out["label"], "aa files", len(inv)); [print(" ", k, v["sha256"][:16], v["size"]) for k, v in out["control"].items()]
