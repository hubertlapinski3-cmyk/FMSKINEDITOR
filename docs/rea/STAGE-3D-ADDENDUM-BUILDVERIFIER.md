# Stage 3D addendum - BuildVerifier static inspection (approved decompiler look)

**Scope:** the owner-approved, limited static inspection of `SI.UnityBuildVerification.BuildVerifier` / `BuildIntegrity`. **No game launch, no runtime test, no installation, no change to any game file, cache, manifest or Studio code.** Source of evidence: native code of `GameAssembly.dll` (SHA-256 `3f4a26c4869d6429d2e73c276adc64bdfaf6f3c86ce44fe0de93d14683a5d7e9`, build 27.1.0.2505117), read with the locally installed Python `pefile` and `capstone` libraries (nothing installed) plus REA's IL2CPP metadata views. **There is no decompiler provider here** (Ghidra, IDA and Kuna are not configured), so this is disassembly with method identities from metadata, not pseudocode. Scripts: `docs/rea/evidence/stage-3d/native/`; data: `stage-3d-buildverifier-analysis.json`.

## Conclusion

**Statically, the manifest mismatch is a low-risk, telemetry-level event, not a gate.** Confirmed in the native code:

1. The verifier **only runs if the process command line contains `--verify_build`** (literal confirmed, section 2); a normal launch goes straight to Addressables initialisation.
2. Even when it runs, **boot does not look at its result** and continues to `Addressables.InitializeAsync` (section 2).
3. Its failure event has **one subscriber**, `BuildIntegrity`, which only sets a state flag and records the file name (section 3).
4. `BuildIntegrity.get_Integrity` has **two readers, both in `FMCrashReporter`**, which attach it to the crash report as an attribute (section 4).
5. None of the 77 methods in the verifier module calls any quit/exit/kill/process API (section 5).

A second, bigger finding bears on the CRC question: **FM wraps the stock bundle provider in `SIAssetBundleProvider`, which has a retry-without-CRC path** (section 6). Together these move the expected outcome of the proposed test from "likely hard failure" to "tolerated by design, flagged in telemetry", with the limits listed in section 7. **The decision to run the test remains the owner's.**

## 1. Method identities (build 27.1, set C)

