# Stage 3E - Bundle-Only CRC Retry Runtime Test: FINAL SUMMARY

**Result: ABORTED (outcome E) with findings. Original bundle restored and verified. Only the authorised bundle was ever replaced.**

| Item | Value |
|---|---|
| Build | 27.1.0.2505117 (Unity 6000.3.18f1-custom) |
| Test condition | 1440x900 windowed, Large UI (the only setting that produced the Standard composition; 1080p/1200p/2K gave Large, 1024x768 Small) |
| Original / restored SHA-256 | `569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6` (both) |
| Replacement SHA-256 | `ec4876b29de9f1a6b33ef19f5901c3d07a6552687233e557c286b80559478b31` |
| Backup | `Documents\FMSKINSTUDIO\stage3e-backup-20261118T095444\ui-tileslayouts_assets_all.bundle`, verified |
| Other files | `catalog.bin`, `catalog.hash`, `settings.json`, `manifest.dat`, cache files, `GameAssembly.dll`, `fm.exe`: unchanged throughout; no `aa` file changed by the game; the whole `aa` inventory equals the preflight after restore |

**Observed**
- `CRC Mismatch. Provided 3949995c, calculated 71f3eb63 from data. Will not load AssetBundle '...ui-tileslayouts_assets_all.bundle'`: Unity enforces the catalog CRC for local bundles in this game build (the Stage 3B/3D expectation was right).
- No later error of any kind (no second mismatch, provider failure, catalog or integrity message, startup failure); the game started and drew the Squad screen. No log line shows a retry; whether the retry-without-CRC path ran is **not proven**.
- **Training did not move** (y 436.4, row 4, same as baseline). Tactics, Human Actions and the overview were unchanged.
- **The Atmosphere (Dynamics) tile was missing** from the Squad grid and the whole UI tree (it was present in every baseline).

**Does it support the retry hypothesis?** Partly. The mismatch is real and nothing failed afterwards, which fits a successful no-CRC retry, and a composition-driven side effect (a missing tile) is hard to explain unless the modified composition was loaded. But the intended geometry was not seen, no log shows the retry, and the cause of the missing tile is unproven. Leading hypothesis: the edited Standard composition (Training moved to row 5) overlaps Atmosphere (row 6), and the layout system resolved the overlap by dropping Atmosphere while keeping Training at row 4. The overlap was a design choice of the experiment; a non-overlapping edit (for example swapping Training and Atmosphere) would test the retry path more cleanly.

**Integrity/cache/unexpected changes:** none found. The shutdown `NullReferenceException` in `ColourSpaceConverter.OnDisable` is in the stock baseline session too.

**Decisions for the owner** (no second test is run without approval): (a) a non-overlapping edit built offline first; (b) a further static read of the retry/completion code; (c) stop here. Evidence is in `docs/rea/evidence/stage-3e/`; data in `stage-3e-bundle-only-test-results.json`. The log excerpt and timestamps are in the observation section below.

---

# Stage 3E - Bundle-Only CRC Retry Runtime Test

**Executive result: ABORTED (outcome E, unexpected behaviour) with findings. The test ran once; the original bundle is restored and verified. Intended change (Training y 4 to 5) NOT observed; the CRC mismatch WAS observed; the Atmosphere tile disappeared. This section was written first and is superseded by the summary below. No installed file was modified, no backup or install was made, the game was not launched, and the original bundle is still installed.**

## Preflight (read-only): done

