# Stage 3B - Addressables Catalog Decoding and Additional Bundle Round-Trips

**Baseline:** archived sets A (`b3067d45`), B (`dfa1892e`, the build on which in-place replacement was seen working in Phase 6) and C (`ccf4d25f`, build 27.1.0.2505117). Offline and read-only: no game launch, no install, no `catalog.bin` edit, no change to Studio code, tests or formats. Scripts and raw output: `docs/rea/evidence/stage-3b/`. Data: `stage-3b-catalog-records.json`, `stage-3b-roundtrip-results.json`.

## Summary

- **The 32-bit field is the CRC-32 of the bundle's uncompressed content.** Verified for 534 of 534 bundle records in the set-C catalog (`zlib.crc32` over all serialized-data nodes, concatenated). The Stage 3A check missed it because it hashed a re-saved node; that conclusion is withdrawn (erratum added to the 3A report and JSON).
- **The record layout matches the stock Addressables 2.7.0 source** (`SerializedData {hashId, bundleNameId, crc, bundleSize, commonId}`), which I downloaded and read. What Stage 3A called the "hash" is the options' bundle name; the real Hash128 is all zeros.
- **Stock 2.7.0 passes that CRC to the loader on local loads:** `AssetBundle.LoadFromFileAsync(path, m_Options == null ? 0 : m_Options.Crc)`, and Unity verifies a nonzero CRC. FM embeds the package, so this is documented stock behaviour, not proof for FM's build.
- **Sets A and B hold no CRC for the replaced bundles.** Only 5 bundle records exist there (all CRC 0); every other bundle, including `ui-styles_assets_default`, has no options record (loader uses CRC 0). Set C has a nonzero CRC for all 534. So the Phase 6 replacement worked where nothing could be checked, and it should not be expected to work on 27.1 without more.
- Any edited bundle has a different CRC (Stage 3A output `773c78a3` vs catalog `0f7b8fe4`). **A plain in-place replacement on build 27.1 is therefore expected to fail to load that bundle** unless FM's build differs from stock.
- Both extra round-trips passed integrity checks (composition position, one texture pixel).
- **Recommendation:** do not run a plain in-place replacement trial. See section 10.

## 1. Catalog format and evidence

| Item | Finding | Evidence |
|---|---|---|
| Header | bytes `42 89 e3 0d 02 00 00 00`: magic `0x0de38942`, version 2, little-endian | identical in A, B, C |
| Addressables version | 2.7.0 (`settings.json`). Format decoded **from the files** first, then checked against the 2.7.0 package source | `settings.json`; structural checks below; `ContentCatalogData.cs` |
| Package source | `com.unity.addressables` 2.7.0 tarball from `download.packages.unity.com`, extracted into its own folder (`reference-tools/addressables-2.7.0-dl/x`), `.cs` files read only, nothing executed. FM embeds the package (`apps/game/FM Unity/Packages/com.unity.addressables` in Player.log stack frames), so this is stock behaviour | `Runtime/ResourceLocators/ContentCatalogData.cs` (`AssetBundleRequestOptionsSerializationAdapter`), `Runtime/ResourceManager/ResourceProviders/AssetBundleProvider.cs` |
| Strings | u32 length at `pointer-4`, characters at `pointer`; pointers are absolute file offsets | every decoded string valid |
| Game class | `AssetBundleRequestOptions` has `m_Hash, m_Crc, m_Timeout, m_ChunkedTransfer, m_RedirectLimit, m_RetryCount, m_BundleName, m_AssetLoadMode, m_BundleSize, m_UseCrcForCachedBundles, m_UseUWRForLocalBundles, m_ClearOtherCachedVersionsWhenLoaded`; `get_Crc`, `get_UseCrcForCachedBundle`; `LoadFromFileAsync` present | `docs/rea/evidence/fm27-set-c-il2cpp-20261117.json` (metadata names only, no code read) |
| Not decoded | top-level header pointers after byte 8, key and location tables, a catalog-wide checksum (none identified) | |

