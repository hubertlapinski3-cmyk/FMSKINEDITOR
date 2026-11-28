"""Stage 3C: offline patch of a COPY of the set-C catalog.bin: CRC field of one record (+0x08) -> new CRC. Reuses the Stage 3B decoder.
Never writes outside the scratch dir. Usage: python patch_catalog.py <scratch dir> <results.json>"""
import sys, os, json, hashlib, zlib, struct, importlib.util
import UnityPy

FM = r"%USERPROFILE%\Documents\FMSKINSTUDIO"
S3B = FM + r"\skin-editor\docs\rea\evidence\stage-3b"
spec = importlib.util.spec_from_file_location("decode_catalog", S3B + r"\decode_catalog.py")
dc = importlib.util.module_from_spec(spec); spec.loader.exec_module(dc)

SETC = FM + r"\bundle-sets-20261117\set-C-ccf4d25f"
NAME = "ui-tileslayouts_assets_all.bundle"
SRC_BUNDLE = SETC + r"\StandaloneWindows64\\" + NAME
MOD_BUNDLE = FM + r"\stage3b-test-bundles\composition\\" + NAME
EXPECT = {"catalog": "7e83abcb289a0401504faf6a6f7dbe092c6663670155962a4576bcc1101ab12d",
          "src": "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6",
          "mod": "ec4876b29de9f1a6b33ef19f5901c3d07a6552687233e557c286b80559478b31",
          "src_crc": 0x3949995c, "mod_crc": 0x71f3eb63}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 22), b""):
            h.update(c)
    return h.hexdigest()


def ucrc(p):
    c = 0
    for v in UnityPy.load(p).file.files.values():
        c = zlib.crc32(bytes(v.reader.bytes) if hasattr(v, "reader") else bytes(v.bytes), c)
    return c


