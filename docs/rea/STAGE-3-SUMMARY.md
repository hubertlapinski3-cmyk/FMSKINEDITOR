# Stage 3 summary: modifying FM27 UI by replacing bundles

**Outcome (2026-11-18, build 27.1.0.2505117):** a rebuilt `ui-tileslayouts_assets_all.bundle` with edited composition data was loaded by the real game and changed the Squad screen layout (Training and Atmosphere swapped places), with the **catalog left untouched**. Unity logs a CRC mismatch on every such launch and refuses the checked load; the game still ends up using the modified bundle, which fits the no-CRC retry design found in FM's own bundle provider. Everything was reversed afterwards; the original file is installed again.

This page is the map. Each claim points to the stage report that holds the evidence.

## 1. How it works

```
 archived set-C bundle (read-only copy)
        │  UnityPy: read typetree of ONE object, change values, save
        ▼
 modified bundle  ── same filename, same CAB name, same object IDs
        │  (not byte-identical; every other object is)
        ▼
 copied over the installed file (backup first)
        │
        ▼  game start
 Addressables looks the bundle up in catalog.bin  → record holds CRC-32 of the ORIGINAL uncompressed bytes
        │
        ▼
 FM's SIAssetBundleProvider (wraps stock AssetBundleProvider)
   • first load with the catalog CRC → Unity: "CRC Mismatch. Provided X, calculated Y ... Will not load AssetBundle"
   • retry path without CRC exists in the provider (NoCrcProviderOperation); result: the modified bundle is used
        │
        ▼
 UI composition data from the modified bundle drives the Squad grid
```

Parts, with the proof:

| Part | What was established | Where |
|---|---|---|
| Rebuilding a bundle | UnityPy can rewrite a bundle faithfully for MonoBehaviour, composition and texture edits; only the target object differs, references, container, dependencies and externals stay identical; output size differs (blocks re-chunked) | 3A, 3B, 3F |
| Existing tooling | `bundles.patch_bundle` (StyleSheet), `tiles.apply_ops` (composition cell positions, gate `tiles.check_ops`), `images.apply_swaps` (textures), `uxml.apply_patches` (VTA layouts) were reused unchanged; no second writer | 3A |
| The catalog value | `catalog.bin` (Addressables 2.7.0 binary catalog, magic `0x0de38942`, version 2) holds per-bundle records; **offset +0x08 is the CRC-32 of the uncompressed bundle content**, +0x0c the file size; 534/534 set-C records verified | 3B |
| Earlier precedent | Phase 6 replacements worked on the older catalog (sets A/B) because that catalog had CRC 0 or no options record; set C (27.1) has a nonzero CRC for every bundle | 3B |
| Catalog patching | a 4-byte edit of the CRC field in a copy is mechanically clean (only 4 bytes differ, 534 records valid). **Never installed or needed** | 3C |
| Integrity checks | `fm_Data\manifest.dat` holds whole-file CRC-32 for 589 of 590 `aa` files. FM's `BuildVerifier` runs only when the process command line contains `--verify_build`; its result feeds only a crash-report attribute (`build.integrity.state`); no quit/exit/scene/dialog calls in that module | 3D, addendum |
| Retry design | `SIAssetBundleProvider.Provide` wraps the stock provider; bundles with a nonzero CRC get a `RetryingProviderOperation`, `Retry` loads via `NoCrcProviderOperation`; events `OnRetry`/`OnLoadFailed` set bits in `BuildIntegrity`. The completion code was not read | 3D addendum |
| Runtime proof | 3E (overlapping edit): CRC mismatch logged, Atmosphere tile vanished, Training did not move; 3G (swap, no overlap): CRC mismatch logged, tiles exchanged exactly, nothing else changed | 3E, 3G |

## 2. Stage index

| Stage | Question | Result | Report / data |
|---|---|---|---|
| 2A-2D | which assets style the SquadScreen | dependency chain panel → VTA → `SquadTileCompositionSet` (six compositions, keys 1/2/3) → 73 VTAs | `STAGE-2*.md` |
| 3A | can bundles be edited and rebuilt? | yes; one StyleSheet value (width 36→48) round-tripped offline | `STAGE-3A-…`, `stage-3a-bundle-test-results.json` |
| 3B | what is the catalog field? | CRC-32 of uncompressed content; composition and texture round-trips pass | `STAGE-3B-CATALOG-ANALYSIS.md`, `stage-3b-*.json` |
| 3C | can a catalog copy be patched? | yes, 4 bytes, offline only | `STAGE-3C-…`, `stage-3c-catalog-patch-results.json` |
| 3D | is a runtime test safe? | `manifest.dat` found; BuildVerifier is opt-in and telemetry-only; FM's retry-without-CRC provider found | `STAGE-3D-RUNTIME-READINESS.md`, `STAGE-3D-ADDENDUM-BUILDVERIFIER.md` |
| 3E | bundle-only runtime test (overlapping edit) | CRC mismatch logged; Atmosphere disappeared; restored | `STAGE-3E-…`, `stage-3e-*.json` |
| 3F | non-overlapping swap, offline | passes; no overlap | `STAGE-3F-…`, `stage-3f-offline-results.json` |
| 3G | swap runtime test | **success**: tiles exchanged; restored | `STAGE-3G-…`, `stage-3g-*.json` |