No Addressables source existed locally (project and `reference-tools` searched); the 2.7.0 package was downloaded for this stage. The layout below was decoded from the files and then matched to the source's serializer.

## 2. Decoded record structure

A bundle record is found by structure, not by file-size search (`decode_catalog.py`): offset `X` is a record when `u32[X+0x18] == X`, `u32[X+4]` points to a 32-hex string, `u32[X+0x1c]` to a name string and `u32[X+0x20]` to an internal id ending `.bundle`. Any byte alignment.

| Offset | Type | Name in 2.7.0 source | Meaning | Status |
|---|---|---|---|---|
| +0x00 | u32 ptr | `hashId` | points at a 16-byte Hash128, all zero (533/534 C, 5/5 A and B): no bundle hash stored | verified |
| +0x04 | u32 ptr | `bundleNameId` | 32-hex-char bundle name (the earlier "hash"; not md5 of the data) | verified |
| **+0x08** | **u32** | **`crc`** | **CRC-32 of the uncompressed bundle content; 0 = none** | **verified 534/534 (C)** |
| **+0x0c** | **u32** | **`bundleSize`** | **bundle file size** | **verified 534/534 (C), 5/5 (A, B)** |
| +0x10 | u32 ptr | `commonId` | `Common {i16 timeout, u8 redirectLimit, u8 retryCount, i32 flags}`: (0, 32, 0, flags 0) for 533 C records, flags 4 (`useCrcForCachedBundle`) for one; flag 8 (`useUnityWebRequestForLocalBundles`) is 0 in all; B (0, 32, 0, 0) for 5/5 | verified |
| +0x14 | u32 ptr | not in the options struct | following location data (constant `0x39162` in C) | unresolved |
| +0x18 | u32 | | own offset (location data pointer self-reference) | verified, structural anchor |
| +0x1c | u32 ptr | | location primary key: `ui-..._<hash>.bundle` | verified |
| +0x20 | u32 ptr | | internal id `{UnityEngine.AddressableAssets.Addressables.RuntimePath}\StandaloneWindows64\<file>.bundle` | verified |
| +0x24.. | u32[] | | provider pointer (`0x40038ef1` in C), `-1`, `0`, ... | not decoded |

Record counts: A 5, B 5, C 534 (C has 537 files; 3 files without a record). All decoded sizes equal the on-disk size.

## 3. Set A/B/C comparison

| | Records | CRC 0 | CRC nonzero | size = file size | CRC = crc32(uncompressed) |
|---|---|---|---|---|---|
| A | 5 | 5 | 0 | 5 | 0 (field is 0) |
| B | 5 | 5 | 0 | 5 | 0 (field is 0) |
| C | 534 | 0 | 534 | 534 | **534** |

The five A/B records are the `ui-visualtreeassets_assets_{gameworld,global,init,intro,match}visualtreeassetpreload` bundles; none is byte-identical to set C. 283 set-C files are byte-identical to set B; none of them has a B record, so their B CRC is "absent", not "unchanged". Full per-bundle rows (identifier, filename, catalog CRC, size, sha256, uncompressed CRC, identity across sets): `stage-3b-catalog-records.json`.

Bundles of interest:

| Bundle | Set B catalog | Set C catalog | Set C actual crc32(uncompressed) |
|---|---|---|---|
| `ui-visualtreeassets_..._gameworldvisualtreeassetpreload` | record, CRC 0 | CRC `0f7b8fe4` | `0f7b8fe4` |
| `ui-visualtreeassets_..._globalvisualtreeassetpreload` (replaced in Phase 6) | record, CRC 0 | CRC `42969618` | `42969618` |
| `ui-styles_assets_default` (replaced in Phase 6) | **no options record** (location data pointer `0xffffffff`, inspected directly) | CRC `9d526d63` | `9d526d63` |

