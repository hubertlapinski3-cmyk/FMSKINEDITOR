"""Stage 3 documentation update (docs only)."""
R = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor"
D = R + r"\docs\rea"


def rd(p): return open(p, encoding="utf-8").read()
def wr(p, s): open(p, "w", encoding="utf-8").write(s)


# ---- CAPABILITY-MATRIX
p = D + r"\CAPABILITY-MATRIX.md"
s = rd(p)
s = s.replace("Static metadata inspection has been completed for the recorded build-C inputs; runtime findings remain open.",
              "Static metadata inspection and the Stage 3 bundle-replacement work (see [STAGE-3-SUMMARY.md](STAGE-3-SUMMARY.md)) are complete for build 27.1.0.2505117; one runtime experiment class (composition position edits) is verified in game.")
s = s.replace("| GameAssembly native methods, pseudocode, calls and references | Address linking is built into the IL2CPP metadata inspection; pseudocode/xrefs require a native analysis provider | Method address table linked; code, call graph, and pseudocode not investigated | No Ghidra/Hopper/IDA/Kuna provider configured; metadata-to-binary structural match is not cryptographic |",
              "| GameAssembly native methods, pseudocode, calls and references | Address linking is built into the IL2CPP metadata inspection; pseudocode/xrefs require a native analysis provider | **Method addresses linked and used; disassembly of `BuildVerifier`, `BuildIntegrity`, `BootToInit`, `SIAssetBundleProvider.Provide/Retry` done with local `pefile`+`capstone`** (Stage 3D addendum); no pseudocode | No Ghidra/Hopper/IDA/Kuna provider configured; generic method bodies have no linked pointer; scope was approved narrowly |")
s = s.replace("| AssetBundles and serialized Unity objects | Not claimed as a universal REA format capability | Continue UnityPy | REA must not replace validated UnityPy tooling absent format-specific evidence |",
              "| AssetBundles and serialized Unity objects | Not claimed as a universal REA format capability | **UnityPy + existing Studio tooling read and rebuilt bundles faithfully (StyleSheet, composition, texture); composition edit verified in game** | REA is not used for bundles; catalog (`catalog.bin`) decoded with project scripts against Addressables 2.7.0 source |")
s = s.replace("| Safe modification of code-driven UI | No capability claim | Not established | Requires a working, reversible proof of concept; no executable modification planned |",
              "| Safe modification of code-driven UI | No capability claim | Not established | No code was modified; only serialized data in a replaced bundle. Reversible procedure proven (3E, 3G) |\n| Replacing a bundle in the install (catalog untouched) | n/a | **Works for composition data on 27.1**: Unity logs a CRC mismatch, FM still uses the modified bundle (3G); retry method not directly observed | One build, one asset type; game update or Steam verification restores/invalidates; `manifest.dat` mismatch is telemetry-level per static analysis |\n| Patching `catalog.bin` CRC | n/a | Mechanically clean offline (3C); **not needed and never installed** | Do not edit catalog; `catalog.hash` derivation unknown |\n| StyleSheet / texture edits in game | n/a | Offline round-trips pass (3A, 3B); **no in-game result on 27.1** | Needs a runtime test per asset type |")
s = s.replace("| Serialized layout and tile edits | Possible through serialized asset modification, with feature-specific validation | Existing UnityPy editor paths; safety and compatibility gates still apply |",
              "| Serialized layout and tile edits | **Verified in game for composition cell positions** (3G); other layout edits need their own validation | Existing UnityPy editor paths; edit must target the active composition (Standard/Large/Small depends on window width); no overlapping cells |")
wr(p, s)

# ---- EVIDENCE register: append
p = D + r"\EVIDENCE.md"
s = rd(p)
s += r'''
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
'''
wr(p, s)

# ---- INVESTIGATION-LOG: append
p = D + r"\INVESTIGATION-LOG.md"
s = rd(p)
s += r'''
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
'''
wr(p, s)

# ---- ARCHITECTURE: add Stage 3 section before Sources
p = D + r"\ARCHITECTURE.md"
s = rd(p)
add = r'''## Stage 3 boundary update (2026-11-18)

- Unchanged: UnityPy and the existing Studio tooling own bundle reading and rebuilding. REA supplied the IL2CPP metadata views (type/method/image tables, string literals) used to find methods; native code was read with the locally installed Python `pefile` and `capstone` because no REA native provider is configured (decompiler use was approved narrowly and recorded).
- New: the Addressables catalog (`catalog.bin`) is decoded by project scripts (`evidence/stage-3b/decode_catalog.py`) checked against the Addressables 2.7.0 source; FM embeds that package and wraps its bundle provider (`SI.Addressables.Runtime.SIAssetBundleProvider`), so stock source is context, not proof.
- Runtime changes to the game were limited to temporary single-file bundle replacement with backup and restore, always owner-launched; see [STAGE-3-SUMMARY.md](STAGE-3-SUMMARY.md) for the procedure and limits.

'''
s = s.replace("## Sources", add + "## Sources", 1)
wr(p, s)

# ---- README (one line)
p = R + r"\README.md"
s = rd(p)
old = "Record evidence and limits in `docs/rea/`."
if old in s and "STAGE-3-SUMMARY" not in s:
    s = s.replace(old, old + " Bundle-replacement findings (Stage 3, verified in game for composition edits) are summarised in `docs/rea/STAGE-3-SUMMARY.md`.", 1)
wr(p, s)

# ---- LEARNINGS: append
p = R + r"\LEARNINGS.md"
s = rd(p)
s += r'''

## Stage 3 findings, 2026-11-18 (bundle replacement on build 27.1; details in docs/rea/STAGE-3-SUMMARY.md)

- `catalog.bin` records: offset +0x08 = CRC-32 of the **uncompressed** bundle bytes, +0x0c = file size. Set C (27.1) has a nonzero CRC for all 534 bundles; sets A/B (earlier builds) had CRC 0 or no record. This is why the Phase 6 in-place replacements worked on the old catalog.
- On 27.1 a replaced bundle with the catalog untouched logs `CRC Mismatch. Provided X, calculated Y from data. Will not load AssetBundle ...` but the game still uses the modified bundle (verified for composition position edits, Stage 3G). FM wraps the stock provider with a no-CRC retry path; the retry itself was not observed. Do not edit the catalog.
- Earlier statement in this file that a no-op re-save loaded fine and that composition geometry in game was unproven: composition **position** edits are now proven in game (swap of two tiles). Size edits remain blocked.
- Overlapping cells in a composition make the grid drop a tile. Move cells only to free positions (swap or reposition without overlap).
- Which composition is active depends on window width in UI units: about 1024 px wide gives Small, about 1440 px wide windowed with Large UI gives Standard, 1920 px and wider gives Large (Large UI is the smallest grid). Test an edit at the setting that activates its composition.
- `fm_Data\manifest.dat` has whole-file CRC-32s for 589/590 `aa` files; FM's `BuildVerifier` only runs with `--verify_build` and only sets a crash-report attribute. The shutdown NullReferenceException in `ColourSpaceConverter.OnDisable` is normal.
- Use `fm_find` to locate the grid root; its index changes between launches (P2, P4).
- Tools: `pefile`/`capstone` are available locally for native reads; string literal slots decode as `(slot & 0x1FFFFFFE) >> 1`.
'''
wr(p, s)
print("done")
