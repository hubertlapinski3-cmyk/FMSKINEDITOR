# Install checklist: first install of the 1.1.2-prep candidate over 1.1.1

Candidate: `FMSKINSTUDIO\release-candidates\FM-Skin-Studio_1.1.1-version-string_from-release-1.1.2-prep-0dd9930_x64-setup_LOCAL-UNSIGNED.exe`
SHA-256: `4162E919D08908AB7F48CD15DEB292043A6F4422A628974201A77B98614F4209` (44,228,010 bytes). Built from branch `release/1.1.2-prep` at 0dd9930, unsigned, not uploaded, not tagged.

Scope: install the app only. **Do not press Install, Restore or any apply-to-game button in this test, and do not run the engine's `snapshot` or `index` commands.** Nothing below touches the live game folder.

Known facts before you start
- The candidate still reports version **1.1.1** (`tauri.conf.json` was not bumped), so it is a same-version reinstall; the in-app updater will not offer it. A release would need a version bump first.
- It is **not signed**: Windows SmartScreen will warn. That is expected for this local file only.

| # | Step | Expected result |
|---|---|---|
| 1 | In PowerShell: `Get-FileHash <the .exe> -Algorithm SHA256` | Equals the hash above. If not, stop. |
| 2 | Close FM Skin Studio. Copy `%LOCALAPPDATA%\FM Skin Studio` to a safe folder as a backup. Your skins and projects live in the workspace, not in that folder. | Backup copy exists. |
| 3 | Run the .exe. If SmartScreen appears: More info, Run anyway. | Installer opens; installs for the current user without asking for admin. |
| 4 | Let it finish and start the app. | Window opens, title FM Skin Studio, no error dialog. |
| 5 | Settings or About: version. | Shows 1.1.1 (see above). |
| 6 | Open an existing project (for example `gallery-forest`). | Project loads; your token overrides are still there. |
| 7 | Open a screen preview and the Images view. | Preview draws; icons and pictures show (the 1.1.1 repair still works). |
| 8 | In PowerShell: `& "$env:LOCALAPPDATA\FM Skin Studio\fm-skin-engine\fm-skin-engine.exe" --selftest` | Prints `selftest ok: the picture code imports and a failed call leaves its traceback in app.log`; exit code 0. |
| 9 | `& "$env:LOCALAPPDATA\FM Skin Studio\fm-skin-engine\fm-skin-engine.exe" snapshot --help` | Prints help only (do NOT run `snapshot` itself). |
| 10 | Close and reopen the app. | Opens normally; project list unchanged. |
| 11 | Record pass/fail for each step and include any dialog text. | |

If anything fails, restore the step-2 backup folder over the install and tell me the step number.

Not covered by this test (needs the game, excluded): the game-updated message wording in the app, install/restore refusal on a changed catalog, and the render notice. Those were tested by unit tests only.
