# Stage 4A - Architecture and repository audit for production bundle editing

**Scope:** audit and design only. No source, test, project-format or game file was changed in this sub-stage; the only new file is this report. Quality-gate baselines were measured read-only (section 9).

Status vocabulary used throughout: **Confirmed** (works and is tested in this repo), **Partial** (exists, with a stated gap), **Proposed** (not built), **Unsupported** (no evidence or known to fail), **Runtime-proven** (seen in the real game), **Static inference** (from files or disassembly, not observed running).

## 1. Evidence available

| Requested | Found |
|---|---|
| `docs/UIDOCUMENT.md` | yes |
| `UIDOCUMENT-GATEB.md` | yes, at `docs/UIDOCUMENT-GATEB.md` |
| `GATE-A-AUDIT.md` | **not found**; the Gate A audit is `docs/UIDOCUMENT-AUDIT.md` (read instead; recorded as a substitution) |
| `docs/rea/STAGE-2A` to `2D` (incl. 2A1) | yes |
| `docs/rea/STAGE-3A` to `3G` (+ 3D addendum) and the Stage 3 JSON, `STAGE-3-SUMMARY.md` | yes |
| Evidence scripts, fixtures | `docs/rea/evidence/stage-3[a-g]/`, test bundles in `Documents\FMSKINSTUDIO\stage3b-test-bundles`, `stage3f-test-bundles`; set-C archive under `bundle-sets-20261117` |

Not rebuilt or re-read in 4A: the multi-hundred-megabyte bundles themselves (their facts come from the Stage 3 results).

## 2. What exists today (repository audit)

**Shape.** `skin_editor/` is a Python 3.14 engine (stdlib HTTP server, JSON-RPC 2.0 + SSE, one `Engine` object with every operation, jobs run one at a time). `studio/` is the current desktop UI (Tauri shell, React/TypeScript/Vite; 19 test files); `frontend/` is the first, older UI. The engine is frozen with PyInstaller for releases (`build-sidecar`, `tools/freeze_engine.py`). Pinned dependencies: UnityPy 1.25.4, Pillow, etcpak, texture2ddecoder, lz4, brotli, svgelements, mapbox_earcut, numpy (`requirements.txt`). UnityPy is imported lazily and only by `bundles.py`, `images.py`, `tiles.py`, `tables.py`, `uxml.py`, `render/*`, `profile.py` and `uidoc/*`.

**Projects and workspace.** The workspace is `%LOCALAPPDATA%\FM27SkinEditor` (`config.Workspace`): `projects/`, `cache/`, `build/`, `backups/`, `logs/`, `state/`, `vanilla/` (read-only snapshot of stock bundles), `images/`, `layout/`, `placements/`, `exports/`, plus `profiles/`. A project is a folder `projects/<name>/` in format `fm-skin-project/1` (`projfmt.py`): `skin.project.json` (target `native` or `bundles`, mode, game build), `mapping.json`, `styles/*.uss`, `config/options.json`, `images/`, and patch files for layouts and tables; legacy single-JSON projects migrate on load. Tile edits live outside the project folder as stored placement edits (`placements/<project>.placements.json`, `placement.py`).

**Build.** `patcher.build` (job `build.bundles`): reads only from the read-only vanilla snapshot, patches StyleSheets (`token_patch.SheetPatcher`, tokens, literals, appended and replaced rules), applies layout patches (`uxml.apply_patches`), table patches (`tables.apply_patches`), tile moves (`tiles.apply_ops`) and image swaps (`images.apply_swaps`, icons through the atlas), writes to `workspace/build/<project>/<timestamp>/`, runs `verify_static.gate` (object-by-object comparison against vanilla for every written bundle, per-kind checks `tiles.check_ops`, `uxml.check_patches`, `tables.check_patches`), writes `build-report.json` and a `package.json` (schema 1: files with hashes, plan digest, gate result, catalog hash). Output is never inside the game folder.

**Install and rollback.** `install.install` / `install.restore` (+ `list_backups`): refuses when the game runs or Steam updates, when the snapshot is from another folder, when the build failed its gate, when the live `catalog.hash` differs from the snapshot reference (`refuse_if_updated`, never overridable), or when UI bundles are not stock/installed-by-us (`tamper_status`). `_write_set` makes a hash-verified backup folder with `manifest.json` and `RESTORE.txt`, copies through a temp file and `os.replace`, re-hashes, and on any exception copies the backups back; every change is appended to `logs/install-log.jsonl`. The native route (`native.py`) writes a skin folder under Documents and changes no game file; it remains the compatibility fallback.

