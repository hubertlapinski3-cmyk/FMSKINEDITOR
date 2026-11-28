# Owner Test Sheet — 1.6.0-rc.1 release candidate (`OWNER-TEST-RC16`)

Run by hand, in order, with the local RC installer (`FM Skin Studio_1.6.0-rc.1_x64-setup.exe`, sha256 `CBFD3005 77F0AD39 D6D742DB 7B7A720C 855D46C8 045DEA66 152C51C4 C7B12F8E`). Keep FM27 closed except where a step says otherwise. Nothing is pushed or published until you write the publish sentence.

## Steps

1. **Install over 1.5.1.** Double-click the RC installer and install into the same place as the installed 1.5.1 (next-next). If Windows SmartScreen asks, click **More info → Run anyway** (the build is unsigned, like every build so far).
2. **Check the version.** Start **FM Skin Studio**, click the **?** tab, then **About**: the version must read **1.6.0-rc.1**.
3. **Game view without captures.** Open **Game view** (left rail, **GV**). Leave **Captures** untouched (empty by default). Open **Portal**, then **Squad**: every tile must show a **Schematic** — the tile's stock structure in stock colours, labelled *"Schematic. The game fills in the content."* — and the badge must read `schematic`.
4. **Cut-outs come back with Captures.** Click **Captures**, point it at `the Crimson workspace\workspace\notes\ui-dumps\screens`, click **Save**. Studio reports the number of captures found and the badge switches to **captured** with the real cut-outs lining up on the tiles (Squad at Small: the Dortmund squad list in its frame, no clipped headers).
5. **Colour tokens on a Squad tile.** On **Squad**, click a tile and check the right-hand **Colours** panel lists colour tokens (about a dozen). Pick one, drag the colour picker — the approximate tint overlay appears on the tile — then **Open in styles editor** lands on that token's exact USS rule.
6. **Game Layouts confidence.** Open **Game Layouts**, pick **SquadComposition-Large**: the runtime pane must show its cells with the confidence label **measured · 27.1.0 (carried over to 27.1.1)** and the edit pane's Apply/Rollback buttons present with **no warnings**.
7. **Update check.** On the Setup tab (or the **U** tab), the update state must read **up to date / same** against the `27.1.1.2511875` profile — the RC must NOT offer itself as an update to the installed 1.5.1, and installed 1.5.1 users must not be offered the rc.
8. **Uninstall is clean.** Quit Studio, run the RC's **uninstall.exe** (silent, `/S`): the folder is removed, the installed 1.5.1's own uninstaller is untouched, and no game file changed.

---

## Results (Owner Fill-In)

- **Date / build installed:**
- **Version shows 1.6.0-rc.1 (`yes/no`):**
- **Game view without captures shows schematics (`yes/no`):**
- **Captures → cut-outs come back (`yes/no`):**
- **Squad tile colour tokens listed (`yes/no`):**
- **Game Layouts confidence label (`yes/no`, label text):**
- **Update banner state (what it says):**
- **Uninstall clean (`yes/no`):**
- **Anything else you noticed:**
  -
