import json
D = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\docs\rea"
j = json.load(open(D + r"\stage-3e-bundle-only-test-results.json"))
j["status"] = "INSTALLED - WAITING AT OWNER LAUNCH CHECKPOINT"
j["install"] = {
    "time": "2026-11-18 09:54:44",
    "installed_bundle": "fm_Data/StreamingAssets/aa/StandaloneWindows64/ui-tileslayouts_assets_all.bundle",
    "installed_sha256": "ec4876b29de9f1a6b33ef19f5901c3d07a6552687233e557c286b80559478b31",
    "backup": "Documents/FMSKINSTUDIO/stage3e-backup-20261118T095444/ui-tileslayouts_assets_all.bundle",
    "backup_sha256": "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6", "backup_verified": True,
    "only_target_changed": True,
    "controls_unchanged": ["manifest.dat", "catalog.bin", "catalog.hash", "settings.json", "GameAssembly.dll", "fm.exe", "cache -1323679235.bin", "cache -1323679235.hash"],
    "inventories": ["evidence/stage-3e/pre-install-inventory.json", "evidence/stage-3e/post-install-inventory.json"],
    "script": "evidence/stage-3e/install_one_bundle.py"}
json.dump(j, open(D + r"\stage-3e-bundle-only-test-results.json", "w"), indent=2)
open(D + r"\STAGE-3E-BUNDLE-ONLY-RUNTIME-TEST.md", "a", encoding="utf-8").write(r'''
## Install (2026-11-18 09:54:44) - owner launch checkpoint

Game closed (no `fm.exe`), preflight hashes re-verified. Backup `Documents\FMSKINSTUDIO\stage3e-backup-20261118T095444\ui-tileslayouts_assets_all.bundle` verified `569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6`. Installed bundle verified `ec4876b29de9f1a6b33ef19f5901c3d07a6552687233e557c286b80559478b31`. Across all 590 `aa` files only the target bundle differs; `catalog.bin`, `catalog.hash`, `settings.json`, `manifest.dat`, the cache files, `GameAssembly.dll` and `fm.exe` are unchanged. Restore with `python evidence/stage-3e/install_one_bundle.py restore` (game closed).
''')
