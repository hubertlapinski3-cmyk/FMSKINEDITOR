# SB1 — Findings: learning from FM Skin Builder

Each technique: theirs (from the shipped backend's code strings), ours (Studio today), the gap, the proposal.

## Licence

No end-user licence file in the install (`AppData/Local/FM Skin Builder`), no "about" repository URL in the app
strings (only Tauri upstream links); third-party licences only (`_internal/*`). Recorded verdict: **no grant found —
treat FM Skin Builder as all-rights-reserved.** Consequence honoured in this task: its code and bundled data were
not copied; the format was re-implemented from observation of its documented behaviour and outputs.

## Techniques

| Technique | Theirs | Ours | Gap | Proposal / status |
|---|---|---|---|---|
| Skin folder format | Folder of CSS/USS + `mapping.json` assets + `table-views/` + `tile-layouts/` (`config.json` schema 1) | `fm-skin-project/1` folder (styles/, images/, fonts/, tables/, layouts/, mapping.json) | Different names and routing; their CSS targets game sheets via a side mapping.json, ours via `target.sheet` entries | Specified in `SB1-FORMAT.md`; import/export implemented in `skin_editor/skinbuilder.py` (round-trip tests pass) |
| CSS→Unity StyleSheet | Own parser/serialiser with Unity selector part types and value types, var() resolution, strict unmapped-file policy | `projfmt.parse_uss` + `uss.py`/`token_patch.py` already parse and patch USS; Studio values are game tokens or literals | Their `var()` is skin-local; ours resolves against the game's token index. Their resource:// passes through unchanged — ours does the same for text values | Import maps their skin-local `--vars` to Studio token overrides and `var()` text through; build diagnostics flag what does not resolve |
| Asset mapping by name with wildcards | `{"src.png": ["Target_*"]}` resolved against a bundle index cache; vector SVGs rebuilt as mesh | `images.py` catalog (name → bundle/path_id) and swaps addressed by (bundle, path_id) | They match by name at build time; Studio pins an exact slot at swap time | Import resolves names through Studio's image catalog at import time (engine resolver) and lists every unresolved name with file/line; wildcards expand to all catalog matches |
| SVG → VectorImage mesh | Rebuilds vertex/index buffers from SVG path data, keeps the SpriteAtlas PPtr | `images.py` `svg_to_vector`/`svg_polygons` (svgelements) — **yes, Studio rebuilds the mesh** (`images.swap` kind `svg` writes vertices/indices) | None of substance; theirs scales by sprite rect/pivot, ours by target w/h | None needed; documented |
| Font swap with format guard | Magic-byte check (TTF vs OTF), refusal or auto-convert with fontTools | `font.set` checks the magic bytes and copies the file; **no bundle-route font swap** | Studio's font swaps work on the native (skin folder) route only; there is no bundle-target font replacement | `SB1-FONTS-PLAN.md` proposes the bundle route with a test plan |
| Table views | Extract columns to JSON, patch `m_tableConfig` back | `tables.py` patches (set-width, hide/show/move) validated against the vanilla tree | Their format stores the full column list + flags; Studio ops are deltas | Import maps width overrides only; flags and hide/show/move are listed unmapped. Export maps set-width ops back; the rest listed |
| Tile layouts | Screen grid JSON, GUID→template via Addressables `catalog.bin` regex, `diagnose` for Unknown_ tiles | `placement.py` legality rules over the imported layout dump; Game Layouts canvas | Their placements are unchecked against overlap/bounds at edit time; Studio's legality gate is stronger | Import runs each placement through `placement.check` when a layout dump exists; without one the file is preserved verbatim under `skinbuilder/tile-layouts/` and listed. Export writes checked placements only |
| UXML text round trip | `export-uxml`/`import-uxml` (V2): anchors = name attribute or primary binding + sibling position, never platform data-ids | Studio patches elements by integer `m_Id` plus type/name guard; `layouts.tree` is JSON, not text | Their anchor is human-readable but ambiguous for repeated nameless elements; ours is exact but opaque | Studio anchor scheme proposed: `Type@name`, and `Type@#m_Id:pos` for nameless elements — exact (carries the id) and readable. Read-only prototype shipped: `layouts.export_uxml` annotates anchors as comments; the write path waits for a later prompt with a launch test |
| CSS usage reports | `report-css-usage` → CSV/Excel of classes used, variables, selectors, unused selectors | `where.search`, `layouts.class_usage`, the style index | No CSV in Studio | Shipped: `reports.style_usage` (binary CSV) built from the style index + layout class rows |
| Asset catalogue | `catalogue` command: extracts colours/tags/sprites/textures/fonts into searchable JSON indices + R2 upload; `catalogue-diff` between versions | `update.diff` over version profiles (tokens, rules, icons, layouts) | No colour clustering or per-asset search in Studio | `SB1-CATALOGUE-PLAN.md` |

## Import/export status

- Import: **yes** (`project.import_skinbuilder`): rule sheets → styles editor sheets (target sheet from their
  mapping.json; unmapped sheets listed), skin-local `--vars` → token overrides, resolved images → swaps (kind
  texture/svg), resolved fonts → font swaps, table views → table patches (widths), tile placements → legality-checked
  placements when a layout dump exists, otherwise preserved verbatim and listed.
- Export: **yes** (`project.export_skinbuilder`): styles → CSS sheets + mapping.json, tokens → styles/tokens.uss,
  images → assets/graphics + mapping.json, fonts → assets/fonts named for their token, table width ops →
  table-views/*.json, checked tile placements → tile-layouts/*.json; `remove:` rules, per-element layout patches,
  hide/show/move table ops and everything without a file are listed by file and line.
- UI wiring (menu entries for the two methods) is not part of this change; both are available through the API and CLI.

## Safety

- The real game folder and LocalLow were only read, for a before/after manifest hash (sorted relative path + size +
  mtime, SHA-256 — a full byte hash of 91 GB twice was disproportionate). Hashes recorded in the task report.
- FMSB's CLI was NOT run at all (its format was already established from code strings and its own sample skin);
  no sandbox bundle copies were needed, so nothing could touch the game.
- `stage5-local` stays unpushed; the existing pre-push marker/hook are untouched.
