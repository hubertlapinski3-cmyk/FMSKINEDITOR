import json
D = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\docs\rea"
pf = json.load(open(D + r"\evidence\stage-3e\preflight-inventory.json"))
c = pf["control"]
exp = {"target bundle": "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6",
       "catalog.bin": "7e83abcb289a0401504faf6a6f7dbe092c6663670155962a4576bcc1101ab12d",
       "manifest.dat": "bb4db720d237e81530fc424fe7c762b355227f9f59258c1682282f7dd474b3ab",
       "cache -1323679235.bin": "e2c32fc2bc6772d3cbffd0a0faa26bb205f924d6daf64ba3354aa27b9d8e83ed",
       "cache -1323679235.hash": "e94edee02d559fd1e385910109a9dab0f36ea97608a06bd7ec292d0f8634a026",
       "catalog.hash": "da9456cc6a92f7e35c05b08715c03073427681ffab5ca4363deb37809a5aa092"}
ok = {k: c[k]["sha256"] == v for k, v in exp.items()}
print(ok)
assert all(ok.values())
res = {
    "stage": "3E", "status": "PAUSED AT PREFLIGHT - no file modified", "result": "NOT RUN",
    "reason": "preflight items 9-10 (stock baseline via inspector) cannot be satisfied: FM27 is not running, the owner-launch rule forbids starting it, and fm_status reports the inspector pipe offline",
    "game_build": "27.1.0.2505117", "steam_appid": 4530370,
    "preflight": {
        "game_process_running": False,
        "steam_state": {"StateFlags": 4, "UpdateResult": 0, "downloading_dir_empty": True, "BytesToDownload_equals_Downloaded": True, "auto_update_behavior": 0,
                        "note": "Steam client running; an auto-update could still start if a new build appears"},
        "launch_options": {"localconfig_LaunchOptions_entries": 0, "verify_build_occurrences_in_localconfig": 0,
                           "shortcuts": "Desktop and Start Menu .url files are plain steam://rungameid/4530370 without arguments",
                           "verify_build_ruled_out": True, "caveat": "command line not observed at runtime; doorstop_config.ini adds no game arguments as far as read"},
        "hashes_match_expected": ok,
        "replacement_bundle": {"path": "Documents/FMSKINSTUDIO/stage3b-test-bundles/composition/ui-tileslayouts_assets_all.bundle",
                               "sha256": "ec4876b29de9f1a6b33ef19f5901c3d07a6552687233e557c286b80559478b31", "size": 941549, "matches_expected": True},
        "aa_files_inventoried": pf["aa_files"], "inventory": "docs/rea/evidence/stage-3e/preflight-inventory.json",
        "baseline_captured": False, "breakpoint_confirmed": False},
    "files_modified": False, "game_launched_by_assistant": False, "catalog_modified": False, "backup_created": False, "bundle_installed": False,
    "next": "owner launches stock game to the Squad screen; assistant captures baseline read-only; owner closes game; then backup, install, checkpoint, owner launch, restore"}
json.dump(res, open(D + r"\stage-3e-bundle-only-test-results.json", "w"), indent=2)

md = r'''# Stage 3E - Bundle-Only CRC Retry Runtime Test

**Executive result: NOT RUN (paused at preflight). No installed file was modified, no backup or install was made, the game was not launched, and the original bundle is still installed.**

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
'''
open(D + r"\STAGE-3E-BUNDLE-ONLY-RUNTIME-TEST.md", "w", encoding="utf-8").write(md)
