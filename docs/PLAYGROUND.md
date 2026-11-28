# The Playground (user guide)

The Playground shows a game screen rebuilt from the game's own files, without touching the game. It is an
approximation: it uses the same layout and style data, but it is not the game's renderer.

## What it can show

- **A screen at different sizes and settings.** Pick a resolution preset (1024×768, 1440×900, 1600×900,
  1920×1080, 2560×1440) or type a width and height. The layout breakpoint composition that the game would use is
  selected from measured facts: about 1024 wide → Small, about 1440 windowed with Large Information Display size →
  Standard, 1920 and above → Large. At **2560×1440 fullscreen**, all three Information Display sizes (`Small`,
  `Medium`, `Large`) select the **Large** layout breakpoint with measured grids of `30×16`, `25×13`, and `20×11`.
  Anything between is an **estimate**, and the panel says which measured points it lies between. Pick the
  Information Display size separately; a combination never observed is labelled as an estimate, and combinations the
  game locks are shown as **locked by the game** (the Playground never unlocks them).
- **Interaction states** the sheets actually declare: normal, hover, pressed/active, and checked/selected/focus
  only where a style rule exists. The list comes from the backend.
- **Placeholder content.** Text the layout already carries is shown as *sample*; empty text gets seeded fake
  names, numbers and dates marked *simulated*. Nothing comes from a save or from real people. Code-drawn
  pictures (pitches, charts, shirts, badges) appear as labelled boxes with the element's real geometry.
- **Optional slots.** Tiles that the composition marks as optional are listed, with their conditions as
  written. You can toggle the **game states** (in a match, Fantasy Draft) and the slots' visibility follows;
  the default is an ordinary career, not in a match.
- **Evidence labels.** Every element says whether it was reconstructed, reconstructed with estimated geometry,
  simulated, or is runtime-only. The panel lists what is measured and what is estimated.
- **Operations.** Edits you make (colour, spacing, a tile move, a tile resize) are shown and saved in the project's
  Playground session; you can undo and redo them. A tile operation is labelled with the composition it applies to,
  and the history marks it inactive when the current preview size selects a different composition: a tile edit only
  takes effect at window sizes where its own composition is the active one.

## What can be built, and through which route

The **Build session** button routes every applied operation by what has been proven. There are two settings, one for each kind of edit:

- **Layout edits** (move, resize, max size, add tile, optional slots, swap tile) go by default to the game's own **custom-layout files** (the project's `layout_route`, default `custom_layout`; `bundle` is the option). No bundle is rebuilt and there is no checksum mismatch; the undo is putting the folder back.
- **Styles and pictures** keep their routes, chosen by the project's `route_preference`: **bundle is the default for a new project, and for any project that has not made an explicit choice; `skin_folder` is stored only when the user chooses it explicitly** (the project records that choice, and an automatic value written by an earlier build is treated as unset). `skin_folder` is the older behaviour: a native skin, changing no game file.

One table, one route column per kind of edit. **Buildable** means the build accepts it on that route; the evidence is what was seen working in the game (game stock, plugin 0.2.40 for the custom-layout route).

