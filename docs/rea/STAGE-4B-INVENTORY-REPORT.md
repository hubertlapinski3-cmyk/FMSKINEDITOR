# Stage 4B report: installation profile, bundle inventory, asset registry

**Scope kept:** read-only installation profiling, bundle inventory, asset index, persistence, progress, cancellation. No game file was modified, nothing was installed, no catalog/CRC comparison (4E), no dependency graph (4C), no editing (4D), no installation (4F), no Studio views (4G), no runtime test, and the game was not launched.

## 1. Decisions applied
| Decision | Applied in 4B |
|---|---|
| D1 SQLite for registry and graph, JSON for manifests, database rebuildable | `registry.py` (SQLite, stdlib); the database is a derived cache (tested: delete and rescan gives the same records); profiles stay JSON (`state/installs.json`) |
| D2 no backup pruning, explicit cleanup | not touched in 4B (belongs to 4F); `install._write_set` unchanged |
| D3 install scope, D4 overlap error, D5 catalog design-only, D6 `studio/` only | no effect in 4B; no second frontend added; no catalog code beyond the read-only status placeholders |

## 2. Protected work: state and ownership boundary
Before any change, SHA-256 and line counts of every protected file were recorded (`evidence/stage-4b/protected-files-before.txt`); after 4B they are **identical** (`protected-files-after.txt`, `diff` empty): `skin_editor/render/{assets,guids,layouts,sheets}.py`, `skin_editor/uidoc/{build,model}.py`, `skin_editor/uxml.py`, `tests/test_uidoc.py`, `skin_editor/asset_hash.py`, `skin_editor/uidoc/{composition,inventory}.py`. No reset, stash, revert or reformat was done.

`skin_editor/uxml.py` (HEAD `2f377fc`): the uncommitted change is 4 insertions / 2 deletions confined to the `Layouts` cache key (about lines 125-135): it imports `asset_hash.sha256_file` and keys the layout cache by file SHA-256 instead of (size, mtime). **Ownership boundary:** that block and the import belong to the uidoc/render work; 4B does not touch `uxml.py`. 4D will need `apply_patches`/`check_patches` (lines ~379-470) and `fix_unitypy_writer` (lines 23-47), which are outside the dirty block, so the two changes can coexist. Note a dependency to keep in mind: tracked `uxml.py` now imports the **untracked** `asset_hash.py`; they must be committed together by their owner. The new `skin_editor/uidoc/inventory.py` (untracked, protected) is unrelated to the new top-level `skin_editor/inventory.py`.

## 3. What was built
| Module | Role | Status |
|---|---|---|
| `skin_editor/gameinstall.py` (new) | installation profile: `describe_install`, `validate`, `drift`, storage in `state/installs.json`, `install_id`, roles (installed/copy/test/production). Records game dir, exe, game build (user/snapshot supplied), Steam build id (appmanifest), Unity version (bundle header), Unity build GUID (`boot.config`), Addressables version (`settings.json`), SHA-256 of `catalog.bin`, `catalog.hash`, `manifest.dat`. No hardcoded path; reuses `detect.describe` | Confirmed (tests; live) |
| `skin_editor/registry.py` (new) | SQLite store: `bundles`, `assets`, `scans`; `AssetKey(install_id, bundle, cab, path_id)`; search by name, type, bundle, GUID, referenced GUID, PathID, panel ID; schema version guard | Confirmed |
| `skin_editor/inventory.py` (new) | `scan` (incremental, verify mode, progress, cooperative cancel, error isolation), `inspect_bundle`, `kind_of` (heuristic, labelled), asset index (container GUIDs, panel descriptions of the panel-id bundle) | Confirmed |
| `skin_editor/bundles.py` (+51 lines) | `crc32_of_env` / `crc32_uncompressed` (zlib CRC-32 over all nodes, the Stage 3B definition), `bundle_header`, `open_readonly` | Confirmed |
| `skin_editor/api/jobs.py` | cancellable jobs: `submit(..., cancellable=True)`, `progress.cancelled()`, `Cancelled`/`cancel_with`, `jobs.cancel` stops a running cancellable job, partial result kept; non-cancellable running jobs are still never interrupted | Confirmed |
| `skin_editor/engine.py`, `api/methods.py`, `plain.py`, `docs/API.md` | methods `install.profile_get`, `install.profile_select`, `inventory.scan` (job), `inventory.status`, `inventory.list`, `inventory.get`, `registry.search`, `registry.get`; two plain-words rules; regenerated API table | Confirmed |
| `tests/test_inventory.py` (new) | 37 tests | pass |