| Check | Result |
|---|---|
| Game process | not running (`fm.exe` absent from the process list) |
| Steam | `appmanifest_4530370`: StateFlags 4 (installed), UpdateResult 0, BytesToDownload = BytesDownloaded, `steamapps\downloading` empty. The Steam client is open and auto-update is on its default, so a new build could still start an update |
| `--verify_build` | Steam `localconfig.vdf` has no `LaunchOptions` entry and no `verify_build` text; the Desktop and Start Menu shortcuts are plain `steam://rungameid/4530370`; `doorstop_config.ini` adds no game arguments. Ruled out as far as the files show (not observed at runtime) |
| Installed target bundle | SHA-256 `569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6`, 933,527 B: matches |
| Replacement bundle | SHA-256 `ec4876b29de9f1a6b33ef19f5901c3d07a6552687233e557c286b80559478b31`, 941,549 B: matches |
| `catalog.bin` | `7e83abcb289a0401504faf6a6f7dbe092c6663670155962a4576bcc1101ab12d`: matches |
| Controls | `manifest.dat` `bb4db720...b3ab`, `catalog.hash` `da9456cc...a092`, `settings.json` `3a74d3cb...`, cache `-1323679235.bin` `e2c32fc2...` and `.hash` `e94edee0...`: all as in Stage 3D |
| `aa\` inventory | 590 files with size, mtime and SHA-256: `evidence/stage-3e/preflight-inventory.json` (`inventory.py`) |

## Why it stopped

Preflight items 9 and 10 and section 4 need a **stock baseline from the running game** (Training at y=4, Atmosphere at y=6, Standard breakpoint confirmed from geometry, screenshot and inspector output). The game is not running (`fm_status`: inspector pipe offline) and I may not launch it. Without a confirmed Standard baseline the test would not be reliable, so nothing was changed.

## To continue

1. Launch FM27 through Steam normally (no launch options), open the **Squad** screen at the window size and UI scale you want to keep for the whole test, and tell me.
2. I capture the baseline read-only (screenshot, `fm_get_screen` / `fm_dump_tree` for Training, Atmosphere and Tactics; confirm Standard from the geometry) and copy `Player.log` and the BepInEx `LogOutput.log`.
3. You close the game. I then back up, install the one bundle, verify the hashes and stop at the launch checkpoint. After your observation I restore and write the final report.

Evidence folder: `docs/rea/evidence/stage-3e/`. Results: `stage-3e-bundle-only-test-results.json`.

## Baseline captured (2026-11-18 09:40, game running, build 27.1.0.2505117)

Files (all in `docs/rea/evidence/stage-3e/`): `stage3e-baseline-squad.png` (2560x1440), `stage3e-baseline-grid.json` (`fm_dump_tree` of the grid), `baseline-get_screen.json`, `baseline-Player.log`, `baseline-BepInEx-LogOutput.log` (hashes in the results JSON). No file was modified.

Grid element bounds (UI units; row pitch about 82):

| Tile | x, y | w x h |
|---|---|---|
| Tactics | 2160.2, 97.7 | 311.5 x 311.5 (4 rows) |
| Training | 2160.2, 425.8 | 311.5 x 311.5 (**4 rows**) |
| Atmosphere | 2160.2, 753.9 | 311.5 x 147.5 (2 rows, at row 8) |
| HumanActionsControlPanelBlock | 28.3, 97.7 | 2115.2 x 66.4 |
| FirstTeamOverview | 28.3, 179.7 | 2115.2 x 1213.9 |

## Result of the breakpoint check: Large, not Standard

From the bundle, the compositions are: **Large** Tactics (16,0,4,4), Training (16,4,4,4), Atmosphere (16,8,4,2); **Standard** Tactics (12,0,4,4), Training (12,4,**4,2**), Atmosphere (12,6,4,2). The observed Training is four rows tall and Atmosphere starts at row 8 (753.9 = 97.7 + 8 x 82), so the active composition is `SquadComposition-Large` (breakpoint 3). The replacement bundle only edits `SquadComposition-Standard`, so at this window size and UI scale **no visible change would be expected** (outcome D, inconclusive). Per section 4 the test does not proceed on an unconfirmed or wrong breakpoint.

The Standard baseline the task expected (Training y=4, Atmosphere y=6) was not observed.

## To continue

Make the Squad screen use the Standard composition: reduce the game window (or raise the UI scale) until the right column shows Tactics (4 rows), then **Training only 2 rows tall**, with Atmosphere directly below it. Keep that size fixed and tell me; I will re-capture the baseline and confirm Standard from the geometry (Training y at row 4, Atmosphere at row 6). I will not edit the Large composition: that would be a different bundle and a new offline round-trip, outside this stage's authorisation.

## Second baseline attempt (owner set Medium UI)

`stage3e-baseline2-squad.png`, `stage3e-baseline2-grid.json`. The grid got narrower (content width 2057 vs 2469 UI units) but the right column is unchanged in rows: Tactics 4, **Training 4**, Atmosphere at row 8, plus an extra `SquadHierachy` tile at row 10. Still the Large composition, not Standard. No file modified.

## Third baseline attempt (2K, Large UI)

`stage3e-baseline3-squad.png`, `stage3e-baseline3-grid.json`. Training is still 4 rows tall and Atmosphere starts at row 8, so still Large. The left block is now exactly 16 columns (1296.1 wide), i.e. the grid is at Large's natural 20 x 10 cell size, so a little less space should flip it to Standard. No file modified.

## Fourth baseline attempt (1920x1080, Large UI)

Identical geometry in UI units to 2560x1440 at Large (Training 4 rows, Atmosphere row 8): at 16:9 the window size does not matter, only the UI scale. Still Large. Unverified hypothesis: the breakpoint follows the number of grid columns, so a narrower aspect ratio (for example 16:10) at Large UI could give Standard. No file modified.

## Fifth baseline attempt (1024x768)

`stage3e-baseline5-squad.png`, `stage3e-baseline5-grid.json`. Tactics, Training and Atmosphere sit side by side in one row at y=599 (x 28, 356, 684; each 312 x 148), with the overview above: this is `SquadComposition-Small` (breakpoint 1), still not Standard. So 4:3 at this size gives Small (12 columns), 16:9 at 1080p-class gives Large (20 columns); Standard (16 columns) should be in between (unverified). No file modified.

## Sixth baseline attempt (1920x1200 windowed, Large UI)

`stage3e-baseline6-squad.png`, `stage3e-baseline6-grid.json`. Still Large with the same grid width (1648.5 units) as 1920x1080 and 2560x1440: the width in UI units follows the window width (not height or aspect). Unverified inference: below about 1680 px of width the scale stays 1.0, so a window about 1400-1600 px wide should give the Standard (16-column) grid. No file modified.

## Final baseline: Standard confirmed (1440x900 windowed, Large UI)

`stage3e-baseline7-squad.png`, `stage3e-baseline7-grid.json`, `baseline-final-Player.log`, `baseline-final-BepInEx-LogOutput.log`.

| Tile | x, y | w x h | Row |
|---|---|---|---|
| Tactics | 1018.8, 108.1 | 312.1 x 312.1 | 0, 4 rows |
| Training | 1018.8, 436.4 | 312.1 x **148** | **4**, 2 rows |
| Atmosphere | 1018.8, 600.5 | 312.1 x 148 | **6**, 2 rows |
| HumanActionsControlPanelBlock | 35.1, 108.1 | 967.6 x 66.4 | 12 columns wide |

Row pitch 82 from y=108.1: Training 436.1, Atmosphere 600.1. This matches `SquadComposition-Standard`. **Expected after the replacement:** Training top about y=518.4 (row 5), height 148, overlapping Atmosphere (top 600.5) by about 66 units; every other tile unchanged. Next: owner closes FM27 (keeping this window setting), then backup and install.

## Install (2026-11-18 09:54:44) - owner launch checkpoint

Game closed (no `fm.exe`), preflight hashes re-verified. Backup `Documents\FMSKINSTUDIO\stage3e-backup-20261118T095444\ui-tileslayouts_assets_all.bundle` verified `569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6`. Installed bundle verified `ec4876b29de9f1a6b33ef19f5901c3d07a6552687233e557c286b80559478b31`. Across all 590 `aa` files only the target bundle differs; `catalog.bin`, `catalog.hash`, `settings.json`, `manifest.dat`, the cache files, `GameAssembly.dll` and `fm.exe` are unchanged. Restore with `python evidence/stage-3e/install_one_bundle.py restore` (game closed).

## Runtime observation (game launched by the owner, about 09:56)

Evidence: `stage3e-post-squad.png`, `stage3e-post-grid.json`, `stage3e-post2-grid.json`, `post-Player.log`, `post-BepInEx-LogOutput.log`.

- **CRC mismatch logged:** `CRC Mismatch. Provided 3949995c, calculated 71f3eb63 from data. Will not load AssetBundle 'aa\StandaloneWindows64\ui-tileslayouts_assets_all.bundle'` (Player.log line 24). Unity does enforce the catalog CRC for this bundle in this game build.
- **No other relevant new log entries:** no second CRC message, no provider failure, no catalog or integrity message.
- **Geometry:** Training stayed at y=436.4 (row 4), so the expected move to row 5 was **not observed**. Tactics, HumanActions and FirstTeamOverview are unchanged.
- **Unexpected:** the **Atmosphere (Dynamics) tile is missing** (absent in two grid dumps and in a full UI-tree scan; present in the baseline).

Classification: not outcome A or B; outcome C (CRC mismatch logged, intended geometry not seen) with an unexpected change, so treated as E: restore. Interpretation (hypothesis): the retry-without-CRC path probably loaded the modified composition (no later error), and the grid resolved the Training/Atmosphere overlap by dropping Atmosphere while keeping Training at row 4. Not established; Atmosphere could be absent for another reason. Restoration follows once the owner closes the game.
