# UiDocument, Gate B: an adapter over the current outputs (2026-11-17)

Scope as approved: a new package `skin_editor/uidoc`, read only, Team Instructions at Large, built and tested on bundle set B (27.0.1.2503222, the reference build, with B's layout dump). Cross-build measurements use set C (27.1.0.2505117), **provisional vanilla, verify pending**. No rendering change, no semantic classification, no fake content, no drag-and-drop, no Studio UI change, no API change. One read-only CLI command was added. Nothing here claims more than was measured.

## What was built
`skin_editor/uidoc/` (`model.py`, `build.py`, `cli.py`) and `tests/test_uidoc.py`. It reads the existing outputs and changes none of them: `render.layouts.LayoutStore.parse/target` (parse records, GUID targets), the layout dump (compositions, cells, tiles), `render.screen.Assembler` (hosts and tile configs exactly as the render decides them), and, when a renderer is given, `render.service.Renderer.layout` for the cascade (`computed_style`), the applied sheets, tokens, fonts and images. `python -m skin_editor` gained one subcommand, `uidoc`; `skin_editor/__main__.py` is the only existing file touched.

**UiDocument:** `root_node`, `composition`, `style_sheets`, `dependencies`, `diagnostics` filled; `semantic_map` (`{}`) and `user_operations` (`[]`) present and empty; `source` (build label, status, dump fingerprint and catalog hash).
**UiNode:** `logical_id`, `structural_key`, `locator` (layout, layout_guid, bundle, file = the CAB inside the bundle, path_id, m_id), `type`, `name`, `classes`, ordered `children`, `computed_style` (the existing cascade result for that node, by reference; `None` where the cascade has none), `render_pos` (the existing render's position string it was paired with), `semantic_role` `""`, `edit_safety` `"unknown"`, `flags`, and `sources` (where each field was read from).

**Identity (as decided in section 11 of the audit):**
- element `logical_id` = top layout GUID + `|` + structural path: for every ancestor its type and `#name`, a template instance as `Template:<alias>#name`, the included layout's root as `UXML@<guid8>`, tile layouts under `host:<element_id>` (with `~<cell_index>` only for a duplicated element id), and an `~k` occurrence mark only among identical siblings. `structural_key` is the same without the `~k` marks. `m_Id` is only in `locator`.
- one identity per template instance: the template node is one node whose child is the included layout's kept root; slot content keeps its AUTHORED path (the outer layout's) while being placed where the existing expansion puts it (content container, else after the included children).
- a rule is `rule:<bundle>/<sheet>|<selectors>|#<occurrence>`; the index is stored as a locator on the graph node, never as the identity.
- roots (the `UXML` root of every layout) and non-visual component nodes are kept and flagged (`root`, `non_visual`); expansion has no depth limit, cycle detection is kept (`INCLUDE_CYCLE`), original child order is kept.

**Dependency graph** (`dependencies`, `uses` and `used_by` indexed both ways from one edge list): node kinds `ui_node, layout, inline_sheet, stylesheet, rule, token, font, image, hard_coded_colour, bundle, composition, cell`; edge types `in_bundle, has_inline_sheet, includes_layout, includes, has_cell, places_tile, tiles_declared_in_panel, matched_by, defined_in, uses_token, defined_by, uses_font, uses_image, uses_literal_colour`. Every edge carries `read_from` = the bundle, the object and the field it was read from; an edge that rests on an assumption is `assumed: true` (the inline sheet, taken to be the layout GUID's second object).

**Diagnostics** (gap nodes: code, object, reason, audit gap): `INCLUDE_UNRESOLVED`, `INCLUDE_CYCLE`, `LAYOUT_UNRESOLVED` (G2, G17); `NONVISUAL_COMPONENT_KEPT` (G6); `INLINE_SHEET_ASSUMED` (G10); `DUPLICATE_CELL_ELEMENT_ID` (G19); `HOST_WITHOUT_TILE`, `OPTIONAL_SLOTS_NOT_IN_DUMP` (G7, G20); `INSTANTIATION_ORDER_UNEXPLAINED` (G8); `PANEL_ID_UNRESOLVED` (G9); `GRID_CONTAINER_NOT_LINKED` (G18); `TILE_CONFIG_ASSUMED` (D14); `LAYOUT_NAME_NOT_UNIQUE`, `IDENTITY_COLLISION`, `TOKEN_DEFINED_MORE_THAN_ONCE` (G14); `TOKEN_DEFINITION_NOT_TRACED`, `STATE_SELECTORS_NOT_APPLIED` (D9); `SHEET_NOT_APPLIED`, `RUNTIME_CLASSES_LEARNED` (6.4); and document-level `BUILD_LABEL_SOURCE` (G4), `RULE_INDEX_IS_A_LOCATOR_ONLY` (G3), `M_ID_IS_A_LOCATOR_ONLY` (G5), `ASSET_BUNDLES_NOT_HASHED` (G12), `STYLE_AND_ASSET_CACHES_HAVE_NO_BUILD_KEY` (G11). Audit gaps not applicable to this screen or not representable in a document are listed under "Gaps".

## Commands
```
# read-only: print the document (B, reference build)
python -m skin_editor uidoc --aa "<set B aa folder>" --cache <scratch folder> --build-label 27.0.1.2503222 --status "reference build B" --indent --out uidoc-B.json
# C, provisional vanilla, verify pending (its own dump and cache)
python -m skin_editor uidoc --aa "<live aa folder>" --dump layout-dump-C-27.1.0.2505117.json --cache <scratch folder> --build-label 27.1.0.2505117 --status "provisional vanilla, verify pending" --out uidoc-C.json
# acceptance tests (the real-data ones skip when a set is not on the machine)
python -m unittest tests.test_uidoc
# the existing suite, as CI runs it
python -m unittest discover -s tests
# the no-change gate: the calibration publisher on set B into a scratch folder (guide update off), compared byte for byte with docs/evidence/phase9-v110-calibration-20261114
```
Outputs written for this report: `%USERPROFILE%\Documents\FMSKINSTUDIO\uidoc-outputs\uidoc-TI-Large-B-20261117.json` (984,450 bytes, sha256 `E09277EF849976A5...`) and `...-C-20261117.json` (987,868 bytes, `1324A4F5B2CF2F0F...`).

## Counts (Team Instructions at Large, composition `TacticalPlannerTeamInstructionsTabComposition-Large`, area 2361.3 x 1213.9, padding 0, reserved_right 4; the five fixture run-time slots, which come from a capture, are not passed)
| | Set B | Set C (provisional vanilla, verify pending) |
|---|---|---|
| UiNodes | 96: 1 screen, 4 hosts, 8 layout roots, 5 template instances, 78 other elements; 5 flagged non-visual | 96, same split |
| Layouts in the graph | 8 (6 reached from the two tile layouts, plus the panel layout and its header) | 8 |
| Nodes with a cascade result (`computed_style`) | 78 (= the 59 + 19 nodes the existing render draws for the tiles and the panel) | 78 |
| Graph nodes | 289: 96 ui_node, 69 rule, 71 token, 8 layout, 8 inline_sheet, 7 stylesheet, 9 bundle, 4 cell, 4 image, 2 font, 10 hard_coded_colour, 1 composition | 290 (70 rules) |
| Edges | 664 (8 assumed) | 666 (8 assumed) |
| Diagnostics | 33 over 17 codes | 33 over the same 17 codes |
| Style sheets | 7 applied, 7529 rules | 7 applied, 7639 rules |
| Cells / hosts the assembler returns | 4 / 3 (cells 2 and 3 share the element id `PhasesAndTeamInstructions`; the model keeps both) | 4 / 3 |

## Acceptance
All results are produced by `tests/test_uidoc.py` and the commands above.

1. **Reachability both ways against an independently collected set.** The independent set is the layout dump's tables (`tiles` > panel and tile layouts > closure over `includes` > `elements`), a different pipeline from the bundle parse the model uses. Set B: the model holds 91 element-level nodes (layout GUID, m_Id); the independent collection holds the same 91; objects in the model but not in the set: 0; objects in the set but not in the model: 0. Template instances: the same 5 `(layout, element, included layout)` triples both ways. Hosts: 4 cells, 4 host nodes. The count 91 equals the audit's independently collected figure (section 0). No difference needed explaining.
2. **Determinism.** Built twice, built with the layouts processed in the reverse order, and built from a source that hands out path ids in another order: the same `logical_id`s, the same tree (ids and child order). Rule ids are the same set.
3. **No change.** `skin_editor/uidoc` is new; the only existing file edited is `__main__.py` (one subcommand). Calibration on set B, run into a scratch folder: PASS 638, FAIL 80, N/A 410; `calibration-report.json` (958,327 bytes) and `.md` (212,259 bytes) byte-identical to `docs/evidence/phase9-v110-calibration-20261114`: yes. Run twice, before the package existed and again with it in place: PASS 638, FAIL 80, N/A 410; `calibration-report.json` sha256 prefix `788d70c16c06`, `.md` `d543250a638d`, both identical to the frozen files..
4. **Existing suite green.** **Not green on this machine as it stands, and not because of this work.** The suite as CI runs it (`python -m unittest discover -s tests`), 493 tests:
   - With the machine's own configuration (the live game, now set C): 490 pass, **3 fail**: `tests.test_uxml.RealLayouts.test_unchanged_round_trip_is_exact_then_apply_and_gate`, `tests.test_fixtures.Calibration.test_every_fixture_runs_and_no_new_failure_appears`, `tests.test_phase7.RealIndex.test_crosscheck_dump_validates_and_screens_resolve`. The same three fail at the base commit `387b3ba` (checked in a separate worktree) against today's live game: they read the live game folder, which an update changed (the cross-check sees 1834 compositions and 5439 cells, not B's 1823 and 5410).
   - With the workspace configuration pointed at set B (a scratch copy of the workspace, `aa_dir` = B): 490 pass; `test_fixtures` passes; `test_uxml.RealLayouts` and `test_phase7` still fail because their game folder is a constant (`GAME = ...Football Manager 27...`), not the configuration; `test_images.RealBundles.test_texture_and_svg` errored on a Windows temp-folder cleanup of a mapped bundle and passes when run alone.
   - The 14 new `tests.test_uidoc` tests pass; the existing tests this work's earlier commits touched pass (`test_core`, `test_plain` and the new guard, message and backup tests).
   So the suite is green on set B except two tests that hard-code the live folder; making them read the configured folder is a separate change (named gap).
5. **Cross-build row, set B against set C (provisional vanilla, verify pending).** Structural key = layout GUID + structural path, `m_Id` excluded. Over element-level nodes: 91 in each; **matched 87 keys (95.6 percent of each side)**, **ambiguous 2 keys (4 nodes per side, 4.4 percent)**, **unmatched 0 on either side**. Ambiguous means a key held more than once by a document, so it is neither called matched nor unmatched: (a) two identical unnamed `VisualElement` siblings under `SIButton#buttons-button-base-default` (the included button layout, reached from `host:TeamInstructionsPitch` through `Template:buttons-button-base-default#AllInstructionsButton`; m_Ids -543389699 and -2064523994 in B); (b) two identical `SIText#text` siblings under `BindableSwitchElement#PossessionText` in the panel layout's `TacticalPlannerTeamInstructionsHeaderSimplified` include (m_Ids 36061161 and -1485073134 in B). The two Team Instructions layouts that changed between B and C (`BUILD-C-WHAT-MOVED.md`) are `TacticalPlannerPhasesPitches` (shape: one class added, four attribute values changed) and `TacticalPlannerTeamInstructionsBlock` (attributes added only): **all 18 and all 25 of their nodes matched**, and none of them is ambiguous, so the unmatched count of 0 is read against those two layouts as: every changed node kept its structural key. The m_Id contrast: among the 87 matched keys 44 have the same m_Id in B and C and 43 a different one (the 18 + 25 nodes of the two changed layouts): the structural key held where `m_Id` did not.

## Gaps (named, not closed here)
- Not in the model by design: semantics, user operations, fake content, rendering, edit safety (`unknown` everywhere).
- G7/G20 the composition's optional slots, placement bindings and per-cell descriptions are not read (the dump lacks them; the product must read them from the bundles in a later stage; the rip was only a cross-check). G8 `instantiation_order` indices 4 to 7 have no cell. G9 no `panels` row for the panel layout. G18 the panel's grid element is not linked to the hosts.
- G19 cells 2 and 3 share an element id and the existing assembler places one host; the model keeps both cells. Whether the game does the same is unknown (the existing fixture passes 3 of 3 hosts).
- G10 the inline sheet is taken from the GUID's second object (assumed edge). G3/G5 rule index and `m_Id` are locators only. G4 a build label is a label; B's comes from the dump, C's from the game itself. G11 the renderer's asset index has no build key, so the CLI uses a cache folder of its own. G12 font and image bundles are not hashed by the dump.
- Tokens defined on an element scope are not traced to a rule (`TOKEN_DEFINITION_NOT_TRACED`). Hard-coded colours are edges to a literal node, with no object of their own in the game.
- Run-time state selectors, the three unnamed root sheets and the `Bundesliga` sheet are not applied (as in the existing render). Learned runtime classes are listed, not modelled.
- Applicable only if the screen had them, and none occurred in Team Instructions: unresolved includes, include cycles, duplicate layout names, identity collisions, bindings with data (0 in these layouts).
- Two existing tests hard-code the live game folder (`tests/test_uxml.py:10`, `tests/test_phase7.py:9`) and fail while the live game is not set B.
- Measured on one screen and two bundle sets; C is provisional until the owner's Steam verify is reported; the 87 / 2 / 0 figures are reopened if a hash differs.


## Follow-ups (offline batch of 2026-11-17)
All measured on the archived bundle sets (`%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117`), through scratch caches; the live game folder was not read. Set C is **provisional vanilla, verify pending**.

### Reachability, extended to every object type (set B, Team Instructions at Large)
Collected straight from `Renderer.layout` results and the dump, aggregated apart from the model (the cascade itself is shared, so this is independent of the model's aggregation and not of the cascade). `tests.test_uidoc.TeamInstructionsOnB.test_reachability_of_sheets_rules_tokens_fonts_images_colours_compositions_and_bundles` asserts each equality.

| Object | Audit's count (section 0) | Independent collection | UiDocument | Difference, explained |
|---|---|---|---|---|
| Tiles (hosts) | 3 hosts from 4 cells | 4 cells in the dump | 4 host nodes, 4 cells | the audit counted the hosts the assembler returns (3, one cell dropped); the model keeps every cell (G19) |
| Tile records | 2 | 2 | 2 | none |
| Template instances | 4 tiles + 1 panel | 5 | 5 | none |
| Sheets applied | 7 | 7 | 7 | none |
| Rules matched | tiles together 60 (depth 12), panel 21; sum 81 | 67 distinct over the three layouts | 67 matched (69 rule nodes: 2 more are token-definition rules the tokens trace to) | **67 is larger than the 60 the audit gave for the tiles and smaller than the sum 81**: the audit's 60 and 21 were two separate renders (tiles, panel); their union is 60 + 21 - 14 shared = 67 |
| Tokens named in var chains | tiles together 66, panel 25; sum 91 | 71 distinct | 71 | same reason: **71 is larger than the tiles' 66 and smaller than the sum 91**; 66 + 25 - 20 shared = 71 |
| Fonts and images | 2 fonts; images 3 (tiles, depth 12) + 1 (panel) | 6 distinct objects (2 fonts, 4 images) | 6 | the panel's image is one of the tiles' |
| Hard-coded colours | 0 (tiles) + 10 (panel) | 10 | 10 | none |
| Compositions | 1 | 1 | 1 | none |
| Bundles | 9 touched at depth 12 | 9 | 9 | the model reaches the included layouts' bundle (global) through the template edges; a first collection that listed only the top layouts' bundles missed it and the test now takes the bundles the store resolved |
| Layouts | 8 | 8 | 8 | none |

### Structural-key matching over all layouts whose shape changed between B and C
Layouts matched by GUID whose preorder shape (type, name, classes, inline style, template alias) differs between B and C: **983**. Key = layout GUID + layout-local structural path (templates unexpanded), `m_Id` excluded. Over those layouts: B has 35,445 nodes, C 34,493. **Matched 25,352 keys (71.5 percent of B's nodes). Ambiguous 2,176 keys (5,278 nodes in B, 4,526 in C; in 486 layouts). Unmatched 4,815 in B only and 4,615 in C only (in 554 layouts).** The three add up: 25,352 + 5,278 + 4,815 = 35,445 B nodes. **Correction after the owner's review: that sentence was wrong.** The two unmatched counts being nearly equal (4,815 and 4,615) suggested real additions and removals, and nothing proved it. Measured: of the 4,815 unmatched B nodes, 2,852 carry a name; **2,305 of those (80.8 percent) have a same-name, same-type partner among the unmatched C nodes of the same layout**, and counting unnamed nodes by type alone 3,458 of 4,815 (71.8 percent) have one. So most unmatched nodes are the same node under a changed ancestor path, not an addition or a removal: **the key's miss rate is about 72 to 81 percent of its unmatched nodes**. Typical cause, for example: `YouthDynamicsTile_2x2` `UXML/BindingExpect#TileBindingExpect/Template:tile-square-2x2#tile-square-2x2` in B against `UXML/ComponentElement/Template:tile-square-2x2#tile-square-2x2` in C (a wrapper element replaced); `PreMatchLeagueTable` `VisualElement#Background` under `BindingRemapper` in B and under `SIAspectRatioFitter` in C. The structural path is brittle when an ancestor is inserted, removed or retyped. The true number of added and removed nodes is therefore at most about 1,500 per side (4,815 - 3,458 = 1,357 in B, 4,615 - 3,458 = 1,157 in C), not 4,800. A second-pass key that ignores the ancestors (same type and name, nearest named ancestor) would recover most of them; it is not built (gap).
- matched, for example: `SquadAtmosphereIssuesTableBlock_8x2` `UXML/VisualElement#Block/BindingExpect#binding-expect`; `FinancesDebtsAndLoansTile_4x2` `.../BindingExpect#TileBindingExpect/Template:tile-wide-4x2#tile-wide-4x2`; `AboutClubTile_2x2` `.../VisualElement#ClubIcon-0/SIAspectRatioFitter#ClubRatioFitter/SIButton#ClubButton`.
- ambiguous, for example: `FinancesDebtsAndLoansTile_4x2` (`.../VisualElement#NetDebtFrame/SIText#text`, 2 in B and 2 in C); `RecruitmentFocusDialogPositionBlock` (`.../VisualElement#title-panel/SIText#text`, 2 and 2); `SquadAtmosphereIssuesTableBlock_8x2` (`.../BindingRemapperComponent`, 1 in B, 2 in C).
- unmatched, for example: B only `PreMatchLeagueTable` (`.../SIAnimation#Fadeout-SIAnimation/BindingRemapper/VisualElement#Background`), `MatchViewer_8x4` (`custom-slidable-bar-left`); C only `MatchViewer_8x4` (`custom-slidable-bar-right`), `PlayerRoleAbilityCell` (`.../Tooltip#RoleAbilityTooltip/SIText#RoleAbilityTooltipText`), `RecruitmentFocusToolMainBlock` (`..._RecommendationText_NearlyMatched`).

Reproduce: `python tools/uidoc_key_miss_rate.py --b <set B aa> --c <set C aa> --cache-b <scratch> --cache-c <scratch>` (committed tool `39df2bf`, offline, reads only the two folders named; result of 2026-11-17 in `FMSKINSTUDIO\uidoc-outputs\key-miss-rate-B-to-C-20261117.json`). Its numbers equal the first measurement: 25,352 matched, 2,176 ambiguous keys, 4,815 and 4,615 unmatched, miss rate 71.8 percent of all unmatched B nodes and 80.8 percent of the named ones.

### The tie rule for ambiguous keys
**Rule:** nodes with the same structural key (identical type and name among siblings) are told apart by their occurrence index `k` among identical siblings, in source order, written `~k` in the `logical_id`; the `structural_key` carries no `~k`. Measured and tested:
- **Moving non-identical siblings changes no id**: in every B layout that has identical siblings (2,310 layouts), reordering the other siblings while the identical ones keep their relative order left all 77,510 nodes' ids unchanged (57,761 unique-key and 19,749 ambiguous). `tests.test_uidoc.TieRule.test_moving_non_identical_siblings_changes_no_id` pins it.
- **Reordering identical siblings that differ in content is not stable**: a full random reorder left 50,378 of 57,761 unique-key nodes (87.2 percent) and 8,157 of 19,749 ambiguous nodes (41.3 percent) with the same id. The ids are a set that is stable, but each id follows the position, not the content (`test_swapping_identical_siblings_with_different_subtrees_swaps_the_ids`); a unique-key node below an ambiguous ancestor inherits that ancestor's `~k`, which is why unique-key nodes are affected too. Identical siblings with identical subtrees are indistinguishable and stay stable (`test_identical_siblings_with_identical_subtrees_...`).
- **Across builds** (the 983 layouts): of the ambiguous keys, 3,885 sibling pairs have the same count in B and C and pair by `k`; in 3,149 of them (81.1 percent) the subtrees below are equal; 619 ambiguous keys have a different count of identical siblings in the two builds and cannot be paired by `k`. So the rule is a tie-break by order, adequate to keep ids unique and deterministic, and it does not promise that an ambiguous node keeps its id across builds. Cross-build matching therefore uses the `structural_key`, and counts the ambiguous ones apart.

## Gate B implementation completion report (2026-11-17)

> **Verification update (2026-11-17):** This dated completion report supersedes earlier historical test-status paragraphs in this file. The latest backend run used the repository virtual environment and completed **506 tests, 42 skipped, 0 failures**. Frontend verification completed with **166 Vitest tests passed**, TypeScript check passed, and production build passed. A fresh v1.1.0 calibration publish against archived set B produced 638 / 80 / 410 and was byte-identical to the pinned report files (full SHA256 values in “Calibration reference” below). Final independent inventory counts are 8 layouts, 8 inline stylesheet objects, 7 applied shared stylesheet objects, 5 template references, 8 tile entries, 69 rules, 71 tokens, 10 literal colours, 2 fonts, 4 images, 1 composition, 10 bundles, 91 physical UI elements, 5 placement bindings, and 15 serialized references. Every category’s graph ID set equals its independently collected ID set in both directions.

### Architecture and decisions

Extended the existing `skin_editor/uidoc` adapter; did not replace parsers, screen assembly, cascade, renderer, API operations, project formats, or either Studio mode. The original Unity bundles remain source evidence. The `fmlayout-index/2` dump remains the assembler input and is now explicitly supplementary to fields read directly from the selected composition asset.

Physical locators qualify a PathID with a game-build/catalog label, bundle SHA256, serialized file/CAB and asset type. Logical IDs keep the tested top-layout-GUID plus structural-path rule; physical IDs and logical IDs remain separate. The documented B-to-C mismatch and ambiguity rates remain constraints, not promised away. Edit safety stays unknown; semantic fields and user operations stay empty.

### Modules changed

`skin_editor/uidoc/model.py`, `skin_editor/uidoc/build.py`, `skin_editor/uidoc/composition.py` (new), `skin_editor/uidoc/inventory.py` (new), `skin_editor/render/layouts.py`, `skin_editor/render/guids.py`, `skin_editor/render/assets.py`, `skin_editor/render/sheets.py`, `skin_editor/uxml.py`, and `tests/test_uidoc.py`.

### Composition and graph

For the Team Instructions Large serialized composition, the graph now represents 4 serialized grid components, 2 derived tile configuration records, 6 optional slots, 5 placement bindings, and the serialized instantiation order. The original asset exposes 15 serialized references in this target (13 non-null PPtrs and 2 GUID references); the implementation resolves each through the available bundle/GUID indexes, retains source field paths and emits a named gap if a reference fails. Configuration targets are represented as referenced asset nodes. Their own nested dependency closure is not recursively extracted yet and remains a named limitation.

The inline stylesheet links use `VisualTreeAsset.inlineSheet.m_PathID`, eliminating the prior second-container-entry assumption. Graph edges retain provenance and reverse queries use the same edge records. Diagnostics are also named gap nodes with deterministic IDs.

### Independent participating-set inventory

The independent collector reads the layout dump closure, serialized VisualTreeAsset/composition bundles, applied sheets and separate renderer results; it does not walk UiDocument or graph nodes to create the expected sets. The Team Instructions Large inventory contains: 8 layouts, 8 serialized inline stylesheet objects plus 7 applied shared stylesheet objects (15 stylesheet IDs), 5 template references, 8 tile entries (2 tile configuration rows and 6 optional slots), 69 rules, 71 tokens, 10 literal colours, 2 fonts, 4 images, 1 composition, 10 bundles, 91 physical UI element locators, 5 placement bindings, and 15 serialized references. The direct-source and graph ID sets are asserted equal in both directions for these categories. This is one measured composition, not a game-wide inventory.

### Identity and expansion

A synthetic 70-template chain verifies structural expansion beyond the renderer’s normal depth-three limit. Repeated template instances have distinct tree IDs; a synthetic cycle remains diagnosed; source child order and traversal-order independence are covered by tests. Computed styles still use the existing renderer at depth 64. If that ceiling is encountered, the document marks style coverage partial; renderer behavior was not changed.

Cross-build identity remains limited: the existing archived B/C measurement records 87 matched structural keys, 4 ambiguous nodes and 0 unmatched within the eight Team Instructions layouts; for 983 changed-shape layouts it records 25,352 matched keys, 2,176 ambiguous keys and 4,815 / 4,615 unmatched. Set C remains provisional pending vanilla verification. Other breakpoints are `ESTIMATE`; runtime elements are `NOT_FROM_BUNDLES`.

### Calibration reference

The guide’s 638 / 80 / 410 requirement refers to `docs/evidence/phase9-v110-calibration-20261114/` (release 1.1.0 report; JSON 958,327 bytes, Markdown 212,259 bytes; SHA256 `788d70c16c065f7ff075a764e30bd0baccae0cc68588a140b268022852bc5c24` and `d543250a638d3991a0796fb0c71e2db65c6432c6e5b5f0968582e818adfe682c`). A fresh scratch publish on set B produced 638 / 80 / 410 and both files were byte-identical to the pinned artifact. The later M7 draft 660 / 77 / 431 is a different artifact/state. No renderer or prediction was changed.

### Limitations

- Only Team Instructions at Large is measured for the new model. Other composition/breakpoint claims remain estimates.
- Optional slots, placement bindings and referenced configuration assets are preserved, but references inside those target assets are not yet recursively inventoried.
- The independent inventory is exact for the defined target categories; it does not claim every serialized object in every FM27 bundle is reachable.
- Font/image asset metadata errors are surfaced as gaps; full nested asset dependency closure is future work.
- Build identity uses the supplied build label/catalog hash plus per-bundle content hashes. If the label or catalog hash is unknown, that uncertainty is retained rather than inferred from IL2CPP metadata.
- Static REA API findings are kept separate from Unity bundle provenance; no method-to-asset runtime mapping or modifiability claim was added.
- Computed style data may be partial beyond depth 64. Calibration predictions and renderer output remain unchanged.

### Dated set-C verification update (2026-11-17)

The owner confirmed Steam verification. Current core inputs and 44 selected UI bundles match set C by SHA-256. See [Stage 2A.1](rea/STAGE-2A1-BUILD-VERIFICATION.md). Provisional labels in this dated report describe its original measurement state; the comparison covers only those selected files and does not establish runtime behavior.