**Identity and graphs.** `render/guids.GuidIndex` (container GUID to layout/sheet objects), `render/assets.AssetResolver` (`asset(F:P)` PPtr resolution through externals and CAB names), `uidoc/` (`UiDocument` with typed nodes and `Graph`/`Edge` with `uses`/`used_by`, identity = layout GUID + structural path, locator = bundle/CAB/PathID/m_Id), `layout_dump` (fmlayout-index/2 from the external FM27_LayoutMCP index), `atlas.py`, `asset_hash.py` (SHA-256 of bundles, manifest of a folder), `profile.py` (version profile per game build: style index, bundle hashes, catalog hash).

**Tests and CI.** `python -m unittest discover -s tests`; `npm test`, `typecheck`, `build`, `lint` in `studio/`; GitHub Actions `ci.yml` and `release.yml`. Real-game tests skip without the game files.

**Not present anywhere in the code:** any reading of `catalog.bin`, any CRC calculation, `manifest.dat` handling, a full-installation bundle inventory, a cross-bundle dependency graph beyond the layout/style graph, an operation journal for interrupted installs, a project-level build manifest richer than `package.json`.

## 3. Implementation map

| Capability | Existing implementation | Current maturity | Stage 4 action |
|---|---|---|---|
| Bundle inventory | `profile.scan` (style bundles only), `install.reference_hashes` / `tamper_status` (`ui-*.bundle` SHA-256 only), `asset_hash.bundle_manifest`, `images.scan_bundle`/`catalog` (images), `render.layouts` (layout bundles) | **Partial**: no whole-installation inventory, no object summary per bundle, no CAB/externals/dependencies | New `inventory` service (4B) on top of `asset_hash`, `bundles.inspect`, `profile` |
| Bundle extraction | UnityPy via `bundles.py`; `images.export*`; `layouts`/`tables` readers | **Confirmed** per asset type | Reuse; add read-only object index (4B) |
| Bundle rebuilding | `bundles.patch_bundle` (`env.save(pack="original")`), `env.file.save(packer="original")` in tiles/uxml/images; `uxml.fix_unitypy_writer` monkeypatch | **Confirmed** (Stage 3 re-validated on set C); writes are not byte-identical | Reuse unchanged; wrap per-bundle in a build step (4D) |
| StyleSheet editing | `token_patch.SheetPatcher`, `patcher.patch_sheet`, `specificity.raise_spec`, gate `verify_static.check_edits` | **Confirmed** (tests; Phase 6 in game on old build); no in-game result on 27.1 | Adapter wrapper (4D); expose only gate-verified properties |
| Tile composition editing | `tiles.apply_ops`/`validate_ops`/`check_ops`, `placement.py` (bounds, locks, limits; **overlap only a warning needing confirm**), `uidoc/composition.read` | **Confirmed**, **runtime-proven** for position edits on 27.1 (Stage 3G); size edits blocked | Adapter (4D); make overlap a required validation with explicit policy; read compositions from bundles directly (removes dependence on the external layout dump for the inventory path) |
| Texture editing | `images.swap_texture`/`apply_swaps` (writable: RGB24, RGBA32, ARGB32, DXT1, DXT5; Crunch re-encoded as plain DXT; mips reduced to 1), `assetcheck.conflicts` | **Confirmed** (tests, Stage 3B offline); no 27.1 in-game result | Adapter (4D); record format/size/mips/stream-vs-inline (Stage 3B: pixel data moved from `.resS` inline) |
| Sprite editing | Sprites are views into an atlas; `images.apply_icon_swaps` writes atlas textures; `images.icon_index` | **Partial**: icon swap via atlas; no sprite rect/pivot/border editing | Adapter limited to what round-trips (4D); report the rest unsupported |
| Font editing | font-family token only (`token_patch._patch_font_token`, native `font.set`); `PHASE6-FONTS-SPIKE.md` | **Partial/Unsupported**: no FontAsset replacement | Keep out of scope; document the split (token / asset / atlas / material) |
| Asset reference resolution | `GuidIndex`, `AssetResolver`, uidoc `Source`, externals lists via UnityPy | **Partial**: layouts and `asset(F:P)` only; no general PPtr resolver | Generalise into the registry/graph (4B/4C) |
| Cross-bundle dependencies | uidoc `Graph` (rules, templates, tile compositions for one screen); `AssetBundle.m_Dependencies` not indexed | **Partial** | `depgraph` with provenance (4C) |
| CRC calculation | none | **Missing** | `crc32_uncompressed` in `bundles.py` + tests against Stage 3 values (4B/4E) |
| Catalog inspection | none (only `catalog.hash` text) | **Missing**; format decoded in Stage 3B (script `decode_catalog.py`) | Read-only `catalog.py` parser (4E) |
| Installation | `install.install` / `_write_set` | **Confirmed**, `ui-*` + style scope; no journal; auto-prunes old backups | Extend (4F): journal, no auto-delete, CRC/integrity report, wider file scope |
| Backup and rollback | `_write_set` backups, `install.restore`, `list_backups`, `skin_backup_dir` for native skins | **Confirmed**; `backup_keep` deletes the oldest backup folders; restore refuses on a changed catalog | Keep; replace auto-prune with an explicit policy (see open decision D2); add independent rollback |
| Build manifest | `package.json` (schema 1), `build-report.json`, `logs/install-log.jsonl`, `plan.plan`, `packages/<id>.json` mirror | **Partial** | Extend to schema 2 (section 6.5), keep reading schema 1 |
| Studio integration | tabs for Setup, Pictures, Tiles, Tables, Layouts, Render, Put in game, Updates; `engine.ts` RPC client; 166 tests | **Confirmed** UI for the existing flows | New views for inventory, asset detail, build review, install review (4G) following existing components |

