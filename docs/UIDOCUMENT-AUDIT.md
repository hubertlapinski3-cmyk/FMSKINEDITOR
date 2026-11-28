# UiDocument audit, Stage 1 Gate A (Team Instructions at Large)

Date: 2026-11-17. Audit only: no code, test, data or release file was changed; nothing committed, tagged or pushed. This is the only file created in the repo.
Evidence rule: every statement cites `file:line` (lines as read on 2026-11-17) or a measurement with its source. Measurement scripts are read-only and live in the session scratchpad (`...\scratchpad\ti_measure_p.py`, `ti_measure2_p.py`, `ti_builds.py`, `ti_final.py`, `ti_rc.py`), not in the repo (gap G13). Outputs quoted below are from their JSON files.
Not used as inputs: screenshots, `data/models/*`, inspector captures (the fixture's five run-time slots come from a capture and were NOT passed to the assembler). Used: the game's bundles (three local sets, below), the imported layout dump (`fmlayout-index/2`, an index of the bundles, not a capture), the style sheets, and the AssetRipper project `%USERPROFILE%\Downloads\asetr\Ripped` (read as a second, textual view of the same build).

## 0. Headline counts

Team Instructions at Large = composition `TacticalPlannerTeamInstructionsTabComposition-Large`, area 2361.3 x 1213.9, padding 0, reserved_right 4 (fixture parameters `tests/fixtures/render/screen-team-instructions-large/fixture.json`). Primary run: bundle set **B** (the build the layout dump and the style snapshot were taken on). "Studio depth" = depth 3 (`engine.py:568`).

| Object type | Count (tiles, depth 3 / depth 12) | Panel layout (depth 3) | Note |
|---|---|---|---|
| Layout | 5 / 6 distinct reached from the 2 tile layouts; 8 distinct in the full include closure of tiles + panel | 2 | all 8 names are unique in the catalog |
| Tile (host) | 3 hosts from 4 cells; 2 have a tile layout, 1 has none | n/a | cells 2 and 3 share an element id |
| Template instance | 4 (3 resolved + 1 stopped by the depth limit / 4 resolved) | 1 | |
| Element (drawn nodes) | 58 / 59 | 19 | plus 2 non-visual (tiles) and 3 (panel) removed from the tree; 1 root per layout dropped |
| Stylesheet applied | 7 (+ one inline sheet per layout) | 7 | `render/sheets.py:31-39` |
| Rule matched (distinct sheet, rule) | 59 / 60 (124 / 125 match events) | 21 | 6 nodes with an inline rule (10 declarations) |
| Token named in a var chain | 66 | 25 | 155 of 301 computed entries carry a chain |
| Hard-coded colour reaching a node | 0 | 10 (9 by rule, 1 inline) | |
| Font | 2 distinct (20 nodes at depth 12) | 2 | resolved to an object and a name, not to font data |
| Texture or sprite | 2 / 3 distinct (3 / 4 nodes) | 1 | the third is a Texture2D, reached only at depth 12 |
| Composition object | 1 composition, 4 cells (3 distinct ids), 2 cell configs, 2 tile records, 1 pitch entry | | the rip shows 6 optional slots and 5 placement bindings the dump does not hold (section 6.3) |
| Bundle | 8 / 9 touched (+0 for the panel) | | 5 of 8 are hashed in the dump's meta; the font and icon bundles are not |

Key findings in one line each:
1. Identity inside one build is better than the hypotheses suggested: element `m_Id` is distinct across all 91 elements of the 8 layouts and equals the dump's `local_id` for all 8 layouts; layout GUID is unique (7467 of 7467) and layout `path_id` is unique.
2. Identity across bundle sets is NOT stable for elements or rules: in the two layouts that changed between sets B and C all 43 elements got new `m_Id`s while `path_id` and name stayed; rule index in `AlwaysAppliedStyleSheet` kept the same content in only 153 of 5510 positions between B and C.
3. The live game files changed today (Steam build id 26620374, catalog hash `ccf4d25f...`), so the Studio's engine would refuse a render now (`state: game_updated`), and the dump's staleness check does not notice (section 8).
4. The composition asset holds more than the dump: `m_optionalSlices` (6 slots), `m_placementBindings` (5, two conditional on `game.IsDuringMatch`), per-cell `Description` assets with their own size lists. The fixture treats the extra slots as "given from a capture"; the asset names them.
5. Hand-off from tile to layout tree is a layout NAME string only; the host loses the dump layout id, the cell index and the config index (section 6.2).

## 1. Method and inputs

Command (primary run, set B): `TAG=B python -I ti_measure_p.py` then `ti_measure2_p.py`. They construct `Renderer(folder, scratch_cache, None)` directly, `layout_dump.load(ws)` for the dump, `screen.Assembler(dump).assemble(composition, area, reserved_right=4, padding=0)` (`screen.py:86-98`), then `Renderer.layout(bundle, path_id, depth)` for each host tile layout and for the panel layout `TacticalPlannerTeamInstructions` (the layout that holds the grid; `tiles.panel_layout_id = 1821`). Depth 3 and depth 12. The same scripts were run on set C (live today). A first run with the Studio's own `fixtures.Context()` (live bundles + cached style index) was mixed-build (section 8) and is not used for the counts.

Bundle sets found locally (hash and size measured; `catalog.hash` content read):

| Set | Folder | catalog.hash | gameworld layout bundle | Relation |
|---|---|---|---|---|
| A | `%USERPROFILE%\Downloads\FM VANILLA\aa\stand2` (same bytes in `workspace\vanilla\2026-11-02`, `SAFE-RESTORE\01-VANILLA`, `...\comparison folder`) | `b3067d45...` | 9,332,777 B, `D0DA7DDC...` | older; no build label found |
| B | `%USERPROFILE%\Downloads\asetr\Ripped\...\StreamingAssets\aa\StandaloneWindows64` (same layout-bundle bytes as `SKIN\03_backups_original_game_files\1_vanilla-before-crimson`) | `dfa1892e...` | 9,332,829 B, `5B017CAD...` | = layout dump `meta.source.catalog_hash` and the snapshot reference; dump label `27.0.1.2503222` |
| C | live game folder | `ccf4d25f...` (modified 2026-11-17 19:46) | 9,333,802 B, `1618945B...` | Steam `LastUpdated` 2026-11-17 18:50Z, buildid 26620374; build string not readable (inspector offline) |

Many other folders hold modified (skinned) bundles of other sizes (e.g. 9,442,110 B, 69,683,971 B); they were listed but not used.

## 2. Hypotheses, verified

| Claim | Verdict | Evidence |
|---|---|---|
| `expand()` stops at depth 3 by default | **True** | `layouts.py:123` `depth=3`; `service.py:92` `depth=3`; `engine.py:568` `int(b.get("depth") or 3)`; cut at `layouts.py:141`. TI: the chain PitchBlock > PhasesPitches > PitchHeader > buttons-button-base-default > mapped-key is 4 includes deep (`ti_final.json: include_chain_to_mapped_key`). At depth 3 one of 4 instances is `not expanded (depth limit)`: 58 vs 59 nodes, 2 vs 3 images, 5 vs 6 layouts. |
| The cascade drops non-visual nodes, hence the position stamp first | **True** | `cascade.py:226-227` (`components` = type names, `children` = visual only); `layers.py:20-22`; call order `service.py:109` (stamp) before `:116` (compute). TI: 5 non-visual nodes removed (BindingExpect, BindingRemapper, BindingVariables, BindingSetter components). Consequence measured: for 4 of 74 drawn child nodes the last position segment differs from the drawn index (`ti_final.json: pos_vs_drawn_index`). |
| `screen.py` keeps tile references apart from layout trees | **True** | `screen.py:36-38` tiles in a dict keyed `(composition, cell_element_id)`; `:95` host carries `tile_layout` as a name string; `Renderer.layout` returns keys `assets, bundle, cascade_stats, delivered, gaps, includes, layers, layout, notice, overlay, path_id, sheet_order, store_stats, summary, timing_ms, tree, truncated` (none names a cell, composition or tile). |
| `delivered.py` pairs nodes by the last three path segments | **True** | `delivered.py:12` K=3, `:19-21`, `:31` unnamed ancestor = `t:<Type>`. TI: 9 drawn text nodes in the tiles give 9 distinct keys (0 collisions); 4 of the 9 keys contain a `t:` fallback segment (`ti_measure2_B.json: delivered_keys_list`). Not exercised against a capture here. |
| Fonts are named but not resolved | **Partly true** | resolved to an asset object: `assets.py:110-121` gives `{bundle, path_id, type, name}` (TMP font asset, type MonoBehaviour); family and weight come from splitting the object's name, `assets.py:135-139`, note `:231-234`; no glyph, file or metric data is read; drawn with a stand-in (`html.py:13-15`, label `html.py:179-182`). |
| Compositions and pitch live in `screen.py` and `pitch.json` | **Partly true** | the composition, cell, config and tile records live in the layout dump (`layout_dump.py:84-102`); `screen.py` holds the placement model and constants (`PADDING=12` `:15`; stride 82 and gap 16 hard-coded in `cell_px` `:25-27`); `pitch.json` feeds only `grid_dims` through `pitch.stride` (`screen.py:18-22`, `pitch.py:19-33`): `cell_px` ignores the pitch entry. |

## 3. Object types

Shapes are the key sets of the dicts in the named function. Lifetime = created, cached, dropped.

### 3.1 Layout (VisualTreeAsset)
- **Lives:** bundle `ui-visualtreeassets_assets_*visualtreeassetpreload.bundle` (a MonoBehaviour with `m_VisualTree`, `m_Usings`, `inlineSheet`, `m_ContentContainerId`, `m_ContentHash`; rip: `Assets/<Name>.asset`). Decoded by `LayoutStore.parse` (`layouts.py:59-103`).
- **Shape:** parse record `{v, bundle, path_id(str), name, content_hash, usings{alias:{guid}}, content_container, root}` (`layouts.py:95-97`). Catalog row `{bundle, name, path_id, elements, classes}` (`uxml.py:121-155`). Dump record `{id, name, guid, bundle}` (`layout_dump.py:85`): no `path_id`.
- **Lifetime:** memory `_parsed` keyed `(bundle, str(path_id))` (`layouts.py:61`); disk `render-layout-<bundle>-<pid>-<size>-<mtime>.json` (`:54-57`), reused only if `v == PARSE_VERSION` (`:67`); catalog in `_catalog` and `layouts-*.json`; GUID map `render-guids-<key>.json` (`guids.py:36`). A changed bundle file means a new cache key; stale files are never deleted by this code.
- **Relations:** to included layouts by alias > GUID > `(bundle, path_id)` (`layouts.py:106-120`, `guids.py:55-57`); from tile records by dump layout id; by NAME from `fixtures.py:71-73` (first row wins), `engine.py:560-563` (first layout of that name) and layout patches (`overlay.py:188`).

### 3.2 Tile (composition cell + config + tile layout)
- **Lives:** dump sections `cells`, `cell_configs`, `tiles` (`layout_dump.py:90-101`); rip: `m_gridComponents` and `m_gridElementConfigs` of the composition asset, plus a `Description` asset per cell.
- **Shape:** cell `{composition, cell_index, element_id, x, y, w, h, min_w, min_h, max_w, max_h, flags, h_align, v_align}`; config `{composition, cell_index, cfg_index, size_w, size_h, tile_layout_id}`; tile `{panel_layout_id, set_name, breakpoint, variant_idx, composition, cell_index, cell_element_id, cfg_index, size{w,h}, tile_layout_id}`. Host (assembler output) `{col, row, w, h, mode, element_id, px, tile_layout, tile_how}` (`screen.py:70, 93-95`).
- **Lifetime:** the dump is read from `workspace/layout/current.json` (`layout_dump.py:372-377`); `Assembler` is built per call (`fixtures.py:369`), result is a transient dict.
- **Relations:** host.`element_id` = cell element id (a string); host.`tile_layout` = layout name; tile record > `tile_layout_id` / `panel_layout_id` (dump-local ints). Moves are addressed `(composition, cell_index)` with guard `cell_id` + `from` (`tiles.py:39-40`).

### 3.3 Template instance
- **Lives:** a `TemplateAsset` entry in the layout's references (`uxml.py:76`, alias `m_TemplateAlias`).
- **Shape:** parsed node `kind:"template"`, `template` alias (`layouts.py:90-91`); expanded node gets `type:"TemplateContainer"` (`:136`) and `include{alias, guid, resolved, layout, slot | problem}` (`:140-160`).
- **Lifetime:** exists in the expanded copy only (`copy.deepcopy`, `:127`); `Renderer.layout` copies each `include` into an `includes` list with the node's name (`service.py:133-141`) and no id or position.
- **Relations:** alias > `m_Usings` > GUID > layout. The alias is not the layout name: alias `controllers-keyboard-inputs` includes layout `mapped-key` (`ti_measure_B.json`, depth 12 list).

### 3.4 Element (VisualElementAsset)
- **Lives:** `references.RefIds[*].data` (`uxml.py:68-83`): `m_Id`, `m_Classes`, `m_Children[rid]`, `m_RuleIndex`, `m_SerializedData{rid}`, `m_FullTypeName`, `m_Properties`.
- **Shape:** parsed node `{id, kind, type, name, classes, inline, attrs, has_bindings, [template], children}` (`layouts.py:87-92`). Render node adds (union over TI nodes, `ti_measure_B.json: a_node_keys_all`): `_classes, _pos, assets, branches, components, computed, flag, font, include, layout, layout_rules, matched, placeholder, runtime_classes, scope_size, shown, style, template, text, visual`.
- **Lifetime:** parse record cached (3.1); every `expand` makes a new tree (`layouts.py:127`); the render tree is built per call and returned, never cached (`service.py:92-151`). Python `id(node)` is the only per-render handle (`layers.py:31-38`).
- **Relations:** parent > children by file-local `rid` (not kept), then by list order; patches by `(layout name, m_Id)` + guard `{type, name}` (`uxml.py:322-334`, `overlay.py:196-203`); position string `_pos` "i/j/k" (`layers.py:20-28`).

### 3.5 Stylesheet
- **Lives:** StyleSheet objects in `ui-styles_*` bundles (`bundles.read_sheets`); a layout's inline sheet is the object `inlineSheet` points to (`layouts.py:79-80`).
- **Shape:** index entry `{bundle, name, rules, failures}` (`index_styles.py:14-28`); compiled `Sheet{pos, bundle, name, rules}` (`sheets.py:45-55`).
- **Lifetime:** shared sheets from the style index (`SheetBank.entry`, `sheets.py:65-75`; index cache `styles4-<key>` keyed by the snapshot manifest, `index_styles.py:159-161`) or decoded and cached `render-sheet-<bundle>-<name>-<size>-<mtime>.json` (`sheets.py:77-92`). `Cascade` per `Renderer` (`service.py:46-49`), skin cascades per project hash (`:58-67`); one `Renderer` per `(folder, id(index))` (`engine.py:524-529`). The inline sheet is read and discarded inside `parse` (its path id is not stored).
- **Relations:** applied in the order of `ROOT_SHEETS` (`sheets.py:31-39`): 7 sheets, 7529 rules on set B; recorded on matches by NAME only (`cascade.py:231`).

### 3.6 Rule
- **Shape:** index `{i, s[selectors], t(token rule), p[[name, value text, colours]]}` (`index_styles.py:26-27`); compiled `{i, chains[(chain, spec, text)], props, token, origin}` (`sheets.py:55`); match record `{sheet, rule, selector, specificity, [origin]}` (`cascade.py:231`).
- **Lifetime:** inside `Cascade.by_key`, keyed by the first compound's id, class or type (`cascade.py:90-94`); dropped with the Cascade.
- **Relations:** identity used everywhere is `(sheet pos or name, rule i)` (`cascade.py:119`, `engine.py:582`); project rules map to file lines by `(sheet, normalised selector)` (`origins.py:42, 47`).

### 3.7 Token
- **Lives:** custom-property declarations in token rules (`t` true) and `:root` rules (`cascade.py:76-82` `root_vars`); `StyleIndex.defs {name:{sheet:value}}` (`index_styles.py:41`).
- **Shape:** a name string `--x`; per-element scope `{name:(value, sheet, selector)}` (`cascade.py:248-251`).
- **Lifetime:** scope is built per node during `_walk` and dropped; only the chain of NAMES survives in `computed[prop]["tokens"]` (`cascade.py:260`).
- **Relations:** token > value text (possibly another `var()`), > declaring sheet and rule only while the scope exists.

### 3.8 Hard-coded colour
- **Lives:** a colour literal inside a declaration; decoded colours sit in the rule's third prop field (`index_styles.py:22`); `StyleIndex.literals` and `by_rgb` index them by value (`:47-51`).
- **Shape:** no object of its own. In a render it is a computed entry with a colour value, no `tokens` chain, `source` = `{sheet, rule, selector, specificity}` or `{inline, layout}` (`cascade.py:242-247, 260`).
- **Lifetime:** the index lives with the style index; computed entries live with the render tree.
- **Relations:** to its rule by `(sheet, rule i, property)`.

### 3.9 Font
- **Lives:** `-unity-font-definition: asset(F:P)` in a rule (`assets.py:14-20`); object in a `ui-fonts_*` bundle.
- **Shape:** `{bundle, path_id, type, name, from_bundle, family, weight}` in `node.assets["-unity-font-definition"]` (`assets.py:110-121, 231-234`) and the label `node.font` (`html.py:179-182`).
- **Lifetime:** `AssetResolver._memo` per resolver (`assets.py:28, 106-108`); `asset-index.json` in the cache, built once (`:35-42`).
- **Relations:** `F` indexes the externals of the bundle of the sheet that declares it (`assets.py:3-6`); the same F means different files in different sheets (measured: F=3 in `FMImages_2x` is the icon bundle, F=14 in `AlwaysAppliedStyleSheet` is the keyboard-icon bundle).

### 3.10 Texture or sprite
- **Lives:** `background-image: asset(F:P)`; Sprite or Texture2D in `ui-icons_*` / `ui-tifo-icons-*` bundles.
- **Shape:** as 3.9 plus `data_url`, `tinted` (`assets.py:217-230`); a project's own picture `{data_url, project, file}` (`:250`).
- **Lifetime:** `Drawn._png` cache keyed `(bundle, path_id, tint)` (`assets.py:152-173`); the PNG bytes are embedded in the render result.
- **Relations:** sprite > atlas texture is followed inside UnityPy only; the atlas identity is not recorded.

### 3.11 Composition object
- **Lives:** dump `compositions` `{name, layout_mode, preset_name, preset_w, preset_h, instantiation_order[int], conditions[str], bundle, path_id}` (`layout_dump.py:94-96, 172`); rip `ExportedProject/Assets/TacticalPlannerTeamInstructionsTabComposition-Large.asset`; measured pitch in `render/pitch.json` (`pitch.py:19-24`); project placement edits (`placement.py:46-61`).
- **Lifetime:** dump file per import (`layout_dump.py:324-369`, one previous generation kept); pitch table re-read per call (`pitch.py:15-16`).
- **Relations:** cells by `(composition, cell_index)`; configs by `(composition, cell_index, cfg_index)`; composition > bundle `ui-tactics_assets_all.bundle`, path id `389868929744452623` (TI Large).

### 3.12 Bundle
- **Lives:** `*.bundle` files; the content catalog (`catalog.bin`, `catalog.hash`).
- **Shape:** file name; sha256 in the dump's `meta.source.bundles` (18 files, `layout_dump.py:106-127`) and in the snapshot manifest; CAB name per bundle and `externals[]` (`assets.py:44-58`).
- **Lifetime:** `LayoutStore._objs` keeps decoded objects per bundle for the store's life (`layouts.py:44-48`); `AssetResolver._env` keeps 4 (`assets.py:77-79`).
- **Relations:** `(file id F, path id P)` pointers resolve through the externals of the file holding the pointer.

## 4. Relations table

| Holder | Identifier it holds | Of what |
|---|---|---|
| catalog row | file name + `path_id` (text) + name | layout |
| layout parse record | `usings` alias > GUID (32 hex) | included layout |
| GUID map | GUID > 2 x `[bundle, path_id]` (7467 of 7467 GUIDs; layout + its inline sheet) | layout and inline sheet |
| template node | alias, GUID (via usings) | included layout; target `(bundle, path_id)` only in `LayoutStore._target[guid]` |
| element (file) | `m_Id` int, `rid` (file-local), `m_RuleIndex` | element; inline rule in the layout's inline sheet |
| render node | layout NAME + `id`(= `m_Id`) + `_pos` string | element in a layout instance |
| layout patch (project) | layout NAME (+ bundle, path_id validated, unused) + `m_Id` + guard `{type, name}` | element |
| `matched[]` | sheet NAME + rule index + selector text | rule |
| `computed[p].source` | sheet NAME + rule index, or `{inline, layout NAME}`, or `{inherited, from}` | declaration |
| `computed[p].tokens` | token names | tokens |
| font / sprite value | `asset(F:P)` text, F relative to the declaring sheet's bundle | asset object |
| `node.assets[p]` | `(bundle, path_id, type, name)` | asset object |
| dump `layouts` | dump-local `id`, `guid`, `bundle` (no path id) | layout |
| dump `elements` | `(layout_id, local_id)`, `parent_local_id`, `ord` | element; `local_id` = `m_Id` (8 of 8 layouts, `ti_final.json: dump_local_id_vs_m_Id`) |
| dump `cells` | `(composition, cell_index)`, `element_id` | cell |
| dump `cell_configs` | `(composition, cell_index, cfg_index)`, `tile_layout_id` | config > layout |
| dump `tiles` | cell `(composition, cell_index, cell_element_id, cfg_index)`, `panel_layout_id`, `tile_layout_id` | tile > panel layout, tile layout |
| dump `compositions` | name, `bundle`, `path_id` | composition object |
| host (screen.py) | cell `element_id`, tile layout NAME | placed cell |
| composition asset (rip) | `m_elementID`, `AssetRef.m_AssetGUID` (= dump layout GUID; PitchBlock `40ee2527...` in both), `Description` GUID | cell, tile layout, description asset |
| layout asset `.meta` (rip) | rip-generated GUID | NOT the addressable GUID (PitchBlock meta `2c4e26d2...` vs addressable `40ee2527...`) |
| `delivered` | last 3 segments of a Binder path | text element |
| dump `meta.source` | catalog hash + bundle sha256 | build state |

## 5. Discards: where information is lost or replaced

| # | Stage and place | Lost or replaced | Measured on TI | Why it matters for reaching an object by id |
|---|---|---|---|---|
| D1 | parse `build()` `layouts.py:83-93` | `rid`, `full_type`, non-scalar attrs (`_scalar_attrs` `:23-24`), `attrs_set` flags, bindings (reduced to a boolean), `m_Properties`, `rule_index` | in 91 elements: 230 of 1598 attribute values non-scalar, 196 set-flags, 7 `m_Properties` (set B); 0 bindings present, so `has_bindings` is untested | the raw element cannot be re-addressed or re-written from the node |
| D2 | root of each layout: `service.py:105` `top = tree["children"]` and `layouts.py:153` `inner = inc.get("children")` | the `UXML` root element (id, type) of the target and of every included layout | 5 roots dropped for PitchBlock at depth 12; reconciles: 42 raw elements - 5 roots = 37 drawn | an included layout instance has no node of its own; it is visible only as the `layout` name on its children |
| D3 | template expansion `layouts.py:136` | original type `Template:<alias>` replaced by `TemplateContainer` | 4 of 4 | the alias survives in `template`; the original type string does not |
| D4 | depth limit `layouts.py:141-148` | content of templates nested more than 3 includes deep | 1 instance, 1 element, 1 Texture2D at depth 3 | the participating set depends on a request parameter |
| D5 | `expand` deep copy `layouts.py:127` | object identity between renders | every render | no stable handle except `(layout, m_Id)` and `_pos` |
| D6 | position stamp `service.py:106-109` before cap and cascade | positions count non-visual siblings | 4 of 74 child nodes have position index != drawn index | a position cannot be used as an index into `children` |
| D7 | cascade `cascade.py:226-227` | non-visual component nodes reduced to a type name | 5 nodes (BindingExpect/Remapper/Variables/Setter) | their `m_Id`, attributes and binding data are unreachable |
| D8 | match record `cascade.py:231` | sheet position and bundle (name kept) | sheet name `default` exists in two bundles (`ui-styles_assets_common.bundle`, `ui-styles_assets_default.bundle`) | a match cannot be traced to a unique sheet by name |
| D9 | compute `cascade.py:254-275` | shorthand names (expanded to longhand), losing declarations, token source (names only), 556 state-selector rules (not applied) | 155 chains of names; 556 state selectors skipped on set B, 568 on C | the cause of a value is recoverable only for the winner |
| D10 | assets `assets.py:202-288` | `asset(F:P)` stays as text with F relative to a sheet; font data not read; atlas texture not recorded; PNG embedded | 5 font/image objects | raw `F:P` is not an identity without its sheet's bundle |
| D11 | `service.py:133-141` `includes` | node id and position | 4 rows, 1 named | an include row cannot be tied to its node except by name |
| D12 | `cap.py` cap (`DEFAULT_NODE_CAP = 1000`, `engine.py:21`) | children behind stubs | not triggered (59 nodes) | opened nodes are addressed by position path |
| D13 | `screen.py:33-38, 70, 95` | duplicate `element_id` cells collapse (`setdefault`); tile key drops `cell_index`; output keeps tile layout NAME only (drops layout id, panel layout id, cfg index) | 4 cells > 3 hosts: second `PhasesAndTeamInstructions` cell (max_h 9 vs 100) is lost | a cell is not reachable by `element_id` alone |
| D14 | `screen.py:81-83` `tile_for` | configs the dump does not hold | rip: PitchDescription lists sizes 6x7 and 6x9; the composition's own config is 6x8; dump holds one config per cell | the assumed config is chosen from an incomplete list |
| D15 | dump import | `m_optionalSlices`, `m_placementBindings`, `m_gridElementSet`, `m_reflowMode`, per-cell `Description` assets and their `m_configDescriptions` | rip composition: 4 grid cells, 3 `m_right` slots, 3 `m_bottomRight` slots, 5 placement bindings; dump: 4 cells | 6 optional slots have no dump record; `instantiation_order` (8 entries) refers to indices 4-7 that the dump's cells lack |
| D16 | dump `layouts` | `path_id` | keys `bundle, guid, id, name` | layout objects are reached by GUID > GUID map, not directly |
| D17 | `delivered.py:15-21, 44-55` | ancestors beyond three segments; GUID names normalised; ties broken by capture order | 0 collisions on TI | pairing is by name, not id |
| D18 | disk caches `layouts.py:54-57`, `sheets.py:82`, `assets.py:35-42` | keyed by size+mtime (layouts, sheets) or not at all (asset index: no folder key) | the asset index was built from the live folder | a cache from another bundle set is silently reused for assets |
| D19 | `overlay.py:188` | patch applies by layout NAME; `path_id` validated (`uxml.py:233-237`) but not used | 25 layout names have more than one row (93 rows) in all three sets | a patch on a duplicated name hits the first match |

## 6. Participating set for Team Instructions at Large

### 6.1 How collected
Section 1. Counts per object type are in section 0; per target:

| Target | Role | Bundle, path id | Elements raw (catalog) | Drawn nodes depth 3 / 12 |
|---|---|---|---|---|
| `TacticalPlannerTeamInstructionsPitchBlock` | tile (cell 0, 6x8) | gameworld `1143215911698030023` | 3 | 36 / 37 |
| `TacticalPlannerTeamInstructionsBlock` | tile (cell 1, 10x8) | gameworld `-8953013921028232467` | 25 | 22 / 22 |
| `TacticalPlannerTeamInstructions` | panel layout (holds the grid) | gameworld `-6374790268008446728` | 12 | 19 |
Included layouts: `TacticalPlannerPhasesPitches` (18), `TacticalPlannerTeamInstructionsPitchHeader` (12), `buttons-button-base-default` (7, global bundle), `mapped-key` (2, global; alias `controllers-keyboard-inputs`), `TacticalPlannerTeamInstructionsHeaderSimplified` (12). Closure: 8 layouts, 91 elements.

### 6.2 Tiles
Hosts from the assembler: `TeamInstructionsPitch` > `TacticalPlannerTeamInstructionsPitchBlock` ("largest config that fits (6x8), ASSUMED"); `TeamInstructionsBlock` > `TacticalPlannerTeamInstructionsBlock` (10x8, ASSUMED); `PhasesAndTeamInstructions` > none ("no tile record for this cell in the layout index"). Grid 29 x 15.

### 6.3 What the rip adds (hypothesis until a later gate confirms it against the live UI)
`TacticalPlannerTeamInstructionsTabComposition-Large.asset` (300 lines): `m_gridComponents` 4 (ids `TeamInstructionsPitch`, `TeamInstructionsBlock`, `PhasesAndTeamInstructions` x2); `m_optionalSlices.m_right` = `ClubTeamReport`, `DataHub`, `Captains`; `m_bottomRight` = `SetPieces`, `Penalties`, `OppositionInstructions`; `m_instantiationOrder` = 8 indices; `m_placementBindings` 5, of which `ClubTeamReport` and `DataHub` carry `game.IsDuringMatch` (inverse) and `game.IsFantasyDraftGame` (inverse). The fixture's five "run-time slots" (`ClubTeamReport, SetPieces, DataHub, Penalties, Captains`) are five of these six; `OppositionInstructions` is the sixth. Rip `m_ContentHash` of PitchBlock `1109217652` equals the bundle's `content_hash` (set B).

### 6.4 Touched but not attributable to an object type
- Learned per-type runtime classes (`cascade.py:102-106`, `data/render/runtime-classes.json`): 26 of 58 nodes carry them (39 entries, depth 3, tiles). They belong to no layout, rule or element.
- Placeholder text: 8 sample (`DebugDisplay`), 4 empty, 0 delivered (tiles, depth 3) (`html.py:149-176`).
- Three unnamed root-sheet entries and the `Bundesliga` sheet: named in `sheets.py:40-42`, not applied, content unknown.
- `layout_rules` set on 4 nodes (switch branches not shown, `html.py:77-96`).
- The 7 `ROOT_SHEETS` order itself (a code constant derived from a rip and one inspector read, `sheets.py:1-22`).

## 7. Identity candidates and uniqueness (counts, set B, TI)

| Type | Identifier today | Uniqueness measured |
|---|---|---|
| Layout | `(bundle, path_id)` | 7467 of 7467 distinct (A 7465, C 7487); path id alone also 7467 of 7467 |
| Layout | GUID | 7467 distinct of 7467 (dump); each GUID maps to 2 objects (layout + inline sheet) in 7467 of 7467 (B) |
| Layout | name | 7399 distinct for 7467 rows; 25 names with more than one row (93 rows), e.g. `VARPopup` x12; the 8 TI layouts are unique in A, B and C |
| Element | `m_Id` | 91 of 91 distinct over the 8 layouts; 0 cross-layout collisions |
| Element | `(layout name, m_Id)` | 58 of 58 (depth 3), 59 of 59 (depth 12) |
| Element | `rid` | not unique: 35 distinct for 91 elements (file-local) |
| Element | name | 37 of 58 nodes named; within `(layout, name)` 36 keys, 1 key twice (`text`, SIText ids 307567751 and -1482002133 under `ButtonGroup` `IP` and `OOP`); panel: 3 nodes share `text` |
| Element | sibling identity `(type, name, classes)` | 0 duplicate groups among tile nodes; 1 group (2 nodes) in the panel |
| Element | `_pos` | unique within one render (36 of 36, 37 of 37, 19 of 19); 56 distinct strings for 58 nodes across the two tile renders (shared between renders); 58 of 58 keep the same position between depth 3 and 12, 1 new node at 12 |
| Template instance | alias / GUID | 4 of 4 distinct each; no layout included twice in TI; 1 of 4 has a node name |
| Stylesheet | name | 77 names for 78 sheets in the style bundles (`default` twice); `(bundle, name)` unique |
| Rule | `(sheet, i)` | unique; selector text not an identity: 20 repeated selector sets (41 rules) within the 7 applied sheets |
| Token | name | 2000 names for 2002 definitions: `--unity-font-button-padding-top` and `-bottom` are each defined twice in `default` (rules 26 and 27); 0 names defined in more than one applied sheet |
| Hard-coded colour | `(sheet, rule, property)` | 10 of 10 distinct in the panel; applied sheets hold 1097 declarations with a colour literal and no var, 8 with both |
| Font | `(bundle, path_id)` | 2; names 2 (1:1) |
| Sprite/texture | `(bundle, path_id)` | 2 (depth 3) or 3 (depth 12); raw refs 3 distinct |
| Composition | name | unique (enforced `layout_dump.py:229-233`) |
| Cell | `(composition, cell_index)` unique (enforced `:234-239`); `element_id` not unique | 4 cells, 3 ids |
| Tile / config | `(composition, cell_index, cfg_index)` | 2 / 2 |
| Bundle | file name, sha256, catalog hash | unique per set; 5 of the 8 touched bundles hashed in the dump |

## 8. Cross-build (cross bundle-set) measurement

Available: three byte-distinct, complete aa sets (534, 534, 537 bundle files; 67 `ui-*` each) with three different catalog hashes (section 1). Only B carries a build label (`27.0.1.2503222`, dump `meta.game_build`, which `layout_dump.py:380-381` calls a display label only). A and C have no readable build string, so I call them bundle sets, not builds.

Measured on the TI closure (8 layouts, 91 elements) (`ti_builds.json`):
- Layout `path_id`, bundle and name: identical in A, B, C for 8 of 8. GUID > target: 6 of 6 GUIDs used by TI map to the same targets in all pairs.
- A to B: `content_hash` and element ids identical, 91 of 91.
- B to C: `content_hash` equal in 6 of 8 layouts; element ids equal in 48 of 91. In the two changed layouts (`TacticalPlannerPhasesPitches` 18 elements, `TacticalPlannerTeamInstructionsBlock` 25) 0 of 43 ids are shared, although element counts are equal. Elements of unchanged layouts keep their ids (12, 12, 3, 12, 7, 2).
- Whole index (unique names present in both): A to B 7372 of 7372 same path id; B to C 7347 of 7347. Same GUID > target: A to B 7465 of 7465, B to C 7442 of 7442. Layouts present only in one set: A to B 2 new in B; B to C 27 names only in B, 47 only in C. Element counts equal for 7362 of 7372 (A, B) and 6846 of 7347 (B, C).
- Rules: `AlwaysAppliedStyleSheet` 5506 (A), 5510 (B), 5620 (C) rules; same index and same content A/B 2087, B/C 153, A/C 156; same content at any index 5493, 5416, 5413. `LanguageDirectionLTRCombined` 95/95/96 (B/C same index 72), `AnimationStyles` 67/67/68 (3), `default` 383 all equal, `FMImages_2x` 1434/1434/1432, `FMControllerIconsPC_2x` 39.
- Tokens: 2002 definitions in B, 2003 in C.

Reading: `(bundle, path_id)` and GUID were stable across all three sets for the layouts present; `m_Id` is stable while a layout's content is unchanged and was re-minted wholesale in both layouts that changed; rule index is not stable. Two layouts is a small sample (named gap G5).

Consequences found while measuring:
- The game updated today. `install.tamper_status` returns `state: game_updated` (live `ccf4d25f...`, reference `dfa1892e...`); `engine._render_folder` (`engine.py:538-550`) would raise rather than render. The snapshot holds only 1 of the layout bundles, so the render would read the live folder.
- `layout_dump.staleness` reports `fresh` (`dump_build 27.0.1.2503222`, `snapshot_build None`): it compares the dump with the snapshot's reference hashes (`layout_dump.py:385-397`), not with the live files.
- A render run through `fixtures.Context()` today mixes sets: layouts and 2x sheets from C, `AlwaysApplied`, `default` and others from the cached style index (set B, 7527 rules in the first run vs 7529 B / 7639 C). The mixed counts differ from B only in cascade statistics.

## 9. Named gaps

- G1 `rid` to `m_Id` and parent links are not kept; only list order survives (D1).
- G2 Included-layout instance has no node or id of its own (D2, D11).
- G3 Rule index is not stable across bundle sets (B to C: 153 of 5510).
- G4 Build identity: only B has a label; A and C unknown; the live string is unreadable (inspector offline).
- G5 `m_Id` re-minting measured on 2 layouts only; no rule on when it happens.
- G6 `bindings` untested: 0 present in the 91 TI elements; non-visual components lose their data (D7).
- G7 Optional slots, placement bindings, descriptions and `m_reflowMode` are absent from the dump (D15); how the game picks among descriptions' size lists is unknown.
- G8 `instantiation_order` entries 4-7 and their meaning (rip hypothesis: optional slots) unverified.
- G9 `panels` has no row for panel layout 1821 although tiles name it; how a panel id reaches its layout is not established (`ui-panelids_assets_all.bundle` not read).
- G10 Inline sheet identity is dropped after parse; the GUID's second object is only assumed to be it (both typed MonoBehaviour in the 400 sampled).
- G11 The style index and the asset index have no folder or build key (D18); staleness is checked against the snapshot, not the live files.
- G12 Font and icon bundles used by TI are not hashed in the dump meta; fonts are never read as font data.
- G13 Measurement scripts are not in the repo (task allowed one file).
- G14 Layout name is used as a key in four places while 25 names are duplicated (D19); no TI layout is affected.
- G15 Delivered-text pairing was not run (captures excluded).
- G16 `unity` GUID from rip `.meta` files differs from addressable GUIDs; the rip is a view, not an id source.
- G17 Dump has 7467 layouts, the bundles of the same set 7467 (B): equal; but C has 7487 and the dump's layout count cannot tell the live set has changed.
- G18 Panel-level and screen-level object (the screen chrome around the grid) are not modelled in `screen.py` (`:86-87`).

## 10. Proposal: minimal fields for logical identity (proposal only, not decided)

| Type | Proposed identity fields | Basis |
|---|---|---|
| Bundle set | catalog hash, platform folder, bundle file name + sha256 | `layout_dump.py:106-127` already records them |
| Layout | GUID (32 hex) as the logical id; `(bundle, path_id)` and name as locators | GUID unique 7467 of 7467 and stable A/B/C for all present layouts |
| Element | `(layout GUID, m_Id)` + type + name + class list as a re-anchoring guard | `m_Id` unique and equals dump `local_id`; unstable when a layout changes, so the guard is needed (the patch format already uses it, `uxml.py:245-248`) |
| Template instance | `(parent element id, alias, GUID)` | alias and GUID unique per layout in TI; instance has no node today |
| Layout instance (an included layout in a tree) | `(template instance id, included layout GUID)` | D2 |
| Stylesheet | `(bundle, name)` | `default` exists twice |
| Rule | `(sheet id, normalised selector set, declaration digest)` with the index as a locator only | index unstable B to C |
| Token | name + declaring `(sheet id, rule locator)` | names unique per sheet except 2 |
| Hard-coded colour | `(rule id, property, value index)` | no object today |
| Font, texture, sprite | `(bundle name, path_id)` + type + name | raw `F:P` needs its sheet's bundle |
| Composition | name + `(bundle, path_id)` | unique |
| Cell | `(composition name, cell_index)` + `element_id` as a label | `element_id` duplicated |
| Config | `(cell id, cfg_index)` + tile layout GUID | |
| Optional slot | `(composition name, slice side, index)` + `element_id` | not in the dump today |
| Bundle | file name + sha256 | |

## 11. Amendments after owner review (2026-11-17)

Owner decision: Gate B approved, data step first, with two changes to the identity design. Sections 0-10 above are left as written; this section overrides section 10 where they differ.

### 11.1 Identity design, as decided
1. **`m_Id` is a within-build locator only**, not the logical key (section 8: all 43 elements of the two changed layouts got new ids between B and C). Logical identity of an element = layout GUID + a structural path (ancestor names and types, plus the template-instance chain). Acceptance row for Gate B: the share of elements the structural key matches between B and C, with **unmatched** and **ambiguous** counted separately; 100 percent is not required.
2. **A rule is identified by sheet, selector and occurrence, never by index** (index kept the same content at 153 of 5510 positions B to C). Position strings count non-visual siblings (D6) and the root element is dropped (D2): **Gate B keeps roots in the model.**

### 11.2 Added to the gap list (not Gate B work)
- G19 Cells 2 and 3 of the TI composition share `element_id` `PhasesAndTeamInstructions` and the assembler returns one host (D13). The Team Instructions fixture passes 3 of 3 hosts, so the drop may match the game's behaviour. Unproven either way; it needs naming, not changing.
- G20 The composition asset holds optional slots and placement bindings the dump lacks (D15). The rip may only cross-check: users have no rip, so a later stage must read them from the bundles.
- G21 (defect, outside Gate B) The dump freshness check says `fresh` against the snapshot while the render guard refuses against the live files (section 8). Checked what a Studio user sees today: `render.layout` and `render.layouts` by id fail with the technical text "...catalog.hash changed since the snapshot...: Take a new vanilla snapshot, re-index and rebuild." but the plain text shown to the user is "A game file has been changed from the original (a test, or another skin). Put the originals back (in Steam: Verify integrity of game files), then try again." (`engine.py:538-550`, `_layouts` `:~545`). That plain text is wrong for an update: Verify does not help and no snapshot is offered. `render.layout` by NAME fails differently ("not found: no layout named ...", plain "That item isn't available in this install. If it should be, reinstall FM Skin Studio or read the game again.") because the L view reads the one-bundle snapshot. So the message does NOT currently tell the user what to do. Not fixed here.

### 11.3 Data step record
- Archive (new folder, nothing overwritten): `%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-A-b3067d45`, `set-B-dfa1892e`, `set-C-ccf4d25f`, each with `MANIFEST.json` (sha256 and size of every bundle, catalog hash) and a copy of the bundles, catalog and settings; 534, 534 and 537 bundles hashed; copy-versus-source hash mismatches 0, 0, 0. Sources were not touched.
- Differences between sets (from the manifests): A to B 56 of 534 bundles differ; B to C 249 of 534 differ and C adds 3 (`shaders_assets_ball2d`, `character2dtext`, `fmunlit`). The update is therefore large, not a layout-only change.
- **C is NOT yet confirmed vanilla.** Evidence so far: none of C's bundles equals a hash this app has ever recorded installing, except `ui-backgrounds_assets_.bundle` and `ui-backgrounds_assets_common.bundle`, which are byte-identical in B (stock) and therefore stock. That is negative evidence only; 249 files have no stock reference. Restore stock or a Steam file check is still required (owner step).
- **C build label, from the game itself:** `27.1.0.2505117` (inspector `fm_status` `game` field, plugin 0.2.2, pid 21392, 2026-11-17; the AutoDev startup line in `BepInEx/LogOutput.log` reads `27.1.0.2505117|59904984`, 59904984 being the size of `GameAssembly.dll`). B's label stays `27.0.1.2503222`; A has none.
- **New layout dump for C: NOT done.** The exporter that writes `fmlayout-index/2` was not found: `Downloads\FM27_LayoutMCP\tools\build_index.py` writes a SQLite index only (usage `build_index.py AA_DIR OUT.sqlite`), and no file in that folder or in the repo names the schema string. B's dump is untouched.
- **Gate B no-change gate on B: passed before any change.** `publish_calibration.publish()` run on set B (renderer on B's folder, B's style index and dump, scratch cache, `update_guide=False`, output to a scratch folder, version 1.1.0): TOTAL PASS 638, FAIL 80, N/A 410, 18 fixtures, failures 80 (origin 41, displaced 39). `calibration-report.json` (958,327 B, sha256 prefix `788d70c16c06`) and `calibration-report.md` (212,259 B, `d543250a638d`) are byte-identical to `docs/evidence/phase9-v110-calibration-20261114/`. (The run's context constructor built B's catalog once through the shared app cache; entries are keyed by size and mtime, so nothing existing was overwritten.)
- Not started: the UiDocument build and its run on C (waits for the dump and the vanilla check).

Stop. Awaiting: the Steam verify (or stock restore) of C, the exporter for C's layout dump, and the Gate B brief for the model build itself.


## 12. Dated notes (2026-11-17, after Gate B was approved)

- **Information Display.** The Simple mode plan's game fact "Information Display locked per resolution" is a **build B fact** (27.0.1.2503222). For build C (27.1.0.2505117, provisional vanilla, verify pending) the publisher's claim that Information Display is available at 1080p and above is **untested**: no layout or style value in the bundles decides it (`docs/BUILD-C-WHAT-MOVED.md`). The plan's history is not rewritten.
- **Publisher claims.** The official PC post "FM27 Update 27.1.0 Changelist" (Sports Interactive community team) is a claim, not evidence; its UI-relevant items were tested against the measured B to C changes and are recorded, paraphrased, with a result each, in `docs/BUILD-C-WHAT-MOVED.md`. The FM27 Mobile 27.1.0 notes are a different product and are not a source.
- **Set C status.** Provisional vanilla, verify pending (owner's Steam file verify). On the owner's report: re-hash the live folder against the set-C manifest, record the result, reopen any cross-build number if a hash differs.
- **Gate B** is built: `docs/UIDOCUMENT-GATEB.md`.

### Dated baseline verification (2026-11-17)

The owner confirmed Steam verification. Current `GameAssembly.dll`, `global-metadata.dat`, catalog hash, and 44 selected UI bundles match the archived set-C values. The comparison is recorded in [Stage 2A.1](rea/STAGE-2A1-BUILD-VERIFICATION.md); findings outside those matched files retain their original limits.

## Gate B implementation update (2026-11-17)

The Gate A audit is preserved above. The adapter now reads the selected composition’s serialized fields directly from its bundle, uses the actual inline stylesheet PathID, qualifies physical locators and relevant caches with content hashes, and emits an independently collected participating-set inventory with two-way graph comparisons. See the Gate B completion report for exact target-set counts and remaining limits. This remains specific to Team Instructions at Large; set C is still provisional.
