import json
D = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\docs\rea"
j = {"stage": "3G", "status": "INSTALLED - WAITING AT OWNER LAUNCH CHECKPOINT", "result": "PENDING",
     "game_build": "27.1.0.2505117",
     "preflight": {"game_running": False, "steam": {"StateFlags": 4, "UpdateResult": 0, "downloads_pending": False},
                   "launch_options_entries": 0, "verify_build_text_in_localconfig": 0, "shortcut": "steam://rungameid/4530370 (no arguments)",
                   "aa_inventory_equals_stage3e_post_restore": True, "files_in_aa": 590, "inventory": "evidence/stage-3g/preflight-inventory.json"},
     "hashes": {"original": "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6", "replacement": "9420942fee00dbf9852cc1def96933ed3787aadf41ad2af4623065fb10bcaa84",
                "catalog.bin": "7e83abcb289a0401504faf6a6f7dbe092c6663670155962a4576bcc1101ab12d"},
     "install": {"time": "2026-11-18 10:09:45", "installed_sha256": "9420942fee00dbf9852cc1def96933ed3787aadf41ad2af4623065fb10bcaa84",
                 "backup": "Documents/FMSKINSTUDIO/stage3g-backup-20261118T100945/ui-tileslayouts_assets_all.bundle",
                 "backup_sha256": "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6", "backup_verified": True,
                 "only_target_changed": True, "controls_unchanged": ["manifest.dat", "catalog.bin", "catalog.hash", "settings.json", "GameAssembly.dll", "fm.exe", "cache -1323679235.bin", "cache -1323679235.hash"],
                 "post_install_inventory": "evidence/stage-3g/post-install-inventory.json", "script": "evidence/stage-3g/install_one_bundle.py"},
     "baseline_used": "Stage 3E: stage3e-baseline7-squad.png / stage3e-baseline7-grid.json (1440x900 windowed, Large UI; build unchanged)",
     "expected_if_loaded": {"Tactics_y": 108.1, "Atmosphere_y": 436.1, "Training_y": 600.1, "heights": 148, "tiles_overlap": False},
     "files_modified_besides_target": False, "game_launched_by_assistant": False}
json.dump(j, open(D + r"\stage-3g-nonoverlap-runtime-results.json", "w"), indent=2)
open(D + r"\STAGE-3G-NONOVERLAP-RUNTIME-TEST.md", "w", encoding="utf-8").write(r'''# Stage 3G - Non-Overlapping Composition Swap Runtime Validation

**Status: swap bundle installed, waiting at the owner launch checkpoint. Final result pending.**

Preflight passed: game closed, Steam idle (StateFlags 4, nothing downloading), no launch options or `--verify_build`, build 27.1.0.2505117, installed bundle and `catalog.bin` at their expected hashes, `aa\` inventory (590 files) identical to the Stage 3E post-restore state.

Install (2026-11-18 10:09:45): backup `Documents\FMSKINSTUDIO\stage3g-backup-20261118T100945\ui-tileslayouts_assets_all.bundle` verified `569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6`; installed bundle verified `9420942fee00dbf9852cc1def96933ed3787aadf41ad2af4623065fb10bcaa84`. Only the target bundle differs across the 590 `aa` files; `catalog.bin`, `catalog.hash`, `settings.json`, `manifest.dat`, cache files, `GameAssembly.dll`, `fm.exe` unchanged.

Expected at 1440x900 windowed, Large UI (Stage 3E baseline: grid top 108.1, row pitch 82): Tactics y 108.1 (row 0); **Atmosphere y about 436.1 (row 4); Training y about 600.1 (row 6)**; both 148 high, both visible, no overlap. Expected log line: `CRC Mismatch. Provided 3949995c, calculated bb1e5719 ...`.
''')