## 4. Current architecture and data flow

```
 Studio (React/Tauri) ──JSON-RPC/SSE──► Engine (skin_editor.engine, jobs)
                                             │
   game folder (read only) ─detect/describe─►│ config, workspace
        │  snapshot (copy 2 style bundles + on-demand ui bundles)
        ▼
   workspace/vanilla (read-only copies) ──► style index, profile, layout dump (external), atlas
        │
 project folder (fm-skin-project/1) + placements ──► patcher.build ──► build/<project>/<ts>/ {bundles, build-report.json, package.json}
        │                                                   │ gate: verify_static.gate (object-level vs vanilla, per kind)
        ▼                                                   ▼
   install.install ─(preflight: game closed, catalog.hash, tamper)─► backup folder ─► temp copy + os.replace ─► re-hash ─► install-log.jsonl
        ▲
        └─ install.restore (backup or vanilla)
 native route: native.export ─► Documents\...\skins\<id>\ (no game file changed)
```

Not in this flow today: catalog/CRC awareness, whole-installation inventory, dependency impact analysis, install journal.

## 5. Constraints and risks

| Risk | Basis | Mitigation in the design |
|---|---|---|
| Catalog CRC mismatch on every replaced bundle | runtime-proven log line (3E, 3G) | Compute and show per bundle; never hide; bundle-only default; no catalog patch by default |
| Tolerance rests on FM's retry-without-CRC | runtime-proven for one edit/build; retry code not read (static inference) | Report as "observed, not guaranteed"; per-build/per-asset-type evidence flag in the manifest |
| `manifest.dat` covers 589/590 `aa` files; opt-in `BuildVerifier` | static inference + 3G no visible effect | Report mismatch status read-only; never edit; document the telemetry risk |
| Overlapping tile cells drop a tile | runtime-proven (3E) | Overlap becomes a validation gate (error by default) |
| Window width selects the composition; an edit is invisible if its composition is inactive | runtime-proven (3E baselines) | Inspect/preview must show which composition each edit targets |
| Game update invalidates hashes, path IDs, CRCs | observed Stage 3B, existing `catalog.hash` staleness logic | Keep `catalog.hash` as a staleness key (bundle replacement leaves it unchanged, measured in 3E/3G); add per-bundle fingerprints |
| Existing auto-prune of backups | `install._write_set` `backup_keep` | Stage 4 rule: no automatic deletion; needs decision D2 |
| UnityPy writer quirks (`fix_unitypy_writer` monkeypatch, re-chunked blocks, non-MonoBehaviour raw compare untested on real bundles) | LEARNINGS, Stage 3A | Pin UnityPy, version-stamp every build, keep gate checks |
| Whole-install scan cost | measured: CRC over all 534 bundles about 13 s; SHA-256 of ~590 files about the same order | Cache by (size, mtime, hash) with periodic re-verify; job with progress/cancel |
| Overlap of responsibilities with the older vanilla-snapshot model | code reading | Keep vanilla snapshot as the build input; inventory is metadata only |
| Dirty working tree (uidoc, render, uxml modifications, untracked uidoc modules) | `git status` | Do not touch in 4A; coordinate before 4D edits `uxml.py` |

