# REA investigation log

## 2026-11-17 — initial readiness check (superseded by setup and inspection below)

- **Purpose:** determine whether REA is available to Codex before starting FM27 reverse engineering.
- **Repository:** official project is `morluto/rea`.
- **Local checks:** no `rea` executable was found on PATH; no REA entry was visible in the local Codex MCP configuration inspected for this task; no REA MCP tools were exposed in this session.
- **Official documentation checked:** repository quick start, installation guide, and published capability list.
- **Result:** REA is not ready in this session. Official setup is `npx rea-agents setup` (or `npx rea-agents@latest setup` for the latest published release). It configures an agent and requires review/approval of proposed config changes. Not run.
- **Prerequisites known from upstream:** Node.js 22.23.4+, 24.22.1+, or 26.12.1+ and npm. This machine reports Node `v26.13.0` and npm `12.2.2`, which meet the documented runtime range. This does not prove package installation or MCP readiness.
- **Game inputs opened:** none.
- **Game files changed:** none.
- **REA investigations performed:** none.
- **Evidence:** upstream README and installation guide linked in [ARCHITECTURE.md](ARCHITECTURE.md).
- **Confidence:** high for current-session tool availability checks; no FM27 findings.
- **Limitations:** tool inventory and Codex config observations are session-local; REA package setup and server startup were not tested.
- **Next:** configure REA through the official reviewed setup flow, restart Codex, and verify its MCP catalog before analysis.

## 2026-11-17 — REA setup and static IL2CPP inspection

- **Setup:** `npx rea-agents setup --client codex` completed. REA 6.9.0 registered its MCP server in Codex and installed skill version 62. `npx rea-agents doctor --client codex --skill --json` reported `healthy: true` for the selected Codex and skill scope. Restart Codex to load the MCP tools.
- **Runtime:** Node v26.13.0, npm 12.2.2.
- **Question:** inventory FM27 IL2CPP metadata and link ordinary method addresses from the supplied native image.
- **Operation:** `rea inspect-il2cpp-metadata` on byte-identical temporary copies with `--binary`, `--detail summary`, and retained Evidence output. REA 6.9.0; no native analysis provider required for this metadata workflow.
- **Input build:** the live install reports FM27 27.1.0.2505117 in `docs/BUILD-C-WHAT-MOVED.md`; build C is provisional pending Steam verification.
- **Inputs:** `global-metadata.dat`, SHA-256 `D6D7158370979A67DBC94DB87CCFD7D624BB6D9EA7FBA87B929EBD250AB02069`, 15,803,356 bytes. `GameAssembly.dll`, SHA-256 `3F4A26C4869D6429D2E73C276ADC64BDFAF6F3C86CE44FE0DE93D14683A5D7E9`, 59,904,984 bytes. Original hashes matched again after analysis; no game files were changed.
- **Result:** metadata version 39; 31 sections; 143 assembly images; 20,104 types; 143,695 methods; 91,932 fields; 29,135 properties; 381 events; 137,768 parameters; 32,323 string literals. Ordinary method slots: 131,002 code addresses, 12,693 zero/no-body slots, and 0 unknown. Generic method instances were not requested.
- **UI evidence:** `UnityEngine.UIElementsModule.dll` contains `UIDocument` (66 methods), `PanelSettings` (75), `VisualElement` (426), `BaseVisualElementPanel` (93), `StyleSheet` (92), `VisualTreeAsset` (68), `VisualElementAsset` (16), and `VisualTreeUpdater` (8). `UIDocument` exposes `panelSettings`, `visualTreeAsset`, and `rootVisualElement`, and methods including `OnEnable`, `RecreateUI`, `AddRootVisualElementToTree`, and hierarchy-change handlers. `VisualTreeAsset` includes `Instantiate`, `CloneTree`, `ResolveTemplate`, and stylesheet-assignment methods. These names show shipped API surface, not FM27 call sites or runtime use.
- **Evidence:** [FM27 set C IL2CPP Evidence](evidence/fm27-set-c-il2cpp-20261117.json), Evidence ID `ev_8e8ffc9f5443bc7393765eb6995011224edddbb937e34e391b4fa005f141ed26`, SHA-256 `E8E6918D07A801B14E254FAFA0926068FC6377B708EA2D503150C409BB804CE0`.
- **Confidence:** derived from shipped artifacts; high for decoded names/counts and static address tables. No runtime behavior was measured.
- **Limitations:** build C is pending vanilla verification. The binary/metadata pairing is structurally matched by module name/count/token, not cryptographically proven. Generic method instances, invokers, and adjustor thunks are not linked. Metadata does not prove invocation, which component sets a UI property, runtime behavior, or safe customization paths.
- **Next:** restart Codex, verify the MCP tool catalog, and trace selected UI creation and styling paths. Repeat on a verified vanilla snapshot if either input hash changes.