Metadata method index (REA) and virtual address (from the image's `methodPointers`; the mapping was validated: the module's first method index computed from image order is exactly 142,973 and its 77-method count equals the module's pointer count).

| Method | Index | VA |
|---|---|---|
| `BuildIntegrity.get_Integrity` | 142973 | `0x1819d4e10` |
| `BuildIntegrity.Initialize` | 142974 | `0x1819d4ac0` |
| `BuildIntegrity.Describe` | 142975 | `0x1819d4960` |
| `BuildIntegrity+<>c.<Initialize>b__7_0/1/2` | 142980-2 | `0x1819d7290` / `7330` / `73d0` |
| `BuildVerifier.add_OnFailure` (event, no `OnFailure` method exists) | 142986 | `0x1819d5b30` |
| `BuildVerifier..ctor` / `BeginVerify` / `ProcessVerify` / `ProcessFileAsync` | 142988-91 | `0x1819d5a50` / `5560` / `57a0` / `5720` |
| `<BeginVerify>d__18.MoveNext` / `<ProcessVerify>d__19.MoveNext` / `<ProcessFileAsync>d__20.MoveNext` | 143006 / 143038 / 143032 | `0x1819d5ce0` / `7050` / `6da0` |
| `<ProcessFileAsync>b__0` (per-file callback) | 143003 | `0x1819d74d0` |
| `BootToInit.<Start>d__6.MoveNext` | | `0x180a3e010` |
| `FMCrashReporter.Initialise` / `BeforeSendReport` | | `0x180a30fb0` / `0x180a30700` |
| `SIAssetBundleProvider.Provide` / `Retry` / `add_OnRetry` / `add_OnLoadFailed` | 143128 / 143129 / 143124 / 143126 | `0x1817454f0` / `56f0` / `59c0` / `5900` |

`ProcessVerify` and `BeginVerify` are thin wrappers that create C# iterator state machines; the logic is in their `MoveNext` methods. `OnFailure` is a static event (field after `s_blockingPaths`, `s_priorityPaths`).

## 2. Where verification starts and what happens after

`BootToInit.<Start>d__6.MoveNext`, state 0 (`0x180a3e060`): calls `Environment.GetCommandLineArgs()`, passes the array and a string literal to a helper (`0x180bd5500`) and tests the result (`test al, al; jne 0x180a3e375`).

- **True:** `0x180a3e375` builds paths from `Application.dataPath` (and a `Path.Combine` of it), constructs `BuildVerifier` (`.ctor`, the only caller of it in the binary) and calls `BeginVerify` (its only caller), yields the returned enumerator (`state = 1`).
- **False:** falls to `0x180a3e0ca`, `Addressables.InitializeAsync`.
- **After the verifier coroutine finishes** (state 1) the code jumps to the same `0x180a3e0ca` and carries on: the boot method never reads a verification result.

**Literal confirmed.** The string slots hold an encoded value; the decode is `index = (value & 0x1FFFFFFE) >> 1` (a first attempt with `value & 0x1FFFFFFF` gave implausible strings and was discarded). Slot `0xa0000961` gives literal 1200 = `--verify_build`; slot `0xa0000a11` gives literal 1288 = `..`, which is the right kind of value for the `Path.Combine(dataPath, "..")` argument that builds the second path, confirming the decode. So the gate is: command line contains `--verify_build` (the helper's exact semantics, array contains-check, is inferred from its arguments and use; it is a generic instantiation I did not read).

## 3. Failure path

`BuildVerifier.<ProcessFileAsync>b__0` and `<IndexFiles>d__21` use the `BuildVerifier` statics; the only code that subscribes to `OnFailure` is `BuildIntegrity.Initialize` (every function that references the `BuildVerifier` class slot is: `BootToInit`, `BuildIntegrity.Initialize`, `BuildVerifier` members). `BuildIntegrity.Initialize` registers three static lambdas:

| Lambda | Subscribed to | Effect |
|---|---|---|
| `b__7_0` | `SIAssetBundleProvider.OnRetry` | `state \|= 2`; adds `Path.GetFileName(path)` to a list (instance +0x18) |
| `b__7_1` | **`BuildVerifier.OnFailure`** | `state \|= 4`; adds the file name to the same list (+0x18) |
| `b__7_2` | `SIAssetBundleProvider.OnLoadFailed` | `state \|= 8`; adds the file name to a second list (+0x20) |

So verification failure only records state and a file name. **`BuildIntegrity.Initialize` runs on every launch.** It has no direct call site because it is a runtime-initialize method: `fm_Data\RuntimeInitializeOnLoads.json` lists `SI.UnityBuildVerification.BuildIntegrity.Initialize` (`loadTypes` 0 = after scene load). So the three subscriptions are always live. Consequences: bit 4 (verification failure) needs `--verify_build`; bits 2 (`OnRetry`) and 8 (`OnLoadFailed`) are set by the bundle provider on any launch, with no flag. That is still only the crash-report attribute (section 4). The same file lists no other `SI.UnityBuildVerification` entry, and `BuildVerifier` has a single construction site (section 2), so there is no second verifier entry point.

## 4. Who reads the integrity state

Complete set of direct call sites of `BuildIntegrity.get_Integrity` (scan of all `call/jmp rel32` in the code sections): `FMCrashReporter.Initialise` (passes it to `BacktraceCrashReporter.SetAttribute`) and `FMCrashReporter.BeforeSendReport` (adds it to the report's attributes next to a layer hash). Combined with the `build.integrity.state`, `verified`, `modified` literals, the state is a **crash-report attribute**. Nothing else reads it. Limit: calls through delegates or virtual dispatch would not appear in this scan.

## 5. Does failure block anything?

Across all 77 methods of `SI.UnityBuildVerification.dll`: 41 distinct named callees (file/dir/path, `Stopwatch`, `Time`, `GameObject`/`StartCoroutine`/`DontDestroyOnLoad`, `XxHash128`, `Force.Crc32`, `Delegate.Combine/Remove`, string helpers, `SIAssetBundleProvider.add_OnRetry/add_OnLoadFailed`). **No `Application.Quit`, `Environment.Exit`, `Process`, scene load, dialog or Addressables call.** 92 further direct targets are runtime helpers or generic instances that could not be named; 7 methods contain indirect calls (delegates/iterators). The verifier hashes paths with `XxHash128` (Base64 key) and CRCs file contents with `Force.Crc32` (consistent with the whole-file CRC-32 entries found in `manifest.dat`). Conclusion: within this module there is no startup or asset-loading block.

## 6. New: FM wraps the bundle provider and has a no-CRC retry path

`SI.Addressables.Runtime.SIAssetBundleProvider.Provide` (`0x1817454f0`) gets the location, tests whether its `Data` is an `AssetBundleRequestOptions` and whether the options' CRC field (`+0x18`) is nonzero:
- **CRC nonzero:** creates `SI.AddressablesBridge.RetryingProviderOperation` and calls the stock `AssetBundleProvider.Provide` with the wrapped handle.
- **CRC zero or no options:** creates `NoCrcProviderOperation` and calls stock `Provide`.

`Retry` (`0x1817456f0`) invokes the `OnRetry` event (flag 2 in `BuildIntegrity`) and re-provides through `NoCrcProviderOperation`; `OnLoadFailed` leads to flag 8. This is FM's own tolerant-load design: a bundle that fails with a CRC is retried without the CRC and the incident is recorded in the integrity attribute.

**Limits:** the completion logic (`RetryingProviderOperation.ProviderCompleted`, `NoCrcProviderOperation.ProviderCompleted`) is generic code with no linked body in the method-pointer table, so it was not read. I did not confirm that the retry triggers on a CRC mismatch (as opposed to any load failure), what `NoCrcProviderOperation` changes in the options, or that the retry succeeds. `Retry` has no direct callers (it is reached through delegate/generic code). The design strongly suggests tolerance; it is not proven.

## 7. What this means for the proposed test (not executed)

- The `manifest.dat` mismatch (two files: the bundle and `catalog.bin`) is, by the code read, **not acted on** at a normal launch and, even with verification enabled, only affects a crash-report attribute. No evidence it blocks startup, asset loading or any feature.
- Expected CRC behaviour: with the patched catalog the CRC matches, so no retry; with the original catalog the CRC mismatches and FM's own path likely retries without CRC. That suggests the catalog patch may be **unnecessary**, and that a **bundle-only** test (one changed file instead of two) is worth considering, because it would also exercise the retry path. This is an inference to be tested, not a finding.
- **Observation table change (applied to the Stage 3D report 7.8):** with FM's retry path, a changed tile no longer shows which path ran: it could be a matching CRC (patched catalog) or a CRC mismatch followed by a successful no-CRC retry. The discriminator is the Unity log: a native CRC-mismatch error for `ui-tileslayouts_assets_all` in `Player.log` while the tile moved means the retry path ran. The exact message for this Unity build (6000.3.18f1) is unverified. No FM log line for `OnRetry` was found; the retry sets only the crash attribute.
- BepInEx and plugins remain a separate confounder; untouched.

## 8. Remaining uncertainties and limits

1. Whether anything else (a launcher, Steam shortcut options, the SI Live backend) passes `--verify_build` or consumes the crash attribute. The current Steam launch options were not inspected.
2. (closed) `BuildIntegrity.Initialize` is a runtime-initialize method and runs every launch.
3. The unread generic completion code (`RetryingProviderOperation`, `NoCrcProviderOperation`) and the 92 unnamed helper targets.
4. Delegate/virtual call targets are not resolved in this static pass; names shared by identical-code-folded functions (e.g. delegate constructors) are aliases, not callees.
5. Static analysis only: no confirmation that the code behaves this way at runtime.

## 9. Decision gate

Evidence supports treating the manifest mismatch as an acceptable, low-impact test risk (telemetry attribute only, verification only with `--verify_build`, no blocking calls found). A retry on CRC mismatch would also set the integrity attribute on a normal launch, since `OnRetry` is subscribed on every launch. The remaining unknowns concern the load path (retry without CRC), which the test itself would observe. **Do not replace either file until the owner decides.** Options for the owner: (a) run the two-file test as specified; (b) run a bundle-only test first (smaller change, exercises FM's retry); (c) approve a further static look at the generic provider-operation code before any test.
