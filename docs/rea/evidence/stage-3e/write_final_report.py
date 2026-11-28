import json, hashlib
D = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\docs\rea"
E = D + r"\evidence\stage-3e\\"
sh = lambda f: hashlib.sha256(open(E + f, "rb").read()).hexdigest()
j = json.load(open(D + r"\stage-3e-bundle-only-test-results.json"))
j["status"] = "COMPLETE - original bundle restored and verified"
j["result"] = "ABORTED (outcome E: unexpected tile disappearance) - with substantive findings; the intended geometry change was not observed"
j["restoration"] = {
    "time": "2026-11-18 about 10:02, game closed (no fm.exe)",
    "restored_sha256": "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6", "restored_equals_original": True,
    "preflight_vs_post_restore_aa_differences": [], "controls_equal_to_preflight": ["manifest.dat", "catalog.bin", "catalog.hash", "settings.json", "GameAssembly.dll", "fm.exe", "cache -1323679235.bin", "cache -1323679235.hash", "target bundle"],
    "game_made_changes_to_aa_during_test": [], "cache_dir_listing_unchanged": True,
    "inventories": ["preflight-inventory.json", "pre-install-inventory.json", "post-install-inventory.json", "post-test-inventory.json", "post-restore-inventory.json"],
    "steam_verification_run": False}
j["hashes_summary"] = {"original": "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6", "replacement": "ec4876b29de9f1a6b33ef19f5901c3d07a6552687233e557c286b80559478b31",
                       "restored": "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6", "catalog.bin_unchanged": "7e83abcb289a0401504faf6a6f7dbe092c6663670155962a4576bcc1101ab12d"}
j["final_session_log"] = {"file": "final-session-Player.log", "sha256": sh("final-session-Player.log"),
                          "notes": "same single CRC Mismatch line; shutdown NullReferenceException in ColourSpaceConverter.OnDisable also appears in the stock baseline session, so it is pre-existing noise"}
j["only_authorised_file_replaced"] = True
j["findings"] = {
    "unity_enforces_catalog_crc": True, "crc_mismatch_text": "CRC Mismatch. Provided 3949995c, calculated 71f3eb63 from data. Will not load AssetBundle '<path>'",
    "retry_without_crc_logged": False, "retry_proven": False,
    "no_later_load_error": True,
    "game_started_and_squad_screen_rendered": True,
    "integrity_or_modified_message": False, "catalog_or_startup_failure": False,
    "intended_change_observed": False, "unexpected_change": "Atmosphere (Dynamics) tile absent from the Squad grid and UI tree",
    "supports_retry_hypothesis": "partial: mismatch enforced; no failure afterwards; a composition-driven side effect appeared; not proven that the modified composition was loaded"}
j["next_decision_for_owner"] = ["whether to investigate why Atmosphere disappeared (overlap handling of the edited composition is the leading hypothesis) with a non-overlapping edit such as swapping Training and Atmosphere positions, built offline first",
                                "whether to read the retry/completion code (RetryingProviderOperation) before another trial",
                                "no second test is run without a separate approval"]
json.dump(j, open(D + r"\stage-3e-bundle-only-test-results.json", "w"), indent=2)

p = D + r"\STAGE-3E-BUNDLE-ONLY-RUNTIME-TEST.md"
s = open(p, encoding="utf-8").read()
s = s.replace("**Executive result: NOT RUN (paused after baseline: the active composition is Large, not Standard).",
              "**Executive result: ABORTED (outcome E, unexpected behaviour) with findings. The test ran once; the original bundle is restored and verified. Intended change (Training y 4 to 5) NOT observed; the CRC mismatch WAS observed; the Atmosphere tile disappeared. This section was written first and is superseded by the summary below.", 1)
summary = r'''# Stage 3E - Bundle-Only CRC Retry Runtime Test: FINAL SUMMARY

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

'''
s = summary + s
open(p, "w", encoding="utf-8").write(s)
print("ok")