Phase 6 (Nov 13, project `p6-class-test`, build 27.0.1.2503222, catalog `dfa1892e` = set B per `INGAME-CHECKLIST.md`) is the in-game evidence. Separately, `install-log.jsonl` records a later install (Nov 16, 12:48Z, project "Full") of modified `ui-styles_assets_common/default`, `ui-tactics` and `ui-tileslayouts` bundles; its in-game outcome is not recorded in the documents read here, and the live catalog on that date is not independently recorded (it predates the Nov 17 19:46 catalog file of the update, so set B is the best candidate). **No modified bundle is known to have been installed on a set-C catalog**; there is no enforcement observation either way for build 27.1.

## 4. Interpretation of the 32-bit field

**Identified: CRC-32 (IEEE, `zlib.crc32`) over the uncompressed bundle content**, i.e. all nodes of the bundle's serialized data concatenated (for multi-node bundles such as `ui-styles_assets_default`: the CAB plus its `.resS`). Evidence: exact equality in 534 of 534 records; for single-node bundles the CRC of the node alone also matches, for the two-node bundle only the concatenation does. It is not computed over the compressed file (file CRC `8f29c412` for the gameworld bundle). It is not a cache key (the struct has a separate Hash128, all zero here).

- **Optional or mandatory:** optional. The serializer writes whatever `AssetBundleRequestOptions.Crc` holds; 0 appears in the A/B records, and most A/B bundles have no options record at all. Set C populates it for all 534 bundles.
- **Not the Hash128 / cache key:** the struct's `hashId` is a separate, all-zero 16-byte value here.
- Unity's own definition matches (Unity docs, `AssetBundle.LoadFromFileAsync`, fetched 2026-11-18): "An optional CRC-32 checksum of the uncompressed content. If this is non-zero, then the content will be compared against the checksum before loading it, and give an error if it does not match." Zero skips the check.

## 5. Implications for modified bundles

Separated by source of knowledge.

**Documented, Unity docs:** a nonzero CRC passed to `LoadFromFile*` is verified against the uncompressed content before loading, and a mismatch is an error (fetched 2026-11-18).

**Documented, stock Addressables 2.7.0 source (read for this stage):** the loader's local path is `AssetBundle.LoadFromFile(m_TransformedInternalId, m_Options == null ? 0 : m_Options.Crc)` / `LoadFromFileAsync(...)` (`AssetBundleProvider.cs`, lines 647 and 651). `UseCrcForCachedBundle` only gates the web/cached path (lines 341-346); a null options object gives CRC 0 (this is the set-B situation). **Caveat:** FM embeds the package and could have modified it; the Player.log stack frames show the embedded copy. FM's own build was not inspected.

**Inferred from FM27 files:**
- Any change to a bundle's content changes the CRC. The Stage 3A bundle has `773c78a3`, the Stage 3B composition and texture outputs `71f3eb63` and `7c1dcf20`, none equal to the catalog's value. Every rebuild from this pipeline therefore disagrees with the C catalog.
- With stock behaviour, an in-place replacement that keeps the original catalog is **expected to fail to load that bundle**. FM-specific enforcement is **not observed** (nothing was loaded).
- A bundle can retain the original catalog value only if its content CRC is unchanged, which would be forging a checksum collision. That is an integrity bypass and was not attempted or recommended.
- So a rebuilt bundle requires its catalog record to be updated if the CRC is enforced. That would mean changing 4 bytes per bundle at record offset +0x08 in `catalog.bin` to the new uncompressed CRC (and, if the size matters, +0x0c; the stock loader does not use `BundleSize` for local loads, not verified for FM). Not done. Whether editing the reference value counts as acceptable is an owner decision, not a technical default. Open risks of that route: `catalog.hash` (`ccf4d25f...`) is not md5 of `catalog.bin` (`da7c958c...`), so its derivation and whether the game compares it are unknown; the Studio's tamper check treats any catalog change as a game update; Steam updates will overwrite it; no other integrity field in the catalog was identified, but the header and tables are not decoded.
- Set B's pattern (5 records with CRC 0, rest without records) suggests the builder wrote CRCs only when its CRC setting was on; set C turned it on. This is interpretation.

