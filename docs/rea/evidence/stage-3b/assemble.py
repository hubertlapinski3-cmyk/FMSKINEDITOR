"""Stage 3B: assemble docs/rea/stage-3b-catalog-records.json and docs/rea/stage-3b-roundtrip-results.json from the script outputs.
Usage: python assemble.py <validated.json> <records.json> <rt.json> <docs/rea dir>"""
import sys, os, json, hashlib, zlib, shutil
import UnityPy

R = r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117"
val, recs, rt, D = (json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), json.load(open(sys.argv[3])), sys.argv[4])


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 22), b""):
            h.update(c)
    return h.hexdigest()


C = {r["file"]: r for r in val["C"]}
Bdir = os.path.join(R, "set-B-dfa1892e", "StandaloneWindows64")
Adir = os.path.join(R, "set-A-b3067d45", "StandaloneWindows64")
Brec = {r["file"]: r for r in val["B"]}
Arec = {r["file"]: r for r in val["A"]}
rows, ident = [], 0
for name, c in sorted(C.items()):
    row = {"bundle_identifier": c["bundle_identifier"], "file": name, "catalog_hash": c["catalog_hash"], "catalog_crc_C": "%08x" % c["catalog_crc_field"],
           "catalog_size_C": c["catalog_size_field"], "file_size_C": c["file_size"], "sha256_C": c["sha256"],
           "uncompressed_crc32_C": "%08x" % c["uncompressed_crc32"], "crc_field_equals_uncompressed_crc32": c["crc_field_equals_uncompressed_crc32"]}
    bp = os.path.join(Bdir, name)
    if os.path.isfile(bp):
        same = os.path.getsize(bp) == c["file_size"] and sha(bp) == c["sha256"]
        row["present_in_B"] = True; row["byte_identical_B_C"] = same; ident += same
        row["B_has_options_record"] = name in Brec
        row["catalog_crc_B"] = ("%08x" % Brec[name]["catalog_crc_field"]) if name in Brec else None
    else:
        row["present_in_B"] = False
    rows.append(row)
focus = ["ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle", "ui-visualtreeassets_assets_globalvisualtreeassetpreload.bundle", "ui-styles_assets_default.bundle"]
spec = []
for n in focus:
    e = {"file": n, "C": {k: C[n][k] for k in ("catalog_crc_field", "catalog_size_field", "file_size", "sha256", "uncompressed_crc32", "crc_field_equals_uncompressed_crc32")}}
    e["B"] = ({k: Brec[n][k] for k in ("catalog_crc_field", "catalog_size_field", "file_size", "sha256", "uncompressed_crc32")} if n in Brec
              else {"options_record": None, "note": "no hash/crc/size record in the set-B catalog for this bundle (its location's data pointer is 0xffffffff, inspected directly for ui-styles_assets_default)"})
    e["A"] = ({k: Arec[n][k] for k in ("catalog_crc_field", "catalog_size_field", "file_size", "sha256", "uncompressed_crc32")} if n in Arec else {"options_record": None})
    e["byte_identical_B_C"] = (sha(os.path.join(Bdir, n)) == C[n]["sha256"]) if os.path.isfile(os.path.join(Bdir, n)) else None
    spec.append(e)
