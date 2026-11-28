# Stage 2B — Stylesheet selection and screen relationships

Investigation date: 2026-11-18  
Baseline: verified set C, FM27 `27.1.0.2505117`, catalog hash `ccf4d25f06156f55e54a3548a6a2bb2d`. The retained IL2CPP metadata and the 44 selected UI bundles were previously hash-matched to the owner-confirmed Steam-verified installation in [Stage 2A.1](STAGE-2A1-BUILD-VERIFICATION.md). No game files were changed and the game was not launched for this investigation.

## 1. Executive summary

The current evidence can identify serialized stylesheet assets by bundle, CAB, PathID, name and (where the AssetBundle container provides it) asset GUID. The panel-ID bundle also contains a reproducible panel-name/ID to VisualTreeAsset GUID mapping. A VisualTreeAsset directly points to its inline `StyleSheet`, so a limited structural path from a panel definition to its own inline sheet is established.

The complete chain **panel ID → panel-driven stylesheet configuration → shared stylesheet asset** is not established. IL2CPP metadata declares that `FM.UI.PanelDrivenStylesheetConfig` contains `PanelID` references, numeric IDs and stylesheet data, but no matching instance of that configuration was found in the 44 selected UI bundles or the relevant project-configuration bundle. Binding-based configuration data does exist: language and competition configuration objects serialize conditions and stylesheet asset references. Those records show configured alternatives, not that a condition was evaluated or a sheet applied at runtime.

For Studio, a reliable serialized asset browser and a partial panel-to-inline-sheet map are supported by evidence. A complete screen-to-effective-cascade map, including shared sheets selected by runtime state, remains unverified.

## 2. Investigation inputs and build identity

The metadata parent Evidence is `ev_0f1df19fcad97dca4dd52578df7c97027801e4b602647da2145caedb1f2de29d`. It records metadata version 39, metadata SHA-256 `d6d7158370979a67dbc94db87ccfd7d624bb6d9ea7fba87b929ebd250ab02069`, and `GameAssembly.dll` SHA-256 `3f4a26c4869d6429d2e73c276adc64bdfaf6f3c86ce44fe0de93d14683a5d7e9`. Evidence is static shipped-artifact metadata; it does not establish runtime behavior.

Serialized assets were read from `%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-C-ccf4d25f\StandaloneWindows64`. The selected UI bundle hashes below match the Stage 2A.1 record. `projectconfigurationassets_assets_all.bundle` was an additional relevant bundle in the full set-C manifest (2,826 bytes; SHA-256 `d459bb9c27de4a4a852c27d43f8ebabd38778e948abb74f1b78a393165906087`); it was not one of the 44 selected UI-bundle comparisons.

Inspection reused the existing UnityPy helpers and structures: `bundles.read_sheets`, `index_styles.sheet_entry`, `layout_export.read_panels`, `render.guids.GuidIndex`, and `uxml.Layouts`. UnityPy object identity is reported as the bundle’s serialized-file/CAB name plus PathID. No new parser was added.

REA’s `inspect_il2cpp_metadata` and retained `inspect_analysis_view` tools were available and used for the static type/member inspection.

## 3. REA metadata findings

### `FM.UI.PanelDrivenStylesheetConfig`

REA identifies this type at metadata type index 2265, with seven declared methods (indices 21845–21851). Relevant fields and signatures are:

| Member | Static metadata declaration |
|---|---|
| `m_stylesheetData` | `SI.UI.RulesBasedStyleSheetConfigBase+StylesheetData[]` |
| `m_panels` | `UnityEngine.AddressableAssets.AssetReferenceT<SI.Bindable.PanelID>[]` |
| `m_panelIDs` | `uint[]` |
| `PanelOpening(panel: SI.Bindable.PanelID, identifier: uint, key: SI.Bindable.Bindings.Key, rebindMethod: SI.Bindable.RebindMethod)` | returns `void` |
| `PanelsOpenedChanged()` | returns `void` |
| `PanelClosed(panel: SI.Bindable.PanelID, identifier: uint)` | returns `void` |
| `OnProcessStylesheets(scaleFactor: int)` | returns `void` |

