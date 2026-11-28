# REA capability matrix for FM27 work

The matrix separates upstream tool capability from FM27 findings. Static metadata inspection and the Stage 3 bundle-replacement work (see [STAGE-3-SUMMARY.md](STAGE-3-SUMMARY.md)) are complete for build 27.1.0.2505117; one runtime experiment class (composition position edits) is verified in game.

| Investigation | REA status | FM27 status | Evidence / limitation |
|---|---|---|---|
| IL2CPP metadata: image, type and method names/indexes | Documented for metadata versions 24, 27, 29, 31 and 39 | **Investigated: version 39 parsed; 20,104 types and 143,695 methods** | Static result is for provisional build C; see retained Evidence and source hashes in `INVESTIGATION-LOG.md` |
| GameAssembly native methods, pseudocode, calls and references | Address linking is built into the IL2CPP metadata inspection; pseudocode/xrefs require a native analysis provider | **Method addresses linked and used; disassembly of `BuildVerifier`, `BuildIntegrity`, `BootToInit`, `SIAssetBundleProvider.Provide/Retry` done with local `pefile`+`capstone`** (Stage 3D addendum); no pseudocode | No Ghidra/Hopper/IDA/Kuna provider configured; generic method bodies have no linked pointer; scope was approved narrowly |
| UI classes and component relationships | Potentially inferable from metadata/references | **API surface identified; runtime relationships not investigated** | UIDocument, VisualElement, PanelSettings, and VisualTreeAsset exist; static names do not establish FM27 call sites or runtime hierarchy |
| Runtime UI behavior and element creation | REA documents runtime/process workflows generally | Not investigated | Must identify a supported workflow and effects before use; no runtime experiment performed |
| USS/UXML versus code control | Not directly established by metadata capability | Existing project has bundle evidence; REA cross-check pending | Use UnityPy/layout dump for serialized UI; runtime observation needed for code-driven claims |
| AssetBundles and serialized Unity objects | Not claimed as a universal REA format capability | **UnityPy + existing Studio tooling read and rebuilt bundles faithfully (StyleSheet, composition, texture); composition edit verified in game** | REA is not used for bundles; catalog (`catalog.bin`) decoded with project scripts against Addressables 2.7.0 source |
| Safe modification of code-driven UI | No capability claim | Not established | No code was modified; only serialized data in a replaced bundle. Reversible procedure proven (3E, 3G) |
| Replacing a bundle in the install (catalog untouched) | n/a | **Works for composition data on 27.1**: Unity logs a CRC mismatch, FM still uses the modified bundle (3G); retry method not directly observed | One build, one asset type; game update or Steam verification restores/invalidates; `manifest.dat` mismatch is telemetry-level per static analysis |
| Patching `catalog.bin` CRC | n/a | Mechanically clean offline (3C); **not needed and never installed** | Do not edit catalog; `catalog.hash` derivation unknown |
| StyleSheet / texture edits in game | n/a | Offline round-trips pass (3A, 3B); **no in-game result on 27.1** | Needs a runtime test per asset type |

## User-requested customization classes

| Possibility | Current classification | Basis |
|---|---|---|
| Theme/color/style edits in skin-accessible USS | Supported by existing skinning | Existing application and release documentation; subject to per-element in-game verification |
| Serialized layout and tile edits | **Verified in game for composition cell positions** (3G); other layout edits need their own validation | Existing UnityPy editor paths; edit must target the active composition (Standard/Large/Small depends on window width); no overlapping cells |
| Add/remove/resize tiles at runtime | Potentially possible through runtime modification | Third-party Tile Organiser decompile is recorded in LEARNINGS as hypothesis/reference, not an FM Skin Studio proof of concept |
| New panels, custom navigation, data-backed cards/statistics | Requires further research | No validated data/API injection path in the current evidence |
| Arbitrary code-driven UI changes | Not currently feasible in the skin-only route | Existing evidence distinguishes code-driven surfaces; runtime routes remain unvalidated |

Reclassify only when new, reproducible evidence exists. Record source hashes, tool/version, exact observation, confidence, and limits in [EVIDENCE.md](EVIDENCE.md).
