# Stage 8 runtime-test plan (as amended, 2026-11-20): separately approved tests

The step 8 plan is a set of **separately approved runtime tests**, ONE CHANGE PER LAUNCH so each result can be
attributed, each with the full transactional install (4F: preflight, verified backups, staged replace, journal)
and the full rollback. Every rollback ends with **all 590 `aa\` files matching the stock inventory** (the Stage 3E
inventory procedure). Launches happen only through the approved scanner, on the disposable Dortmund save, one
change per launch, with the owner's approval and a recorded checkpoint. Offline-first as before: the whole chain
runs on copies first.

| Test | Change | Window | Status |
|---|---|---|---|
| **A** | one SquadComposition-Standard tile move, authored in the Playground, installed through the transactional installer | 1440x900 windowed with Large UI, screenshot | **PASS** |
| **B** | ONE sheet edit through the bundle route (a stylesheet bundle replaced in the build) | one launch, the edited sheet's effect on screen | **PASS** |
| **C** | ONE resize through m_maxSize on a single tile (the 5I resize writer) | the WINDOW WIDTH that activates its composition | **PASS 2026-11-20**: Atmosphere 4x2→4x4 at 2560x1440 rendered 311.5x311.5; ResizeNode promoted to buildable (enlargement, config unchanged; a shrink below the config stays refused) |
| **D** | ONE added cell (the AddCell writer) from SquadComposition-Large's own tile set, at rows 12-15 of the right column | the window width that activates SquadComposition-Large | **PASS after C+D 2026-11-20**: the writer and data binding passed; the single run packed the cell to row 10, and the combined C+D run proved PACKING (Atmosphere rows 8-11, Happiness row 12, no overlap). AddCell is promoted for aligned column-end placements; an unaligned placement is refused with the packed row named |
| **E** | SetOptionalSlots: add a fourth bottom slot; replace Loans with Happiness; remove-only; swap two slots; instantiation-order control | 2560x1440 Small (the measured m_bottom setting) | **PASS 2026-11-20**: add at row 16 hidden; replace visible at row 14; remove-only matched; reorder matched (M10/H12/L14). The row-16 control was inconclusive; Prompt 2's row-14 control decided it: order **NOT REQUIRED** at runtime. add/remove/reorder promoted for this measured case; m_right untested |

Expected launch changes (not failures; named per the owner's reclassification of Test C): the automatic session
counter `setting_user_session_count.xml`, and the BepInEx cfg header line rewritten to the new plugin version on
start. A failure is a changed **setting value** (compared by value inside the cfg) or any other preference/config
file changing. Saves are hashed before and after; the disposable Dortmund save is the only save used.

Procedure per test, in order: (1) offline on copies - author, build.review, the schema 2 package,
install.preflight; (2) owner approval, the recorded preflight, the baseline inventory (590 files), the verified
backup; (3) the owner launches the game and records the checkpoint (screenshot/log); (4) rollback; (5) the
590-file stock verification; (6) the result recorded in `rea.md` and the 5H report (per test: A/B/C/D). The
Stage 3G caveat stands on every CRC mismatch warning (observed in one scenario, not guaranteed).

A failed test marks the corresponding operation kind back to preview-only (the candidate flag in the model
stays; the build route stays blocked) and the failure is recorded before anything else runs.
