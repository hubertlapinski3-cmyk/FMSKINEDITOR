import json, hashlib
D = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\docs\rea"
E = D + r"\evidence\stage-3g\\"
sh = lambda f: hashlib.sha256(open(E + f, "rb").read()).hexdigest()
j = json.load(open(D + r"\stage-3g-nonoverlap-runtime-results.json"))
j["status"] = "OBSERVED - outcome A; game still running; restoration pending (owner must close the game)"
j["observation"] = {
    "launch": "owner launched through Steam about 10:11 (fm.exe pid 22856), 1440x900 windowed, Large UI (screenshot 1440x900); build 27.1.0.2505117; observed 2026-11-18 about 10:12",
    "crc_mismatch_logged": True,
    "log_line": "CRC Mismatch. Provided 3949995c, calculated bb1e5719 from data. Will not load AssetBundle 'aa\\StandaloneWindows64\\ui-tileslayouts_assets_all.bundle'",
    "log_position": "post-Player.log line 25, before the first plugin timestamp (2026-11-18T10:11:10)",
    "other_new_log_entries": "only memory-unload statistics lines; no second CRC message, no provider/catalog/integrity message, no exception; BepInEx log shows only the known AutoDev self-check warning",
    "geometry_ui_units_x_y_w_h": {"Tactics": [1018.8, 108.1, 312.1, 312.1], "Atmosphere": [1018.8, 436.4, 312.1, 148], "Training": [1018.8, 600.5, 312.1, 148],
                                  "HumanActionsControlPanelBlock": [35.1, 108.1, 967.6, 66.4], "FirstTeamOverview": [35.1, 190.7, 967.6, 639.4], "grid": [22.8, 96.8, 1320.5, 745.6]},
    "baseline_geometry": {"Training": [1018.8, 436.4, 312.1, 148], "Atmosphere": [1018.8, 600.5, 312.1, 148]},
    "positions_exchanged": True, "both_tiles_present": True, "both_visible": True, "dimensions_unchanged": True, "overlap": False,
    "atmosphere_found_by_full_scan": "P4/.../1 (fm_find not partial)",
    "screenshot_confirms": "Dynamics tile directly under Tactics, Training below it",
    "note_ui_root": "the grid was under root P4 in this launch (P2 in Stage 3E); path found with fm_find",
    "outcome": "A: both tiles exchange positions and remain visible",
    "interpretation": "The modified composition was loaded although Unity rejected the CRC-checked load. Strong evidence of a successful load through a no-CRC path (consistent with FM's retry design); the retry itself was not observed in any log",
    "files": {k: sh(k) for k in ["stage3g-post-squad.png", "stage3g-post-grid.json", "post-Player.log", "post-BepInEx-LogOutput.log"]}}
json.dump(j, open(D + r"\stage-3g-nonoverlap-runtime-results.json", "w"), indent=2)
open(D + r"\STAGE-3G-NONOVERLAP-RUNTIME-TEST.md", "a", encoding="utf-8").write(r'''
## Observation (about 10:12, game launched by the owner, 1440x900 windowed, Large UI)

Evidence: `stage3g-post-squad.png`, `stage3g-post-grid.json`, `post-Player.log`, `post-BepInEx-LogOutput.log`.

| Tile | Baseline y | Observed y | Height |
|---|---|---|---|
| Tactics | 108.1 | 108.1 | 312.1 |
| Training | 436.4 | **600.5** | 148 |
| Atmosphere | 600.5 | **436.4** | 148 |

Human Actions and the overview are unchanged. Both tiles are present and visible (confirmed by a full UI-tree scan and the screenshot: the Dynamics tile sits directly under Tactics, Training below it), with no overlap. Log: `CRC Mismatch. Provided 3949995c, calculated bb1e5719 from data. Will not load AssetBundle 'aa\StandaloneWindows64\ui-tileslayouts_assets_all.bundle'` (line 25) and nothing else relevant.

**Outcome A.** The modified composition was loaded even though Unity refused the CRC-checked load. That is strong evidence of a successful load through a no-CRC path, consistent with FM's `SIAssetBundleProvider` retry design. No log line shows the retry itself, so the retry method is not directly observed. Restoration follows once the owner closes the game.
''')
print("ok")