These declarations establish that the type’s serialized shape can contain panel asset references, numeric IDs and stylesheet data, and that the metadata includes panel-event-named methods. They do **not** establish how the arrays correspond, which panel IDs are configured, which stylesheet asset is in a `StylesheetData` entry, or whether these methods run.

The related `SI.Bindable.PanelID` type (metadata type index 6624) declares `m_id: uint` and `m_panelDescription: PanelID+PanelDescription`; its metadata properties are `Description`, `ID` and `Title`. This is static type evidence for the identifier/description shape, separate from the serialized panel records.

### `FM.UI.BindingSelectableStylesheetConfig`

REA identifies this type at metadata type index 2259, with ten declared methods (indices 21812–21821). Its fields include:

| Field | Static metadata type |
|---|---|
| `m_binding` | `SI.Bindable.BindingPath[]` |
| `m_stylesheetData` | `FM.UI.BindingSelectableStylesheetConfig+StylesheetDataValue[]` |
| `m_bindingKey` | `SI.Bindable.Bindings+Key[]` |
| `m_scaleFactor` | `int` |
| `m_currentValue` | `FM.UI.BindingSelectableStylesheetConfig+StylesheetDataKey` |
| `m_hasBoundData` | `bool[]` |
| `m_indexedStylesheetdata` | `System.Collections.Generic.Dictionary<FM.UI.BindingSelectableStylesheetConfig+StylesheetDataKey, UnityEngine.AddressableAssets.AssetReferenceT<UnityEngine.UIElements.StyleSheet>[]>` |

`FindStyleSheet(stylesheetData: UnityEngine.AddressableAssets.AssetReferenceT<UnityEngine.UIElements.StyleSheet>[]&)` returns `bool`; `TryProcessStylesheets()` returns `void`; `OnProcessStylesheets(scaleFactor: int)` returns `void`. This is strong static evidence of a data structure for keyed stylesheet references and a lookup method. The member name alone does not show which key is used at runtime or whether any discovered asset is selected.

### Navigation-related declarations

`FM.UI.FMNavigationManager` (type index 1765) declares fields including `m_navigationUIDocument: UIDocument`, `m_navigationUISettingsAssetReference: AssetReferenceT<PanelSettings>`, and `m_navigationUIDocumentSourceAsset: AssetReferenceT<VisualTreeAsset>`, plus `MainPanel`. `FM.UI.PanelHistoryManager` (2173) declares history fields and methods such as `OnPanelOpening`, `OnPanelClosing`, `MoveToPanel`, and `OpenPanel`. `FM.UI.GameWorldPanel` (2191) declares references to dashboard, store and background panel settings and an addressable VisualTreeAsset preloader. These declarations place panel navigation and UI document/assets in FM UI metadata, but do not identify stylesheet selection for any screen.

Metadata view coverage includes fields, return types and parameter names/types. It did not provide a call graph or runtime traces for these methods. The declarations therefore remain separate from the serialized configuration records below.

## 4. Panel identifier findings

`ui-panelids_assets_all.bundle` contains 630 MonoBehaviour objects. The existing `layout_export.read_panels` reader extracted **624** records with unique `m_Name` values and 592 unique nonempty UXML GUIDs. Each normal panel record carries an `m_id` value and `m_panelDescription.uxml.m_AssetGUID`. Repeated GUIDs mean multiple panel definitions can refer to the same layout; panel name, numeric ID and layout GUID are not interchangeable keys.

The existing `GuidIndex` resolves the panel’s UXML GUID through the VisualTreeAsset AssetBundle container. For example:

