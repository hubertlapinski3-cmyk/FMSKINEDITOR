# Atlas contract, amendment 1 (2026-11-16)

`docs/ATLAS-CONTRACT.md` is generated and is not edited: this addendum amends it. Where they differ, the addendum wins for the points below. The contract's `fm27-atlas-join/1` record shape is unchanged (same keys); only the allowed values of `source`, the decision order and two evidence shapes change.

## Owner decisions behind it
1. **Property 5 (inline): accept, do not widen.** The plugin reads ten paint properties; the contract's inline-layout-style hypothesis is a layout property. No paint property observed in Session B was inline-sourced (all 739 inline values were set at run time; 133 named, indexed elements checked). The `inline` path is implemented and unexercised. A future session with a layout-property target would exercise it. (Also on `docs/ATLAS-BLIND-SPOTS-B.md`.)
2. **Add `inherited` and `initial` as sources.** Observed in Session B: `code` was returned for values that are not set by code (a value no rule on the element reaches, or a property's initial value). `code` tells a user to look in a DLL; `inherited` tells them which ancestor rule to change.
3. **Taxonomy rule.** This is the fifth source-related change in the project (`markup`, then these two). If a sixth gap appears, rebuild the taxonomy from the question "how can a style value reach an element" instead of patching again.

## Source values (six)
`"rule"`, `"inherited"`, `"initial"`, `"inline"`, `"markup"`, `"code"`. Exactly one per property, as before. `atlas.SOURCES` carries all six.

## Decision order per property
1. **inline**: stored in the element's own layout inline rule (unchanged).
2. **rule**: Cascade finds a winner for the element itself among the measured root's sheets and its value equals the live value (8-bit) (unchanged).
3. **inherited** (new): the property is inheritable (`color`), no rule reaches the element, and the nearest ancestor whose own rule gives the live value is found. Evidence is the rule evidence of that ancestor, and the command carries the distance: `python tools/atlas_evidence.py rule --path-file <seq>.path.json --property=color --inherit-levels N`.
4. **markup**: the live value comes from one complete colour tag stored in one string (unchanged; the tag's own colour is the property `rich-text-colour`).
5. **initial** (new): no rule of the measured root declares the property for the element (and, for an inheritable property, for any ancestor) and the live value equals the initial table's value.
6. **code**: none of the above and the code search over every sheet found `matching_selector_hits == 0`. A matching hit the rule path missed is still `"discrepancy": "rule-missed"` with source `rule`, never `code`.

## Evidence shapes
- **inherited**: the `rule` evidence block (selector, sheet, sheet_bundle, sheet_ordinal, rule, line, specificity, active_pseudo_states, resting_winner, hover_only, value, value_rgba, reproduce) of the ancestor's rule; `reproduce` includes `--inherit-levels N` (N levels above the element).
- **initial**: `{"initial_value": "#RRGGBBAA", "declarations_found_on_path": 0, "checked": "element only (not inherited)" | "element and ancestors", "initial_table": "...", "reproduce": "python tools/atlas_evidence.py initial --path-file <seq>.path.json --property=<css property> --value <RRGGBBAA>"}`.
- Commands record `--property=<name>` with an equals sign (a property such as `--end-colour` or `-unity-background-image-tint-color` begins with `-`, which argparse reads as an option otherwise).

## The initial table (a fact with a receipt, and a hypothesis)
`background-color`, `border-top-color`, `border-right-color`, `border-bottom-color`, `border-left-color`: `#00000000`; `-unity-background-image-tint-color`: `#FFFFFFFF`. Source: the resolved values the live game reported on elements that no rule reaches (observation files, `atlas/session-b/evidence/`), **not** the engine's documentation. A game patch can change it, so a changed table is a finding. `color` has no initial entry: its value is not established (below).

## Results on the Session B observations (same observations, amended join)
`tools/atlas_join.py` re-run on the five committed targets/scored elements (`atlas/session-b/evidence/joins-targets-amendment1/`): property joins now attributed `initial` for transparent backgrounds and borders and the white tint (15 joins); the `rule` joins are unchanged. **All 37 stored evidence blocks reproduce identically** when their recorded command is re-run (17 `rule`, 15 `initial`, 5 `code`).

**`color` is still `code` on three of five elements** (`#EBEBEB`): no rule in the 78 sheets of the index carries it, on the element or any ancestor, so `inherited` does not claim it either. The likely source is a theme sheet the index does not contain (the live game's second root carries `UnityDefaultRuntimeTheme`; the main root's sheet list does not), but that is a hypothesis and not observed. It is the remaining unexplained case and is left as `code` with that note.

## Test 8 reframed (from the Session B record)
A save-file change with the plugin absent means the test needs a control that is genuinely idle. The Method B control in Session B was not idle (a new career file appeared), so it is not evidence that the game writes saves by itself; it only shows the control must be a load, a wait and a quit with no other input. Method A ended clean in its hover window (9 to 9 `.fm` files). The same hashing applies to the Simple-mode Sessions 1(e) and 2: whatever those sessions do must not leave a save changed, and the first-ever quit in this project did rewrite the main save (`last save overwrite backup.fm` rotation, autosave on).

## Environment drift recorded
The contract's pinned Inspector config hash `ad6b2013…` (AllowActions = true) is not recoverable: no backup holds it, and the `9231f4bb…` baseline with AllowActions flipped hashes to `501780d3…`. The contract's config hash therefore describes a file that no longer exists. The deployed Inspector binary `1c698c3d…` is on `Desktop\plugins\FM27Inspector`; the `SAFE-RESTORE` copy (`cc68c2c6…`) is a different build. The Inspector's repo source (0.5.1-capture) is not the deployed 0.2.2.