| What you changed | Route | Buildable | Evidence and notes |
|---|---|---|---|
| A token value (`ReplaceToken`) | Bundle package (`route_preference`), or skin folder when chosen | Yes | Rewrites **every** definition of the token in both `ui-styles_assets_default.bundle` and `ui-styles_assets_common.bundle`. The common bundle's replacement is **UNVERIFIED by this project** (third-party Golden Boy/Kuvaaia evidence only). |
| A colour or spacing on a joined element, where the edit carries the winning declaration (`SetColor`/`SetSpacing`) | Bundle package | Yes | A **per-declaration** edit of that one declaration, keyed by (bundle, sheet, normalised selector, occurrence, property) and carrying its expanded-tree element reach. No rule is appended. Test B. |
| A colour/spacing without a winning declaration, or a style/visibility change (`SetStyle`/`SetVisibility`) | Skin folder | Yes | **Appended scoped rules**; appended rules stay skin-folder-only. A *remove* cannot be expressed and is refused. |
| A wallpaper/icon/logo picture (`ReplaceAsset`) | Skin folder | Yes | The Simple-mode picture writer; if the picture bytes are not in the project, it is refused with that reason. |
| A tile move (`MoveNode`) | **Custom-layout file** (default); bundle package as the option | Yes | Custom-layout route: verified in-game. Bundle route: rebuilds the tile's own bundle into a schema-2 package. |
| A tile resize (`ResizeNode`) | **Custom-layout file** (default); bundle package as the option | Yes, enlargement only | Custom-layout route: verified in-game (matches Test C to 0.0 px). Bundle route: Test C. The configured size stays unchanged; a shrink below it is **refused** (the configuration list is not rewritten). The operation names the composition it applies to, and the history says it only takes effect at window sizes where that composition is active. |
| A cell's maximum size (`SetCellMaxSize`) | **Custom-layout file** | Yes | Verified in-game (Fitness 4x4 to 6x4, one byte). On the bundle route it has no build path (only a recorded test-only override builds it); a customised screen ignores a bundle edit. |
| Adding a tile (`AddCell`) | **Custom-layout file** (default); bundle package as the option | Yes, aligned placements | Custom-layout route: verified in-game. Bundle route: Tests D and C+D. The build review **defaults to the lowest-impact aligned placement**: the row the runtime will pack, chosen to hide the fewest optional tiles. For Happiness that is y=10 (keeps Hierarchy); y=12 hides all three. A placement the runtime would move is not silently changed. Duplicate ids, a foreign size and overlaps are refused. |
| Swapping a cell's tile (`SwapTile`) | **Custom-layout file** | Yes | Verified in-game (Happiness back in the profile's first slot by name). The tile must be in the composition's own tile set. No bundle writer exists. |
| An optional tile slot: **replace** (`SetOptionalSlots`, one remove and one add in the same region) | **Custom-layout file** (default); bundle package as the option | Yes | Custom-layout route: verified in-game. Bundle route: Test E (`m_bottom` on `SquadComposition-Large` at 2560x1440 Small). The review says when a slot will not appear, e.g. "adding optional slot Happiness starts at row 16; the grid's last row is 15 (needs a taller grid) at 2560x1440 Small". |
| An optional tile slot: **add, remove or reorder alone** (`SetOptionalSlots`) | **Custom-layout file** (behind `experimental: slot edits`, off by default) or bundle package | Experimental (custom-layout) / Bundle route | Add and remove were observed on `m_bottom` of `SquadComposition-Large` via custom-layout JSON; on the custom-layout route slot edits stay gated behind `experimental: slot edits` (off by default). Reorder, other regions/settings, and `m_right` remain not yet confirmed in the game. |
| Reordering elements, moving non-tile elements, editing layout trees or bindings | Refused | No | No writer is proven; the Playground can show the change but never builds it. |

Only what is proven in the game through the JSON is buildable on the custom-layout route: `SetCellMaxSize`, `ResizeNode`, `SwapTile`, `MoveNode`, `AddCell` and the `SetOptionalSlots` replace.

### The custom-layout files

- **Customised screens.** A screen the player customised in the game already has a file in the game's `CustomGridCompositions` folder (named by the composition), and the game uses it instead of the bundle. The Playground marks such a screen with the badge "customised in the game: this file is used instead of the bundle", and a bundle layout edit on it gets the warning that it will not show.
- **Putting the files into the game.** `customlayout.preflight` lists every file to write and flags each file already in the folder; replacing one needs an explicit confirmation. `customlayout.apply` backs the whole folder up and verifies the backup first, writes each file through a temporary file and checks its hash, and keeps a journal; `customlayout.rollback` restores the exact earlier state (files it created are removed, your own files come back byte for byte, a file changed since is never overwritten); `customlayout.recovery_scan` finds a half-finished transaction. A file of yours is never deleted without a backup.
- **Swap tile.** Each tile on the screen canvas has a swap button: the inspector lists the tiles of that composition's own tile set and their sizes; the backend checks the choice and records a `SwapTile`.

A mixed session produces **one skin folder, one package and the custom-layout files** when the routes all have work; a session with only layout edits produces the custom-layout files alone. The build panel shows, per operation, the route and its reason, the translation, and refusals, and the custom-layout files that will be written; it also shows the built cell comparison (intended against built) for bundle edits, the bundles rebuilt, bundles that only *refer* to them (affected, not rebuilt), and integrity notes. Building and installation readiness are shown separately: building installs nothing.