## 2026-11-17 — Steam-verified baseline comparison

- **Steam verification:** owner-confirmed.
- **Active installation:** `C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27`.
- **Reported game version:** `27.1.0.2505117`, previously observed by the game inspector/startup and now bound to this installation by matching core hashes. The game was not launched for this check. Steam AppID `4530370`, Steam build ID `26620374`; Steam's build ID is not the FM version.
- **Core inputs:** current `GameAssembly.dll` (59,904,984 bytes; SHA-256 `3f4a26c4869d6429d2e73c276adc64bdfaf6f3c86ce44fe0de93d14683a5d7e9`) and `global-metadata.dat` (15,803,356 bytes; SHA-256 `d6d7158370979a67dbc94db87ccfd7d624bb6d9ea7fba87b929ebd250ab02069`) both **MATCH** set C.
- **UI bundles:** 44 selected layout/style/table/navigation/tactics/data/font/icon/image bundles all matched the archived set-C manifest by size and SHA-256. Current `catalog.hash` also matches `ccf4d25f06156f55e54a3548a6a2bb2d`.
- **Report:** [STAGE-2A1-BUILD-VERIFICATION.md](STAGE-2A1-BUILD-VERIFICATION.md) records paths, manifest identity, and each selected bundle hash.
- **Conclusion:** the retained metadata Evidence is byte-identical to the current Steam-verified installation for both core input files. Other installation files and all non-selected bundle entries were not exhaustively re-hashed; static identity does not establish runtime behavior.

## 2026-11-18 - Stage 3 (bundle modification, catalog, runtime validation)

Summary and map: [STAGE-3-SUMMARY.md](STAGE-3-SUMMARY.md). One entry per stage:

- **3A feasibility:** existing pipeline audited; one StyleSheet value round-tripped offline (`TacticsPositionFilledMediumForTacticsTile` width 36 to 48). Catalog CRC suspected; section 7 later corrected (erratum).
- **3B catalog:** record layout decoded from the files and matched to the Addressables 2.7.0 source; CRC field = CRC-32 of uncompressed content (534/534); composition (y 4 to 5) and texture (one pixel) round-trips pass; the unresolved Phase 6 precedent explained (sets A/B CRC 0).
- **3C offline catalog patch:** 4-byte CRC change in a copy; validated; never installed.
- **3D readiness:** cache folder is FM's SI Live catalog, unrelated; `manifest.dat` found (589/590 CRCs); static native inspection (approved) of `BuildVerifier`: opt-in via `--verify_build`, telemetry-only, no blocking calls; `SIAssetBundleProvider` retry-without-CRC path found; `RuntimeInitializeOnLoads.json` lists `BuildIntegrity.Initialize`.
- **3E first runtime test:** overlapping edit, bundle only; CRC mismatch logged, no other errors, Atmosphere tile disappeared, Training unmoved; restored. Required finding the Standard composition (window width, not resolution).
- **3F offline swap:** non-overlapping Training/Atmosphere swap, passes.
- **3G runtime swap:** CRC mismatch logged, tiles exchanged exactly, nothing else changed; restored and verified.
- **Files:** none of the game installation, cache, catalog, manifest or Studio code was left modified. Owner-run launches only; the assistant never launched the game.
- **Open:** direct observation of the retry, runtime tests for other asset types, behaviour after a game update.
