# Session B records
- `test8-start.json`: saves baseline taken at session start, game running (before the owner quit it).
- `test8-baseline-after-quit.json`: **the baseline test 8 uses.** Quitting the game changed two files before any plugin ran: `Manager - Borussia Dortmund.fm` and `last save overwrite backup.fm` (hashes in the two files). Cause not established (the owner exited intending not to save; the game may save or autosave on exit). These two names are the named control-exclusion candidates for test 8.

## Method A: autosave setting captures (local images, hashes only; game UI is not committed)
- ticked ("Use Auto Saves" on), screen-20261116-111120.png: sha256 6c3fee54e311d7d25de877afe37d733a5207271277e84fc152b7d137b40d0f91
- unticked, dialog still open and not yet confirmed, screen-20261116-111156.png: sha256 da96e22a7de7944ab4b126ac5f02ff318644a6a146e367558e9eeecc55f3f6b1
- "Auto save type: Single File" is a different setting (it makes each autosave overwrite one file); it is not the off switch.
- **Method A "before" capture (setting confirmed and reopened, Use Auto Saves UNTICKED, Auto save type Single File untouched), screen-20261116-111243.png: sha256 da96e22a7de7944ab4b126ac5f02ff318644a6a146e367558e9eeecc55f3f6b1**
- Saves folder compared to the after-quit baseline after loading the career and confirming Preferences: 0 files differ (`test8-baseline-after-quit.json` is the test 8 baseline).
- Spike evidence (LogOutput.log): `Loading [FM27 Atlas 0.1.0-spike]`; Inspector `0.2.2 ready on \.\pipe\fm27-crimson-inspector`; `PointerMoveEvent hooked on root` x5; hover logged element names.
- Quitting the spike session with autosave unticked and answering don't-save: 0 files differ from `test8-baseline-after-quit.json` (Method A, part 1: the game itself did not rewrite saves on exit with autosave off).
- FM27Atlas.dll 0.2.0-capture deployed, sha256 2fc6293fd737c23fa5deb2d46eebeffab0f56bea4683822eeaec3eab032c543c.
- **Method A capture at the start of the hover run (new launch, FM27Atlas 0.2.0 loaded, Use Auto Saves UNTICKED), screen-20261116-112824.png: sha256 1c56df6f1b79bd47261d234a9040bcd221eb305bb95525fbc945a3048811288d**
- Test 8 run-start record: `test8-run-start.json` (taken after the career loaded, before the hover sitting).

## First hover run ended contaminated (recorded as a failed end state, not relabelled)
- Hover run (run-start 10:28:41Z, run-end 10:32:59Z): 0 files differing, `.fm` count 9 -> 9 (Method A window).
- Afterwards the game stayed in use until 10:53:29Z (log last write; observation file grew to ~148 MB, 23,798 observations). **`jackwicked2.fm` (93,635,424 bytes) was created 10:42:05Z and last written 10:42:09Z, mid-session (not at exit, 11 minutes before the game quit).** Autosave was unticked; the log has no save lines; the name is not a game-generated one. Consistent with a manual Save As; the owner has not confirmed it. End count 10 vs start 9, so that end state does not pass.
- Method B follows: `test8-methodB-baseline.json` (includes `jackwicked2.fm` as a pre-existing, named file), a control run with FM27Atlas disabled (DLL renamed to `FM27Atlas.dll.disabled`), then a run with it.

## Control contamination explained (owner, 2026-11-16 ~21:41Z)
The owner played another career (not the BVB one) and saved it. Changes since the Method B baseline (12:06Z), all of the owner's other careers: `Hubert Lapinski - Unemployed.fm` (new, 21:41:20Z, 442,544,215 bytes), `jackwicked2.fm` (changed 12:24:50Z), `last save overwrite backup.fm` (changed 21:36:27Z). `Manager - Borussia Dortmund.fm` did not change. So the earlier no-plugin "control" changed files because other careers were being played and saved, not because the game rewrote saves by itself. New baseline for the clean control: `test8-methodB2-baseline.json` (11 `.fm` + `config.xml`, taken 21:41:36Z, plugins folder empty).

## Clean control (Method B2, no plugins, plugins folder empty, "0 plugins to load")
Baseline 21:41:36Z, control end 21:44:26Z, load of the BVB career, 60 s no input, quit. `.fm` count 11 -> 11. **Files that changed with no plugin of mine present (named, excluded from the with-plugin comparison): `Manager - Borussia Dortmund.fm` (written 21:44:11Z, at quit) and `last save overwrite backup.fm` (previous main save rotated in).** Same pattern as the first quit of the session (autosave on). What was pressed at the quit prompt is not recorded by me (asked of the owner). The earlier spike-session quit (autosave unticked, don't-save) changed nothing, so the quit path is not deterministic from the setting alone. `test8-methodB2-control.json`.

## With-plugin leg (21:46Z launch): chip targets
Committed targets 2 and 4 captured (seq 356 defender chip, seq 823 GK chip; `evidence/joins-chips/`). Property 2: `rule` `.tactics-visualiser-player-position-type-defenders-colour` (line 26649). Property 4: `rule` `.tactics-visualiser-player-position-type-gk-colour` (line 26671): the hypothesis `code` is wrong for the GK chip. Extra, unplanned: seq 511 (OOP role chip, `#00756B`) is `code` (rule winner `#02796F` rejected; 78 sheets, 0 matching hits); not counted as property 4. 21 of 21 evidence blocks reproduce identically.

## Owner's answer about the quit prompt (2026-11-16)
"quit game and exit. then you have option to save if you didn't save before." The game's exit path offers a save when the session has not been saved. Which choice was made at the control quit (which rewrote `Manager - Borussia Dortmund.fm`) and at the with-plugin quit (which wrote nothing) is not recorded.