**Competition sheets.** The Bundesliga sheet (in `ui-styles_assets_default.bundle`, 22 rules) is bound to a
club's competition, so a plain render does not apply it. The build warns where its rules set a colour, font or
size on an element an edit touches (`.prematch-table-bundesliga` / `.prematch-lineup-bundesliga` background
colour; `.bundesliga-licensed-*`, `.bundesliga-font`, `.bundesliga-table-text-*` typography and sizes), and lists
competition sheets that redefine an edited token in that token's reach. Changing a competition sheet's own
definitions is a separate per-project choice (`options.edit_competition_sheets`), **off by default and stored only
when chosen explicitly**. The
Playground's **Bundesliga competition context** switch is likewise **preview data, off by default**, explicit per
project, and does not claim the sheet is applied by the ordinary render.

Building reads the **verified stock snapshot**, never the live game folder. If the snapshot is incomplete or
does not match the session, the build refuses instead of guessing.

## What has been seen working in the game

- The game's own layouts, styles and tile compositions render as the base of every preview.
- A earlier probe (one composition edit in `ui-tileslayouts_assets_all.bundle`, build 27.1.0.2505117)
  **loaded a modified bundle in the one tested scenario**, with Unity logging a catalog CRC mismatch; this is
  an observation, not a guarantee.
- **A tile resize (Test C, 2026-11-20):** an Atmosphere cell enlarged from 4x2 to 4x4 rendered at the predicted
  geometry (2160.2, 753.9, 311.5x311.5 at 2560x1440) with its configuration unchanged. The CRC mismatch was
  logged and the game still used the bundle.
- **An added cell (Test D + C+D, 2026-11-20):** the Happiness cell was added and rendered with real content.
  Alone (stock 2-row Atmosphere) it packed to row 10; with C's 4-row Atmosphere it packed to row 12, no overlap.
  The runtime rule is **packing per column**, and the preview now shows the packed position.
- A sheet edit through the bundle route was seen in the game (Test B), and so was a tile add (Test D), a resize
  (Test C), slot add, slot replace, slot remove and slot reorder (Test E / Part 2). Fixed names, colours and the
  current composition selection are measured facts; interaction states and optional slots are drawn from the
  sheets' own rules and marked as such.
- **Custom layouts (2026-11-21):** the game keeps a customised screen as a JSON file in `CustomGridCompositions` and uses it instead of the bundle (which is why the bundle edit of Fitness 4x4 to 6x4 did not show on the profile: it had a custom file); changing one byte in that file gave the predicted layout within 0.8 px, and with the file removed the bundle layout returned and the game did not recreate it.
- **Generated file and tile swap (2026-11-21):** a custom file generated from the bundle for a screen that had none (Squad, Atmosphere 4x4) loaded and matched Test C to 0.0 px; Happiness went back into the profile's first slot by name alone (instance ids 0) and showed HAPPINESS.
- **Move, add tile and slot replace through the JSON (2026-11-21):** Atmosphere and Training traded places in the right column, a Happiness tile added at y=10 showed with its text at the Test D position, and Loans replaced by Happiness in the bottom slots showed as in Test E: each within 0.8 px of its prediction, with no bundle change.

## Known limits

- **The overlap gate checks collisions between cells, not whether a cell fits the grid the game shows.** The
  game picks the grid size at run time (the serialized composition stores a 0×0 preset), so an out-of-grid move
  can pass the gate. Treat a move as safe only when it exchanges rows/columns inside the composition's design
  size and the game has been observed at that setting.
- **A tile resize is enlargement only.** The configuration list is not rewritten, so a resize that shrinks below
  the tile's configured size is refused. A resize (like a move) only takes effect at window sizes where its own
  composition is active; the Playground names the composition and marks the operation inactive when the current
  preview selects another one.
- **An added cell beyond the design grid is packed, not placed where its serialized row says.** The game
  compacts each column (`m_reflowMode = 1`; CompactMode/FindPlacement in the metadata): Test D alone put a 4x4
  cell serialized at `y=12` at row 10 under the stock 2-row Atmosphere; with C's 4-row Atmosphere the same cell
  landed at row 12. The preview now computes the packed position, and the build refuses a placement the runtime
  would move rather than silently changing it.
