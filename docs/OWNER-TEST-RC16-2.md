# Owner Test Sheet — 1.6.0-rc.3 (`OWNER-TEST-RC16-2`)

Local RC installer: `FM Skin Studio_1.6.0-rc.3_x64-setup.exe`
- sha256 `0D3D222B AF2D2782 CAB4AA14 7D7DDC34 8ACE025D 705FC4EF E31240F4 78863952`
- built from commit `e06dbcc9b53dd404872676d193d92d6fccfc652c` (stamp in the sidecar: built 2026-11-28T18:07:58Z)
- installer ProductVersion `1.6.0-rc.3`

Keep FM27 closed except where a step says otherwise. Nothing is pushed or published until you write the publish sentence.

## Steps

1. **Install over 1.5.1.** Run the rc.3 installer. If SmartScreen asks, choose **More info → Run anyway** (the build is unsigned).
2. **Check the version and the stamp.** **?** tab → **About**: version **1.6.0-rc.3**, and the line under it reads `Commit: e06dbcc9b53dd404872676d193d92d6fccfc652c · Built: 2026-11-28T18:07:58Z`.
3. **Game view colours on Messages.** Open **Portal → Messages** (no captures needed): the right-hand **Colours** panel lists **24 colour tokens** and **1 literal**. The first three tokens are `--colours-alpha-light-20` (24 elements, `.bookmarks-button`), `--colours-ui-text-strong` (16, `.sitext`) and `--global-text-primary` (16, `.sitext`); the literal is `#E6E6FA1F` (4 elements). Picking one tints only the schematic nodes that colour paints.
4. **Colours on the other three tiles.** `HumanActionsControlPanelBlock` reports **0 tokens / 0 literals** ("the tile paints no colour through its stock styles"); `Tactics` has **7 / 1**; `FirstTeamOverview` has **17 / 2**. **Open in styles editor** lands on the token's USS rule.
5. **Game Layouts confidence.** **Game Layouts → SquadComposition-Large**: the confidence label reads **measured — 27.1.0 (carried over to 27.1.1)**.
6. **Stage and apply the GV1 edit.** Drag **Atmosphere** from row 8 to row 4 (4×2) and **Training** from row 4 to row 6 (4×4): no overlap or runtime warning.
7. **Apply.** Apply writes `SquadComposition-Large` with sha256 `0364a93ce5f91e275ce964048ffa846b726c14ffa45a0ef970313597c28228dd` (the GV1 replay file).
8. **Uninstall is clean.** Quit Studio, run the installer's **uninstall.exe /S**: the install folder is removed and no game file changed.

## Results (Owner Fill-In)

- **Date / build installed:**
- **About shows 1.6.0-rc.3 with the commit (`yes/no`):**
- **Messages colours: 24 tokens + 1 literal (`yes/no`):**
- **Tactics / FirstTeamOverview / HumanActions counts (`yes/no`):**
- **GV1 edit: no warnings, Apply wrote 0364a93c (`yes/no`):**
- **Uninstall clean (`yes/no`):**
- **Anything else you noticed:**
  -