## 6. Target architecture

Layers (names fit existing modules; each is a new module or an extension, never a second bundle writer):

```
 Studio views ──► Engine RPC (inventory.*, registry.*, depgraph.*, edit.*, build.*, catalog.*, install.*)
                       │
   ┌───────────────────┼─────────────────────────────────────────────────────────────┐
   │ GameInstall profile (detect.py + profile.py)    Catalog reader (catalog.py, read-only)
   │ Inventory service (inventory.py) ──► Asset registry (registry.py) ──► Dependency graph (depgraph.py)
   │ Adapter framework (adapters/…)   ──► Build pipeline (patcher.build generalised) ──► Validation/diff (verify_static + structural diff)
   │ Build manifest (manifest.py)     ──► Install manager (install.py + journal)
   └─────────────────────────────────────────────────────────────────────────────────┘
       UnityPy only through bundles.py / the existing asset modules
```

### 6.1 Game installation profile
Extend `config` (`game_dir`, `aa_dir`) and `detect.describe`; add a profile record in `workspace/state/installs.json`:
`{install_id, role (installed|copy|test|production), game_dir, exe, game_build, build_id (Steam appmanifest), unity_version, addressables_version (settings.json), catalog_path, catalog_sha256, catalog_hash_path, catalog_hash_sha256, manifest_dat_path, manifest_dat_sha256, aa_roots[], last_inventory_utc, verification: {state, checked_utc}}`. `install_id` = hash of (normalised path, catalog sha256, executable size/hash). Explicit user selection (existing `game.select`/`game.detect`), no hardcoded path. Never launches the game.

### 6.2 Bundle inventory (4B)
Per bundle record (JSON lines per install in `workspace/inventory/<install_id>/bundles.jsonl`): `rel_path, size, mtime_ns, sha256, uncompressed_crc32, cab, unity_version, kind (heuristic from name prefix, labelled as such), object_count, type_counts, dependencies (AssetBundle.m_Dependencies), externals, catalog: {found, offset, crc, size, bundle_name}, crc_status, manifest_dat: {found, crc}, manifest_status, state, scanned_utc, error`. States as an enum (`unscanned, scanning, valid, partially_valid, unsupported, corrupt, missing, catalog_unresolved, crc_match, crc_mismatch, manifest_match, manifest_mismatch`; the last four are orthogonal status fields, not one state). Stale test: (size, mtime) cheap check, SHA-256 authoritative; a failed bundle records an error and the scan continues; the scan is a job with progress and cancel (existing job system supports queue/cancel of unstarted jobs; mid-job cancel needs a cooperative flag, to be added).

### 6.3 Asset identity and registry (4B)
`AssetKey = (install_id, bundle_rel_path, cab, path_id)` as the primary key, with `class_id/type`, `name`, `guid` (container key where present), `panel_id` (for panel assets). Keep the five identifier kinds separate fields: physical bundle, CAB, PathID (decimal string, 64-bit), Unity type, GUID/asset-reference GUID, logical panel ID, display name. This is compatible with the uidoc `locator` and the Stage 2D chain. Registry = lightweight index (SQLite or JSONL under `workspace/inventory/<install_id>/assets`, to be decided in 4B; SQLite is in the standard library) built from `AssetBundle.m_Container` and object tables without reading every typetree (names via `peek_name`); typetrees are read on demand and cached separately. Search: name, type, bundle, GUID, PathID, panel ID, relationship, known screen/composition (composition names come from the composition sets).

