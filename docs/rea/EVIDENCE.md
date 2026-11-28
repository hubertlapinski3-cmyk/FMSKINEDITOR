# REA evidence register

This register separates upstream tool claims from FM27 observations. FM27 static evidence is recorded below; runtime behavior has not been established by REA.

| ID | Claim | Evidence | Confidence | Limitations |
|---|---|---|---|---|
| REA-DOC-1 | REA's published capability list includes static IL2CPP metadata decoding for versions 24, 27, 29, 31 and 39 | [Official repository](https://github.com/morluto/rea), capability list | High for the published claim | Does not prove FM27's metadata version, successful parsing, or native method analysis |
| REA-DOC-2 | REA setup supports Codex and previews configuration changes before approval | [Official installation guide](https://github.com/morluto/rea/blob/main/docs/getting-started/installation.md) | High for documented workflow | Exact installed version and local readiness not tested |
| REA-LOCAL-1 | REA was not available before setup at the start of this session | PATH check, Codex config inspection, session tool inventory, 2026-11-17; superseded by the setup below | High for the initial check | Does not establish availability in another profile or machine |
| FM27-REA-1 | Build-C metadata decodes as IL2CPP version 39; REA linked 143,695 ordinary method address slots from the supplied GameAssembly image | Retained Evidence `ev_8e8ffc9f5443bc7393765eb6995011224edddbb937e34e391b4fa005f141ed26`; hashes and counts in [INVESTIGATION-LOG.md](INVESTIGATION-LOG.md) | High for static metadata observations; derived for address links | Live build C is pending Steam verification; structural pairing is not cryptographic; no runtime behavior is established |
| FM27-REA-2 | Shipped metadata contains Unity UIElements APIs including UIDocument, VisualElement, PanelSettings, VisualTreeAsset, and stylesheet/tree operations | Same retained Evidence; filtered type and method records summarized in [INVESTIGATION-LOG.md](INVESTIGATION-LOG.md) | High for API presence in the shipped artifacts | Does not prove FM27 call sites, runtime hierarchy, invoked methods, or safe modding |

## Dated baseline verification — 2026-11-17

Owner-confirmed Steam verification was followed by a read-only hash comparison. The two source files for `FM27-REA-1` both **MATCH** the current installation, and 44 selected UI bundles plus the Addressables catalog hash match the archived set-C baseline. Detailed sizes, full paths, and hashes are in [STAGE-2A1-BUILD-VERIFICATION.md](STAGE-2A1-BUILD-VERIFICATION.md). The original “pending Steam verification” limitation records the state at the time the Evidence was first collected; the new comparison upgrades file-identity confidence only. No runtime behavior is established, and the entire installation/manifest was not exhaustively re-hashed.

## Evidence template for future entries

For every FM27 result record: identifier; question; exact target file(s) and SHA-256; game build; REA version; MCP tool/CLI operation and arguments; provider/version; raw output path and hash; observation; interpretation; confidence; limitations; independent cross-check; and whether the result was verified in game. Keep raw outputs immutable and do not include private saves or user data without a need.

## Stage 3 entries (2026-11-18, build 27.1.0.2505117, set C)

| ID | Claim | Evidence | Confidence | Limitations |
|---|---|---|---|---|
| FM27-S3-1 | UnityPy rebuilds set-C bundles with only the edited object changing (StyleSheet width, composition y, texture pixel) | `stage-3a-bundle-test-results.json`, `stage-3b-roundtrip-results.json`, `stage-3f-offline-results.json`; objects, PPtrs, container, dependencies compared | High (offline) | Output is not byte-identical; in-game proof only for compositions |
| FM27-S3-2 | The catalog bundle record's offset +0x08 is the CRC-32 of the uncompressed bundle content; +0x0c is the file size | `stage-3b-catalog-records.json`; 534/534 set-C records; stock Addressables 2.7.0 `SerializedData {hashId, bundleNameId, crc, bundleSize, commonId}` | High | Record tail (+0x14 onward) not decoded; FM embeds the package |
| FM27-S3-3 | Sets A/B carry CRC 0 or no options record; set C carries a nonzero CRC for every bundle | same file (sets A, B, C columns) | High | Only 5 records exist in A/B |
| FM27-S3-4 | A catalog copy can be patched in 4 bytes with all 534 records still valid | `stage-3c-catalog-patch-results.json`, `evidence/stage-3c/patch_catalog.py` | High (offline) | Never installed; `catalog.hash` derivation unknown |
| FM27-S3-5 | `BuildVerifier` runs only if the command line contains `--verify_build`; boot ignores its result; the failure event has one subscriber (`BuildIntegrity`), read only by `FMCrashReporter` as a crash attribute; no quit/exit/scene/dialog calls in the module | `stage-3d-buildverifier-analysis.json`, `STAGE-3D-ADDENDUM-BUILDVERIFIER.md`, `evidence/stage-3d/native/` | Medium-high (static disassembly) | Delegate/virtual targets and generic helpers unresolved; no runtime confirmation of the attribute |
| FM27-S3-6 | `manifest.dat` holds a whole-file CRC-32 for 589 of 590 `aa` files | `stage-3d-runtime-readiness.json`, `evidence/stage-3d/manifest.py` | High | Entry layout (25 bytes) not decoded |
| FM27-S3-7 | FM wraps the bundle provider (`SIAssetBundleProvider`) with a retry-without-CRC path | disassembly of `Provide`/`Retry`, `STAGE-3D-ADDENDUM-BUILDVERIFIER.md` section 6 | Medium (static) | Completion code not read |
| FM27-S3-8 | With the original catalog, a replaced composition bundle logs `CRC Mismatch ...` and the edited composition is still used | Stage 3E (`STAGE-3E-...`, overlapping edit: tile dropped) and Stage 3G (`STAGE-3G-...`, swap applied exactly); logs, screenshots, grid dumps in `evidence/stage-3e/` and `stage-3g/` | High for this build/edit | One edit class, one display setting; retry call not directly observed |
| FM27-S3-9 | The active Squad composition follows window width (Small at 1024 px, Standard at about 1440 px windowed Large UI, Large at 1920 px and above) | six baseline captures in `evidence/stage-3e/` | Medium-high | Thresholds not located exactly |
| FM27-S3-10 | The installed game was restored to stock after each test | `post-restore-inventory.json` equals `preflight-inventory.json` (3E and 3G), all 590 `aa` files | High | Steam verification not run |