| Panel definition | Panel bundle CAB / PathID | `m_id` | UXML GUID | Resolved VisualTreeAsset |
|---|---|---:|---|---|
| `SquadScreen` | `CAB-e16c6056a53390e132761eee07a04286` / `3231362464821714919` | `1355920640` | `191de70061e7d0448a95bb8ae4ec39ad` | `ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle`, `CAB-1ab8e16d7264cd64aba00192bdf91ea2`, PathID `-8846846942422787309`, `SquadScreen` |
| `MatchTactics` | same CAB / `-3453086097995130096` | `1648771639` | `f25b7e83699db3c4084b44d7b64a055c` | `ui-visualtreeassets_assets_matchvisualtreeassetpreload.bundle`, `CAB-50c66fe1f933fcfd7900beaedef011da`, PathID `5637082473195171217`, `MatchTacticsRoot` |
| `ClubScreen` | same CAB / `-8400298944281755695` | `3706171392` | `b154a8e11e0e7024595d07f0a86f9580` | `ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle`, `CAB-1ab8e16d7264cd64aba00192bdf91ea2`, PathID `-3741644877788538029`, `ClubScreen` |

These are **CONFIRMED serialized links**: panel definition → UXML GUID → VisualTreeAsset. They do not show that each panel is opened, nor do they identify the complete runtime stylesheet cascade.

The serialized `ui-globalnavigation_assets_all.bundle` (SHA-256 `46a02128b767ddf7b02ab824ca56eba1b4380f129fab9827f25f2128a3ed629f`) also contains `ClubManagerGlobalNavigationMap` (CAB `CAB-6fbed69fce25f8f99ecd8728508bb8ca`, PathID `964192730995352965`). Its second map row has `PanelID` PPtr `{m_FileID: 2, m_PathID: 3231362464821714919}` and `PanelSubTabsList` PPtr `{m_FileID: 0, m_PathID: -4955723548701225357}`. The global-navigation CAB’s external file ID 2 resolves to `CAB-e16c6056a53390e132761eee07a04286`, the panel-ID CAB; the target PathID is the `SquadScreen` record above. This is a **CONFIRMED serialized navigation-map → panel-definition link**. It connects navigation structure to a panel, but contains no stylesheet reference.

## 5. Stylesheet asset inventory

The set-C style bundles contain identifiable serialized `StyleSheet` objects. Counts below come from the existing UnityPy stylesheet reader; the repeated `default` name is distinguished by bundle.

| Bundle | Sheets | Examples and observations |
|---|---:|---|
| `ui-styles_assets_common.bundle` | 5 | `SIStyles` (632 rules), `default` (383), `IGEStyles`, `FigmaStyleVariables`, `UnityDefaultRuntimeTheme` |
| `ui-styles_assets_default.bundle` | 44 | `default` (383), `AlwaysAppliedStyleSheet` (5,620), `AnimationStyles` (68), `SquadStyles` (20), `TableStyles` (14), `Bundesliga` (22), `FMStyles`, `FMColours`, `FMImages_SVG`, language variants |
| `ui-styles_assets_match.bundle` | 1 | `MatchUIStyles` (171) |
| `ui-styles_assets_1x.bundle` through `_4x.bundle` | 7 each | Scale-specific `FMImages_*`, `FMCImages_*`, and controller-icon sheets |

Examples with exact serialized locators:

| Sheet | Bundle / CAB / PathID | SHA-256 of bundle |
|---|---|---|
| `SIStyles` | `ui-styles_assets_common.bundle` / `CAB-13b5ba58a39383c6bff6b292627313b1` / `-6275161654120610136` | `8a95687e800f996b0234d7c5a039da17e578f14834eeb97054aeaf138870baea` |
| `AlwaysAppliedStyleSheet` | `ui-styles_assets_default.bundle` / `CAB-dd59d2df87468740f8e943f25099ef9a` / `-1868520061851585845` | `44f92ef5b5bc0537e3821cbf963aab2fa25563e1b9695895337d26cc0fc914a7` |
| `SquadStyles` | same default bundle and CAB / `1099279884915303475` | same default-bundle hash |
| `MatchUIStyles` | `ui-styles_assets_match.bundle` / `CAB-1f2b1b3b0b942888a26d5f4f7b6117b4` / `-2423163402758071834` | `309a1834c44b3a5658f9488758f6b4e071bde8b9ebb02dabdd2a01880b834108` |
| `FMImages_2x` | `ui-styles_assets_2x.bundle` / `CAB-8967588a82212b5f6beb613dc3aa6200` / `-4949728900041558089` | `acfd796d88a0132d74611b85bc498c704dbe9ceaa386e168a14f11f369f8ccf5` |

