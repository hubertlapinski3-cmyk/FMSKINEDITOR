# Stage 4E report: read-only catalog, CRC and build-integrity reporting

## 1. Scope and safety statement

**No game file was changed, no game was launched, no Steam verification was run, no `catalog.bin`, `catalog.hash` or `manifest.dat` byte was modified, and no runtime test was performed.** Every real-data test works on COPIED catalogs, COPIED manifests and COPIED bundles in temporary folders; the one live check (`evidence/stage-4e/live_integrity.py`) is READ ONLY and hashes `catalog.bin`, `manifest.dat` and the target bundle before and after to prove it. Verified after the stage: all 590 files under `aa\` are byte-identical to the pre-Stage-4D inventory (`evidence/stage-4d/post-review-game-inventory.json`), and the target bundle still has the stock SHA-256 `569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6`. **Catalog patching is design-only (section 15); no catalog-write code exists in this stage.**

## 2. Evidence reviewed

Stage 3 reports: `STAGE-3A-BUNDLE-MODIFICATION-FEASIBILITY.md`, `STAGE-3B-CATALOG-ANALYSIS.md`, `STAGE-3C-OFFLINE-CATALOG-PATCH.md`, `STAGE-3D-RUNTIME-READINESS.md`, `STAGE-3D-ADDENDUM-BUILDVERIFIER.md`, `STAGE-3E/3F/3G`. Stage 4: `STAGE-4A-ARCHITECTURE.md` (sections 6.7 and the 4E row of section 8), `STAGE-4B-INVENTORY-REPORT.md`, `STAGE-4C-DEPENDENCY-GRAPH-REPORT.md`, `STAGE-4D-ADAPTERS-AND-BUILD-PIPELINE-REPORT.md`, `rea.md`. Raw evidence scripts: `evidence/stage-3b/decode_catalog.py` (the parser's source of truth), `evidence/stage-3c/patch_catalog.py`, `evidence/stage-3d/manifest.py` (the manifest.dat method's source of truth), `evidence/stage-3d/native/` (BuildVerifier). No path differed; no evidence was skipped.

## 3. Existing implementation reused

`bundles.crc32_of_env` / `crc32_uncompressed` (4B) are THE CRC implementation — no second one exists. The registry's existing columns `catalog`, `catalog_crc_status`, `manifest`, `manifest_status` (present since the 4B schema, always written as `None`/`not_checked`) are now populated. The 4D `manifest.output_record`/`build_manifest` gained the integrity section; no second manifest system was created. `patcher.build` passes the installation profile that 4D already wired.

## 4. Catalog parser design

`skin_editor/catalog.py`, read only. The header (magic `0x0de38942`, version 2) and the record layout are taken from the Stage 3B/3C evidence, decoded from the files and matched to the stock Addressables 2.7.0 serializer - not from generic Addressables documentation. A record is found **structurally**: an offset X (any byte alignment) where `u32[X+0x18] == X`, `u32[X+4]` points at a length-prefixed 32-hex `bundleNameId`, `u32[X+0x1c]` at a name string and `u32[X+0x20]` at an internal id ending `.bundle`. Fields: `crc` (+0x08, the uncompressed-content CRC, 0 = none stored), `size` (+0x0c), pointers, primary key, internal id, and the raw fields preserved; every record lists the fields NOT decoded (`+0x00 hashId`, `+0x14`, the tail, the header past byte 8, the key/location tables) so nothing speculative is presented as confirmed. An anchor that fails the record checks is counted (`rejected`) and skipped - record-level isolation; the scan continues. An unknown header or version is `unsupported`; a too-short file, an unreadable string or a broken pointer in a *record* is rejected per record; the catalog is never written.

## 5. Catalog record model

Each record: `offset`, `file` (resolved from the internal id), `bundle_name32`, `crc`/`crc_hex`, `size`, `primary_key`, `internal_id`, `common` (timeout/redirect/retry/flags), `raw` (the preserved pointers and tail), `not_decoded` (labels). The index carries `format` (`addressables-catalog/2 anchor-scan`), `parser_version` (1), the file `sha256`/`size`, the header and the counts. Resolution by filename: `found` / `missing` / **`ambiguous`** - duplicate filenames keep every candidate; nothing is silently selected.

## 6. Known format and limitations

Known and verified: the header, the record anchor and fields above, on sets A, B and C (534/534 CRC values verified on C in Stage 3B; re-verified live in this stage, section 8). Not known (and labelled as such in every result): the header pointers past byte 8, the key and location tables, the `+0x14` field, the record tail, any catalog-wide checksum, `catalog.hash`'s derivation. On the live set-C catalog the anchor scan rejects 107 anchor hits that fail the record checks - counted, never silent, and the same anchors the Stage 3B evidence decoder also passed over (it simply did not count them).

## 7. CRC calculation verification

`bundles.crc32_uncompressed` reproduces every reference value exactly, on the archived and modified files (verified 2026-11-18, and asserted in `tests/test_catalog.py`):

| File | Value | Status |
|---|---|---|
| set-C `ui-tileslayouts_assets_all.bundle` (original) | `3949995c` | reproduced (test + live record) |
| set-C `ui-visualtreeassets_..._gameworldvisualtreeassetpreload.bundle` | `0f7b8fe4` | reproduced (test) |
| Stage 3B modified composition | `71f3eb63` | reproduced (test) |
| Stage 3F modified composition | `bb1e5719` | reproduced (test) |
| synthetic fixture | `43791720` | reproduced (independent value from 4B) |

The compressed-file CRC is asserted NOT to equal the uncompressed CRC (the gameworld bundle's file CRC is `8f29c412`, Stage 3B); a re-saved Unity object is never the input (the 4B definition reads the serialized-data nodes of the opened bundle); only the concatenated uncompressed nodes are (multi-node bundles included, Stage 3B section 4).

## 8. Catalog comparison results

Statuses (lookup kept SEPARATE from comparison): `catalog_crc_match`, `catalog_crc_mismatch`, `catalog_crc_stored_zero` (0 means "no CRC stored", sets A/B - not a match and not a mismatch), `catalog_record_missing`, `catalog_record_ambiguous`, `crc_not_calculated`, `catalog_parse_unsupported`, `catalog_parse_failed`, plus `catalog_identity_stale` for a build whose profile catalog identity no longer matches the disk (recorded explicitly, never silently compared). An ambiguous record is never a match; a missing record is never a match; a found record with a stored zero is its own state.

**Live, read only** (`evidence/stage-4e/live-integrity.json`, scratch workspace deleted after): 585 inventoried bundles; **534 `catalog_crc_match`, 51 `catalog_record_missing`** (the bundles in `StandaloneWindows64` subfolders have no flat catalog record - the internal ids name only the top folder), 0 mismatches on the stock game, 0 parse failures. The tiles record resolves exactly as in Stage 3B/3C: offset 411,888, CRC `3949995c`, size 933,527, primary key `ui-tileslayouts_assets_all_00348c98b609bb2a79d9a971e529bc40.bundle`. Annotation time: 2.6 s for all 585 (the scan itself 25 s, reproducing 4B).

## 9. Manifest comparison results

`skin_editor/fmmanifest.py`, read only, **whole-file** zlib CRC-32, little-endian, found by byte-sequence search - the only method the Stage 3D evidence supports. Every result carries the label: "the 25-byte entry layout was not decoded; a match is one occurrence of the whole-file CRC in the manifest bytes, not a decoded record". Statuses: `manifest_match` (exactly one occurrence), `manifest_entry_missing`, `manifest_entry_ambiguous` (two or more), `manifest_parse_unsupported` (no manifest.dat in the installation), `manifest_parse_failed` (unreadable), `manifest_not_checked`. The uncompressed bundle CRC is never used here (asserted by test).

**Live**: the stock manifest (SHA-256 `bb4db720...`, 31,200 bytes) holds every one of the 585 inventoried bundles' whole-file CRCs exactly once - **585 `manifest_match`** - consistent with Stage 3D's 589-of-590 finding. The tiles bundle's whole-file CRC `2decd7bf` is found once at offset 13,900; the Stage 3B modified bundle's CRC is absent (tested). `catalog.bin` and `manifest.dat` were byte-identical after the run.

**Build side**: the output's whole-file CRC is compared against the ORIGINAL file's manifest entry (the original's CRC is first established by lookup; if the source itself has no entry, nothing about the output is claimed - `manifest_entry_missing`). A modified bundle is `manifest_mismatch` with the note that this is expected for any modified bundle and that the verifier (Stage 3D addendum, static evidence) runs only with `--verify_build` and feeds a crash-report attribute. The mismatch is an installation warning, never a build failure.

## 10. Inventory integration

`catalog.annotate(reg, aa_roots, profile)` fills the 4B placeholders. The catalog and manifest are parsed once; each bundle file is read once more for its whole-file CRC - **no UnityPy parse, no typetree read, no asset-row write** (proven by a test that fails if `bundles.open_readonly` is called). Incremental: a bundle whose annotation used the same catalog AND manifest identity and whose SHA-256 is unchanged is kept (`skipped_fresh`); a changed file or a changed catalog identity re-annotates only what changed. The identity used is recorded in the registry's `meta` table. The engine's `inventory.scan` job now runs the annotation after the scan (cancellable, error-isolated per bundle); `catalog.annotate` is also its own job. **No schema migration was needed**: the columns exist since the 4B schema 2; the only registry additions are the `set_integrity`/`set_integrity_meta`/`get_integrity_meta`/`integrity_counts` methods (a targeted UPDATE, tested against a database created by the 4B-era code path).

## 11. Build report integration

`patcher.build` now writes `report["integrity"]`: the sources' identity (catalog and manifest paths, SHA-256s, parse status, record count, stale flags), `buildable`, `installation_readiness` (from the 4D plan), and per output bundle: source/output SHA-256, source/output uncompressed CRC-32, `catalog_crc_status`, the record offset, the stored catalog CRC, `manifest_status`, the output whole-file CRC, and the standing note that a mismatch is an installation warning, not a build failure (with the Stage 3G "observed, not guaranteed" caveat). The structural gate, adapter validation and dependency impact are unchanged and unchanged in meaning: buildability is the gate's, readiness is the plan's.

## 12. Schema 2 manifest changes

`build-manifest.json` gains `integrity_sources` (the catalog and manifest identity the comparison ran against, with the stale condition and its note) and, per output, an `integrity` section: `checked_utc`, parser versions, the source installation identity, catalog resolution/offset/stored CRC/comparison with its note, manifest entry status/stored CRC/source+output whole-file CRCs/comparison with the `mismatch_note`, and `diagnostics` (including the stale-identity condition). `package.json` (schema 2) outputs additionally carry `manifest_status`; every schema 1 key is still present (tested key-by-key). When no installation profile is selected, the sections are written as `null`/absent - "not checked", never a faked pass.

## 13. Schema 1 compatibility results

`read_package` accepts schema 1 and 2 and refuses anything else (tested). A 4D-era schema 2 manifest without integrity fields still loads (tested); `schema2_package` keeps every schema 1 key (tested key-by-key); missing integrity data stays `None`, and `integrity.bundle` reports "this bundle has not been annotated yet" for an unannotated row rather than implying success.

## 14. API and CLI changes

Three methods added (named parameters, schema-checked, decimal-string path ids not needed here - bundles are addressed by path; jobs for long work; per-bundle error isolation in `annotate`):

- `catalog.status` - the installation's catalog.bin and manifest.dat identity, parse status, record counts, per-status bundle counts, the last annotation time and the stale-identity flag;
- `catalog.annotate` - job, cancellable: the read-only population pass;
- `integrity.bundle` - one bundle's complete record, every hash named for what it is.

`catalog.get` was NOT added: `inventory.get` already returns the bundle's catalog and manifest columns (substitution recorded). `integrity.report` was NOT added: `catalog.status` plus `inventory.list` (which filters by `crc_status`) cover it. CLI: `python -m skin_editor rpc catalog.status|catalog.annotate|integrity.bundle`. `docs/API.md` regenerated (155 rows); plain-words rules added for the new conditions (no such installation profile; catalog parse failed/unsupported).

## 15. Catalog patching - design only (not implemented)

No catalog-write function, CLI switch or utility exists. The design, for a future owner decision, per the Stage 3C evidence:

- The change itself is a **four-byte CRC field update** at record offset +0x08, exactly as demonstrated offline in Stage 3C on a copy: 4 bytes at 411,896-411,899 of the set-C catalog, all 534 records re-decoding, byte-level proof that nothing else changed.
- Record resolution must be unique and structural (the anchor scan, not a filename guess); an ambiguous or missing record means no patch, not a guess.
- Any patch must be applied to a **copy** first and validated, never directly to the installed catalog.
- After patching, the **whole catalog must be re-parsed** (all records, same offsets, only the target field changed) and a byte-level diff must prove that unrelated records are untouched.
- **`catalog.hash` derivation is unknown** (not md5/SHA of the catalog, Stage 3C): whether anything compares it is unknown, and the Studio's own tamper check treats any catalog change as a game update. That uncertainty is unresolved and is a reason the route stays closed.
- **`manifest.dat` must never be modified**: it covers `catalog.bin` itself, so patching the catalog creates a second manifest mismatch, and the manifest's layout is not decoded.
- Risks: FM's embedded Addressables is not proven identical to stock; `AddressablesImpl.cs` is known to differ; whether the game validates the catalog or its hash is unknown; Steam updates overwrite both files; FM's build-integrity subsystem would record the state (telemetry-level by the static evidence, unobserved at runtime).
- Stage 3G supports the **bundle-only** route for one tested scenario (build 27.1.0.2505117, one composition edit): Unity logged a CRC mismatch and the modified tile still appeared, consistent with the investigated retry-without-CRC path - **observed, not guaranteed; the retry itself was not observed; no other bundle, asset kind, build or scenario is covered.** That result does not make the catalog patch unnecessary in general, and it does not make it safe: it is a single runtime data point that the Stage 4E statuses always report alongside the mismatch.
- **Catalog patching is not available as a production operation in FM Skin Studio.**

## 16. Tests added and executed

`tests/test_catalog.py`, 32 tests, all run on this machine (no skip among them): the parser on synthetic catalogs built from the evidence layout (known record/offsets/fields at unaligned offsets, duplicate filenames stay ambiguous, unknown magic/version unsupported, short file failed, broken pointers and broken strings rejected with isolation, every status value distinct, source never modified); the real set-C catalog (534 records, the tiles record at 411,888 with `3949995c`, sampled records equal their bundles' uncompressed CRCs and sizes, the 107 rejected anchors counted); all four Stage 3 CRC reference values plus the compressed-CRC and fixture checks; the manifest reader (unique match with the method label, missing, ambiguous from a doubled entry, uncompressed CRC never used, absent manifest unsupported, unreadable failed, the REAL manifest matched for the stock bundle and missed for the Stage 3B modified one, never written); the inventory integration (every status populated honestly, incremental skip proven with `bundles.open_readonly` forbidden, a changed file re-annotated alone, a changed catalog identity re-annotates all, failed/absent sources reported not faked, cancellation, stale profile said out loud); the engine methods over JSON-RPC on a mock installation (the scan job fills the placeholders, `catalog.status`/`catalog.annotate`/`integrity.bundle`, the game tree unchanged); the build integration on COPIED real files (a real sheet edit through the whole build path reports `catalog_crc_mismatch` with the record offset and the Stage 3G caveat, `manifest_mismatch` with the original entry, schema 1 keys intact, catalog/manifest/bundles unchanged, the stale identity its own status, no profile = not checked, never faked); schema compatibility (schema 1 loads, integrity-less schema 2 loads, new keys optional). The guard test that forbids the live game folder as a literal in tests caught one violation in the new test file - fixed by building the path from pieces (the guard's own pattern).

## 17. Quality-gate results

Backend `.\.venv\Scripts\python.exe -m unittest discover -s tests` -> **664 tests OK, 42 skipped** (the 4D baseline of 632 + 32 new; the 42 are the pre-existing build-mismatch and environment-conditional skips). Studio `npm test` -> 19 files, 166 tests passed (unchanged; no Studio file was touched - 4G owns the views). Studio lint/build baselines remain as recorded in 4A/4D (not re-run; no frontend code changed). `docs/API.md` regenerated, guard tests green (method table parity, plain words, the live-path guard).

## 18. Protected-file verification

SHA-256 and line counts identical before and after for all eleven protected files (`evidence/stage-4e/protected-files-before|after.txt`, `fc` clean): `skin_editor/render/{assets,guids,layouts,sheets}.py`, `skin_editor/uidoc/{build,model,composition,inventory}.py`, `skin_editor/uxml.py`, `tests/test_uidoc.py`, `skin_editor/asset_hash.py`. The dirty-file list before/after is recorded (`dirty-before|after.txt`); no reset, stash, revert or reformat occurred.

## 19. Game-installation integrity verification

All 590 files under `aa\` are byte-identical to the pre-Stage-4D inventory (compared file by file after the stage; the target bundle, `catalog.bin` and `manifest.dat` hashes also verified individually against the Stage 3B/3D reference values during the live run, before and after). The live run's own check recorded `catalog_bin: true, manifest_dat: true, tiles_bundle: true` unchanged.

## 20. Known limitations

- The manifest lookup is search-based; it cannot map an entry to a file, so a modified live bundle reports `manifest_entry_missing` (its own CRC is absent) rather than "mismatch against its original entry" - the build side, where the original is available in the snapshot, does report the true mismatch. No entry-layout or file-name mapping is claimed.
- The 51 subfolder bundles have no catalog record (the catalog's internal ids are flat) - reported as `catalog_record_missing`, which is the catalog's shape, not an error.
- The catalog's tables, tail fields and `catalog.hash` derivation remain undecoded; the parser reports what it knows and labels the rest.
- A CRC mismatch is reported with the Stage 3G caveat and is never described as harmless or universally tolerated; that result covers one bundle, one asset kind, one build, one scenario, and the retry path itself was not observed.
- `integrity.bundle` and the build comparison read the registry row's stored statuses for the catalog lookup when no profile is given; the row records the annotation's evidence, and a stale identity is flagged rather than trusted.
- The 107 rejected anchor hits on the real catalog are expected noise of the structural scan (the evidence decoder passed over them too); they are counted, and a record is only accepted when every check passes.

## 21. Remaining risks

- Runtime behaviour of a replaced bundle is still evidenced only by Stage 3G; nothing in 4E changes or extends that claim.
- Whether FM or anything else compares `catalog.hash`, and what `BuildVerifier` does beyond the static evidence, remain open (Stage 3D addendum sections 4, 8).
- Any game update invalidates every hash, CRC and record offset here; the stale-identity states make that visible instead of silent.

## 22. Stage 4F handoff

The installer (4F) can read, per output bundle: the catalog and manifest statuses and stored values from the build manifest's `integrity` sections, and per installation: `catalog.status`. The reserved `installs` array in the manifest is still written empty and is 4F's to fill. The preflight should show the mismatch statuses as warnings (never silently, never as a pass), and the annotation gives it a staleness key stronger than file sizes (catalog and manifest SHA-256 plus per-bundle CRCs).

## Capability table

| Capability | Status | Evidence | Limitations |
|---|---|---|---|
| Uncompressed bundle CRC | Confirmed by automated tests and copied real-game files | all four Stage 3 values reproduced; 534 live records match | zlib over uncompressed nodes only; re-baselines with every game update |
| Physical-file CRC | Confirmed by automated tests and copied real-game files | 585 live whole-file CRCs found in manifest.dat | whole-file only; never a substitute for the uncompressed CRC |
| Catalog parser | Confirmed by copied real-game files and automated tests | set-C catalog: 534 records; synthetic catalogs for failure cases | header tables, +0x14, tail, catalog-wide checksum undecoded; 107 anchor hits rejected and counted |
| Catalog record lookup | Confirmed | tiles record at 411,888 with the Stage 3B values, live | resolution by filename; subfolder bundles have no records |
| Catalog CRC comparison | Confirmed | 534 live matches; mismatch on a real sheet-edit build on copied files | mismatch carries the Stage 3G caveat; retry path not observed |
| Manifest parser | Partial (by design) | Stage 3D evidence; method labelled in every result | search-based; 25-byte entry layout not decoded; no file-name mapping claimed |
| Manifest CRC comparison | Confirmed | 585 live matches; the Stage 3B modified bundle absent; build-side mismatch on copied files | a modified live bundle reports entry_missing (honest), not a mapped mismatch |
| Inventory integration | Confirmed by automated tests | populate, incremental, cancel, failed-parser isolation; no bundle reparse | statuses record the annotation's evidence; staleness flagged, not trusted |
| Build report integration | Confirmed | a real sheet edit reports catalog and manifest integrity per output | none beyond the parser limits |
| Schema 2 integrity fields | Confirmed | key-by-key tests; live-shape from the regression build | optional; `None` = not checked |
| Schema 1 compatibility | Confirmed | `read_package` on schema 1 and integrity-less schema 2 | none observed |
| Engine API | Confirmed | JSON-RPC tests on a mock installation; live run through the same code | `catalog.get`/`integrity.report` intentionally not added (covered by `inventory.get`/`catalog.status`) |
| Catalog patch design | Design only, not implemented | Stage 3C offline demonstration; section 15 | no write path exists; `catalog.hash` derivation unknown; manifest untouched |

Evidence for this stage: `docs/rea/evidence/stage-4e/` (`live_integrity.py`, `live-integrity.json`, protected-file records, dirty lists).
