# REA investigation: architecture

Status: **REA 6.9.0 is configured for Codex; restart Codex to load the MCP tools.** A first static IL2CPP metadata inspection has been performed on byte-identical temporary copies of the current game files. Findings and retained Evidence are in [INVESTIGATION-LOG.md](INVESTIGATION-LOG.md). The game build status at initial inspection was provisional pending Steam verification.

**Verification update (2026-11-17):** the owner confirmed Steam verification. The current core metadata inputs and 44 selected UI bundles match set C by SHA-256; see [the verification report](STAGE-2A1-BUILD-VERIFICATION.md). This is a scoped file-identity result, not a full installation hash audit or runtime finding.

## REA's documented scope

The official REA repository describes a local MCP server and CLI for reverse engineering binaries, applications, and runtime behavior. Its published capability list includes static decoding of Unity `global-metadata.dat` metadata for IL2CPP versions 24, 27, 29, 31, and 39. Native code analysis is a separate capability requiring a configured provider such as Ghidra, Hopper, IDA, or Kuna. Static metadata decoding does not establish that GameAssembly methods can be decompiled or that runtime UI behavior can be observed.

## FM27 boundary

- UnityPy and the existing bundle pipeline remain authoritative for AssetBundle and serialized Unity object inspection.
- REA supplements UnityPy for IL2CPP metadata and supported native-analysis tasks.
- Static class/method and API-surface findings are documented in the investigation log; invocation, UI control, and runtime behavior remain unverified.
- Inputs must be copied from a clean, hash-recorded game snapshot. Investigation must not write to the game installation.

## Readiness gate

1. Confirm the Codex MCP registration and bundled skill with `npx rea-agents doctor --client codex --skill --json`.
2. Restart Codex and inspect the REA MCP tool catalog.
3. Record REA version, tool names, provider, and target hashes for each analysis.

The official `npx rea-agents setup --client codex` completed. The scoped doctor check passed for Codex registration and the installed skill. Optional native providers remain unconfigured. The IL2CPP metadata decoder used here does not require a native analysis provider.

## Evidence workflow

Inspect copied `GameAssembly.dll` and `global-metadata.dat` independently. Capture tool output and hashes, then cross-check class/method names against Unity metadata and existing FM27 inspector observations. Keep static findings, observed runtime behavior, and hypotheses in separate records. Never infer that a method or class is reachable or safe to modify merely because metadata names it.

## Stage 3 boundary update (2026-11-18)

- Unchanged: UnityPy and the existing Studio tooling own bundle reading and rebuilding. REA supplied the IL2CPP metadata views (type/method/image tables, string literals) used to find methods; native code was read with the locally installed Python `pefile` and `capstone` because no REA native provider is configured (decompiler use was approved narrowly and recorded).
- New: the Addressables catalog (`catalog.bin`) is decoded by project scripts (`evidence/stage-3b/decode_catalog.py`) checked against the Addressables 2.7.0 source; FM embeds that package and wraps its bundle provider (`SI.Addressables.Runtime.SIAssetBundleProvider`), so stock source is context, not proof.
- Runtime changes to the game were limited to temporary single-file bundle replacement with backup and restore, always owner-launched; see [STAGE-3-SUMMARY.md](STAGE-3-SUMMARY.md) for the procedure and limits.

## Sources

- [Official REA repository and capability overview](https://github.com/morluto/rea)
- [Official REA installation and setup guide](https://github.com/morluto/rea/blob/main/docs/getting-started/installation.md)

Confidence: high for the description of REA's published capabilities; none for FM27-specific behavior. Limitation: upstream REA evolves quickly; re-check version-specific capability availability when setup is performed.