Raw evidence (scripts, inventories, logs, screenshots, grid dumps) is under `docs/rea/evidence/stage-3[a-g]/`. Test bundles are outside the repo in `Documents\FMSKINSTUDIO\stage3b-test-bundles`, `stage3f-test-bundles` and the timestamped `stage3e-backup-*` / `stage3g-backup-*` folders.

## 3. Tested and known facts

- **Which composition is active** depends on window width in UI units, not on resolution as such: 1024 px wide → `SquadComposition-Small`; 1920 px and above at Large UI → `SquadComposition-Large` (about 20 columns); about 1440 px wide windowed at Large UI → `SquadComposition-Standard` (16 columns). Small/Medium/Large "Information Display" changes the units per pixel (Large is the smallest grid). An edit to one composition is only visible when that composition is active.
- **Geometry check used:** `fm_dump_tree`/`fm_find` on the `GridLayoutElementContent` grid; row pitch about 82 UI units; tile top = grid top + row × 82. The grid root index differs between launches (P2, P4): find it with `fm_find`.
- **Overlapping cells** in a composition make the layout drop a tile (3E: Atmosphere vanished). Edit with non-overlapping positions.
- **Every launch with a replaced bundle logs** `CRC Mismatch. Provided <catalog crc>, calculated <bundle crc> from data. Will not load AssetBundle '<path>'`.

## 4. Not established

- The retry call itself was never logged or observed; "retry worked" is the best-fit explanation, not a direct observation. The retry/completion code was not read.
- Only one asset type (composition) was runtime-tested. StyleSheet (3A) and texture (3B) edits round-trip offline but have no in-game result on this build; fonts and VTA structure writes were not touched.
- Effect on the crash-report integrity attribute is unobservable locally; online/multiplayer effects were not tested.
- Any game update changes bundle hashes and catalog CRCs; every edit must be re-derived against the new build.
- Not a supported mechanism: it replaces game files, so Steam verification or an update restores the originals, and a build-integrity flag may be reported.

## 5. Operating procedure (as used in 3E/3G)

1. Preflight: game and Steam idle, no launch options / `--verify_build`, SHA-256 of target bundle, `catalog.bin`, `catalog.hash`, `settings.json`, `manifest.dat`, `GameAssembly.dll`, `fm.exe`, cache files; full `aa\` inventory (`evidence/stage-3e/inventory.py`).
2. Baseline from the stock bundle at the display setting that activates the target composition (screenshot, grid dump, logs).
3. Game closed → `install_one_bundle.py install` (verified backup, verified install, only the target differs).
4. Owner launches via Steam; capture screenshot, grid dump, UI-tree scan, new logs.
5. Game closed → `install_one_bundle.py restore`, verify the original SHA-256, compare the inventory to the preflight (all 590 files must match), return the display to the owner's setting.
6. No Steam verification, no catalog or `catalog.hash` edit, no second experiment without approval.

## 6. Tool and method notes

- Native inspection used the locally installed Python `pefile` and `capstone` plus REA's IL2CPP metadata views (REA has no decompiler provider here). Method addresses: module `methodPointers` indexed from the image's first method; string literals decode as `(slot & 0x1FFFFFFE) >> 1`; code lives in the PE `il2cpp` section. Scripts: `evidence/stage-3d/native/`.
- The Addressables 2.7.0 package source (read-only, from the Unity registry) is in `reference-tools\addressables-2.7.0-dl\x\package`; FM embeds the package, so stock source is context, not proof of FM's build (`AddressablesImpl.cs` differs).
- No FM Skin Studio source, API, project format, test or calibration data was changed in Stage 3.

## 7. Suggested next steps (not started, need owner decisions)

1. Runtime-test a StyleSheet edit and a texture edit the same way (offline round-trips already exist).
2. Read the retry/completion code (`RetryingProviderOperation`, `NoCrcProviderOperation`) for a direct confirmation (decompiler policy: ask first).
3. Design the Studio bundle-edit subsystem per 3A section 8 with manifest, backup/restore, game-build and catalog-hash staleness checks, and per-composition breakpoint awareness.
