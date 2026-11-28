"""Validate atlas/index.json against its schema (docs/ATLAS-CONTRACT.md) and report the total sheet count.

  python tools/check_atlas.py [--index atlas/index.json] [--rebuild]

Without --rebuild: validates and prints a report that depends only on the file (so two runs print identical bytes).
With --rebuild: also builds the index twice from the same inputs into a scratch folder and compares the two files byte for byte after replacing the
`generated_at` value, then compares the committed file to a rebuild the same way. Exit 0 when valid (and identical); 1 otherwise."""
import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from skin_editor import atlas, config  # noqa: E402

GEN = re.compile(rb'"generated_at":"[^"]*"')


def strip(b):
    return GEN.sub(b'"generated_at":""', b)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--index", default=str(ROOT / "atlas" / "index.json"))
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--workspace", default=str(config.default_workspace()))
    a = ap.parse_args()
    raw = Path(a.index).read_bytes()
    idx = json.loads(raw)
    bad = atlas.validate_index(idx)
    m = idx["meta"]
    print("file: %s" % Path(a.index).name)
    print("sha256: %s" % hashlib.sha256(raw).hexdigest())
    print("schema: %s  valid: %s" % (m.get("schema"), "yes" if not bad else "NO"))
    print("total sheet count: %d (sheets list %d)  inline sheets (separate population): %s" % (m["sheet_count"], len(idx["sheets"]), m.get("inline_sheet_count")))
    for k, v in sorted(m["counts"].items()):
        print("count %s: %d" % (k, v))
    print("crlf bytes: %d" % raw.count(b"\r"))
    for b in bad:
        print("PROBLEM:", b)
    rc = 1 if bad or raw.count(b"\r") else 0
    if a.rebuild:
        import build_atlas
        aa = json.loads((Path(a.workspace) / "config.json").read_text(encoding="utf-8"))["aa_dir"]
        im = ROOT / "docs" / "image-map.json"
        outs = [atlas.dumps(build_atlas.build(a.workspace, aa, im, "x%d" % i)).encode("utf-8") for i in (1, 2)]
        same = strip(outs[0]) == strip(outs[1])
        print("rebuild twice, byte-identical modulo generated_at: %s" % ("yes" if same else "NO"))
        same_committed = strip(raw) == strip(outs[0])
        print("this file equals a rebuild, modulo generated_at: %s" % ("yes" if same_committed else "NO"))
        rc = rc or (0 if same and same_committed else 1)
        return rc
    return rc


if __name__ == "__main__":
    sys.exit(main())
