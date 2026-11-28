# Stage 3G - Non-Overlapping Composition Swap Runtime Validation: FINAL SUMMARY

**Result: SUCCESS (outcome A). Original bundle restored and verified.**

| Item | Value |
|---|---|
| Build / display | 27.1.0.2505117; 1440x900 windowed, Large UI |
| Original / restored SHA-256 | `569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6` (both) |
| Replacement SHA-256 | `9420942fee00dbf9852cc1def96933ed3787aadf41ad2af4623065fb10bcaa84` |
| Backup | `Documents\FMSKINSTUDIO\stage3g-backup-20261118T100945\ui-tileslayouts_assets_all.bundle`, verified |
| Other files | `catalog.bin`, `catalog.hash`, `settings.json`, `manifest.dat`, cache files, `GameAssembly.dll`, `fm.exe` unchanged; all 590 `aa` files match the preflight after restore; the game changed no `aa` file |

**Observed:** `CRC Mismatch. Provided 3949995c, calculated bb1e5719 from data. Will not load AssetBundle '...ui-tileslayouts_assets_all.bundle'`, no other relevant log entry. Training moved from y 436.4 to **600.5** and Atmosphere from 600.5 to **436.4** (both 148 high, both visible, no overlap, Tactics/Human Actions/overview unchanged).

**Conclusion:** FM27 build 27.1 loads an edited composition from a replaced bundle with the original catalog (CRC `3949995c`), despite Unity's CRC rejection. This is strong evidence of a successful no-CRC load, consistent with `SIAssetBundleProvider`'s retry design; the retry call itself was not observed. The Stage 3E disappearing Atmosphere tile is consistent with the layout resolving the overlap that edit created.

**Caveats:** one run, one edit, one build and display configuration; no integrity effect was visible but the crash-report attribute is not observable here; a game update changes the hashes; the Standard composition only shows at 1440x900 windowed with Large UI, so the edit is invisible at the owner's 2K setting. The owner returns the display to 2K.

No further runtime test, catalog patch or two-file test was run. Evidence: `evidence/stage-3g/`; data: `stage-3g-nonoverlap-runtime-results.json`.

---

# Stage 3G - Non-Overlapping Composition Swap Runtime Validation

(Checkpoint record, superseded by the summary above.)

Preflight passed: game closed, Steam idle (StateFlags 4, nothing downloading), no launch options or `--verify_build`, build 27.1.0.2505117, installed bundle and `catalog.bin` at their expected hashes, `aa\` inventory (590 files) identical to the Stage 3E post-restore state.

Install (2026-11-18 10:09:45): backup `Documents\FMSKINSTUDIO\stage3g-backup-20261118T100945\ui-tileslayouts_assets_all.bundle` verified `569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6`; installed bundle verified `9420942fee00dbf9852cc1def96933ed3787aadf41ad2af4623065fb10bcaa84`. Only the target bundle differs across the 590 `aa` files; `catalog.bin`, `catalog.hash`, `settings.json`, `manifest.dat`, cache files, `GameAssembly.dll`, `fm.exe` unchanged.

Expected at 1440x900 windowed, Large UI (Stage 3E baseline: grid top 108.1, row pitch 82): Tactics y 108.1 (row 0); **Atmosphere y about 436.1 (row 4); Training y about 600.1 (row 6)**; both 148 high, both visible, no overlap. Expected log line: `CRC Mismatch. Provided 3949995c, calculated bb1e5719 ...`.

## Observation (about 10:12, game launched by the owner, 1440x900 windowed, Large UI)

Evidence: `stage3g-post-squad.png`, `stage3g-post-grid.json`, `post-Player.log`, `post-BepInEx-LogOutput.log`.

| Tile | Baseline y | Observed y | Height |
|---|---|---|---|
| Tactics | 108.1 | 108.1 | 312.1 |
| Training | 436.4 | **600.5** | 148 |
| Atmosphere | 600.5 | **436.4** | 148 |

Human Actions and the overview are unchanged. Both tiles are present and visible (confirmed by a full UI-tree scan and the screenshot: the Dynamics tile sits directly under Tactics, Training below it), with no overlap. Log: `CRC Mismatch. Provided 3949995c, calculated bb1e5719 from data. Will not load AssetBundle 'aa\StandaloneWindows64\ui-tileslayouts_assets_all.bundle'` (line 25) and nothing else relevant.

**Outcome A.** The modified composition was loaded even though Unity refused the CRC-checked load. That is strong evidence of a successful load through a no-CRC path, consistent with FM's `SIAssetBundleProvider` retry design. No log line shows the retry itself, so the retry method is not directly observed. Restoration follows once the owner closes the game.