out = {
    "stage": "3B", "tool": "docs/rea/evidence/stage-3b/decode_catalog.py + validate_records.py",
    "format": {"header": {"magic": "0x0de38942 (bytes 42 89 e3 0d)", "version_u32_at_4": 2, "byte_order": "little-endian", "evidence": "all three catalogs start 42 89 e3 0d 02 00 00 00"},
               "strings": "u32 length at (pointer - 4), characters at pointer; pointers are absolute file offsets (verified: hash, bundle name and internal id strings of every decoded record)",
               "bundle_record_fields": [
                   {"offset": "+0x00", "type": "u32 ptr", "name": "hashId", "meaning": "points at a 16-byte Hash128, all zero (533/534 C, 5/5 A and B): no bundle hash is stored", "status": "verified against Addressables 2.7.0 source struct SerializedData and the files"},
                   {"offset": "+0x04", "type": "u32 ptr", "name": "bundleNameId", "meaning": "string (32 lowercase hex chars, length-prefixed); the options' BundleName (hash-named, split on '_' by the writer if it contains underscores). Earlier labelled 'hash' in this stage's decoder; it is the bundle name", "status": "verified"},
                   {"offset": "+0x08", "type": "u32", "name": "crc", "meaning": "CRC-32 (zlib/IEEE) of the UNCOMPRESSED bundle content (all serialized-data nodes concatenated); 0 in the 5 A/B records", "status": "verified: equal in 534/534 set-C records"},
                   {"offset": "+0x0c", "type": "u32", "name": "bundleSize", "meaning": "bundle file size in bytes", "status": "verified: 534/534 (C), 5/5 (A, B)"},
                   {"offset": "+0x10", "type": "u32 ptr", "name": "commonId", "meaning": "points at Common {i16 timeout, u8 redirectLimit, u8 retryCount, i32 flags}: C values (0,32,0,flags 0) for 533 records and flags 4 (useCrcForCachedBundle) for 1; useUnityWebRequestForLocalBundles (flag 8) is 0 everywhere; B (0,32,0,0) for 5/5", "status": "verified"},
                   {"offset": "+0x14", "type": "u32 ptr", "meaning": "following location/provider data (constant 0x39162 in C); not part of the options struct per the 2.7.0 source", "status": "unresolved"},
                   {"offset": "+0x18", "type": "u32", "meaning": "equals the record's own offset (self reference); structural anchor", "status": "verified"},
                   {"offset": "+0x1c", "type": "u32 ptr", "meaning": "location primary key: bundle name string ui-..._<hash>.bundle", "status": "verified"},
                   {"offset": "+0x20", "type": "u32 ptr", "meaning": "location internal id {UnityEngine.AddressableAssets.Addressables.RuntimePath}\\StandaloneWindows64\\<file>.bundle", "status": "verified"},
                   {"offset": "+0x24..", "type": "u32[]", "meaning": "provider pointer (0x40038ef1 in C), -1, 0, ...: remaining location fields", "status": "not decoded"}],
               "source_evidence": "Addressables 2.7.0 package (download.packages.unity.com tarball, extracted read-only under reference-tools/addressables-2.7.0-dl): Runtime/ResourceLocators/ContentCatalogData.cs AssetBundleRequestOptionsSerializationAdapter.SerializedData {hashId, bundleNameId, crc, bundleSize, commonId}; Runtime/ResourceManager/ResourceProviders/AssetBundleProvider.cs lines 647/651 AssetBundle.LoadFromFile(Async)(path, m_Options == null ? 0 : m_Options.Crc) on the local path (LoadType.Local when UseUnityWebRequestForLocalBundles is false). Caveat: FM embeds the package (apps/game/FM Unity/Packages/com.unity.addressables per Player.log), so this is stock 2.7.0 behaviour, not proof of FM's build.",
               "game_class_evidence": "docs/rea/evidence/fm27-set-c-il2cpp-20261117.json: AssetBundleRequestOptions has fields m_Hash, m_Crc, m_Timeout, m_ChunkedTransfer, m_RedirectLimit, m_RetryCount, m_BundleName, m_AssetLoadMode, m_BundleSize, m_UseCrcForCachedBundles, m_UseUWRForLocalBundles, m_ClearOtherCachedVersionsWhenLoaded; properties Crc, UseCrcForCachedBundle; AssetBundle.LoadFromFileAsync is present in the game's metadata",
               "not_decoded": "top-level header pointers (bytes 8..), key/location tables; no catalog-wide checksum field was identified"},
    "catalogs": {k: {"sha256": recs[k]["catalog_sha256"], "size": recs[k]["catalog_size"], "bundle_files_in_set": recs[k]["bundle_files"], "decoded_bundle_records": len(recs[k]["records"]),
                     "records_with_crc_zero": sum(1 for r in recs[k]["records"] if r["crc_field"] == 0), "records_with_crc_nonzero": sum(1 for r in recs[k]["records"] if r["crc_field"] != 0),
                     "records_size_equals_file_size": sum(1 for r in val[k] if r.get("size_matches")),
                     "records_crc_equals_uncompressed_crc32": sum(1 for r in val[k] if r.get("crc_field_equals_uncompressed_crc32"))} for k in recs},
    "set_c_files_byte_identical_to_set_b": ident,
    "focus_bundles": spec,
    "set_a_records": [{k: r[k] for k in ("file", "catalog_crc_field", "catalog_size_field", "file_size", "sha256", "uncompressed_crc32")} for r in val["A"]],
    "set_b_records": [{k: r[k] for k in ("file", "catalog_crc_field", "catalog_size_field", "file_size", "sha256", "uncompressed_crc32")} for r in val["B"]],
    "set_c_records": rows}
json.dump(out, open(os.path.join(D, "stage-3b-catalog-records.json"), "w"), indent=1)

# round-trip results (+ catalog crc of the source bundles vs the output's uncompressed crc)
for k, name in (("composition", "ui-tileslayouts_assets_all.bundle"), ("texture", "ui-prematch-backgrounds_assets_common.bundle")):
    c = C[name]
    rt[k]["catalog_crc_C"] = "%08x" % c["catalog_crc_field"]
    rt[k]["source_uncompressed_crc_equals_catalog"] = ("%08x" % c["catalog_crc_field"]) == rt[k]["uncompressed_crc32"][0]
    rt[k]["output_uncompressed_crc_equals_catalog"] = ("%08x" % c["catalog_crc_field"]) == rt[k]["uncompressed_crc32"][1]
json.dump(rt, open(os.path.join(D, "stage-3b-roundtrip-results.json"), "w"), indent=1, default=str)
print("ok", ident)