**CONFIRMED:** the objects can be identified as serialized stylesheet assets. Asset names and bundle placement alone do not prove whether a sheet is applied globally, to one screen, or only under a condition.

## 6. Panel-to-stylesheet relationships

### Direct inline-sheet path

The existing `uxml.Layouts` reader follows a VisualTreeAsset’s `inlineSheet` pointer to the inline `StyleSheet` object in the same serialized file. This creates a direct, reproducible **panel definition → VisualTreeAsset → inline StyleSheet** path for the examples above:

| Panel | VisualTreeAsset | Inline sheet locator | Serialized rule count |
|---|---|---|---:|
| `SquadScreen` | `SquadScreen`, PathID `-8846846942422787309` | same CAB, PathID `3611671695009618707`, name `inlineStyle` | 0 |
| `MatchTactics` | `MatchTacticsRoot`, PathID `5637082473195171217` | same CAB, PathID `8899500847156489617`, name `inlineStyle` | 0 |
| `ClubScreen` | `ClubScreen`, PathID `-3741644877788538029` | same CAB, PathID `-489723093474075821`, name `inlineStyle` | 4 |

Inline sheets with zero rules still establish the serialized pointer, not visible styling. A screen’s tree can also include reusable templates; this investigation did not trace every template/style dependency for these examples.

### Configuration-to-stylesheet paths

The serialized configuration records below contain direct asset GUID references, and the style bundle AssetBundle containers resolve those GUIDs to named sheet objects. They establish **configuration → stylesheet asset** links, but none of these records includes a panel ID.

| Serialized configuration object | Serialized selection data | Resolved sheet assets |
|---|---|---|
| `LanguageStylesheetConfig`, `ui-styles_assets_default.bundle`, CAB `CAB-dd59d2df87468740f8e943f25099ef9a`, PathID `6504317856379828467` | `LoadIfLTR` / `LoadIfRTL` flags | `LanguageDirectionLTRCombined`, PathID `-1992280606888706544`; `LanguageDirectionRTLCombined`, `-2496440575172780448` |
| `LanguageNameOrderStylesheetConfig`, same CAB, PathID `7566322451485307192` | `LoadIfGivenNameFirst` / `LoadIfSurnameFirst` flags | `LanguageNameOrderGivenFirst`, PathID `-8879420418903872120`; `LanguageNameOrderSurnameFirst`, `2523830429155270207` |
| `MatchWCCompetitionStylesheetConfig`, `ui-styles_assets_.bundle`, CAB `CAB-e5fc96f80d62dcd1dc7df6a5cd21a4a4`, PathID `8390209347735627751` | binding paths `game.GameCurrentManager.NextManagedFixture.Competition.UniqueId` and `game.CurrentGameYear`; expected-value rows `[1301385]` and `[1301385, 2026]` | `FIFAWC`, default-bundle PathID `2964067609373950743`; `FIFAWC2026`, PathID `-4766775313400212402` |
| `EditorOnlySheetsWillNotBeProvidedConfig`, `projectconfigurationassets_assets_all.bundle`, CAB `CAB-d5dd5b4fafb6e59f6be09c95e9e4b263`, PathID `-416584961952353436` | one `StyleSheetRef` | `SIStyles`, common-bundle PathID `-6275161654120610136` |

The GUID-to-sheet mappings are **CONFIRMED serialized references**. That a condition is evaluated, that the corresponding stylesheet becomes active, or that a particular visible screen uses it is **UNKNOWN** here.

