"""Z2 (offline): find the profile tab menu texts in archived stock set C (all ui-* bundles). Read-only.

    python tools/fm_find_menu_texts.py <out-dir>

For every object of every ui-* bundle, searches the raw object bytes for each needle (UTF-8 and UTF-16LE) and
records bundle, object type, name and path id. Writes hits.json into <out-dir> (keep it outside the repository).
"""
import json
import sys
from pathlib import Path

import UnityPy

SET_C = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-C-ccf4d25f\StandaloneWindows64")
NEEDLES = ["Eligibility", "Contract Offer", "Transfer Status", "Progress Report", "Coach Report", "Milestones", "Playing Time"]


def raw_name(raw):
    """MonoBehaviour layout: m_GameObject(12) m_Enabled(4, padded) m_Script(12) then the m_Name string; o.read() can crash natively."""
    import struct
    try:
        n = struct.unpack_from("<i", raw, 28)[0]
        return raw[32:32 + n].decode("utf-8") if 0 < n < 200 else None
    except Exception:
        return None


def scan_one(b):
    """Scan one bundle; run in its own process because UnityPy can crash natively on some bundles."""
    needles = {n: (n.encode("utf-8"), n.encode("utf-16-le")) for n in NEEDLES}
    hits = []
    if True:
        env = UnityPy.load(str(b))
        for o in env.objects:
            try:
                raw = o.get_raw_data()
            except Exception:
                continue
            for n, (u8, u16) in needles.items():
                if u8 in raw or u16 in raw:
                    name = raw_name(raw)
                    hits.append({"text": n, "bundle": b.name, "type": o.type.name, "name": name, "path_id": o.path_id,
                                 "encoding": "utf-8" if u8 in raw else "utf-16"})
    print(json.dumps(hits))


def main(argv):
    import subprocess
    if argv[1] == "--one":
        scan_one(Path(argv[2]))
        return 0
    out = Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    hits, crashed = [], []
    for b in sorted(SET_C.glob("ui-*.bundle")):
        r = subprocess.run([sys.executable, "-I", __file__, "--one", str(b)], capture_output=True, text=True)
        try:
            hits += json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            crashed.append({"bundle": b.name, "returncode": r.returncode})
    (out / "hits.json").write_text(json.dumps({"hits": hits, "crashed": crashed}, indent=1), encoding="utf-8")
    print("hits:", len(hits), "crashed bundles:", len(crashed), "->", out / "hits.json")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
