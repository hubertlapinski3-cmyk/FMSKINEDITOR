# Atlas blind spots, Session B additions

Carries forward `docs/ATLAS-CONTRACT.md` section 9 (it is not edited; the contract file is generated and stays as Session A committed it). Everything below was observed in Session B on the owner's save, game 27.0.1.2503222, FM27Atlas 0.2.0-capture. Raw observation files are not in the repo (they hold game UI text): sha256 and sizes are in `atlas/session-b/evidence/observation-files.json`.

## State-dependent or untested elements (test 2, the 7 not present)
| Element | Screen | What was seen |
|---|---|---|
| `base-details-tab-changed-icon` | ContractNegotiationTool | not instantiated on the contract terms step (`Bonuses & Clauses` present), negotiation in progress |
| `bonuses-tab-changed-icon` | ContractNegotiationTool | same |
| `FrameCompensationWarning` | ContractBreakdownTool | not instantiated on the staff contract view; its parent `SIVisible#compensation-warning-visible` exists and is hidden |
| `AdditionalFundsValue` | BudgetAdjustmentDialog | not instantiated in the dialog titled "Budget Adjustment" opened from Club > Finances |
| `AvgWageValue` | BudgetAdjustmentDialog | same |
| `servers` | OnlineLobbyBrowser | not opened: online state |
| `ContinentTabs` | AddNationsModal | not opened: probably a new-game flow |

The first five were observed with the Inspector (`atlas/reachability-observations.json`); the last two were excluded without opening. No reason beyond what is written was established. Whether the first five need a state change (an edit, a request) is a hypothesis.

## Hover-only cases found
- `BindableIntEditBox#thershold-edit-box` (layout AttributeColourSelectionTemplate): `color` is won by `.bindableeditbox:hover` (sheet AlwaysAppliedStyleSheet, line 3056) while the pointer is on it; the resting winner is `.bindableeditbox`. `hover_only: true`. The renderer draws the resting state, so the offline render shows a different colour. (`atlas/session-b/evidence/joins-targets/joins.jsonl`, seq 2522.)

## Gaps in the join, found by running it (the contract does not say these)
1. **Inherited properties.** `color` is inherited. The join looks for a winning rule on the element, then up the ancestors (`--inherit-levels N` on the evidence command). On the scored elements and targets, `color` reported `code` with 0 matching hits over 78 sheets and 188 coincidental hits; the value (e.g. `#EBEBEB`) is probably inherited from a sheet outside the index (the live root carries `UnityDefaultRuntimeTheme`), which is not a `code` source in any real sense. Not established.
2. **Initial values.** A transparent background, transparent borders and an opaque-white `-unity-background-image-tint-color` are initial values. The contract has no "default" source, so the join does not attribute them unless a rule gives them; they are listed in the diagnostics, not as `code`.
3. **Gradient colours.** `--start-colour` and `--end-colour` of an `SIGradient` are not in `resolvedStyle`; the plugin reads them from the component (`Accessors/SiGradient.cs`) and the join attributes them as properties.
4. **The tag colour is not `resolvedStyle.color`.** For `SIText_headlinesubtitle`, `color` comes from rule `.secondary-text-colour`; the tag `<color="#FFFFFF">` colours the glyphs and never appears in resolved style. The join attributes the tag as the property `rich-text-colour` (an interpretation of the contract's "live value comes from one complete colour tag").
5. **Hover lands on the deepest element.** Position chips are a transparent text element inside a filled container; hovering the text records the text's style, not the chip's fill. Chip fills need the pointer on the chip's edge. Not captured in this session.
6. **Ancestor styles are not recorded.** An observation carries `resolvedStyle` for the hovered element only; ancestors have names, classes and states.
7. **Inline layout styles.** The plugin reads inline values only for the ten contract properties. All 739 inline-bearing observations in the first run (`display`, `visibility`, `opacity`, `backgroundColor`) were runtime-set; none was stored in a layout's inline rule (133 named, indexed elements checked). Layout inline styles such as `width` or `flex` are outside the ten properties and were not read.
8. **Layout identity** comes from the index by element name: unique name gives the layout, several give `null` plus `candidates`, unnamed gives `null`. The asset source (`visualTreeAssetSource`, available on this build) is recorded as a hint only. Unnamed or duplicated elements (e.g. the SIGradient with no name, `SIText_headlinesubtitle` with several layouts) get `layout: null`.
9. **`enabled` and `selected`.** The `PseudoStates` enum on this build is `None, Active, Hover, Checked, Disabled, Focus, Root` (logged in the session header). `enabled` is derived as "not Disabled"; `selected` is listed in `unread_states`.

## Files named as changed during test 8
- Method A, first run, window 10:28:41Z to 10:32:59Z: none.
- First run, end state: `jackwicked2.fm` created 10:42:05Z (written to 10:42:09Z), mid-session, 11 minutes before the game quit at 10:53:29Z. Cause not confirmed (consistent with a manual Save As; autosave was unticked; no save line in the log).
- Method B control (no plugin loaded; the owner moved every plugin to `Desktop\plugins` and the game logged "0 plugins to load"), observed at 21:25:51Z against `test8-methodB-baseline.json`: **`Hubert Lapinski - Unemployed.fm` (new), `jackwicked2.fm` (changed), `last save overwrite backup.fm` (changed)**. These changed with no plugin of mine present, so they are excluded from the comparison and named here. The control was not a quiet load-and-quit: a new career file appeared.

## Environment changes found mid-session
- The owner moved the plugins out of `BepInEx/plugins`. The four plugins' DLLs are intact on the Desktop (hashes equal: AutoDev `ab059919…`, FM27Inspector `1c698c3d…`, FM27Atlas `2fc6293f…`). The plugin config files are no longer in `BepInEx/config` (only `BepInEx.cfg`). `app.hubert.fm27inspector.cfg` with the contract's hash `ad6b2013…` (AllowActions = true) is in no backup; the baseline copy (`9231f4bb…`) with AllowActions flipped does not reproduce it (`501780d3…`). On the next launch the Inspector will write a default cfg (AllowActions false).
- The repo source of the Inspector (0.5.1-capture) is not the deployed binary (0.2.2, sha256 `1c698c3d…`). The contract's parity data is from the deployed binary. If the Inspector is rebuilt before another session, its tool surface must be re-read.