The scan of all 44 selected UI bundles plus `projectconfigurationassets_assets_all.bundle` found no serialized MonoBehaviour with both `m_panelIDs` and `m_stylesheetData`, and no instance matching the `BindingSelectableStylesheetConfig` field shape. This is a bounded result for those files, not evidence that no such instance exists anywhere in the game’s full asset set.

## 7. Binding/state-dependent stylesheet findings

There are two distinct evidence classes:

1. **Static IL2CPP metadata:** the `BindingSelectableStylesheetConfig` declaration contains bindings, keys and addressable stylesheet arrays; `FindStyleSheet` is declared to return `bool`. `PanelDrivenStylesheetConfig` contains panel-ID references, numeric IDs and stylesheet data. No metadata call graph or runtime invocation was established.
2. **Serialized configuration objects:** the language and match-competition examples above store condition fields or binding paths alongside stylesheet GUID references. These establish authored alternatives and direct object links. They are not evidence that selection logic ran.

The serialized examples do not establish that `MatchWCCompetitionStylesheetConfig` is an instance of `BindingSelectableStylesheetConfig`; similar roles or field names are insufficient to make that type attribution. Likewise, the serialized set examined does not provide a `PanelDrivenStylesheetConfig` instance to connect a specific panel ID to one of its sheet references.

**Conclusion:** binding/condition-based configuration is supported as a static authored pattern; runtime selection is unknown. Panel-state stylesheet selection is a metadata-supported hypothesis without a matching serialized instance in the examined subset.

## 8. Evidence-backed relationship map

| Relationship | Evidence | Status / confidence |
|---|---|---|
| Panel definition `m_Name` / `m_id` → `m_panelDescription.uxml` GUID | `ui-panelids_assets_all.bundle` serialized object; 624 rows from existing `read_panels` structure plus inspected `m_id` | **CONFIRMED**, direct serialized fields |
| Global navigation map row → `PanelID` object | `ClubManagerGlobalNavigationMap` PPtr plus external file-ID table resolving to the panel-ID CAB; SquadScreen target PathID | **CONFIRMED**, direct serialized PPtr |
| UXML GUID → VisualTreeAsset object | VisualTreeAsset AssetBundle container resolved by existing `GuidIndex`; examples in section 4 | **CONFIRMED**, direct container lookup |
| VisualTreeAsset → inline StyleSheet object | `inlineSheet.m_PathID` in VTA; resolved within the same CAB by existing `Layouts.load` structure | **CONFIRMED**, direct serialized pointer |
| Panel ID → inline stylesheet object | Composition of the three direct links above | **CONFIRMED** for the demonstrated records; completeness across all templates and runtime instantiations is **UNKNOWN** |
| `PanelDrivenStylesheetConfig` → `PanelID[]` and stylesheet data | IL2CPP field types in Evidence `ev_0f1df19...` | **CONFIRMED** as a type declaration; no serialized instance or specific panel-to-sheet entry established |
| Language/competition configuration → named stylesheet asset | Configuration `StyleSheetRef` GUID plus exact AssetBundle-container match | **CONFIRMED**, direct serialized references |
| Panel ID → panel-driven config → shared stylesheet | No instance/path connecting these records in the examined subset | **UNKNOWN** |
| Binding condition → selected active sheet at runtime | Serialized conditions exist; no runtime observation | **UNKNOWN** |
| Stylesheet → visible screen’s effective cascade | No build-qualified live screen observation in this stage | **UNKNOWN** |

Do not collapse the direct inline-sheet map and the separate shared configuration references into one graph. The serialized evidence does not connect those branches.

## 9. Answers to the nine Studio questions