### 6.4 Dependency graph (4C)
Edge: `{source: AssetKey, target: AssetKey|unresolved, kind, provenance, resolution, direct}` with kinds `bundle_dependency` (`m_Dependencies`), `pptr` (typetree PPtr with file ID resolved through externals), `guid_reference` (`m_AssetGUID`, `m_Usings`, `m_Container`), `vta_template`, `stylesheet`, `texture_sprite`, `composition_ref`, `external_file`; `provenance` = the field path and file; `resolution` = `resolved | unresolved | ambiguous`; `direct` = true for serialized references, false only for derived edges (labelled, never invented from names). Built incrementally per bundle, stored per bundle so a changed bundle only re-derives its edges. Queries: uses/used_by (as in uidoc `Graph`), affected bundles for an asset edit, assets affected if a bundle is replaced, whether another bundle needs rebuilding (only when an edit changes a reference or an object ID/count; value-only edits provably need none, as in all Stage 3 cases; unresolved edges force an explicit "unknown" answer).

### 6.5 Adapter framework (4D)
Interface (one registry keyed by Unity type / MonoBehaviour signature):

```
class AssetAdapter:
    name, version, asset_types, evidence (dict: status, stage refs)
    def identify(obj) -> bool
    def read(obj) -> StructuredAsset            # fingerprint of the serialized object included
    def properties() -> list[PropertySpec]      # only gate-verified ones: name, type, range, evidence
    def validate(asset, ops) -> list[Finding]   # error / warning / info (e.g. overlap, grid bounds, format writable)
    def apply(asset, ops) -> (tree_or_bytes, touched_path_ids)   # via the existing writer
    def verify(src_bundle, out_bundle, ops) -> list[str]         # existing check_* functions
    limitations: list[str]
```
Initial adapters wrap existing code only: `stylesheet` (`token_patch`, `verify_static.check_edits`), `composition` (`tiles.*` + new overlap/bounds validation using `placement.Grid`), `texture` (`images.swap_texture`), `sprite` (icon atlas path, limited), `font` (token only; asset replacement reported unsupported). Unknown properties and unknown serialized fields are preserved by construction (typetree round trip), as proven by the object-level comparison.

### 6.6 Build pipeline (4D)
Generalise `patcher.build`: ops grouped per bundle; each bundle edited from the read-only vanilla copy (or a verified copy of the installed file when the snapshot lacks it, then recorded); output to `build/<project>/<ts>/`; then the standard steps: reopen, structural diff (object count, IDs, types, raw bytes of untouched objects, container, dependencies, externals, CAB, PPtr multiset, deserialisation errors: the Stage 3B `compare()` becomes a library function), adapter `verify`, SHA-256 and uncompressed CRC-32, report. Only bundles with ops are rebuilt; the affected set comes from the dependency graph and is shown before install. Reproducibility record: source SHA-256, op list, UnityPy/adapter/pipeline versions, output hashes and CRC; byte-level, object-level and semantic differences reported separately (byte identity is not required).

### 6.7 CRC, catalog and integrity handling (4E)
- `crc32_uncompressed(path)`: zlib CRC-32 over the concatenation of all serialized-data nodes in UnityPy order (reproduces Stage 3 values `0f7b8fe4`, `3949995c`, `71f3eb63`, `bb1e5719`).
- `catalog.py` read-only parser: structural record finder (self pointer at +0x18, string pointers at +0x04/+0x1c/+0x20), returns `{offset, bundle_name, file, crc, size, tail}` and a status per bundle (`catalog_crc_match | catalog_crc_mismatch | catalog_record_missing | catalog_record_ambiguous | crc_not_calculated | crc_calculation_failed`); unknown layout fails safe (reports, preserves bytes, never writes).
- `manifest.dat` comparison: whole-file CRC-32 lookups (read-only, status only; entry layout not fully decoded, so "found/not found" is reported, not a claim of full format knowledge).
- Catalog patching: **not default**. If implemented later, an explicit second operation that writes a copy only (4-byte field, full re-parse, byte diff), never touches `catalog.hash`/`manifest.dat`, and requires its own acknowledgement; design only in 4E unless the owner asks for the code.
- UI wording: a CRC mismatch is shown as "the game logs a CRC mismatch and, in the tested build and scenario (27.1.0.2505117, composition edit), still used the modified bundle; this is observed, not guaranteed".

