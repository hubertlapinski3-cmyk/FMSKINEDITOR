"""Stage 3B part 2: for every decoded record, compare the catalog crc field with zlib.crc32 of the UNCOMPRESSED bundle content
(all nodes of the bundle's serialized data concatenated, as UnityPy exposes them), plus size, sha256 and cross-set identity.
Read-only. Usage: python validate_records.py <records.json from decode_catalog.py> <out.json>"""
import sys, os, json, zlib, hashlib, time
import UnityPy

R = r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117"
SETS = {"A": "set-A-b3067d45", "B": "set-B-dfa1892e", "C": "set-C-ccf4d25f"}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 22), b""):
            h.update(c)
    return h.hexdigest()


def uncompressed_crc(path):
    env = UnityPy.load(path)
    c, n = 0, 0
    for v in env.file.files.values():
        data = bytes(v.reader.bytes) if hasattr(v, "reader") else bytes(v.bytes)
        c = zlib.crc32(data, c)
        n += len(data)
    return c, n


def main(recs_json, out_json):
    d = json.load(open(recs_json))
    out = {}
    t0 = time.time()
    for k, s in SETS.items():
        if k not in d:
            continue
        base = os.path.join(R, s, "StandaloneWindows64")
        rows = []
        for i, r in enumerate(d[k]["records"]):
            fp = os.path.join(base, r["file"])
            row = {"set": k, "bundle_identifier": r["bundle_name"], "file": r["file"], "catalog_hash": r["hash"],
                   "catalog_crc_field": r["crc_field"], "catalog_size_field": r["size_field"], "record_offset": r["offset"]}
            if os.path.isfile(fp):
                row["file_size"] = os.path.getsize(fp)
                row["size_matches"] = row["file_size"] == r["size_field"]
                row["sha256"] = sha256(fp) if k != "C" or True else None
                crc, n = uncompressed_crc(fp)
                row["uncompressed_bytes"] = n
                row["uncompressed_crc32"] = crc
                row["crc_field_equals_uncompressed_crc32"] = crc == r["crc_field"]
                row["file_crc32"] = None
            else:
                row["file_missing"] = True
            rows.append(row)
            if i % 50 == 0:
                print(k, i, len(d[k]["records"]), round(time.time() - t0), "s", flush=True)
        out[k] = rows
    json.dump(out, open(out_json, "w"), indent=1)
    print("done", round(time.time() - t0), "s")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
