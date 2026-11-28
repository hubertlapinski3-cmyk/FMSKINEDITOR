# FM27 Atlas contract: `fm27-atlas-join/1` and `fm27-atlas-index/1`

Written by `python tools/make_atlas_contract.py`. Every number and hash below was read from a file or a listing when that script ran; none is typed. The prose is fixed text. This contract is the authority for the runtime plugin (FM27Atlas): the plugin is built to it, and a difference between this document and a brief is reported, not resolved by the plugin.

## 0. Inputs this contract was made from
| What | Value |
|---|---|
| Layout dump | `fmlayout-index/2`, fingerprint `65a3d2b49e25a18d9ab5f590158d1a9e62c3af162090e5f51a9e0676160d68e5`, file sha256 `ecc46c66bc63496f73f09686e8f927a7ec0eadde622d5fd5c4b58b1b74a21443` |
| Game build label (display only) | `27.0.1.2503222` |
| `catalog.hash` (equal in the dump and in the game folder when this ran) | `dfa1892e861eef5fd9c26d5c909a552f` |
| `atlas/index.json` sha256 | `325c9a074d33e41ed06030899dbb6f6f5fbcf41e6fb435b3d8ae05063ef6a9bf` |
| `docs/image-map.json` sha256 | `0aace65a7d15e0f00c52f54e9788e1a54dc8eec73c319a20b282a3db55f5a413` |
| Sheets in the index (shared `.uss` style sheets, **the total sheet count**) | **78** |
| Inline sheets (one per layout, a separate population) | 7467 |
| Layouts / named elements / distinct element names | 7467 / 54395 / 18886 |
| Selector strings / assets / gradients in the index | 10175 / 7506 / 1110 |