### 6.8 Build manifest schema (4D/4F)
Extend the existing `package.json` to **schema 2** (read schema 1 unchanged) and mirror it as `projects/<name>/packages/<id>.json`:

```
{ schema: 2, id, project: {id, name, format, studio_version, created, modified},
  target: {install_id, game_build, build_id, unity_version, catalog_sha256, catalog_hash_sha256, manifest_dat_sha256},
  edits: [ {asset: AssetKey, bundle, adapter: {name, version}, ops: [...], before: {...}, after: {...},
            source_object_fingerprint, validation: [...], dependencies: [...], evidence: {status, stage} } ],
  outputs: [ {rel_path, source_sha256, output_sha256, source_crc, output_crc, diff: {objects_changed, ...}, references: {...},
              catalog_crc_status, manifest_status, build_status} ],
  tools: {unitypy, pipeline, python}, built_utc, plan_digest,
  installs: [ {install_id, files: [{rel_path, original_sha256, replacement_sha256, backup_path}], installed_utc, rollback_status, approved_by, warnings} ] }
```
Installation history stays append-only (`logs/install-log.jsonl` remains; the manifest holds the summary). Existing project files do not change; edits for non-style assets are stored in a new optional project file (`edits/bundle-edits.json`, `fm-bundle-edits/1`) that older versions ignore; tile edits keep working through `placements/`.

### 6.9 Installation, backup and rollback (4F)
Keep `install._write_set` semantics (hash-verified backup, temp file + `os.replace`, re-hash, restore on failure) and add: (1) an **operation journal** written before the first replace (`state/journal/<op>.json`: planned files, hashes, phase) so a crash mid-install can be recovered at next start (roll back to the verified backups); (2) preflight additions from the brief (target dir, game not running, files still match the inventory, backup destination writable, disk space, build targets this game build, unexpected modifications); (3) no automatic backup deletion (needs decision D2); (4) `rollback` that works from backups plus their `manifest.json` without the project; (5) the integrity report (CRC/manifest status) shown before confirmation; (6) never kills the game, never writes `catalog.bin`, `catalog.hash`, `manifest.dat`, never runs Steam verification.