| Question | Finding |
|---|---|
| 1. Can stylesheet assets be identified reliably? | **CONFIRMED.** Serialized StyleSheet objects have bundle, CAB, PathID and name; configuration GUIDs can be resolved through the matching bundle container. This identifies assets, not where they are active. |
| 2. Can panel IDs be identified reliably? | **CONFIRMED.** The panel bundle yields 624 named definitions with numeric `m_id` and UXML GUIDs. Repeated GUIDs mean layout GUID is not a unique panel key. |
| 3. Can panel IDs be mapped to stylesheet assets? | **SUPPORTED, partial.** Direct panel→VTA→inline-sheet mapping is confirmed for inspected records. A complete map to shared/config-selected sheets is **UNKNOWN**. |
| 4. Can shared sheets be distinguished from screen-specific sheets? | **SUPPORTED, structurally.** A VTA has a linked inline sheet object; separately bundled StyleSheets and configuration references are identifiable. A VTA can be referenced by multiple panel definitions, and the full screen reach and runtime scope of any sheet are **UNKNOWN**. |
| 5. Can binding/state-selected sheets be identified? | **SUPPORTED as configuration.** Language and competition records serialize condition/binding data and exact sheet references. Which branch is selected at runtime is **UNKNOWN**. `BindingSelectableStylesheetConfig` has no matching serialized instance in the scanned subset. |
| 6. Can we determine which sheet affects a particular visible screen? | **UNKNOWN** for the effective cascade. Static inline rules can be tied to a VTA, but panel opening, root-attached sheets, conditional selections, templates and runtime state were not observed as a complete chain. |
| 7. Can selectors or tokens affecting that screen be identified? | **SUPPORTED for static tree/rule analysis.** Existing UXML/USS tooling can associate serialized element classes and inline rules; the complete active shared-sheet cascade and runtime-added classes remain **UNKNOWN**. |
| 8. What can current evidence support in Studio? | Asset inventory and locators; panel-ID-to-layout links; direct inline-sheet links where present; configuration-to-sheet links with explicit condition metadata; evidence labels that separate direct links from inferred/runtime claims. Do not present these as a complete “styles affecting screen” answer. |
| 9. What is needed for remaining capabilities? | Locate relevant configuration instances in the wider asset set and link their PanelID references to panel definitions; trace all template and shared-sheet references for a named screen; obtain a build-qualified runtime observation of opened screens and attached sheets/state; then validate selector matching against the observed tree and active cascade. |

## 10. Confirmed findings and unresolved hypotheses

### Confirmed

- Set-C stylesheet objects and panel definitions have stable serialized locators; the principal style, panel-ID, navigation and global-navigation bundles are in the previously matched set-C UI inventory.
- `PanelDrivenStylesheetConfig` metadata declares both `PanelID` asset references and stylesheet-data fields. Its event-like methods have the signatures listed above.
- `BindingSelectableStylesheetConfig` metadata declares binding/key-indexed `StyleSheet` asset-reference arrays and `FindStyleSheet`.
- The serialized language and World Cup configuration records contain exact condition/binding data and GUIDs resolving to named sheets.
- The panel-ID bundle directly links example screen IDs to VisualTreeAssets; those trees directly link to inline StyleSheet objects.

### Unverified or unresolved

- Whether either target configuration class is instantiated in other game bundles, and how configuration assets are registered or reached.
- Whether numeric `m_panelIDs` correspond positionally to the `m_panels` references or `m_stylesheetData` rows.
- Whether declared methods execute, which bindings/state values are live, and which stylesheet branch wins.
- Which shared sheets are attached to each visible screen and in what order for the verified build.
- Whether a serialized selector/token matches a node that is actually visible after runtime templates, data and state are applied.
- Runtime stylesheet editability or acceptance by the game; this stage did not test either.

## 11. Recommended next investigation

In a separate authorized stage, first locate concrete instances of the two configuration types and resolve all of their `StyleSheetRef` and `PanelID` asset references using the existing inventory. For one named screen, join the panel definition, VTA, template references, inline sheet and candidate shared-sheet configurations, recording each link independently. If a suitable build-qualified runtime observation is available, compare its root/element stylesheet list and active state with that static graph. Keep runtime observations separate and do not infer a runtime call from the metadata declarations.