Existing functions reused: `detect.describe`, `bundles.sha256`, `config.Workspace` (new `inventory/` folder created on demand under the workspace root), the `JobQueue`/`EventBus`, `methods` table and schema validation, `plain.py`. UnityPy is used only through `bundles.py` (`open_readonly`) and `inventory.py` via it.

## 4. Data models implemented
**Installation profile:** `schema, install_id, role, game_dir, aa_dir, platform_folder, store, executable, executable_size, game_build, steam_build_id, steam_app_id, unity_version, unity_build_guid, addressables_version, catalog_path/sha256, catalog_hash_path/sha256/value, settings_path, manifest_dat_path/sha256, aa_roots[], other_copies[], last_inventory_utc, verification{state,checked_utc}, described_utc`. `install_id = sha256(normalised path | catalog sha | exe size)[:16]`, so a game update or a move gives a new identity.

**Bundle record** (`bundles` table): `rel_path, abs_path, filename, size, mtime_ns, sha256, crc32 (uncompressed), cab, unity_version, kind (heuristic), object_count, type_counts, dependencies (AssetBundle.m_Dependencies), externals, state, error, scanned_utc, verified_utc`, and placeholders `catalog, catalog_crc_status, manifest, manifest_status` (value `not_checked`; filled in 4E). States: `unscanned, scanning, valid, partially_valid, unsupported, corrupt, missing`; CRC and manifest status are separate fields, not states.

**Asset row** (`assets` table, lightweight; no typetree stored): `bundle, cab, path_id (decimal string), class_id, type, name, guid (container key), ref_guid (a GUID the asset references), panel_id, container (non-GUID container key)`. The identifier kinds are separate columns and never interchanged.

## 5. Behaviour decisions worth knowing
- **Staleness:** (size, mtime) is a hint only. A record is reused without hashing only if size and mtime are unchanged **and** it was verified (hashed) within `max_unverified_days` (default 7). `verify=true` hashes everything; an unchanged hash keeps the parsed record and assets; a changed hash re-parses and replaces the bundle's rows in one transaction.
- **Cancellation** is honoured between bundles; each finished bundle is already stored; the scan is recorded as `cancelled`; the next scan completes the rest.
- **Error isolation:** a non-UnityFS or unreadable `.bundle` becomes `unsupported`/`corrupt` with an error text; the scan continues.
- **No handle left on game files:** `open_readonly` reads the bundle into memory and opens it from bytes. This was a real defect caught by a test: loading by path left Windows file handles open after a scan (a later delete failed with "in use"), which would have blocked an installer. Fixed and covered by `test_no_file_handle_stays_open_on_a_scanned_bundle`.
- **Panel IDs:** populated only from the panel-id bundle's MonoBehaviours (`m_id` plus `m_panelDescription.uxml.m_AssetGUID`), the structure documented in Stage 2D; other assets have none.

## 6. Verification
**Automated (`tests/test_inventory.py`, 37 tests, mock installations built from the committed synthetic bundle; no game file touched):** CRC against an independently computed value and not equal to the compressed-file CRC; header parsing; profile fields, roles, non-game folder, identity change, drift, storage, "describing writes nothing" (tree hashes before/after); scan states, reuse, verify mode, mtime-only change, changed file reindexed (old rows gone), corrupt/unsupported isolation, missing bundle, cancel with partial result and resumption, progress, no open handles; registry search/identity/escaping/filters/rebuild/schema guard; job cancellation (running cancellable, running non-cancellable, queued); method table and engine RPC end to end including "game folder unchanged". Real-bundle Stage 3 values (`3949995c`, `f04ea76d`) are checked when the archived set C is present, otherwise skipped.

