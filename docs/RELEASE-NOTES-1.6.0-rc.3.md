# Release notes — FM Skin Studio 1.6.0-rc.3

Release candidate. Nothing is published until the owner says "publish".

## Game View

- **Browse like the game**: the game's own menus, subtabs and Information Display profiles (Small/Medium/Large), with cut-outs at their measured rectangles when you have captures.
- **Schematic tiles for everyone**: users without captures see each tile's stock structure in stock colours — "Schematic. The game fills in the content." One toggle switches all tiles between cut-outs and Schematic; the alignment of cut-outs was fixed (one unified placement function; 938 of 1,049 crops within 1 px).
- **Edit with the same checks**: moves and swaps go through the legality gates, Apply writes through the transactional path with backup and journal, Rollback restores byte for byte.
- **Match coverage is 1 of 24** and is shown as such; other users have no captures, so for them Game view means the menu, the schematics and editing.

## Fixed

- **Tile colour tokens**: the tile inspector's Colours panel finds the game tokens again, with the rule source, and now lists the literal colours too; the tint uses the nodes each colour paints.
- **Layout transaction recovery**: a failed rollback no longer blocks Apply silently — the refusal carries the reason and offers "Restore to before Apply" or "Mark resolved".
- **Captures folder**: flat files and per-entry subfolders both index recursively; Studio reports how many captures it found.
- **Multi-file USS diagnostics**: `@import` chains resolve relative to the importing sheet, variables from any sheet of the same skin count as defined, missing imports are errors with file and line, and packaging warnings (a TESTING sheet shipped in a release, token hues outside the skin's accent family, global border-width zeroing) are reported. On the CTRL27 third-party skin this takes 27 false errors to 0 and ~1,200 false warnings to 89 real ones.
- **Confidence labels**: measured/measured-mismatch/computed/unverified are exact per profile (Small reads the ALL1 M1 measurements, Medium M2, Large M3); a test pins that every matched composition is labelled measured at its own profile.
- **Build stamp**: the frozen engine carries the commit and UTC build time; About and `app.state` report them.
- **rc.3**: the ALL1-PANELS reference is packaged as runtime data, the goldenboy test is restored, and the shipped tests use environment-based fixture paths.

## Known issues in rc.3

- The colour tint does not apply on some tiles (Tactics Body).
- Game Layouts can show an old bundle-install warning (a stale transaction or a profile from before the game update) even though layout Apply works.
- Repair from game data is not yet confirmed in the game.

## Docs

- Reworked user guide, the GV1 owner test sheet, the SKIN-CTRL1 third-party analysis, and the PAR1/ALIGN1 placement verification records.

## Experimental (unchanged, off by default)

- Slot edits, bundle layout edits, experimental bundle tile sizes.

## Out of scope

- The FM27 inspector pipe (`inspector_status`, `preview_live`) is not part of this build; both report "not included in this build" instead of loading.
