import json, hashlib
D = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\docs\rea"
E = D + r"\evidence\stage-3e\\"
sh = lambda f: hashlib.sha256(open(E + f, "rb").read()).hexdigest()
j = json.load(open(D + r"\stage-3e-bundle-only-test-results.json"))
j["status"] = "OBSERVED - game still running; restoration pending (owner must close the game)"
j["observation"] = {
    "launch": "owner launched through Steam at about 09:56 (new fm.exe pid 4920), 1440x900 windowed, Large UI; owner also opened Preferences (screenshot of the dialog showed 1440x900 / Windowed / Information Display Large / Text Scaling Larger)",
    "crc_mismatch_logged": True,
    "log_line": "CRC Mismatch. Provided 3949995c, calculated 71f3eb63 from data. Will not load AssetBundle 'aa\\StandaloneWindows64\\ui-tileslayouts_assets_all.bundle'",
    "log_position": "Player.log line 24, before the first plugin timestamp (2026-11-18T09:56:36); the Unity text matches the prediction from memory",
    "other_new_log_entries": "none relevant: no second CRC message, no Addressables provider failure, no catalog error, no integrity message; only the usual theme-style-sheet warnings, backtrace network errors and the AutoDev self-check warning that were also in earlier logs",
    "second_load_attempt_logged": False,
    "training_geometry": {"baseline": [1018.8, 436.4, 312.1, 148], "after": [1018.8, 436.4, 312.1, 148], "moved_to_row_5": False},
    "unexpected": "the Atmosphere (Dynamics) tile is missing: absent from the grid dump taken twice and from a full UI-tree scan (fm_find, not partial); present in baseline dumps and in the baseline screenshot",
    "other_tiles": "Tactics, HumanActionsControlPanelBlock and FirstTeamOverview bounds identical to baseline",
    "classification": "not A or B (Training did not move); matches C (CRC mismatch logged, intended geometry not observed) with an unexpected change (Atmosphere missing); treated as outcome E (unexpected behaviour) -> restore",
    "interpretation": ("Unity refused the CRC-checked load, as predicted. The absence of any later error is consistent with a successful no-CRC retry, but no log line proves a retry. "
                       "A tile disappearing while the Training tile stays at row 4 is consistent with the modified composition having been loaded and the layout resolving the Training/Atmosphere overlap by dropping Atmosphere; "
                       "this is a hypothesis, not established. Atmosphere could be missing for another reason."),
    "supports_retry_hypothesis": "weakly: CRC mismatch confirmed enforced by Unity; no subsequent load failure; a composition-driven change (missing tile) appeared. Not proven",
    "files": {k: sh(k) for k in ["stage3e-post-squad.png", "stage3e-post-grid.json", "stage3e-post2-grid.json", "post-Player.log", "post-BepInEx-LogOutput.log"]}}
json.dump(j, open(D + r"\stage-3e-bundle-only-test-results.json", "w"), indent=2)
open(D + r"\STAGE-3E-BUNDLE-ONLY-RUNTIME-TEST.md", "a", encoding="utf-8").write(r'''
## Runtime observation (game launched by the owner, about 09:56)

Evidence: `stage3e-post-squad.png`, `stage3e-post-grid.json`, `stage3e-post2-grid.json`, `post-Player.log`, `post-BepInEx-LogOutput.log`.

- **CRC mismatch logged:** `CRC Mismatch. Provided 3949995c, calculated 71f3eb63 from data. Will not load AssetBundle 'aa\StandaloneWindows64\ui-tileslayouts_assets_all.bundle'` (Player.log line 24). Unity does enforce the catalog CRC for this bundle in this game build.
- **No other relevant new log entries:** no second CRC message, no provider failure, no catalog or integrity message.
- **Geometry:** Training stayed at y=436.4 (row 4), so the expected move to row 5 was **not observed**. Tactics, HumanActions and FirstTeamOverview are unchanged.
- **Unexpected:** the **Atmosphere (Dynamics) tile is missing** (absent in two grid dumps and in a full UI-tree scan; present in the baseline).

Classification: not outcome A or B; outcome C (CRC mismatch logged, intended geometry not seen) with an unexpected change, so treated as E: restore. Interpretation (hypothesis): the retry-without-CRC path probably loaded the modified composition (no later error), and the grid resolved the Training/Atmosphere overlap by dropping Atmosphere while keeping Training at row 4. Not established; Atmosphere could be absent for another reason. Restoration follows once the owner closes the game.
''')
print("ok")
