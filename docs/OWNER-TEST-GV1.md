# Owner Test Sheet — Game View (`GV1`)

Use this 10-step checklist to test Game view end-to-end with your existing captures and one reversible layout edit. Keep Football Manager 27 closed until Step 9.

## Steps

1. **Open Game view and set Captures.** Start Studio, open your test project, switch to **Game view**, click **Captures**, paste `the Crimson workspace\workspace\notes\ui-dumps\screens`, and click **Save** (`Captures ✓` should appear, the badge should read `captured`, and Studio says how many captures it found). Flat files (`all1-M1-…-<Panel>.png`) and per-entry subfolders (`all1\M1\<Panel>.png`) both work.
2. **Browse core screens at `Small`.** Confirm **Small** is active in the top-right Information Display switcher, then open **Portal**, **Squad**, **Tactics**, a player screen (via **More screens ▾ → Player → PlayerReport**), **Club**, and **Match (1/24)**.
3. **Repeat at `Large`.** Switch Information Display to **Large** and revisit **Portal**, **Squad**, **Tactics**, **PlayerReport**, **Club**, and **Match (1/24)**.
4. **Check cut-out alignment.** On each visited screen at both `Small` and `Large`, verify that every tile cut-out sits cleanly on its card frame over the background screenshot (no clipped headers, shifted borders, or blank boxes).
5. **Note any empty menu targets.** Click through several dropdown/subtab items across the top menus and note below any menu click that lands on an empty `Not captured yet` / `grid only` page unexpectedly.
6. **Toggle Schematic view.** Click **Schematic** in the top bar to switch all tiles from captured cut-outs to stock UXML schematics (or name + size where no UXML layout exists), then click **Cut-outs** to switch back.
7. **Inspect and open a tile's colours.** Click any tile on **Squad** or **Portal**, pick a colour token in the right-hand **Colours (approximate preview)** list, adjust the colour picker to see the approximate tint overlay, and click **Open in styles editor** to confirm it jumps to the exact USS token rule; then return to **Game view**.
8. **Stage and Apply one layout edit.** On **Squad** (at `Small`), click **Edit**, drag or swap two compatible right-strip tiles (for example `Atmosphere` and `Training`), verify there are no overlap or runtime warnings, and click **Apply**.
9. **Verify in Football Manager 27.** Launch FM27, load your career, open **Squad** at `2560×1440` fullscreen (`Small` Information Display, `Larger` text scaling), confirm the applied tile edit appears in-game as shown in Studio, and quit FM27 without saving.
10. **Roll back and confirm clean state.** Back in Studio's **Edit** view (or **Custom Layouts**), click **Rollback** on the transaction from Step 8 and confirm `exact match to the backup` / `confirmed gone`.

---

## Results (Owner Fill-In)

- **Date / Studio build:**
- **Captures folder loaded (`yes/no`):**
- **Cut-out alignment at `Small` (`pass/issues`):**
- **Cut-out alignment at `Large` (`pass/issues`):**
- **Schematic toggle (`pass/issues`):**
- **Tile colours → Styles editor (`pass/issues`):**
- **In-game edit + Apply (`pass/issues`):**
- **Rollback verified (`pass/issues`):**
- **Menu clicks ending on an empty page (list menu path + screen name):**
  -
- **Other notes / rough edges:**
  -
