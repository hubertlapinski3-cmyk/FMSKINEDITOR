# Changelog

All notable changes to **FM Skin Studio** are documented here.

<<<<<<< HEAD
=======
## [1.5.1] - 2026-11-24

### New & Fixed
- **FM27 `27.1.1` support**: verified layout compatibility and updated stock baseline support for FM27 build `27.1.1.2511875`.
- **"FM27 was updated" launch banner & reread flow**: when `update.status` detects `catalog_changed`, Studio now displays a top launch banner (*"FM27 was updated. Studio needs to reread the game before installing anything."*) with a **Reread now** button that runs the guided reread flow and reports the result, while **Game Layouts** keeps working throughout.
- **Clearer Restore stock explanation**: when Restore stock refuses old-build backups after a game update, Studio now explains why mixing two builds is unsafe and how to verify in Steam and reread first.
- **Build-tagged measurement labels**: confidence labels now tag the build they were measured on, including carried-over entries (`measured (27.1.0, carried over to 27.1.1)`).
- **Information Display viewport profiles**: added `2560x1440 fullscreen, Medium, Larger` (`25x13`) and `2560x1440 fullscreen, Large, Larger` (`20x11`) alongside `2560x1440 fullscreen, Small, Larger` (`30x16`).

>>>>>>> release/1.5.1
## [1.6.0-rc.1] - 2026-11-27

### New
- **Game view**: browse the game's own screens like the game (menus, subtabs, profiles). Every tile shows a **Schematic** - the stock structure in stock colours, for everyone, no captures needed ("Schematic. The game fills in the content."); with your own capture folder, tiles show **cut-outs** at their measured rectangles (alignment verified after the unified-placement fix). One toggle switches all tiles; edit mode works the same in both. Match coverage is 1 of 24 and is shown as such.
- **Colour handoff**: click a tile, tint it approximately, open the token in the styles editor.
- **Squad edit + Apply/Rollback** through the same legality gates as Game Layouts, with the transaction journal and "Restore to before Apply" / "Mark resolved" recovery.

### Fixed
- **Cut-out alignment**: one unified placement function for cut-outs, the edit overlay and the runtime pane (938/1049 crops within 1 px; measured sets unchanged, PAR1).
- **Tile colour tokens**: the tile inspector finds the game tokens again (`nav.tile_tokens`), with the rule source.
- **Multi-file USS diagnostics**: `@import` chains resolve relative to the importing sheet, variables from any sheet of the same skin count as defined, missing imports are errors with file and line, and packaging warnings (a TESTING sheet in a release, token hues outside the skin's accent family, global border-width zeroing) are reported. CTRL27: 27 false errors and ~1,200 false warnings -> 0 errors.
- **Layout transaction recovery**: a failed rollback no longer blocks Apply silently - the refusal carries the reason and the recovery actions.
- **Captures folder**: flat and nested layouts both index recursively; Studio reports the capture count.

### Docs
- Reworked user guide (Game view, captures), owner test sheet (GV1), SKIN-CTRL1 third-party analysis, PAR1/ALIGN1 placement verification records.

### Experimental (unchanged, off by default)
- Slot edits, bundle layout edits, experimental bundle tile sizes.

## [1.5.1] - 2026-11-24

### New & Fixed
- **FM27 `27.1.1` support**: verified layout compatibility and updated stock baseline support for FM27 build `27.1.1.2511875`.
- **"FM27 was updated" launch banner & reread flow**: when `update.status` detects `catalog_changed`, Studio now displays a top launch banner (*"FM27 was updated. Studio needs to reread the game before installing anything."*) with a **Reread now** button that runs the guided reread flow and reports the result, while **Game Layouts** keeps working throughout.
- **Clearer Restore stock explanation**: when Restore stock refuses old-build backups after a game update, Studio now explains why mixing two builds is unsafe and how to verify in Steam and reread first.
- **Build-tagged measurement labels**: confidence labels now tag the build they were measured on, including carried-over entries (`measured (27.1.0, carried over to 27.1.1)`).
- **Information Display viewport profiles**: added `2560x1440 fullscreen, Medium, Larger` (`25x13`) and `2560x1440 fullscreen, Large, Larger` (`20x11`) alongside `2560x1440 fullscreen, Small, Larger` (`30x16`).

## [1.5.0] - 2026-11-24

### New
- **Game Layouts**:
  - Edit pane and live Runtime pane (`design` and `slot` coordinate spaces) for screen compositions.
  - Safe **Apply**, **Rollback**, and recovery backups for custom layout files (`CustomGridCompositions`), plus **Restore to before Apply**.
  - Built-in legality checks (overlaps, bounds, locked cells) before writing.
  - Breakpoint selector (`Small`, `Standard`, `Large`) with automatic viewport selection.
  - Fullscreen (`2560x1440`) and windowed viewport profiles.
  - Screen index, **Favourites**, and the **Apply to Standard & Small** option.
  - Confidence labels (`measured`, `measured mismatch`, `computed`, `unverified`) showing how closely the preview matches recorded game measurements.
- **Slots**: add, remove, and reorder tiles in expandable slots on a screen (ships behind **experimental: slot edits** in `BUILD`, off by default — journal `20261124T070834Z-03e293d7` was rolled back before an in-game check).
- **Tile sizes and allowed tiles** (bundle route): add tiles from other screens to a tile set and build/install bundle updates (`tile sizes` ships behind an opt-in experimental setting in `BUILD`, off by default, until confirmed on its own run).
- **Injected styles editor** (`AlwaysAppliedStyleSheet`): edit custom CSS classes and CSS variables with cascade reach preview.
- **Inspect skin (read only)**: compare a third-party skin folder against stock game bundles without modifying files.
- **Install guards**: verified stock backups required before bundle installs, stale-package confirmation when a project was edited after build, and automatic refusal to install over modified (non-stock) game files.

### Known limits
- Bundle edits (colours, images, fonts, tile sets, tile sizes) must be rebuilt after a Football Manager game update.
- Custom layout files survive game updates, **but Football Manager's own "Reset Layout" deletes them**.
- Unmeasured screens show `computed` or `unverified` confidence labels, and the out-of-sample check scored only **1 of 42** compositions.
- One known measurement mismatch: `3_Tiles_8x4-Expandable_2x4x2`, where `FitHeightToContent` is not modelled yet.
- Tile UXML editing (bindings, conditions, templates) is not included yet.
- Another skin tool that modifies the same game bundles makes them non-stock, and FM Skin Studio will refuse to install until stock files are restored.