### 6.10 Engine API boundaries (proposed methods)
`install.profile.*` (get/select/validate), `inventory.scan` (job), `inventory.list/get`, `registry.search/get`, `depgraph.uses/used_by/affected`, `catalog.status`, `edit.adapters`, `edit.read`, `edit.apply` (writes the project's edit file only, not the game), `build.bundles` (extended; returns manifest), `build.review`, `install.preflight`, `install.apply`, `install.rollback`, `install.history`. All follow the existing conventions (named parameters, decimal-string path IDs, jobs for long work, schema-checked in `api/schema.py`, listed in `docs/API.md`). The existing methods stay.

### 6.11 Studio integration (4G)
New views next to the existing tabs: Inventory (filter/search, states, CRC/manifest columns), Asset detail (identity, relations with provenance, editable properties, unsupported properties), Build review (modified assets, affected bundles, hashes, CRC status, validation, unresolved dependencies), Install review (paths, hashes, backups, mismatch warnings, explicit confirm), History/rollback. Reuse `engine.ts`, the job/progress components and the existing Tiles/Pictures editors as the typed editors; no navigation rewrite.

## 7. Compatibility and migration
- `fm-skin-project/1` folders and legacy JSON projects: untouched; new data in optional files; `projfmt.read` ignores unknown files.
- `package.json` schema 1 builds remain installable; schema 2 adds fields; `install.install` reads both.
- `vanilla` snapshot and `profiles/` stay; the inventory is a separate cache under `workspace/inventory/` and can be deleted and rebuilt (derived cache, as the uidoc docs already require).
- `native` route stays as the fallback; no behaviour change.
- Backups: existing `backups/<timestamp>/manifest.json` format stays; the auto-prune behaviour changes only through a decided policy.

## 8. Implementation sequence (4B to 4G) with exit tests
| Sub-stage | Deliver | Exit criteria (tests) |
|---|---|---|
| 4B | install profile, read-only inventory + CRC, asset registry, identity, persistence, progress/cancel, error isolation | unit: identity, CRC (Stage 3 values), stale detection, corrupt/missing bundle isolation; integration on copied set-C bundles in a temp dir; no write to the game dir (asserted) |
| 4C | dependency graph with provenance, affected-bundle query | known Stage 2D chain reproduced with edge provenance; unresolved edges reported; value edit yields empty extra set |
| 4D | adapters, working-copy edit, selective rebuild, structural diff library, build report, manifest schema 2 | regression fixtures: 3A width edit, 3B composition/texture, 3F swap; overlap gate; only target object differs; schema-1/2 compatibility |
| 4E | catalog reader, CRC status, manifest.dat status, compatibility check | parser on set A/B/C records (534/534, 5/5), ambiguous/missing cases, fail-safe on unknown layout; Stage 3C patch only as an optional offline function if approved |
| 4F | preflight, journal, atomic replace, rollback, crash recovery | mock installation in a temp dir: success, interruption at each phase, backup mismatch, disk full, game running, rollback failure; restoration hash equals original |
| 4G | Studio views, docs, final report | vitest for new views; full backend and studio gates; manual checklist for the owner (no game run by the assistant) |

Per sub-stage the owner gets a short report; no runtime test is part of any sub-stage.

## 9. Baseline quality gates (measured in 4A, read-only)
- Backend: `.\.venv\Scripts\python.exe -m unittest discover -s tests` → **506 tests, OK, 42 skipped** (69 s). Note: running with `-t .` or the system interpreter produces spurious import errors/UnityPy errors; the documented command is the reference.
- Studio: `npm test` (`tsc -b` + vitest) → **19 files, 166 tests passed**; `npm run lint` (oxlint) → warnings only (several `react(set-state-in-effect)` warnings in `App.tsx`, `Tiles.tsx`); `npm run build` was not run in 4A.
- Working tree: pre-existing uncommitted changes (README, several docs, `skin_editor/render/*`, `uidoc/*`, `uxml.py`, `tests/test_uidoc.py`, untracked `uidoc/composition.py`, `uidoc/inventory.py`, `asset_hash.py`). Not modified by this stage except docs under `docs/rea/` and the Stage 3 doc updates.

## 10. Classification of what is known

| Item | Class | Evidence |
|---|---|---|
| StyleSheet, composition, texture edits rebuild faithfully offline | Confirmed | Stage 3A/3B/3F, existing tests |
| Composition position edit changes the Squad layout in game, catalog untouched | Runtime-proven (one edit, build 27.1.0.2505117, 1440x900 windowed Large) | Stage 3G |
| Unity enforces the catalog CRC and logs a mismatch | Runtime-proven | 3E, 3G logs |
| FM's no-CRC retry loads the modified bundle | Static inference + indirect runtime support; retry call not observed | 3D addendum, 3G |
| `BuildVerifier` opt-in, telemetry-only; `manifest.dat` CRCs | Static inference | 3D addendum |
| StyleSheet/texture edits work in game on 27.1 | Unsupported until tested (offline only) | 3A/3B |
| Font asset replacement | Unsupported | `PHASE6-FONTS-SPIKE.md` |
| Catalog patching | Partial (offline copy only), not needed | 3C |
| Overlap handling by the game | Runtime-proven that a tile is dropped (3E); mechanism inferred | 3E |

## 11. Open decisions for the owner (before 4B/4F)
- **D1 Persistence format for the asset registry:** SQLite (stdlib, query-friendly) vs JSONL. Recommendation: SQLite for the registry/graph, JSON for manifests.
- **D2 Backup retention:** the current `backup_keep` (default 20) deletes the oldest backup folders; Stage 4 says never delete automatically. Recommendation: stop pruning, show backup size, offer explicit user-initiated cleanup.
- **D3 Install scope:** current install handles `ui-*`/style bundles through the vanilla snapshot. Recommendation: allow any inventoried bundle for which a verified source copy exists (snapshot on demand, as `add_image_bundle` already does).
- **D4 Overlap policy:** error by default with an explicit override recorded in the manifest, or warning. Recommendation: error.
- **D5 Whether `catalog.py` includes the optional offline patch function in 4E** or design only. Recommendation: design only until a runtime need appears (Stage 3G worked without it).
- **D6 Frontend:** confirm `studio/` is the only UI to extend (`frontend/` older).

4A is complete. Nothing from 4B onward has been started.
