# SB1 — FM Skin Builder skin folder format

Derived from the shipped backend's own module strings and docstrings (`resources/backend/fm_skin_builder.exe`,
PyInstaller, Python 3.10; modules `fm_skin_builder/core/*` and `cli/commands/*`), from its sample skin
(`Documents/FM Skin Builder/skins/crimsonclean`), and from reading the backend's code strings. No FMSB code or data
is copied into this repo; the format is re-implemented in `skin_editor/skinbuilder.py`.

Every skin folder has `config.json`:

```json
{"schema_version": 1, "name": "CrimsonClean", "includes": ["fonts", "graphics", "panels", "styles"]}
```

`includes` names the folders that participate in a build. Everything below is inside the skin folder.

## 1. CSS/USS (`styles/*.uss`, `css/*.css|*.uss`)

- Ordinary CSS: `selector { property: value; }`, comments, media of no kind (Unity USS properties only).
- Variables: `--name: value;` declarations. FMSB resolves `var(--name)` references across the collected CSS
  (`resolve_variable_references` in `core/css_sources.pyc`); variables are skin-local, not game tokens.
- `resource://` values (`url('resource://fonts/MyFont')`, `-unity-font`) pass through as Unity resource references
  (`core/value_parsers.pyc`, `ResourceValue`): FMSB writes the value into the Unity StyleSheet unchanged.
- Which game stylesheet a CSS file patches is decided by a `mapping.json` next to the CSS (created by its
  `auto-map` command, which scores stylesheets by how many of the file's variables/selectors they contain). CSS
  files with no mapping entry are NOT applied (strict mode, `CollectedCss.unmapped_files`).
- Value types (from `core/value_parsers.pyc`): keyword/enums (`bold`, `visible`), floats with units (`12px`, `100%`,
  `1.5em`), colours (`#RGB[A]`, `#RRGGBB[AA]`, `rgba(...)`), variable references (`var(--x)`), resource references
  (`url(...)`). Colours are normalised for Unity while the user's original text is kept for display (`CssValue`).
- Properties are the Unity USS set (`core/property_handlers.pyc`): layout (`width/height/min/max`, `padding*`,
  `margin*`, `border-width*`, `border-radius*`), text (`font-size`, `color`, `-unity-font*`, `-unity-text-align`,
  `-unity-text-outline-*`, `white-space`), backgrounds and borders (`background-color`, `border-color*`), etc.
- Selector model mirrors Unity's own (`core/uss_constants.pyc`): wildcard, element, class, pseudo, child,
  descendant — with Unity's specificity weights when serialising back to a StyleSheet.

## 2. `mapping.json` (assets)

Lives in an asset folder (e.g. `assets/graphics/mapping.json`) and maps a source file in the same folder to one or
more game assets **by name** (`core/texture_utils.pyc`):

```json
{
  "banner.png": "Banner_Main",
  "frame.png": ["Frame_Small", "Frame_*"],
  "icon.svg": {"type": "vector", "targets": ["pattern_*"]}
}
```

- `source -> target` (string): one exact game asset name.
- `source -> [targets]`: several; **wildcards with `*`** match many game names.
- `source -> {"type": "vector", "targets": [...]}`: an SVG rebuilt as a Unity **VectorImage** — FMSB extracts the
  SVG path data (`svg.path`), tessellates it into a polygon-fan mesh (`core/vector_sprites.pyc`), scales it to the
  sprite rect and pivot and writes new vertex/index buffers, keeping the original SpriteAtlas reference.
- The replacement image is converted to the target texture's format (`texture2ddecoder`, `etcpak`, Pillow).

## 3. Assets and fonts (`assets/`, `assets/fonts/`)

- Images: `.png`, `.jpg`, `.svg` next to a `mapping.json`; folder names are free (`graphics/`, `icons/`, ...).
- Fonts: `.ttf`/`.otf` under `assets/fonts/`, matched to game fonts by file/target name. FMSB validates the format
  by magic bytes (`\x00\x01\x00\x00` = TTF, `OTTO` = OTF) and refuses to write a TTF where the game asset is OTF or
  vice versa (`core/font_swap_service.pyc`: "CRITICAL: font format MUST match the original"); with `auto_convert`
  it converts the file with fontTools instead (OTF uses CFF tables, TTF uses glyf).
- A skin can restrict what participates through `config.json` `includes`.

## 4. `table-views/*.json`

One file per table view (extracted from a MonoBehaviour whose type tree has `m_tableView.m_tableConfig`,
`core/tableview_service.pyc`):

```json
{"schema_version": 1, "name": "SquadView",
 "columns": [{"columnID": "name", "widthOverride": 220, "minWidthOverride": null,
              "required": 0, "sortingDisabled": 0}]}
```

`columnID` is the game's column identifier; `widthOverride`/`minWidthOverride` are pixels (null = default);
`required` and `sortingDisabled` are 0/1. Patching writes the columns back into the bundle's `m_tableConfig`.

## 5. `tile-layouts/*.json`

One file per screen grid layout (the compositions behind Portal, Career, Club; `core/tilelayout_service.pyc`):

```json
{"schema_version": 1, "composition": "Portal", "tiles": [{"tile": "...", "cell_index": 3, "w": 4, "h": 2}]}
```

Tiles are addressed by cell in the composition's grid; the sizes come from the game's TileDescription
configurations (`Large/Small/Standard/Phone_Landscape` breakpoints) and a tile GUID resolves to its template through
the game's Addressables `catalog.bin`. FMSB can `diagnose` "Unknown_" tiles (GUID not found in the catalog parse).

## What Studio imports and exports

Import (`project.import_skinbuilder`) and export (`project.export_skinbuilder`) route each type to Studio's model;
everything that has no route is returned in `unmapped` with file and line — see `SB1-FINDINGS.md`.