## 6. Composition round-trip (SquadTileCompositionSet chain)

Tooling: `tiles.validate_ops`, `tiles.apply_ops`, `tiles.check_ops` (existing, unchanged). Source: copy of `ui-tileslayouts_assets_all.bundle` (sha256 `56966660...792e6`, CAB-ee9fb57ee732c9abd565f5c4171f2bad, identical to the archive).

- Object: `SquadComposition-Standard`, PathID -8744014289983900540 (one of the six compositions referenced by `SquadTileCompositionSet`, PathID 2783768945364804139, key 2).
- Property: `m_gridComponents[0]` (cell `Training`) `m_location.y`: **4 -> 5** (x 12, width 4, height 2 unchanged). Breakpoint selection and runtime fields untouched. This cell then overlaps `Atmosphere` at y 6; it is a data experiment, not a usable layout.
- Output sha256 `ec4876b2...78b31`, 941,549 bytes (source 933,527; not byte-identical).
- Results: reopened, first difference `/m_gridComponents[0]/m_location/y` only (applying that one change to the source tree reproduces the output tree); 4,198 objects both sides; only the target's raw bytes differ; the `SquadTileCompositionSet` object is byte-equal; `AssetBundle` object (4,197 container entries, dependencies), CAB name, externals identical; 41,079 PPtrs equal, 0 mismatches; 0 deserialisation errors; `tiles.check_ops` returned no failures. Header flags unchanged.

## 7. Texture/sprite round-trip

Tooling: `images.check_swap`, `images.apply_swaps` (existing). Source: copy of `ui-prematch-backgrounds_assets_common.bundle` (sha256 `9b4586d5...cbe2e`, CAB-1ad33c2c3c80a92cfe10bba56e4737b7, identical to the archive). The SquadScreen chain has no image or font handles (Stage 2D), so this texture is an independent, easily verifiable target, not part of that chain.

- Object: `Texture2D playerbadge`, PathID 7406977133025223356, 40x52, RGBA32 (lossless, 1 mip). Referenced by one `Sprite` (PathID 360873419693613756) and the bundle's `AssetBundle` container.
- Change: exported pixels, set pixel (0,0) `(237,32,36,0)` to `(255,0,255,255)`, wrote it back with `fit: stretch` (same size, so no resampling).
- Results: only pixel (0,0) differs after decode; width, height, format and mip count unchanged; the other 25 textures decode pixel-identical; only the target object's raw bytes differ (the Sprite is byte-equal); `AssetBundle` object, 28 container entries, dependencies, externals identical; 0 deserialisation errors; output 745,987 bytes (source 734,436), not byte-identical.
- **Noted limitation:** the texture's pixel data was streamed from the bundle's `.resS` node (8,320 bytes); UnityPy wrote it inline (`m_StreamData` path empty, size 0). The old bytes remain orphaned in `.resS`, which is why the bundle grew. Same-size same-format RGBA32 is safe; crunched, mipmapped or resized textures were not attempted (the existing code rewrites Crunch as plain DXT and drops mips; not tested here).
- Neither experiment's output CRC equals the catalog's (see section 5).

## 8. Integrity checks (both experiments, plus Stage 3A for reference)

| Check | Composition | Texture |
|---|---|---|
| Reopens, 0 errors | yes | yes |
| Intended field changed | `y` 4 -> 5 | pixel (0,0) |
| Objects with differing raw bytes | 1 (target) | 1 (target) |
| PathID set, types, count | equal | equal |
| `AssetBundle` object, container, dependencies, externals, CAB | identical | identical |
| PPtr count / mismatches | 41,079 / 0 | 0 / 0 (non-MonoBehaviour PPtrs not enumerated; referrers checked instead) |
| Header format/flags | same | same |
| Byte-identical overall | no (+8,022 bytes) | no (+11,551 bytes) |

Neither stop condition (corruption of unrelated objects or references) triggered.

## 9. Remaining uncertainties