Where the 78 sheets came from:
  - `ui-styles_assets_.bundle`: decoded from the game folder (hash equals the dump's)
  - `ui-styles_assets_1x.bundle`: decoded from the game folder (hash equals the dump's)
  - `ui-styles_assets_2x.bundle`: decoded from the game folder (hash equals the dump's)
  - `ui-styles_assets_3x.bundle`: decoded from the game folder (hash equals the dump's)
  - `ui-styles_assets_4x.bundle`: decoded from the game folder (hash equals the dump's)
  - `ui-styles_assets_common.bundle`: style index cache (hash equals the dump's)
  - `ui-styles_assets_default.bundle`: style index cache (hash equals the dump's)
  - `ui-styles_assets_match.bundle`: decoded from the game folder (hash equals the dump's)

The AssetRipper output (`%USERPROFILE%\Downloads\asetr\Ripped`) contains no `.uxml` and no `.uss`. It is not a source of anything here. (`render/sheets.py` cites it for the sheet-configuration assets that fix the measured sheet order; that order is also confirmed by the inspector reads recorded in that file, and is the only use made of it.)

## 1. Findings that shape this contract (each is a fact the brief did not know)
1. **The matcher exists, and it is not `specificity.py`.** `skin_editor/specificity.py` only raises appended selectors above vanilla competitors; it never matches a selector to an element, and `layout._ok` treats every pseudo-class as true. The element-to-rule match is `skin_editor.render.cascade.Cascade` (`matches(path)` at rest; ancestors, ids, type selectors and classes; ties broken by `(specificity, sheet position, rule ordinal)`; specificity from `token_patch.specificity`). It had no resting-plus-state entry point, so this session added `Cascade.matches_with_states(path)` (additive; `matches`, `state_declarations` and `compute` are unchanged; `tests/test_atlas.py` covers it). **"The specificity pass" in this contract means `Cascade`.**
2. **The style index has 49 sheets, the game has 78.** The cached style index covers only `ui-styles_assets_common` and `_default`. The other six `ui-styles_*` bundles (`_`, `1x`..`4x`, `match`) hold sheets too. A code search over 49 would be narrowed, so the index is built over all 78, each decoded after its bundle's sha256 was checked against the dump's.
3. **Sheet names are not unique across bundles** (`default` in `ui-styles_assets_common.bundle` and `ui-styles_assets_default.bundle`). Inside one bundle `(bundle, name)` is unique (`validate_index` fails otherwise), and the cascade keys sheets by it; a sheet is named `(bundle, name, ordinal)` in the index, text form `<bundle>:<name>:<ordinal>`.
4. **Inline sheets are a separate population.** The `ui-visualtreeassets_*` bundles hold 7467 StyleSheets, one per layout, each applying only to its own layout. They are not part of `sheets_searched`; `inline_sheets_searched` records their count, and hits in them are listed as coincidental unless they belong to the element's own layout (then the source is `inline`, decided by the inline lookup).
5. **Which sheets apply is measured, not assumed.** The sheets of the measured root, in order (`render/sheets.py` ROOT_SHEETS):
  1. `ui-styles_assets_default.bundle` / `default`
  2. `ui-styles_assets_default.bundle` / `AlwaysAppliedStyleSheet`
  3. `ui-styles_assets_default.bundle` / `LanguageDirectionLTRCombined`
  4. `ui-styles_assets_default.bundle` / `LanguageNameOrderGivenFirst`
  5. `ui-styles_assets_default.bundle` / `AnimationStyles`
  6. `ui-styles_assets_2x.bundle` / `FMImages_2x`
  7. `ui-styles_assets_2x.bundle` / `FMControllerIconsPC_2x`
   A rule in any other sheet is searched but is not applied by the `rule` evidence. Three further root entries with empty names and the competition sheet (`Bundesliga`) are known gaps there; they are blind spots here too (section 9).
6. **The dump's types are full names** (`UnityEngine.UIElements.VisualElement`, `SI.Bindable.SIText`); selectors use the short form. The path in a join record carries the short form (text after the last `.`).
7. **"Line number" is defined.** Bundles carry no source lines. A line is the 1-based line of the rule's selector in `skin_editor.ussprint.print_sheet(sheet)` (header on line 1). A second session regenerates the same line.
8. **Custom properties are probably not in `resolvedStyle`** (hypothesis, not observed: Unity's resolved-style interface has no entry for `--start-colour` / `--end-colour`). Whether the plugin can read a gradient's end colour at all is a Session B finding, not an assumption here.
9. **Colour tags are not stored in the UI bundles.** A census of every layout's decoded attributes (`tools/atlas_markup_census.py`, 7467 layouts) found 9 strings containing `<color`, in 9 layouts, by key `{"DebugDisplay": 9}`; 0 without a complete tag. A scan of the TextAssets of all 67 `ui-*` bundles found none (they hold only credits and tactical-animation text). Bindings are not decoded. So the strings that carry colour tags at run time come from outside the six UI bundles (game data or localisation). This does not change the markup evidence shape, it changes what a second session can reproduce offline (section 4).
10. **Naming.** The Session A brief names the join field `layout`; the Session B brief names it `uxml`. This contract uses **`layout`** and the plugin emits no `uxml` field.
11. **One join per property.** "Exactly one source" only makes sense per property, so a record carries `joins[]`, one per attributed property (section 2). If the owner wants one join per element, `joins` collapses to one entry; nothing else changes.

## 1a. Owner decisions (recorded 2026-11-16; they settle the questions in the Session A report)
1. **Join field and shape:** `layout` (not `uxml`), and `joins[]` with one source per property (findings 10 and 11 stand). The `uxml` wording in the Session B brief is a typo to correct there; the plugin emits `layout`.
2. **Test 8 method:** Method A first (autosave off, settings screen captured before and after). If the saves hash set is identical, test 8 is PASS. If it differs, run Method B (control run without FM27Atlas, then with it): when the same files changed in the control, test 8 is INCONCLUSIVE and those files are named (on the blind-spots page too); if files changed only with FM27Atlas loaded, test 8 is FAIL. The report records which method produced the result. Layer 2 does not start on INCONCLUSIVE.
3. **Markup evidence:** run-time-only reproduction is accepted for `markup` (section 4: `"reproduce": "runtime"` with the inspector call `fm_describe` on the element, field `text`). If the observation shows the tag is assembled from pieces, the source is `code`, and that is a finding, not a failure. Property 3 stays in the five.
4. **Status:** the only open blocker is section 7's reachability. Session B starts after the owner has supplied the verified screens and the list has been re-picked and committed.

## 2. The join record, `fm27-atlas-join/1`
```json
{
  "schema": "fm27-atlas-join/1",
  "element": {
    "name": "ClubPersonalBudgetValue",
    "type": "VisualElement",
    "classes": ["..."],
    "path": [ {"type": "VisualElement", "name": "", "classes": ["..."], "states": ["hover"]}, "... root first, the element last" ]
  },
  "resolvedStyle": { "color": "rgba(r, g, b, a)", "backgroundColor": "rgba(r, g, b, a)" },
  "joins": [
    {
      "property": "background-color",
      "layout": {"name": "BudgetAdjustmentDialog", "guid": "<32 hex>"},
      "bundle": "ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle",
      "rule": {"selector": ".x", "sheet": "AlwaysAppliedStyleSheet", "sheet_bundle": "ui-styles_assets_default.bundle", "sheet_ordinal": 21, "rule": 2023, "line": 14246} ,
      "source": "rule",
      "active_pseudo_states": ["hover"],
      "evidence": { "...": "one of the four shapes in section 4" }
    }
  ]
}
```
- `layout`: the dump's layout name and guid. `null` when no layout is found (then `bundle` is `null` and the source can still be decided). When one element name occurs in several layouts, `layout` is `null` and `candidates` lists them (`[{name, guid, bundle}]`); the plugin never picks one.
- `bundle`: the bundle that holds the layout, as the dump records it.
- `rule`: the winning rule (the `rule` evidence's selector/sheet/ordinal/line) or `null`.
- `source`: exactly one of `"rule"`, `"inline"`, `"markup"`, `"code"`. Never a fifth value, never `null`, never collapsed.
- `active_pseudo_states`: the pseudo-states the plugin reads from each live element of the path, recorded per node in `path[].states`; the record's list is their union. Which states exist in the index (selectors using each, counted from `atlas/index.json`): `:hover` 442, `:enabled` 276, `:active` 130, `:checked` 100, `:disabled` 84, `:focus` 43, `:selected` 3, `:root` 1. The plugin reports every state that is true on the element, including `enabled` (true at rest on an enabled element, so it is part of the resting state) and `disabled`, `checked`, `selected`; `hover`, `active` and `focus` are the pointer states. `root` is not an element state. A state the plugin cannot read is named in the record (`"unread_states": [...]`), never guessed. (Hypothesis, to be observed by Session B: the pointer's presence sets `hover` on the element and on its ancestors.) The rule match is made with exactly these states.
- `resolvedStyle` names (the plugin reads these, nothing more): `color`, `backgroundColor`, `borderTopColor`, `borderRightColor`, `borderBottomColor`, `borderLeftColor`, `unityBackgroundImageTintColor`, `opacity`, `display`, `visibility`.
- Decision order the plugin follows for each property (the first that holds): (1) **inline**, the property is stored in the element's own layout inline rule; (2) **rule**, the `rule` evidence finds a winner among the measured root sheets and the winner's `value_rgba` (colour properties) or `value` text (others) equals the live resolved value; a winner whose value differs from the live one is not the source, and the property falls through to (3) and (4); (3) **markup**, the live value comes from one complete colour tag stored in one string; (4) **code**, none of those, and the code search over every sheet found `matching_selector_hits == 0`. If the search finds a matching hit the rule path missed, the record carries `"discrepancy": "rule-missed"` and `source` is `"rule"` with that hit, never `"code"`.
- A rule that wins only because a pointer state (`hover`, `active`, `focus`) is on is labelled `hover_only: true` in its evidence and listed on the blind-spots page (section 9). The resting winner is computed with only those three cleared (`enabled`, `disabled`, `checked`, `selected` stay), so a `:checked` winner is not mislabelled. The renderer draws the resting state, so the resting winner is carried too.

## 3. `atlas/index.json`, `fm27-atlas-index/1`
Pointers only. Serialised by `atlas.dumps`: sorted keys, compact separators, LF, trailing newline (`.gitattributes` marks the file `-text`, so the recorded sha256 survives a checkout). Top-level keys, exactly: `meta`, `sheets`, `elements`, `selectors`, `assets`, `gradients`.
- `meta`: `schema`, `generated_at` (the one field allowed to differ between builds), `inputs` (sha256 of the dump and of the image map), `source` (catalog hash, dump schema and fingerprint, build label), `sheet_count`, `sheet_provenance`, `inline_sheet_count`, `counts`.
- `sheets`: `[{bundle, name, ordinal, rules}]`, sorted by `(bundle, ordinal)`. Its length equals `meta.sheet_count`.
- `elements`: `{element name: [{layout, guid, bundle}]}`, named elements only (unnamed elements have nothing to look up).
- `selectors`: `{selector text: [{sheet, sheet_ordinal, rule, bundle}]}`.
- `assets`: `{"<bundle>:<path id>" | "<bundle>:font:<name>": {kind: texture|sprite|svg|font, name, container: atlas name or "none", bundle}}`.
- `gradients`: `{id: {holder, bundle, asset}}`. `SIGradient` elements: id `<layout guid>:<local id>`, `holder` the layout name, `asset` the literal `"code"` (no asset path exists: the element paints in code). Image assets named like a gradient: id `asset:<asset id>`, `asset` that asset id.
- No USS body, no layout content and no texture is stored. `python tools/check_atlas.py` validates all of it and prints the sheet count; `--rebuild` proves two builds are byte-identical apart from `generated_at`.

## 4. The four evidence shapes
Each block is reproduced by a command in `tools/atlas_evidence.py`; a second session runs the command and compares. The path file is the record's `element.path`.

**rule**
```json
{"selector": ".x", "sheet": "AlwaysAppliedStyleSheet", "sheet_bundle": "ui-styles_assets_default.bundle", "sheet_ordinal": 21, "rule": 2023, "line": 14246,
 "specificity": 11, "active_pseudo_states": [], "resting_winner": {"selector": ".x", "sheet": "...", "rule": 2023}, "hover_only": false,
 "value": "<the winner's declaration text>", "value_rgba": {"rgb": "#RRGGBB", "a": 1.0},
 "reproduce": "python tools/atlas_evidence.py rule --path-file <path.json> --property <css property>"}
```
`value_rgba` is the winner's decoded colour (a literal, or the end of a `var()` alias chain), `null` for a non-colour value. The path file is the record's `element.path`, kept next to the record; a second session runs the command from the folder that holds it. The tool's output keys are exactly those shown (tests assert it).
The match is decided by `Cascade` (ancestors, ids, type selectors, classes; pseudo-classes at rest and with the recorded states), never by comparing class lists.

**inline**
```json
{"attribute": "background-color", "value": "<as stored>", "layout": "<guid>", "element": "<name>",
 "reproduce": "python tools/atlas_evidence.py inline --guid <guid> --element <name> --property background-color"}
```

**markup**
```json
{"key": "<binding path, text node or asset entry>", "stored": "<the whole string>", "tag": "<color=#20665a>", "complete_tag": true,
 "reproduce": "python tools/atlas_evidence.py markup --guid <guid> --element <name> --key <attribute key>"}
```
The tag counts as stored only when one complete tag is in one string. If the tag is assembled from more than one piece at run time (a format placeholder, a concatenation), `complete_tag` is false and the source is `code`. Strings that arrive from outside the UI bundles (finding 9) cannot be reproduced offline: the evidence then carries `"reproduce": "runtime"` with the inspector call (`fm_describe` on the element, field `text`) and the record states that no offline reproduction exists. That is stated, never hidden.

**code** (the recorded search)
```json
{"command": "python tools/atlas_evidence.py code --path-file <path.json> --colour 20665a --alpha 1",
 "sheets_searched": 78, "sheets": ["<bundle>:<name>:<ordinal>", "... 78 entries"],
 "inline_sheets_searched": 7467,
 "needle_forms": ["#20665a", "#20665A", "rgb(32, 102, 90)", "rgba(32, 102, 90, 1)", "var(--<each token that resolves to the colour>)"],
 "matching_selector_hits": 0, "matching_hits": [],
 "coincidental_hits": [{"sheet": "<s>", "line": 0, "selector": "<sel>"}],
 "by_text_only": 0, "by_colour_only": 0}
```
The hex in the command has no `#` (it starts a comment in bash and PowerShell); a leading `#` is accepted and stripped. A hit is found by the needle forms in the value text **or** by the decoded colour (rgb and alpha); `by_text_only` and `by_colour_only` count what one method alone found, so a print format the needles miss shows as a number, not as a missed hit. `sheets_searched` must equal the index's total sheet count (78); narrowing is not a code search. A hit is a (sheet, rule, property) whose value text contains a needle form. It is *matching* when `Cascade`, built over all 78 sheets, matches the rule's selector to the element's path with the recorded states; each matching hit also says whether its sheet is on the measured root (`on_measured_root`). Every other hit is coincidental and does not affect the verdict. Counts are reproducible: the same command yields the same counts.

## 5. Hover semantics
The plugin emits a record for the element under the pointer on pointer move. The resting state is what the renderer draws and what the offline index describes. A rule that wins only when `:hover` is active is `hover_only` and goes on the blind-spots page. `active_pseudo_states` lists what was read, not what is assumed.

## 6. The five properties (hypotheses, not answers)
Each is a hypothesis about where the value comes from. A hypothesis that proves wrong is a finding; it is never corrected by relabelling.

| # | Property | Hypothesis |
|---|---|---|
| 1 | `SIGradient` end colour on Tactics (`#20665A` to `#036150`) | `code` |
| 2 | defender position chip fill | none; determined by experiment (a prior observation exists in `docs/HANDOFF-SIMPLE-MODE.md`, and it is not an expectation) |
| 3 | one rich-text colour tag | `markup` |
| 4 | one position chip | `code` |
| 5 | one inline layout style | `inline` |

No search for these properties was run to write this table. Their sources are decided by the plugin session's observations and reproduced by the commands in section 4.

## 7. The 10 elements for the correctness test (committed before any plugin code)
**Standing rule: every test names its inputs, and every input is verified before the test runs.** Test 2 scores only elements whose screen the owner verified as reachable without creating or modifying a save. Threshold: **8 of 10**, denominator fixed at 10 (never "of the ones that happened to be reachable").

**Reachability: VERIFIED.** The owner navigated to each screen on 2026-11-16 without creating or modifying a save. Reachable: `AveragePositionsCard` (opened by the owner on the Dortmund save (player average-position map); elements seen present with the inspector); `InterfaceColoursPreferencesCard` (cog > Preferences > Interface > Colours; element seen present (8 instances)). Excluded: `OnlineLobbyBrowser` (online state); `AddNationsModal` (not opened; probably a new-game flow); `ContractNegotiationTool` (needs a live negotiation; the changed-icons are not instantiated on the terms step); `BudgetAdjustmentDialog` (dialog opened; its two fields are not instantiated); `ContractBreakdownTool` (staff contract view opened; the warning frame is not instantiated).

Chosen by `tools/atlas_select.py` (output `atlas/contract-elements.json`) by these criteria, applied by the script, not by a person:
  C0  The element is a real element: its type is not a `Template:<alias>` placeholder (believed to be replaced by the included layout's root at run time; not observed).
  C1  The element has a non-empty name that occurs in exactly ONE layout of the whole dump, and that layout's guid is unique (so name -> layout is a function), and the name occurs once inside that layout (several same-named instances would carry different run-time classes).
  C2  Its layout belongs to a screen: it is an area layout (areas.map), a panel layout (panels), or is reached from one through `includes` or `tiles`
      (breadth-first from the roots in sorted order; the first root to reach it names its `screen`). Layouts reached from none are skipped.
  C3  One property per element, fixed by its type: SIText -> `color`; every other type -> `background-color`. (`color` is inherited, so the SIText
      criterion C4 is applied to the element's own compound only; the property stays well defined because exactly one rule declares it for the compound.)
  C4  Ancestor-independence: among the rules of the measured root sheets (render/sheets.py ROOT_SHEETS) whose LAST compound matches the element's own
      type/id/classes (pseudo-classes ignored, ancestors ignored), exactly ONE declares the property, and its selector is a single compound with no pseudo-class.
      So the winning rule does not depend on include ancestors, on the specificity tie-break, or on the hover state.
  C5  The layout's inline sheet has no value for that property on that element (read with the layout decoder), so the answer is not 'inline'.
  C6  Deterministic order and spread, no judgement: candidates are sorted by (layout name, element name) inside each layout bundle; the pick takes one from each
      bundle in turn (bundles in sorted order), skipping a candidate whose screen already has 2 picks or that fails C5, until 10 are scored and 5 more are recorded.
      The scored list must span at least 3 bundles; if it cannot, `finding` says so and the set is NOT widened.

  C7  Observed at run time (state coverage, not screen coverage). With --observed FILE, only an element listed there as `present` (seen with the inspector on the
      owner's save, on a screen in its default state, no mutation click needed) is eligible for the scored list. An element whose layout needs a state change to
      populate (a value edited, funds requested, a contract type) is `state-dependent`: it is recorded, never scored. The offline criteria C1 to C6 describe what is in
      the dump; C7 is what is instantiated at run time.

Reachability (test validity: a test must not fail for a reason unrelated to what it measures). A first run, with no --reachable file, is PROVISIONAL: its
reachability is "unverified". The owner navigates to screens in the game without creating or modifying a save and records them in a --reachable JSON file
({"verified_on": "YYYY-MM-DD", "reachable": [{"screen": ..., "how": ...}], "excluded": [{"screen": ..., "reason": ...}]}); a second run then restricts the
candidates to those screens. Only the `scored` list counts toward test 2 (threshold 8 of 10, denominator fixed at 10). Every other element the provisional run
picked goes to `recorded` with the reason it is not scored; it is not tested.

Counts at each filter (from that run):
  - C1 name unique to one layout: 10198
  - C2 layout belongs to a screen: 5317
  - C3+C4 exactly one declaring rule, single compound, no pseudo: 141
  - C5 rejected for an inline value of the property (while picking): 0
  - C7 candidates left after the observed filter: 3
  - C7 observed present (input): 3
  - layouts with a screen: 2661
  - named_elements: 71667
  - recorded: 0
  - scored: 3
  - skipped: layout guid not found by the layout decoder (while picking): 0

Bundles spanned by the scored list: `gameworldvisualtreeassetpreload.bundle`, `globalvisualtreeassetpreload.bundle`. Finding: the scored list spans 2 bundle(s), fewer than 3; the candidate set was not widened.

**Test 2 status when this list was committed: PARTIAL, 3 of 10 scored elements exist.** The threshold stays 8 of 10 and the denominator stays 10: Session B reports `PARTIAL: <present> of 10 present, <correct> correct, 7 state-dependent` and does not lower it. The gate for Layer 2 is unmet while test 2 is partial.

**Finding (C7): runtime state, not screen reachability, decides presence.** The offline criteria C1 to C6 describe what is in the dump; they predict run-time presence poorly. On the owner's save, with ordinary screens opened in their default state and no mutation click, 3 elements were present and 11 checked elements were not instantiated (`atlas/reachability-observations.json`). Elements that only exist after a state change (a value edited, funds requested, a contract type, an unread message) are `state-dependent`: recorded below, never scored. `atlas_select.py --eligible` on 13 ordinary screens found 2 eligible elements in total, because ordinary screens reuse element names across layouts (C1). A sweep of navigation-safe clicks would widen screen coverage, not state coverage, so it would not change this.

The expected join is what the **offline** index says (layout, bundle, and the winning rule for the one property). The observation will be compared to it; it is not copied from the game. The `screen` is the root layout (area or panel) that reaches the element through includes and tiles, as a hint for where to look.

**Scored list (test 2 counts only these):**

| # | Element | Type | Layout (guid) | Bundle | Property | Expected rule |
|---|---|---|---|---|---|---|
| 1 | `average-position-visuals-frame` | VisualElement | `AveragePositionsMapBlock` (`16298c92…`) | gameworld | `background-color` | AlwaysAppliedStyleSheet `.sibutton-background-colour` ordinal 11 line 1833 |
| 2 | `thershold-edit-box` | BindableIntEditBox | `AttributeColourSelectionTemplate` (`efa6651f…`) | global | `background-color` | AlwaysAppliedStyleSheet `.inputs-text-field-default-small-validation-default-type-filled` ordinal 2637 line 18449 |
| 3 | `average-positions-frame` | VisualElement | `AveragePositionsMapBlock` (`16298c92…`) | gameworld | `background-color` | AlwaysAppliedStyleSheet `.tile-states-pass-maps.block` ordinal 4170 line 27941 |

**Recorded list (not scored, not tested; each with the reason):**

| Element | Layout | Screen | Reason |
|---|---|---|---|
| `base-details-tab-changed-icon` | (layout of `ContractNegotiationTool`) | ContractNegotiationTool | state-dependent: not instantiated when observed (contract terms step (Bonuses & Clauses present), negotiation in progress) |
| `bonuses-tab-changed-icon` | (layout of `ContractNegotiationTool`) | ContractNegotiationTool | state-dependent: not instantiated when observed (same) |
| `FrameCompensationWarning` | (layout of `ContractBreakdownTool`) | ContractBreakdownTool | state-dependent: not instantiated when observed (staff contract view; parent SIVisible compensation-warning-visible exists and is hidden) |
| `AdditionalFundsValue` | (layout of `BudgetAdjustmentDialog`) | BudgetAdjustmentDialog | state-dependent: not instantiated when observed (dialog titled Budget Adjustment opened from Club > Finances > Adjust Transfer Budget) |
| `AvgWageValue` | (layout of `BudgetAdjustmentDialog`) | BudgetAdjustmentDialog | state-dependent: not instantiated when observed (same) |
| `textbox` | (layout of `Data Hub`) | Data Hub | state-dependent: not instantiated when observed (Tactics > Data Hub default view) |
| `oop-chance-circle` | (layout of `Data Hub`) | Data Hub | state-dependent: not instantiated when observed (same) |
| `oop-formationused-circle` | (layout of `Data Hub`) | Data Hub | state-dependent: not instantiated when observed (same) |
| `MessagesListSwitch` | (layout of `MessagesScreen`) | MessagesScreen | state-dependent: not instantiated when observed (Portal default view) |
| `SenderArea` | (layout of `MessagesScreen`) | MessagesScreen | state-dependent: not instantiated when observed (Portal default view (checked twice)) |
| `UnreadMessagesDot` | (layout of `PortalScreen`) | PortalScreen | state-dependent: not instantiated when observed (Portal default view) |

Lower bound: these expectations use the elements' static classes and no ancestors (criterion C4 makes the winner ancestor-independent). A class added by game code at run time can change the live result; the plugin reports the live classes, and a difference is recorded as a failure with the returned join, never absorbed.

## 8. Facts for the plugin session
- **Saves folder** (fixed): `%USERPROFILE%\Documents\Sports Interactive\Football Manager 27\games\`. 9 `.fm` files when this ran (the count is not fixed here):
- `auto save (v02).fm` (290168349 bytes)
- `auto save.fm` (328078337 bytes)
- `Manager - Borussia Dortmund (v02).fm` (160119641 bytes)
- `Manager - Borussia Dortmund (v03).fm` (161555701 bytes)
- `Manager - Borussia Dortmund.fm` (164289329 bytes)
- `last save overwrite backup.fm` (314859703 bytes)
- `Michal Markowski - Borussia Dortmund (v02).fm` (141958611 bytes)
- `Michal Markowski - Borussia Dortmund (v03).fm` (133550840 bytes)
- `Michal Markowski - Borussia Dortmund.fm` (151331987 bytes)
  Hypothesis (not observed): `auto save.fm` and `last save overwrite backup.fm` are the files an autosave rewrites, and so the first candidates for the control exclusion in test 8. Session B records which files actually change in the control run.
- **FM27Inspector.dll** sha256: `1c698c3db45dc59fcf01fda0c4a8a64819ddc6185982237898ff29638ffd7c6f`. The plugin must coexist: distinct assembly name, distinct GUID, deployed to `BepInEx/plugins/FM27Atlas/`.
- **Config contract:** `BepInEx/config/app.hubert.fm27inspector.cfg` sha256 `ad6b2013eecb96bede74683338edc19f310044f5e8a3c0cc577a1ea7ff8a7092` (read-only to the plugin; `AllowActions = true` is the owner's recorded waiver in `docs/HANDOFF-SIMPLE-MODE.md`).
- **Deep hook allowlist** (Layer 2, `EnableDeepHook = false` by default): the two properties whose hypothesis is `code`: (1) the `SIGradient` end colour, (2) the position chip fill (the `background-color` of the chip element). Output `{property, method, callsite}` only.
- Tests 6 and 7 are not Session B's. Test 7 (index reproducibility) is covered here by `python tools/check_atlas.py --rebuild`.

## 9. Blind spots (the page the plugin report must carry forward)
1. Template and table-factory instantiation is not in the dump (`docs/fmlayout-index-2.md`), so hover can land on an element whose layout the index cannot name; the join then says `layout: null`.
2. Visuals painted entirely by a mesh callback (generateVisualContent) have no style source to join.
3. Anything outside the six UI visual-tree bundles (`ui-visualtreeassets_*`: fantasydraft, gameworld, global, init, intro, match). That includes the strings that carry rich-text colour tags (finding 9).
4. A property whose setter IL2CPP inlines: the deep hook cannot see the caller.
5. A value that wins only under `:hover`: the renderer draws the resting state. Each such case is listed with its element.
6. Sheets the measured root attaches that are known only by name: three entries with empty names and the competition sheet are not in the index's order; a rule in them cannot be matched.
7. Custom properties (`--start-colour`, `--end-colour`) are not in the resolved style (finding 8).
8. Classes added by game code at run time (the dump has no `runtime_classes` for any element).
9. Fonts: the dump's source does not list the font bundles; their names in the index are checked against the snapshot manifest's reference hashes instead.
10. Every file excluded from any test is named here by the plugin report (test 8's control exclusion, in particular).
11. The recorded list in section 7: elements not tested, each with what would be needed to reach it (a throwaway save, online state, a new game).

## 10. How these numbers were produced (reproduce them)
```
python tools/build_atlas.py                 # writes atlas/index.json
python tools/check_atlas.py --rebuild       # validates, prints the sheet count, proves byte-identical rebuilds
python tools/atlas_select.py                # writes atlas/contract-elements.json
python tools/atlas_markup_census.py --out atlas/markup-census.json
python tools/check_contract_elements.py     # each expected rule found literally at its recorded line (independent of the picker)
python tools/make_atlas_contract.py         # writes this file
python -m unittest tests.test_atlas
```
