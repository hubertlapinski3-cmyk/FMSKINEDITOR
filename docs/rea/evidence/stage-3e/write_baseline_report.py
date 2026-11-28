import json
D = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\docs\rea"
jp = D + r"\stage-3e-bundle-only-test-results.json"
j = json.load(open(jp))
j["status"] = "PAUSED AFTER BASELINE - active composition is Large, not Standard; no file modified"
j["result"] = "NOT RUN"
j["reason"] = ("baseline captured, but the geometry matches SquadComposition-Large (breakpoint 3). The replacement edits SquadComposition-Standard only, "
               "so at this window size/UI scale no visible change is expected (outcome D). Section 4 requires stopping when Standard cannot be confirmed")
j["preflight"]["baseline_captured"] = True
j["preflight"]["breakpoint_confirmed"] = False
j["baseline"] = {
    "taken": "2026-11-18 09:40", "game_build": "27.1.0.2505117", "unity": "6000.3.18f1-custom", "fm_pid": 23712, "inspector_plugin": "0.2.2",
    "screenshot": {"file": "docs/rea/evidence/stage-3e/stage3e-baseline-squad.png", "size_px": [2560, 1440], "sha256": "536e784732d2ae08c6f6b2c3330b0e4d2a3c51d38be547d5ada8496a0b0386d5"},
    "inspector_files": ["stage3e-baseline-grid.json (fm_dump_tree of the grid, depth 2)", "baseline-get_screen.json (first 400 visible nodes)"],
    "logs": {"Player.log": {"file": "baseline-Player.log", "sha256": "b73421a3eb774e3d6952ff3688872cd927b7cc3e2a40b616bc1381b9dcae2b45", "saved": "2026-11-18 09:41 (game running)"},
             "BepInEx LogOutput.log": {"file": "baseline-BepInEx-LogOutput.log", "sha256": "cbc1f46da9d3b4aa20de144cada8d34ad866f86edda0b1aec74748720ceb0111"}},
    "grid_element_bounds_ui_units_x_y_w_h": {
        "Tactics": [2160.2, 97.7, 311.5, 311.5], "Training": [2160.2, 425.8, 311.5, 311.5], "Atmosphere": [2160.2, 753.9, 311.5, 147.5],
        "HumanActionsControlPanelBlock": [28.3, 97.7, 2115.2, 66.4], "FirstTeamOverview": [28.3, 179.7, 2115.2, 1213.9]},
    "grid_path": "P2/0/4/0/0/0/0/0/0/0/1/0/0/0/0 (VisualElement#GridLayoutElementContent, bounds 15.6, 85.9, 2468.8 x 1319.3)",
    "row_pitch_ui_units": 82.0,
    "composition_match": {
        "observed": "Tactics 4 rows at row 0; Training 4 rows tall at row 4; Atmosphere 2 rows at row 8; HumanActions 1 row; right column starts at the right edge",
        "SquadComposition-Large": "Tactics (16,0,4,4), Training (16,4,4,4), Atmosphere (16,8,4,2): matches",
        "SquadComposition-Standard": "Training (12,4,4,2), Atmosphere (12,6,4,2): does not match (Training would be 2 rows tall, Atmosphere at row 6)",
        "conclusion": "active composition = Large (breakpoint 3)"},
    "expected_standard_baseline_not_observed": "Training y=4 h=2 and Atmosphere y=6 (about y 425.8 and 589.9 UI units at this scale)"}
j["next"] = ("owner reduces the window size or changes the UI scale until the Squad screen switches to the Standard composition (right column: Tactics 4 rows, Training only 2 rows tall, "
             "Atmosphere directly below it, about 328 UI units lower than Training's top... see report), holds it fixed, and tells me; I re-capture the baseline; then close game, backup, install, checkpoint")
json.dump(j, open(jp, "w"), indent=2)

p = D + r"\STAGE-3E-BUNDLE-ONLY-RUNTIME-TEST.md"
s = open(p, encoding="utf-8").read()
s = s.replace("**Executive result: NOT RUN (paused at preflight).", "**Executive result: NOT RUN (paused after baseline: the active composition is Large, not Standard).")
s += r'''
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
'''
open(p, "w", encoding="utf-8").write(s)
print("ok")