- **The optional bottom tiles move with the design bottom.** SquadHierachy, MedicalCentre and Loans start after
  the last serialized grid row, so an added or enlarged cell pushes them down and can hide them: stock shows all
  three (rows 10/12/14), Test C hides Loans, and the C+D build hides all three. The preview reports the hidden
  slots, and the build panel lists what an AddCell or resize hides or moves.
- **Pitch (resolved):** Standard at 1440×900 uses **cell 67.1 + gap 14.4 = stride 81.5** (not 67.1 as a
  stride). The earlier probe screenshot fits this: a two-row tile is 2×67.1 + 14.4 = **148.6**, and rows two apart
  are 2×81.5 = **163** (observed ≈148 and ≈164). The 1440 grid is an **ESTIMATE** computed from the window:
  `(1440−24+14.4)/81.5 = 17.55 → 18` columns and `(900−24+14.4)/81.5 = 10.93 → 11` rows. The measured grid is
  2560×1440 Small: area **2468.8 × 1319.3** inside the window, **30×16**. No calibration change.
- **Token overrides change every definition of the token, in both `ui-styles_assets_default.bundle` and
  `ui-styles_assets_common.bundle`.** `get_styles` on Squad (Tactics base container, a FirstTeamOverview table
  row, the HumanActions panel, every ancestor level) returned only `AlwaysAppliedStyleSheet`,
  `LanguageDirectionLTRCombined`, `LanguageNameOrderGivenFirst`, `AnimationStyles`, `FMImages_2x`,
  `FMControllerIconsPC_2x`, `Bundesliga`. That list covers element and ancestor sheets only; a theme stylesheet
  applied through the panel settings would not appear there, so it does **not** prove the common bundle is
  unused. The common bundle's replacement is **UNVERIFIED by this project** (third-party evidence only: Golden
  Boy, Kuvaaia).
- **Portal at 2560×1440 Small:** the grid holds only `Messages` and the three-tile right column
  (`ClubTeamReport`, `DataHub`, `TransferBudget`); the middle content is outside the grid and needs **layout
  edits**, not tile moves (confirmed in the full Information Display captures, where Portal's grid passed within 1.5 px).
- **In-game composition coverage:** `143` of `1,815` editable compositions are directly measured across the three
  2560×1440 fullscreen Information Display sizes (`Small`: 141 scored / 140 pass; `Medium`: 141 scored / 139 pass;
  `Large`: 139 scored / 138 pass). The remaining `1,672` are not reached in those runs (`992` non-selected
  breakpoint/platform variants, `642` without a direct navigation route, `28` action/dialog panels, `10` match-only
  screens), so `computed` confidence outside the 143 measured compositions still rests on parity between the two
  layout models.

## Safety

- The Playground never writes to the live game folder (`fm_Data`, `BepInEx`) and never launches the game.
- **One exception outside the workspace, only on your confirmation:** `customlayout.apply` writes the custom-layout files into the game's own custom-layout folder (`CustomGridCompositions`, under `AppData\LocalLow\Sports Interactive\Football Manager 27`; not the game folder). It runs only after `customlayout.preflight`, with your explicit confirmation to replace any file already there, refuses while the game is running, backs the whole folder up and verifies the backup before the first write, and `customlayout.rollback` restores the exact earlier state byte for byte. Nothing else outside the workspace is written.
- Installing a bundle package is a separate step (Install view), done only with your approval, one runtime test at a time.
- Builds and tests write to the workspace's build folder or to scratch folders; the live game is only read.

## The layout index (developer-only)

The Tiles view's "Load the layout index" and the table-view usage read `FM27_LayoutMCP`'s
`index/layout-vanilla.sqlite`. **`FM27_LayoutMCP` is a developer-only tool and is not shipped** with FM27 Skin
Studio, so a normal installation has no layout index. Point the app at one with `FM27_LAYOUT_INDEX` (and
optionally `FM27_LAYOUT_AREAS`), or with `layout_index` / `layout_areas` in the workspace `config.json`. With
none configured, the app refuses in plain words naming the variable — it never guesses a path.


The **Game Layouts** view applies layout edits: Apply shows the preflight (target file, whether it replaces an existing file, your files highlighted) and asks for a replacement confirmation; the backup path and journal entry are shown afterwards. Rollback is byte-exact and verifies the sha256, deleting a file that did not exist before. An unfinished transaction is offered on Studio start with Complete and Undo. For implementation and developer notes, see [DEV-NOTES.md](DEV-NOTES.md).