def main(scratch, out_json):
    os.makedirs(scratch, exist_ok=True)
    R = {"stage": "3C", "game_files_modified": False, "game_launched": False, "catalog_hash_modified": False}
    cat_path = SETC + r"\catalog.bin"
    # Phase 1/2: identities and independent CRCs
    got = {"catalog": sha(cat_path), "src": sha(SRC_BUNDLE), "mod": sha(MOD_BUNDLE)}
    for k in got:
        if got[k] != EXPECT[k]:
            R["stopped"] = "hash mismatch for %s: %s != %s" % (k, got[k], EXPECT[k]); json.dump(R, open(out_json, "w"), indent=1); print(R["stopped"]); return
    crc_src, crc_mod = ucrc(SRC_BUNDLE), ucrc(MOD_BUNDLE)
    assert crc_src == EXPECT["src_crc"] and crc_mod == EXPECT["mod_crc"], (hex(crc_src), hex(crc_mod))
    R["inputs"] = {"original_catalog": {"path": cat_path, "size": os.path.getsize(cat_path), "sha256": got["catalog"]},
                   "original_bundle": {"path": SRC_BUNDLE, "size": os.path.getsize(SRC_BUNDLE), "sha256": got["src"]},
                   "modified_bundle": {"path": MOD_BUNDLE, "size": os.path.getsize(MOD_BUNDLE), "sha256": got["mod"]},
                   "recomputed_uncompressed_crc32": {"original": "%08x" % crc_src, "modified": "%08x" % crc_mod},
                   "crc_method": "zlib.crc32 over the concatenation of all nodes of the bundle's serialized data (UnityPy env.file.files order), as in Stage 3B"}
    # Phase 3
    orig = open(cat_path, "rb").read()
    recs = dc.decode(orig)
    target = [r for r in recs if r["file"] == NAME]
    assert len(target) == 1, len(target)
    t = target[0]
    assert t["crc_field"] == crc_src and t["size_field"] == os.path.getsize(SRC_BUNDLE)
    off = t["offset"] + 8
    patched = bytearray(orig)
    assert bytes(patched[off:off + 4]) == struct.pack("<I", crc_src)
    patched[off:off + 4] = struct.pack("<I", crc_mod)
    pp = os.path.join(scratch, "catalog.bin")
    open(pp, "wb").write(bytes(patched))
    # Phase 4
    new = open(pp, "rb").read()
    diff = [i for i in range(len(orig)) if orig[i] != new[i]]
    precs = dc.decode(new)
    chk = {}
    chk["sizes_equal"] = len(orig) == len(new)
    chk["header_unchanged"] = orig[:8] == new[:8] and orig[:8].hex() == "4289e30d02000000"
    chk["record_count"] = [len(recs), len(precs)]
    chk["all_534_records_found_in_patched"] = len(recs) == len(precs) == 534
    chk["record_offsets_identical"] = [r["offset"] for r in recs] == [r["offset"] for r in precs]
    ne = []
    for a, b in zip(recs, precs):
        d = [k for k in a if a[k] != b[k]]
        if d:
            ne.append((a["file"], d))
    chk["records_with_any_field_difference"] = ne
    chk["only_target_crc_field_differs"] = ne == [(NAME, ["crc_field"])]
    chk["target_size_unchanged"] = precs[[r["file"] for r in precs].index(NAME)]["size_field"] == t["size_field"]
    chk["other_533_crc_unchanged"] = sum(1 for a, b in zip(recs, precs) if a["file"] != NAME and a["crc_field"] == b["crc_field"])
    chk["changed_byte_offsets"] = diff
    chk["expected_offsets"] = [off, off + 1, off + 2, off + 3]
    chk["exactly_four_bytes_changed_at_expected_offsets"] = diff == [off, off + 1, off + 2, off + 3]
    chk["every_other_byte_identical"] = len(diff) == 4 and all(orig[i] == new[i] for i in range(len(orig)) if i not in set(diff))
    chk["original_catalog_unchanged_after_run"] = sha(cat_path) == EXPECT["catalog"]
    chk["decode_errors"] = None
    # CRC of all 534 patched fields still equals the bundle CRC except the target which equals the modified bundle CRC
    chk["target_crc_field_in_patched"] = "%08x" % precs[[r["file"] for r in precs].index(NAME)]["crc_field"]
    R["patch"] = {"scratch_dir": scratch, "patched_catalog": {"path": pp, "size": len(new), "sha256": hashlib.sha256(new).hexdigest()},
                  "record": {"bundle_identifier": t["bundle_name"], "file": NAME, "record_offset": t["offset"], "crc_field_offset": off,
                             "before": {"crc": "%08x" % t["crc_field"], "bytes_le": orig[off:off + 4].hex(" "), "size": t["size_field"]},
                             "after": {"crc": "%08x" % crc_mod, "bytes_le": new[off:off + 4].hex(" "), "size": t["size_field"]}},
                  "validation": chk}
    R["validation_passed"] = all([chk["sizes_equal"], chk["header_unchanged"], chk["all_534_records_found_in_patched"], chk["record_offsets_identical"],
                                  chk["only_target_crc_field_differs"], chk["target_size_unchanged"], chk["other_533_crc_unchanged"] == 533,
                                  chk["exactly_four_bytes_changed_at_expected_offsets"], chk["every_other_byte_identical"], chk["original_catalog_unchanged_after_run"]])
    # Phase 5 (read only)
    hp = SETC + r"\catalog.hash"
    hb = open(hp, "rb").read()
    H = {"set_c_catalog_hash_file": {"path": hp, "size": len(hb), "bytes": hb.decode("ascii", "replace"), "sha256": hashlib.sha256(hb).hexdigest()}}
    cands = {}
    for label, data in (("catalog.bin", orig), ("catalog.bin[8:]", orig[8:]), ("patched catalog.bin", new)):
        for alg in ("md5", "sha1", "sha256"):
            d = hashlib.new(alg, data).hexdigest()
            cands["%s %s" % (alg, label)] = d
    want = hb.decode().strip()
    H["candidate_digests_matching_hash_file"] = [k for k, v in cands.items() if v[:32] == want or v[-32:] == want]
    H["md5_of_catalog_bin"] = cands["md5 catalog.bin"]
    pairs = {}
    for k, s in (("A", "set-A-b3067d45"), ("B", "set-B-dfa1892e"), ("C", "set-C-ccf4d25f")):
        cb = open(FM + "\\bundle-sets-20261117\\" + s + "\\catalog.bin", "rb").read()
        hh = open(FM + "\\bundle-sets-20261117\\" + s + "\\catalog.hash", "rb").read()
        pairs[k] = {"catalog_size": len(cb), "catalog_md5": hashlib.md5(cb).hexdigest(), "catalog_sha1": hashlib.sha1(cb).hexdigest(), "hash_file": hh.decode("ascii", "replace"),
                    "hash_len": len(hh), "hash_equals_md5_or_sha1_prefix_of_catalog": hh.decode().strip() in (hashlib.md5(cb).hexdigest(), hashlib.sha1(cb).hexdigest()[:32])}
    H["pairs"] = pairs
    st = json.load(open(r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27\fm_Data\StreamingAssets\aa\settings.json"))
    H["live_settings_json_catalog_location_dependencies"] = st["m_CatalogLocations"][0]["m_Dependencies"]
    H["live_settings_json_DisableCatalogUpdateOnStart"] = st["m_DisableCatalogUpdateOnStart"]
    R["catalog_hash"] = H
    json.dump(R, open(out_json, "w"), indent=1)
    print("validation_passed", R["validation_passed"], "diff", diff, "target", t["offset"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