**Live read-only inventory of the installed game** (scratch workspace; scripts `evidence/stage-4b/live_scan.py`): build 27.1.0.2505117, install id `9762c3bb3aaf8a94`, Steam build 26620374, Unity 6000.3.18f1-custom, Addressables 2.7.0, catalog sha `7e83abcb...a12d`, catalog hash `ccf4d25f...`, `manifest.dat` sha `bb4db720...b3ab`. **585 bundles, all `valid`, 378,672 assets, first scan 26 s, repeat scan 0.02 s (all reused), verify scan 4.3 s;** database about 150 MB. Spot checks reproduce earlier stages: `ui-tileslayouts_assets_all.bundle` CRC `3949995c`, 4,198 objects, CAB-ee9fb57e...; gameworld preload CRC `0f7b8fe4`, 10,226 objects; panel ID `1355920640` returns `SquadScreen` with UXML GUID `191de700...` (Stage 2D); GUID `a2afae9a...` returns the VTA and its inline sheet; `SquadTileCompositionSet` found by PathID; 6 assets match "SquadComposition". The game folder was inventoried before and after: `post-scan-game-inventory.json` equals the Stage 3G restored inventory for all 590 `aa` files and all control files, and no `aa` file has a modification time after Stage 3G.

**Quality gates** (documented commands): backend `.\.venv\Scripts\python.exe -m unittest discover -s tests` -> **543 tests, OK, 42 skipped** (baseline 506/42; +37). Studio `npm test` (tsc -b + vitest) -> **19 files, 166 tests passed** (unchanged; no Studio code was touched). Two existing guard tests caught the new engine code and were satisfied the project's way: the API table was regenerated (`python -m skin_editor methods --markdown`, the `docs/API.md` table updated) and plain-words rules/message reuse were added; the method-name test required `install.profile_get` rather than `install.profile.get`. Studio lint, typecheck and production build were not re-run beyond `npm test` (typecheck is inside it); the production build baseline is left for a later stage as instructed.

## 7. Limits and assumptions
- Catalog CRC, `manifest.dat` comparison and the build-compatibility check are **not** implemented (4E); the columns exist and read `not_checked`.
- No relationships: `dependencies` and `externals` are stored per bundle exactly as serialized, but no graph or resolution exists yet (4C).
- `kind` is a name-prefix heuristic; `game_build` is supplied by the user or the vanilla snapshot (Windows installs expose no version file).
- The registry stores no typetrees; names come from UnityPy's `peek_name` and may be empty for types without a name.
- Memory: scanning reads each bundle fully (the largest bundles are tens of MB in the set measured; a much larger bundle would need more memory).
- One scratch measurement on one machine (SSD); timings are indicative.
- `jobs.cancel` for running jobs only affects jobs submitted as cancellable; the existing build job is unchanged.
- The Studio has no view for this yet (4G); the methods are reachable through the JSON-RPC API and CLI (`python -m skin_editor rpc inventory.scan '{}'`).

## 8. Files
Created: `skin_editor/gameinstall.py`, `skin_editor/registry.py`, `skin_editor/inventory.py`, `tests/test_inventory.py`, `docs/rea/STAGE-4B-INVENTORY-REPORT.md`, `docs/rea/evidence/stage-4b/` (protected-files before/after, `apply_engine_patch.py`, `apply_plain_docs_patch.py`, `live_scan.py`, `post-scan-game-inventory.json`). Modified: `skin_editor/bundles.py`, `skin_editor/api/jobs.py`, `skin_editor/api/methods.py`, `skin_editor/engine.py`, `skin_editor/plain.py`, `docs/API.md`. Nothing else.

## 9. Next
4C (dependency graph) reads `dependencies`, `externals`, container GUIDs and typetree PPtrs from the registry and these bundles; it needs no change to the 4B schema except new tables. Before 4C: confirm whether the graph should live in the same SQLite file (recommended) and whether the uidoc `Graph` model should be reused for the screen-level view.
