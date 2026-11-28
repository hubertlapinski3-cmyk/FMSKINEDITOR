# Stage 3A - Bundle-Based Skin Modification Feasibility

> **Erratum (Stage 3B):** the catalog value discussed in sections 7 and 9 is the CRC-32 of the bundle's *uncompressed* content (verified for 534/534 set-C records). The statement that it matched neither the file nor the CAB-payload CRC used the wrong input (a re-saved node) and is withdrawn. Enforcement by the game is still unproven. See `STAGE-3B-CATALOG-ANALYSIS.md`.

**Baseline:** archived set C (catalog ccf4d25f06156f55e54a3548a6a2bb2d, reported build 27.1.0.2505117). UnityPy 1.25.4. Bundles carry Unity 6000.3.18f1-custom.
**Result in one line:** one offline round-trip of a StyleSheet property completed and passed every integrity check; nothing was loaded in the game, so there is no in-game claim. The Phase 6 in-game precedent for replacing bundles does not transfer to build 27.1, because the 27.1 catalog carries a nonzero per-bundle value (probably a CRC) that was zero or absent in the 27.0.x catalog.
Machine-readable results: `docs/rea/stage-3a-bundle-test-results.json`. Scripts and raw output: `docs/rea/evidence/stage-3a/`.

No Studio code, formats, parsers, renderers or calibration outputs were changed. The game installation was not touched (only read: `settings.json`, `catalog.bin`). Original set-C files were not written; the source copy was hash-checked against the archive.

## 1. Existing pipeline audit

Status labels are the four requested ones. "Tested" means a test in `tests/` calls the function; the real-bundle tests read the game's own bundles and **skip without them**, were written against builds 27.0.x, and were **not re-run in Stage 3A** (no test files were changed or run). Stage 3A's own round-trip is listed separately.

