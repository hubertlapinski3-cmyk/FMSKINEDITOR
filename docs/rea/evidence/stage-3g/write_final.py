import json, hashlib
D = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\docs\rea"
E = D + r"\evidence\stage-3g\\"
sh = lambda f: hashlib.sha256(open(E + f, "rb").read()).hexdigest()
j = json.load(open(D + r"\stage-3g-nonoverlap-runtime-results.json"))
j["status"] = "COMPLETE - original bundle restored and verified"
j["result"] = "SUCCESS (outcome A): modified composition loaded and Training/Atmosphere exchanged positions; retry-without-CRC supported but not directly observed"
j["abort_reason"] = None
j["restoration"] = {"time": "2026-11-18 about 10:15, game closed (no fm.exe)", "restored_sha256": "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6", "restored_equals_original": True,
                    "preflight_vs_post_restore_aa_differences": [], "files_in_aa": 590,
                    "controls_equal_to_preflight": ["manifest.dat", "catalog.bin", "catalog.hash", "settings.json", "GameAssembly.dll", "fm.exe", "cache -1323679235.bin", "cache -1323679235.hash", "target bundle"],
                    "game_made_changes_to_aa_during_test": [], "cache_dir_listing_unchanged": True, "steam_verification_run": False,
                    "owner_display_note": "the owner returns the display to 2K; the assistant cannot change game settings",
                    "inventories": ["preflight-inventory.json", "post-install-inventory.json", "post-test-inventory.json", "post-restore-inventory.json"]}
j["hashes_summary"] = {"original": "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6", "replacement": "9420942fee00dbf9852cc1def96933ed3787aadf41ad2af4623065fb10bcaa84",
                       "restored": "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6", "catalog.bin_unchanged": "7e83abcb289a0401504faf6a6f7dbe092c6663670155962a4576bcc1101ab12d"}
j["final_session_log"] = {"file": "final-session-Player.log", "sha256": sh("final-session-Player.log"), "notes": "single CRC Mismatch line (line 24); the shutdown NullReferenceException is also in the stock baseline session"}
j["only_authorised_file_replaced"] = True
j["supports_no_crc_retry_hypothesis"] = {"supported": True, "directly_observed": False,
                                         "basis": "Unity logged the CRC mismatch for the bundle and refused the checked load; the edited composition nevertheless drove the Squad layout; no other error"}
j["caveats"] = ["single run, one edit, one game build (27.1.0.2505117) and one display configuration", "the retry call itself is not logged or observed", "no integrity or BuildVerifier effect was visible; crash-report attribute is not observable here",
                "a game update will change the catalog and bundle hashes", "the Standard composition only appears at 1440x900 windowed with Large UI, so the edit is not visible at the owner's 2K setting"]
json.dump(j, open(D + r"\stage-3g-nonoverlap-runtime-results.json", "w"), indent=2)
p = D + r"\STAGE-3G-NONOVERLAP-RUNTIME-TEST.md"
s = open(p, encoding="utf-8").read()
summary = r'''# Stage 3G - Non-Overlapping Composition Swap Runtime Validation: FINAL SUMMARY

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

'''
open(p, "w", encoding="utf-8").write(summary + s.replace("**Status: swap bundle installed, waiting at the owner launch checkpoint. Final result pending.**", "(Checkpoint record, superseded by the summary above.)"))
print("ok")
