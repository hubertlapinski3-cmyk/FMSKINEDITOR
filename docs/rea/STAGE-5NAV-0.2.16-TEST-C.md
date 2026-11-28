# Test C (Atmosphere resize), 0.2.16: PASS

Run: 2026-11-20, one game session against the disposable Dortmund save. Plugin `0.2.16-scan-nav`
(`B5287630…`), game `27.1.0.2505117`, client 2560x1440 windowed, Information Display Small / Text Scaling
Larger (unchanged; never opened).

## Result

The **Atmosphere** cell of `SquadComposition-Large` was resized from 4x2 (max 4x2) to **4x4 (max 4x4)** and the
game rendered it at **2160.2, 753.9, 311.5 x 311.5** — the offline prediction was 2160.2, 753.9, 311.5 x 311.4
(+0.1 px on height). The other four cells are unchanged: Tactics 2160.2, 97.7, 311.5x311.5; Training 2160.2,
425.8, 311.5x311.5; HumanActionsControlPanelBlock 28.3, 97.7, 2115.2x66.4; FirstTeamOverview 28.3, 179.7,
2115.2x1213.9. The screenshot shows the taller Atmosphere tile.

**Visible optional tiles changed (correction, 2026-11-20).** Stock has eight visible hosts, not five: besides the
five grid cells, the bottom region shows **SquadHierachy at row 10, MedicalCentre at row 12 and Loans at row 14**.
Resizing Atmosphere 2→4 rows raises the design bottom from 10 to 12, so in Test C they became **SquadHierachy
row 12, MedicalCentre row 14, Loans hidden** (its row 16 is outside the 16-row grid). The five grid cells were
unchanged, but the visible optional tiles were not. The earlier "five cells" reading filtered only the known grid
ids and missed the slot hosts; the stock baseline is `STAGE-5NAV-STOCK-SLOT-BASELINE.md`.

Composition identification: at 2560 px the serialized breakpoint data selects the **Large** composition; the
measured Tactics tile is 311.5 px (4 rows at the 82 px stride) and Atmosphere was 147.5 px (2 rows) before the
edit, matching Large rather than Standard/Small.

**CRC line** (Player.log, after the load):
`CRC Mismatch. Provided 3949995c, calculated 8d308457 from data. Will not load AssetBundle
'aa\StandaloneWindows64\ui-tileslayouts_assets_all.bundle'`
The log says it will not load, yet the resized layout rendered. This is the Stage 3G no-CRC retry path being
used in practice; the retry call itself is still not observed (the Stage 3G caveat stands).

**Quit:** clean via the 0.2.16 primary path (`stage: menu`, 15.0 s). No kill, no `ForceQuitGame` fallback.
The save hash is unchanged (`589CCF3D…`). The live save was restored from `scanner\saves-clean` before launch
and again after the close.

## Build and install

- Project `scanner-test-c` (folder project, `target: bundles`) created and saved in `%LOCALAPPDATA%\FM27SkinEditor`
  with the live reference profile (`catalog_hash ccf4d25f…`, 67 bundles). `layout.scan` ran **in-app**: 67
  bundles, fingerprint `2bfdadd4cc6f` (identical to the accepted set C dump), 10 s.
- Session: one `ResizeNode`, `SquadComposition-Large` cell 0 (`Atmosphere`), 16,8,4x2 → 16,8,4x4, max 4,4.
- Built from archived stock set C with `build5g` and `patcher.write_package`. The built
  `ui-tileslayouts_assets_all.bundle` is **941,544 bytes, sha256
  `5AE24724DAD3CE858F36F01BB542048527031E613FDC8EC957EBEFBA5DD33DEA`** — identical to the offline payload.
  Object set 4198/4198, `check_ops []`; the leaf diff of the composition is exactly
  `/m_gridComponents[0]/m_maxSize/y` and `/m_gridComponents[0]/m_location/height`.
- Two test-only overrides are recorded in `package.json` and `build-5g-report.json` (and `build-manifest.json`):
  1. `ResizeNode allowed for Test C` — the candidate kind routed to the bundle writer for this build only; the
     normal build still refuses candidates.
  2. `design grid bound relaxed for rows 10-11` — rows 10-11 are outside the 20x10 design grid and empty on the
     30x16 screen; the overlap gate found no collision.

The build code change is `skin_editor/build5g.py`: an optional `test_only` argument in `plan()`/`build()` that
routes named candidate kinds and records the override; a resize op is written as `resize-cell`, and the cell
check accepts exactly the intended `m_location`/`m_maxSize` change. Default builds are unchanged (all 22
`tests.test_build5g` tests pass).

Install: preflight was ready with exactly the two expected confirmations (`catalog_crc_mismatch`,
`manifest_mismatch`); checked both and applied in transaction `20261120T131238Z-af05e949`. Installed bytes
verified `5AE24724…`; then rolled back. After rollback the bundle is `56966660…` again, 590 aa files and the 3
catalog/manifest controls are byte-identical to the pre-apply inventory (only the target's mtime changed).
`install.recovery_scan`: no unfinished transactions.

## Expected launch changes: the session PASSES

The owner reclassified the two changes the run produced. Both are automatic side effects of launching the game,
not settings that were changed through the UI, and they are now on the expected-change list by name:

1. `…\AppData\Local\Sports Interactive\Football Manager 27\Preferences\version 6\setting_user_session_count.xml`
   — the game's automatic session counter (value 146; size unchanged at 57 bytes, hash changed). Preferences were
   never opened or edited.
2. `…\BepInEx\config\app.hubert.fm27inspector.cfg` — BepInEx rewrote the file's header line to the new plugin
   version (`0.2.16-scan-nav`) on start. The settings themselves are compared **by value**: `AllowActions = true`,
   `RecordClicks = true`, `DumpFolder = the Crimson workspace\workspace\notes\ui-dumps` and every other setting
   are unchanged. A changed setting value is still a failure.

Re-evaluated against the pre-run snapshot with the expected-change list, the run is **clean**: `differences {}`,
`expected_changes_seen` names exactly those two. All saves: `saves_changed []`. Dortmund live save after restore:
`589CCF3D90518B3C40E26EDD6A052CBC94616C99EE58841B78CB5618AA1998E6`.

## Verdict

**Test C PASSED.** The resize writer and the runtime path are proven: the cell resized exactly as predicted and
the game used the modified bundle despite the CRC mismatch. `ResizeNode` is promoted from candidate to buildable
for enlargement with the configured size unchanged; a shrink below the tile's configured size stays refused.
Resize operations are labelled with their composition, and the Playground marks an operation inactive when the
current preview size selects a different composition.

## Evidence

Game-derived evidence is outside the repo; the committed pointer is
`docs/rea/evidence/stage-5nav/test-c-pointer.txt`. The project stays in place as
`%LOCALAPPDATA%\FM27SkinEditor\projects\scanner-test-c` with `TEST-C.md` marking it as a test.
