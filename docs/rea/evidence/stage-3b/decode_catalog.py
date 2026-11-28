"""Stage 3B: structural decode of Addressables 2.7.0 catalog.bin bundle records (read-only).

Anchors (not file-size byte search): a bundle record starts at X (any byte alignment) when
  u32[X+0x04] points at a length-prefixed (u32 length at ptr-4) 32-char lowercase-hex string (bundleNameId of the AssetBundleRequestOptions; field named 'hash' in the output),
  u32[X+0x18] == X (the location's data pointer refers back to this record),
  u32[X+0x1c] points at a length-prefixed bundle-name string, u32[X+0x20] at a length-prefixed internal id ending in .bundle.
Usage: python decode_catalog.py <out.json>   (reads the archived sets A, B, C, writes the records)
"""
import sys, os, json, struct, hashlib, zlib, re

R = r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117"
SETS = {"A": "set-A-b3067d45", "B": "set-B-dfa1892e", "C": "set-C-ccf4d25f"}
HEX = re.compile(rb"^[0-9a-f]{32}$")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def crc32_file(p):
    c = 0
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            c = zlib.crc32(ch, c)
    return c


def decode(b):
    u = lambda o: struct.unpack_from("<I", b, o)[0]

    def sstr(o):
        if o < 4 or o >= len(b):
            return None
        n = u(o - 4)
        if n > 1000 or o + n > len(b):
            return None
        return b[o:o + n]

    out = []
    # a record needs the self pointer at +0x18: look for every u32 whose value equals its own offset - 0x18, 
    for x in range(8, len(b) - 0x30):
        if u(x + 0x18) != x:
            continue
        h = sstr(u(x + 4))
        if h is None or not HEX.match(h):
            continue
        name, iid = sstr(u(x + 0x1c)), sstr(u(x + 0x20))
        if name is None or iid is None or not iid.endswith(b".bundle"):
            continue
        out.append({"offset": x, "f0": u(x), "hash_ptr": u(x + 4), "hash": h.decode(), "crc_field": u(x + 8), "size_field": u(x + 12),
                    "f4": u(x + 16), "f5": u(x + 20), "self_ptr": u(x + 0x18), "bundle_name": name.decode(), "internal_id": iid.decode(),
                    "file": iid.decode().rsplit("\\", 1)[-1], "tail": [u(x + 0x24 + 4 * k) for k in range(6)]})
    return out


def main(out_json):
    res = {}
    for k, s in SETS.items():
        cp = os.path.join(R, s, "catalog.bin")
        if not os.path.exists(cp):
            continue
        b = open(cp, "rb").read()
        d = os.path.join(R, s, "StandaloneWindows64")
        recs = decode(b)
        files = set(os.listdir(d))
        for r in recs:
            fp = os.path.join(d, r["file"])
            r["file_exists"] = r["file"] in files
            if r["file_exists"]:
                r["actual_size"] = os.path.getsize(fp)
                r["size_matches"] = r["actual_size"] == r["size_field"]
        res[k] = {"catalog_sha256": hashlib.sha256(b).hexdigest(), "catalog_size": len(b), "header": b[:8].hex(), "records": recs,
                  "bundle_files": len(files)}
        print(k, "records", len(recs), "files", len(files), "size matches", sum(1 for r in recs if r.get("size_matches")),
              "crc zero", sum(1 for r in recs if r["crc_field"] == 0), "crc nonzero", sum(1 for r in recs if r["crc_field"] != 0))
    json.dump(res, open(out_json, "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