1. Whether FM's embedded Addressables behaves like stock 2.7.0 (passes `m_Crc` for local bundles), and what the game does on a load failure. Needs a runtime observation or, with the owner's approval under the decompiler last-resort policy, a targeted look at the compiled provider.
2. The tail of the location record (+0x14 and after) and the rest of the catalog structure; `catalog.hash` derivation.
3. Whether the game or its tamper handling validates anything else (catalog-level checks, file hashes). No evidence found.
4. Texture editing beyond same-size lossless RGBA32; fonts (not touched).
5. Set A/B comparison is limited by there being only 5 records in those catalogs.

## 10. Recommendation for Stage 3C

**Do not proceed to a plain in-place replacement trial.** Stock behaviour says it fails on build 27.1, and the Phase 6 precedent was obtained where no CRC existed.

Proposed Stage 3C:
1. **Offline: build a patched copy of the catalog** (scratch folder, never installed) with the updated uncompressed CRC for one test bundle, and validate it with the decoder here (534-record structure intact, only the 4 bytes changed). This establishes whether the catalog route is mechanically clean. It does not touch the game.
2. **Owner decision, before any trial:** whether editing `catalog.bin` (plus the open `catalog.hash`/tamper-check questions) is acceptable. If yes, one owner-run trial of {modified bundle + patched catalog} with hash-checked backups of both files and the restore steps from the Stage 3A report. If no, the bundle route is closed for build 27.1 and the project falls back to native skins (`skins/<name>/skin.json`).
3. **Optional, to confirm enforcement first** (only with the owner's approval of the decompiler policy): inspect how FM's compiled `AssetBundleProvider` passes the CRC. A trial with an unpatched catalog is the alternative confirmation and is harmless if backed up (the expected outcome is a load error), but it needs the game to be run with a replaced file, which the owner must choose.

Do not forge CRCs or strip the checksum. Re-baseline after every game update: the set-C CRCs change with each content update.

### Baseline for a later trial (stock bundles, build 27.1.0.2505117)

`Player.log` from the current stock session (2026-11-18 08:31) already contains, with no CRC or bundle-load error: four warnings `No Theme Style Sheet set to PanelSettings {NavigationLayerSettings, ColourSpaceConversionLayerSettings, DefaultLayerSettings, ShortcutLayerSettings}, UI will not render properly` (each followed by Addressables-related stack frames), repeated `Curl error 6: Could not resolve host: events.backtrace.io`, and `[USS] skin sheet 'Full-preview/images.uss' decoded to 0 applied rules`. A later trial should treat these as pre-existing and look for new Addressables or bundle load errors for the replaced bundle.

## 11. Architecture assessment update (documentation only)

- **Catalog reader:** feasible and small. The record anchor method decodes 534/534 bundles; Studio needs `{file, hash, crc, size, name}` per bundle, read-only. It also gives a cheap build-staleness key (catalog sha256 plus per-bundle CRC) stronger than file size.
- **Integrity verification:** add "uncompressed CRC-32 of the output vs catalog CRC" as an explicit, reported check; expected to differ for any edited bundle, so it is expected to differ for every edited bundle, so it must report the enforcement status (stock: enforced) rather than pass/fail, until Stage 3C settles FM's behaviour.
- **Cross-bundle dependency graph:** unchanged requirement; the composition chain crosses `ui-tileslayouts` (CAB-ee9f...) to the VTA bundles by externals and GUIDs. Composition and texture edits did not alter externals or container entries.
- **Composition editing:** supported by `tiles.*` (position only); one value verified here on set C.
- **Texture/sprite editing:** supported for same-size writable formats; note the inline-vs-`.resS` change and size growth.
- **Build compatibility / stale detection:** use the catalog (hash, per-bundle CRC) plus file sha256; Phase 6 evidence cannot be assumed valid across catalog generations, as this stage shows.
- **Backup/restore:** unchanged, with one addition: if a catalog edit is ever approved, `catalog.bin` and `catalog.hash` need the same hash-checked backup as the bundles.