| Capability | Status | Modules / functions | Tests (grep of `tests/`) |
|---|---|---|---|
| Read AssetBundles, enumerate objects | Already implemented and tested | `bundles.inspect`, `bundles.object_digests`; UnityPy `env.objects` | `test_core.py`, `test_phase7.py`, `test_uxml.py` (`object_digests`); Stage 3A read 10,226 objects of a set-C bundle, 0 errors |
| MonoBehaviour typetree read/write | Already implemented and tested | `save_typetree` in `bundles.patch_bundle`, `tiles.apply_ops`, `uxml.apply_patches` | `test_phase7.py`, `test_uxml.py`; `tools/make_selftest_bundle.py` |
| VisualTreeAsset read | Partially implemented (reader tested through `uidoc`/`uxml`; `bundles.read_visual_trees` has no test, only `tools/build_atlas.py` uses it) | `bundles.read_visual_trees`, `uxml.py`, `uidoc/` | `test_uxml.py`, `test_uidoc.py` |
| VisualTreeAsset write | Already implemented and tested (on the 27.0.x fantasy-draft layout bundle); not exercised on set C in Stage 3A | `uxml.apply_patches`, `uxml.fix_unitypy_writer` (monkeypatch of UnityPy's writer) | `test_uxml.py` (`fix_unitypy_writer`, `apply_patches`, `check_patches`), `test_phase7.py` |
| StyleSheet read/write | Already implemented and tested; Stage 3A re-validated one property on set C | `bundles.patch_bundle`, `token_patch.SheetPatcher`, `patcher.patch_sheet` | `test_core.py` (`patch_bundle`), `test_uss.py`, `test_s1_engine.py` |
| Composition (m_gridComponents) write | Already implemented and tested (gate-proven; not seen in game) | `tiles.apply_ops`, `tiles.check_ops` | `test_phase7.py` |
| Textures / sprites | Already implemented and tested | `images.apply_swaps`, `images.apply_icon_swaps` | `test_images.py`, `test_s6_pictures.py` |
| Fonts | Partially implemented (font-family token only; no FontAsset replacement) | `token_patch._patch_font_token`; spike `docs/PHASE6-FONTS-SPIKE.md` | no FontAsset-write test |
| GUID resolution | Partially implemented (VTA bundles only; a miss is not proof of absence) | `render.guids.GuidIndex` (reads `AssetBundle.m_Container`) | `test_uidoc.py` |
| External PPtr (file ID -> CAB) resolution | Partially implemented (done ad hoc in Stage 2D; no reusable cross-bundle resolver) | externals list via UnityPy | none |
| Rebuild/save a modified bundle | Already implemented and tested | `env.save(pack="original")` in `patch_bundle`; `env.file.save(packer="original")` in tiles/uxml | `test_core.py`, `test_phase7.py`; Stage 3A re-validated on set C |
| Preserve object IDs and references | Already implemented and tested (post-build gate) | `verify_static.gate`, `bundles.object_digests`, `tiles.check_ops`, `uxml.check_patches` | `test_core.py`, `test_uss.py`, `test_uxml.py`, `test_phase7.py`. `bundles.first_difference` has no direct test hit. Raw-byte comparison of non-MonoBehaviour objects has not been exercised on a real bundle (LEARNINGS) |
| Install / backup / restore | Already implemented and tested | `install.py` | `test_install_guard.py`, `test_skin_backup.py` |
| Cross-bundle dependency graph | Missing | n/a | n/a |
| `catalog.bin` (Addressables catalog) reader | Missing | n/a | n/a |

Do not implement a second pipeline: every Stage 3A step used `bundles.patch_bundle` unchanged. The Stage 3A checks live in `docs/rea/evidence/stage-3a/` as scripts, not in the Studio.

## 2. Bundle modification feasibility

Using the existing `bundles.patch_bundle` unchanged, the seven required steps succeeded on a copy of the set-C bundle:

1. Extract/open: `ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle`, CAB-1ab8e16d7264cd64aba00192bdf91ea2, 10,226 objects (10,225 MonoBehaviour + 1 AssetBundle).
2. Modify one property: see section 5.
3. Serialize: `obj.save_typetree` for exactly one object.
4. Save: `env.save(pack="original")`.
5. Reopen: fresh `UnityPy.load` of the output.
6. Verify value: 36.0 -> 48.0 read back.
7. Unrelated objects: all 10,225 other objects byte-identical (raw `get_raw_data`) and typetree-identical.

UnityPy therefore *can* faithfully rebuild this bundle, for a MonoBehaviour edit. Limits found: output is not byte-identical overall (9,429,800 vs 9,333,802 bytes, block layout differs; flags and header identical); only a MonoBehaviour edit was tested here; the VTA writer needs the project's monkeypatch (not needed for StyleSheet edits).

## 3. Candidate asset inventory

From Stage 2D (no new metadata scan; only the objects below were opened).

| Candidate | Bundle | CAB | PathID | Type | GUID | Referenced by | Modifiable (appears) | Risk | Round-tripped |
|---|---|---|---|---|---|---|---|---|---|
| inlineStyle of TacticsPositionFilledMediumForTacticsTile | ui-visualtreeassets_..._gameworldvisualtreeassetpreload | CAB-1ab8e16d7264cd64aba00192bdf91ea2 | 7179116860271591937 | StyleSheet (MonoBehaviour) | a2afae9a26be60f4b8da6a64e23557ff (m_Container key of its VTA) | VTA 5502019306032038401 only | width, top/left/bottom/right, position | Low: one referrer, pools append-only | **Yes (this stage)** |
| inlineStyle of TrainingTile_4x2 | same | same | 7877486713415733797 | StyleSheet | 0ac43ed68f31a8743afc71b6e5cf84d9 | VTA -327648902542519771 (TrainingTile_4x2) | flex-grow | Low | Not in this stage (same code path) |
| inlineStyle of TacticsTile_4x4 | same | same | -2248279373110617210 | StyleSheet | a653d065e432dd049ac74d64b85659f2 | VTA 3128036188561496966 (TacticsTile_4x4) | 9 rules: flex, max sizes, display | Medium: shared with Tactics screen | No |
| inlineStyle of SquadOverviewTableBlock | same | same | 4240343082569105837 | StyleSheet | 3c6b24be8ba166141859febbd8e11c20 | its VTA (PathID not recorded) | width/height/flex/display | Medium: sizes drive table layout | No |
| SquadScreen VTA | same | same | -8846846942422787309 | VisualTreeAsset | 191de70061e7d0448a95bb8ae4ec39ad | panel ui-panelids (CAB-e16c6056...) | root inline sheet has zero rules | Low value: nothing to edit statically | No |
| SquadTileCompositionSet | ui-tileslayouts_assets_all.bundle | CAB-ee9fb57ee732c9abd565f5c4171f2bad | 2783768945364804139 | MonoBehaviour (composition set) | n/a | ScalableBindableGridLayoutElement (file ID 2) | cell position (x,y) only | Medium: size blocked; breakpoint choice is runtime | Position ops round-tripped in Phase 7 (tactics); not for this set |
| Tile VTAs (73 in closure) | gameworld/global preload bundles | CAB-1ab8e16d...; global preload bundle CAB-db5c0b8ab967d8aedf4e50ce6cea36d7 | many | VisualTreeAsset | in 2D report | compositions, m_Usings | classes, inline rules, attributes (`uxml.apply_patches`) | Medium: GUID links between VTAs must stay | Phase 6 (other layout), not this set |
| Fonts / images in the chain | n/a | n/a | n/a | n/a | n/a | none | No resolved font/image handles in the chain (Stage 2D) | n/a | n/a |

`TacticsPositionFilledMediumForTacticsTile` is also used wherever that template is instanced (Tactics screens), so an edit there is not SquadScreen-only. It was chosen because it is the lowest-dependency sheet with a plain dimension.

## 4. Dependency and reference risks

- **Cross-bundle references.** The VTA bundle has five externals (default resources + 4 CABs). They were identical after rebuild. Edits that only change values inside an object leave them untouched; edits that add object references (new sprite/font) would have to add or reuse externals and also update `AssetBundle.m_Dependencies`.
- **Pools.** StyleSheet values live in shared pools (`floats`, `dimensions`, `colors`, `strings`); a rule points at them by index. Editing a pool slot changes every rule that uses it. In the target the slot was used by exactly one declaration (verified by reading all 3 rules); the existing patcher's append-only pools avoid this problem by design.
- **VTA <-> sheet <-> GUID links.** VTAs find sheets and templates by PPtr and by 32-hex GUID in `m_AssetGUID`/`m_Usings`; GUIDs are resolved via the bundle's `m_Container`. A rebuilt bundle must keep `m_Container` and path IDs (verified here).
- **Composition geometry.** Size is largely derived from config, so size edits stay blocked.
- **Catalog.** `catalog.bin` holds a per-bundle 32-bit value before the bundle-size field that does not equal the file CRC32. If it is an enforced CRC, in-place replacement can fail to load; this is unresolved (section 7).
- **Game updates.** Path IDs and the catalog change between builds; the existing staleness check is by file hash.
- **Runtime behaviour.** Visibility, bindings, dynamic rows and breakpoint choice are not asset-controlled (Stage 2D).

## 5. Controlled round-trip experiment

- Source copy: set C `ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle`, sha256 `1618945b...059d2` (identical to the archive).
- Object: StyleSheet `inlineStyle`, PathID 7179116860271591937, rule 0, declaration `width` (property id 131105, value type 3 = dimension, valueIndex 0).
- Original serialized value: `dimensions[0] = {"unit": 1, "value": 36.0}`.
- Change: `value` 36.0 -> 48.0 (px). Exactly one field.
- Method: `bundles.patch_bundle(src, out_dir, fn, touched)`; `fn` matched the sheet by its exact signature (one dimension slot, one float, three rules, rule 0 width) and the run asserted `touched == {7179116860271591937}` and exactly one match.
- Output: `...\FMSKINSTUDIO\stage3a-test-bundles\modified\ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle`, sha256 `e6adce40...a3146`, 9,429,800 bytes.

## 6. Serialization and integrity results

| Check | Result |
|---|---|
| Output reopens, 0 deserialisation errors across all 10,226 objects | Pass |
| Modified value read back | 48.0 |
| First typetree difference source vs output | `/dimensions[0]/value` only; applying that one change to the source tree reproduces the output tree exactly |
| Object count / PathID set / type set | 10,226 = 10,226 / equal / equal |
| Objects whose raw bytes differ | 1 (the target) |
| Objects whose typetree digest differs | 1 (the target) |
| `AssetBundle` object (m_Container 10,225 entries, m_PreloadTable, m_Dependencies) | Identical |
| CAB name, externals list, serialized version | Identical |
| PPtr count across all MonoBehaviours / objects with different PPtrs | 241,061 = 241,061 / 0 |
| Bundle header | Format 8, same revision, same flags; directory size 2,122 -> 2,110 |
| Byte-identical re-save | No (+95,998 bytes, block layout) |
| Original archived bundle | Unchanged |

Stop condition ("rebuilding corrupts unrelated objects or references") did not trigger.

Not run: the Studio's own `verify_static.gate` (it needs a workspace/manifest, which would mean running Studio code against a project). The checks above are an independent equivalent over the whole bundle.

## 7. In-game loading feasibility

Nothing was installed or launched.

**Loading mechanism.** `settings.json` lists one catalog (`catalog.bin`), Addressables 2.7.0; no mod directory, no secondary catalog (`AddressablesLink/link.xml` is a linker file). No sanctioned replacement-bundle route was found. The route the project has used is replacing the original bundle file in `fm_Data\StreamingAssets\aa\StandaloneWindows64\` with a same-named file. The rebuilt bundle keeps the same filename and CAB name, so catalog entries still resolve.

**Prior in-game evidence (Phase 6, build 27.0.1.2503222, catalog `dfa1892e`, user-reported):** patched `ui-visualtreeassets_assets_globalvisualtreeassetpreload.bundle` and `ui-styles_assets_default.bundle` were installed in place and a class/rule edit appeared in game; a no-op re-saved tactics bundle also loaded.

**Catalog comparison (offline, read-only, from the archived catalogs; set-C `catalog.bin` sha256 `7e83abcb...` is byte-identical to the live one that was read; scripts `cat.py`, `cat2.py`).** Each bundle's catalog record contains a 32-bit field directly before a 32-bit field equal to the bundle's file size (layout inferred, not decoded). Findings:

| Catalog | Bundles | Unique size match, value before it is zero | Unique size match, value nonzero | No size match | Ambiguous |
|---|---|---|---|---|---|
| Set B (`dfa1892e`, the Phase 6 build) | 534 | 6 | 3 | 386 | 139 |
| Set A (`b3067d45`) | 534 | 6 | 3 | 387 | 138 |
| **Set C (`ccf4d25f`, current)** | 537 | **0** | **414** | 2 | 121 |

- In set B, for the two bundles Phase 6 patched in the game: `globalvisualtreeassetpreload` has value `0`; `ui-styles_assets_default` has no record containing its file size at all. In set C every uniquely matched bundle (414) carries a nonzero value and nearly every bundle's file size is findable; for this bundle the value is `0x0f7b8fe4`, with size 9,333,802 following.
- Same-content test: of the bundles with byte-identical files in B and C, the two with unique matches changed value from B to C (`0` -> nonzero). So it is not a checksum that was already populated in B; it is a field that 27.1 populates (or a record format change).
- The value does not equal `zlib.crc32` of the file (`0x8f29c412`) or of the CAB payload (`0x98c201bd`) for this bundle. Whether it is Addressables' `AssetBundleRequestOptions.Crc`, what it covers, and whether the game enforces it for local bundles are **unresolved**.

**Verdict:** the Phase 6 success happened on a catalog where this field was zero (or the size absent). The precedent therefore does **not** carry over to build 27.1.0.2505117. If the nonzero value is an enforced Unity CRC, an in-place replacement (any change at all, including a byte-different no-op re-save, which is what the pipeline produces) can fail to load that bundle, and a working route would need catalog handling, which has never been attempted and has no evidence behind it. If it is not enforced, the replacement route may still work. Only decoding the record against Addressables 2.7's binary catalog layout or an in-game trial can settle it. Treat this as the main open risk.

**Manual, reversible trial (do not execute automatically):**
1. Close FM27. Confirm `catalog.hash` is `ccf4d25f06156f55e54a3548a6a2bb2d`.
2. Copy the live `ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle` to a backup folder; its sha256 must equal `1618945b...059d2` (otherwise stop; the live file is not set C).
3. Copy the modified bundle over it; no other file changes.
4. Start the game; on the Squad screen dashboard open the tactics tile (SquadScreen -> TacticsTile_4x4, the Stage 2D route to this template) and look for the position markers widening from 36 to 48 px. Read `Player.log` for Addressables/bundle errors (a CRC failure would show as a load error for this bundle, and the layout preload could be missing).
5. Close the game, copy the backup back, check the sha256 equals the recorded one. Fallback: Steam "Verify integrity of game files".

`install.py` already implements backup/restore with a tamper check and is the right tool for later automation; Stage 3A did not use it.

## 8. Proposed Studio architecture (design only)

Layers, each reusing existing modules:

1. **Bundle inventory + dependency graph** - `BundleIndex`: per bundle `{file, sha256, CAB, externals, m_Dependencies, object table (pathID, type, name), m_Container GUIDs}` built lazily from `bundles.py`/`GuidIndex` and cached by file hash. Edges: PPtr (fileID -> external CAB), GUID (`m_AssetGUID`, `m_Usings`), AssetRef. Cached graph answers "what else breaks if I change X".
2. **Asset inspection** - typed readers: StyleSheet (rules/pools), VTA (element tree), composition set, Texture2D/Sprite, FontAsset. Existing `uidoc` and `uss` helpers feed the UI.
3. **Editors (typed, op-based)** - one op language per asset type, ops are data (as today in `uxml.apply_patches`, `tiles.apply_ops`): StyleSheet set/append (append-only pools), VTA set-classes/set-attr/set-inline, composition move, texture/sprite replace (existing `images.py`), font: native-family token first; FontAsset replacement only after a spike that also handles `m_Dependencies` and catalog.
4. **Reference preservation** - invariants enforced before save: PathID set unchanged, `m_Container` unchanged, externals and `m_Dependencies` unchanged unless the op declares otherwise, pool indices valid, GUID targets present.
5. **Rebuild** - existing `save(pack="original")` per bundle; write only changed bundles, to a build folder (never in the game dir).
6. **Integrity verification** - generalise the Stage 3A `verify.py` into the gate: all objects raw-bytes compared to vanilla, only declared PathIDs may differ; PPtr multiset equal; 0 deserialisation errors; header flags equal.
7. **Backups and manifests** - per build manifest: source hashes + CAB, output hashes, ops with original and new values, touched PathIDs, game build/catalog hash, tool versions. Backups of originals taken by `install.py` before replacement.
8. **Reversibility** - restore from backup by hash; manifest-driven "undo build"; Steam verify as fallback; tamper check refuses to install over an unknown file.
9. **Compatibility check** - refuse to apply when catalog hash, file sha256 or the target object signature (name + structure) differs from the manifest; report instead of guessing.

**Asset-controlled vs runtime.** Asset editing can change serialized values: sheet properties, element classes and inline styles, composition positions, textures, SVG/sprite pictures, and the font-family token. It cannot change what the game decides at runtime: which composition/breakpoint is active, element visibility and binding, dynamic row counts, data-driven content, or code-built UI. Edits in those areas need runtime evidence (Stage 2D list) and may be impossible without code modification, which is out of scope.

## 9. Technical blockers

1. **The catalog's per-bundle value (probably a CRC) is populated in the 27.1 catalog and was zero or absent in the 27.0.x catalog under which in-place replacement worked (section 7).** Whether it is enforced for local bundles is unknown; this is the gating risk for the whole replacement route. In-game acceptance of any rebuilt bundle on 27.1.0.2505117 is unverified.
2. No mod/override loading path found; replacement of originals is the only known route, so every game update (new hashes) invalidates builds. A catalog edit (not attempted) might be required.
3. Rebuild is not byte-identical; if the game or an anti-tamper layer ever hashes bundles, that would matter (no evidence it does).
4. VTA writes depend on a UnityPy writer monkeypatch.
5. Non-MonoBehaviour objects, textures and fonts have not been round-tripped on set C; font replacement is unproven.
6. Cross-bundle PPtr resolution and a catalog reader are missing.
7. The chosen sheet is a Tactics template; visibility of its effect in game is uncertain.

## 10. Recommended next stage

**Stage 3B, offline and read-only first: decode the `catalog.bin` bundle records** (against the Addressables 2.7 binary catalog layout, checked with the identity tests above) to establish what the nonzero field is and whether it is a CRC. That decides whether the in-place route is plausible on 27.1 before anyone touches the install. Also in 3B: round-trip a second asset type on set C (the composition set and one texture) to complete the audit.

**Stage 3C, one owner-run in-game trial** of the rebuilt bundle using the manual procedure in section 7, with a clearly visible property. Outcomes: it loads and the change is visible (replacement route confirmed for 27.1); or a load error in `Player.log` (then investigate catalog handling, with its own backup and restore plan).

Only after that should the Studio get the subsystem in section 8.
