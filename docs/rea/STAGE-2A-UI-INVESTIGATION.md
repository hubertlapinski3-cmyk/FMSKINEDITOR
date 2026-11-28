# Stage 2A — FM27 UI and skinning investigation

Date: 2026-11-17  
Scope: investigation only. This report does not implement the skinning roadmap, change the UiDocument baseline, or validate an edit in a running game.

**Dated baseline update (2026-11-17):** after the owner-confirmed Steam verification, the current `GameAssembly.dll`, `global-metadata.dat`, `catalog.hash`, and 44 selected UI bundles matched the recorded set-C files. See [Stage 2A.1 build verification](STAGE-2A1-BUILD-VERIFICATION.md). The provisional wording below records the status at the original investigation and is superseded only for those matched files; no runtime claim is changed.

## 1. Executive summary

**CONFIRMED — static API surface:** the retained FM27 IL2CPP metadata contains Unity UIElements types including `UIDocument`, `VisualElement`, `PanelSettings`, `VisualTreeAsset`, and `StyleSheet`, as well as their declared properties and method names. The evidence is a metadata decode of files recorded as build 27.1.0.2505117 (“set C”), with hashes listed in section 2. Set C remains **provisional vanilla, verify pending**; these observations are not a fresh verification of the current installation.

**SUPPORTED — serialized UI and existing skin route:** the project’s UnityPy-based evidence describes serialized VisualTreeAssets, compositions, templates, stylesheets, tokens, images, and fonts. Existing project documentation describes a skin-folder route for USS/theme assets and a separate bundle-patching route for layout or bundle changes. Gate B remains the UiDocument baseline; its exact measured scope is Team Instructions at Large, not every screen or runtime hierarchy.

**UNKNOWN — runtime relationship and editability:** no runtime observation in this investigation links a named FM class to a particular visible screen, establishes that a metadata method executes, or proves that a given property/element accepts skin edits. Metadata presence is not evidence of invocation or editability. No game process was launched.

## 2. REA capabilities available

The live REA MCP server reports **rea-agents 6.9.0**, 255 MCP tools, 196 CLI commands, and 6 MCP prompts. `binary_session` reports no active binary target in this chat. The catalog exposes `inspect_il2cpp_metadata`, `inspect_analysis_view`, `inspect_artifact`, string/procedure search, and native-analysis tools. The retained metadata analysis was produced earlier and is available in [the Evidence JSON](evidence/fm27-set-c-il2cpp-20261117.json), rather than in this chat’s current REA memory.

| Capability | Stage 2A finding | Boundary |
|---|---|---|
| IL2CPP metadata inspection | **Available and previously used.** Version 39 metadata parsed; 143 images, 20,104 types, 143,695 methods, 91,932 fields, 29,135 properties, 381 events, 137,768 parameters, and 32,323 string literals were reported. | Static file evidence only. Binary/metadata pairing is structurally matched, not cryptographically proven. Generic method instances were not requested. |
| Type/class discovery | **Available.** Type names, namespaces, image ranges, member owner indexes, and nested-type indexes are present. | This is discovery, not proof a type is instantiated or used by FM27 gameplay. |
| Inheritance analysis | **Not established by this evidence.** The retained type rows include nested-owner indexes, but no base-type relationship was recorded. | Do not infer inheritance from class names or API conventions. |
| Fields, properties, methods | **Available at metadata-name/table level.** The evidence includes declaring-type indexes and names; separate type/parameter tables exist. | No C# reconstruction. This report does not claim complete resolved signatures for every member. |
| Cross-references / call graph | **Unavailable for this target in the current setup.** Native provider candidates are not configured: Ghidra (`GHIDRA_INSTALL_DIR` absent), Hopper (unsupported on Windows), IDA (invalid/unset registration), and Kuna (command unset). | The metadata decoder’s method-address links are not call edges or xrefs. |
| Native code / pseudocode | **Unavailable for this target.** Native-analysis tools require an opened target and a configured provider. | No native disassembly, pseudocode, or method-body control-flow analysis was done. |
| Strings | **Available in IL2CPP metadata.** The retained result contains 32,323 string-literal rows. | A string’s presence does not demonstrate a live screen or feature. No additional string search was run for this report. |
| Serialized resources / Unity bundles | REA’s generic artifact-inventory provider is available, but a Unity AssetBundle workflow was not established here. The project’s existing **UnityPy** pipeline and Gate B reports remain the evidence for serialized UI objects. | No REA bundle inspection or recursive dependency extraction was performed. |
| Runtime behavior | REA has runtime-related tools in its catalog, but no safe, build-qualified UI capture was performed in this stage. | No runtime observations; no game launch. |

**Evidence identity.** Retained record `ev_8e8ffc9f5443bc7393765eb6995011224edddbb937e34e391b4fa005f141ed26`; Evidence file SHA-256 `e8e6918d07a801b14e254fafa0926068fc6377b708ea2d503150c409bb804ce0`. Recorded input copies: `global-metadata.dat`, 15,803,356 bytes, SHA-256 `d6d7158370979a67dbc94db87ccfd7d624bb6d9ea7fba87b929ebd250ab02069`; `GameAssembly.dll`, 59,904,984 bytes, SHA-256 `3f4a26c4869d6429d2e73c276adc64bdfaf6f3c86ce44fe0de93d14683a5d7e9`. The investigation log records the copies under `%LOCALAPPDATA%\Temp\fmskin-rea-il2cpp-set-c-20261117`; original files reportedly re-hashed equal after that analysis. Build identity remains provisional pending Steam verification.

## 3. FM27 UI architecture findings

### Unity UIElements API

The metadata places these types in `UnityEngine.UIElementsModule.dll`:

- `UnityEngine.UIElements.UIDocument` (66 declared methods): properties include `panelSettings`, `parentUI`, `visualTreeAsset`, and `rootVisualElement`; method names include `OnEnable`, `RecreateUI`, `AddRootVisualElementToTree`, and hierarchy-change handlers.
- `UnityEngine.UIElements.PanelSettings` (75): properties include `themeStyleSheet`, `scaleMode`, `referenceResolution`, `screenMatchMode`, `clearColor`, and `visualTree`.
- `UnityEngine.UIElements.VisualTreeAsset` (68): methods include `Instantiate`, `CloneTree`, `ResolveTemplate`, and stylesheet-assignment methods; member names include `usings`, `templateDependencies`, `stylesheets`, and `slots`.
- `UnityEngine.UIElements.VisualElement` (426): metadata properties include resolved-style names such as `backgroundColor`, `backgroundImage`, border colors/widths, `display`, `fontSize`, margins, padding, alignment, dimensions, `visibility`, and text styling. Its rows also contain class-list and pseudo-state related members.
- `UnityEngine.UIElements.VisualElementAsset` (16) contains member names for classes, stylesheet paths, serialized data, and rule index. `UnityEngine.UIElements.StyleSheet` (92) contains rules, typed value tables, imports, and methods for reading/writing style values.

These are **CONFIRMED as declared API names in shipped metadata**. They do not show which FM27 code calls them, whether any particular panel uses them, the runtime tree, or whether a field/property can be influenced by a skin. The metadata has no recorded base-type graph, so relationships such as `VisualElement` inheritance are not established by this dataset.

### FM-specific types and per-area evidence

The FM-owned UI image `FM.UI.dll` contains named classes and data references. Useful examples from the retained type/method tables:

- `FM.UI.FMTacticsPanel` (type row 2432) declares names including `BindToDataInternal`, `OnAttachToPanel`, `OnGenerateItemVisualContent`, `DrawPitchMarkings`, `DrawPartnershipLines`, and `HandleClick`; its properties include template assets and tactical binding keys. **SUPPORTED** evidence that a custom tactics visual component and data-binding hooks are declared. It does not prove this class is instantiated on the normal tactics screen or that those methods run.
- `FM.UI.FMTacticsWithPhases` and `FM.UI.FMTacticsShirt` are named FM UI types. `FM.UI.TacticalTweakEntry` and tactics-related references/data handlers are also present. Names establish static types only.
- `FM.UI.PanelDrivenStylesheetConfig` declares stylesheet-data/panel fields and methods including `PanelOpening`, `PanelsOpenedChanged`, `PanelClosed`, and `OnProcessStylesheets`. `FM.UI.BindingSelectableStylesheetConfig` declares stylesheet-data/binding fields and `FindStyleSheet` / `TryProcessStylesheets`. These names support a **hypothesis** that style selection can depend on panel or binding state; no runtime selection behavior was observed.
- `FM.UI.FMNavigationManager` and `FM.UI.PanelHistoryManager` expose navigation/panel-history names. `FM.UI.GameWorldPanel` names panel references and panel-opening methods. These are not proof of the navigation architecture of a specific screen.
- `SI.Bindable.StreamedTable` declares row/header/factory template assets, sorting, resizing/reordering flags, and selection/binding properties. `SI.Bindable.StreamedTableView` has table configuration and column-related properties. These support the existence of a configurable table component API; there is no evidence here tying a specific FM table screen to a particular serialized table instance.
- FM types such as `SquadOverviewPlayerReference`, `MatchStatsReference`, `ClubReference`, `CompetitionStatsPlayerStatsReference`, and `CompetitionStatsTeamStatsReference` occur in the metadata. Their names suggest data/reference domains, not screen ownership or layout.

The existing serialized-bundle evidence is a different source class from the metadata above. Gate B’s measured set-B Team Instructions at Large inventory records 8 layouts, 8 inline stylesheet objects, 7 applied shared stylesheet objects, 5 template references, 69 rules, 71 tokens, 10 literal colours, 2 fonts, 4 images, 1 composition, 10 bundles, and 91 physical UI element locators. This is a direct serialized/derived inventory for one composition and its measured render inputs, not a game-wide or runtime inventory. See [UIDOCUMENT-GATEB.md](../UIDOCUMENT-GATEB.md), “Independent participating-set inventory.”

For build C, the existing bundle comparison records 7,487 layouts, 78 stylesheets by matched sheet name across B/C, and changes in match/tactics-related layouts and sheets. Set C remains provisional. See [BUILD-C-WHAT-MOVED.md](../BUILD-C-WHAT-MOVED.md), “Part 3” and “Style sheets.” These findings show serialized UI assets and style data exist; they do not establish all screens share the same implementation.

## 4. Important classes and relationships

| Item | Evidence | Classification and what it does not establish |
|---|---|---|
| `UIDocument` → `PanelSettings`, `VisualTreeAsset`, `rootVisualElement` | Property names and `RecreateUI`/hierarchy method names in `UnityEngine.UIElementsModule.dll` metadata. | **CONFIRMED** as declared API. A runtime relationship in FM27 is **UNKNOWN**. |
| `VisualTreeAsset` → templates, slots, stylesheets, clone/instantiate APIs | `usings`, `templateDependencies`, `slots`, `stylesheets`, `CloneTree`, `Instantiate`, `ResolveTemplate` names. Separately, UnityPy/Gate B records serialized layout/template links for the measured composition. | **CONFIRMED** API and measured serialized links in the Gate B target. Runtime instantiation is **UNKNOWN**. |
| `VisualElement` → USS-like resolved style properties and class/pseudo-state members | Metadata property/member names; Gate B separately measured stylesheet rules/tokens for one composition’s applied cascade. | **CONFIRMED** API names. Which FM nodes receive which runtime declarations is not established globally. |
| `FM.UI.FMTacticsPanel` → binding/template names and custom drawing method names | Type and method rows in retained IL2CPP metadata. | **SUPPORTED** as a declared custom component surface; screen ownership, invocation, exact inheritance, and modifiability are **UNKNOWN**. |
| `SI.Bindable.StreamedTable` / `StreamedTableView` → row, header, factory, and view configuration names | Type member rows in retained IL2CPP metadata. | **CONFIRMED** names exist. Table instance-to-screen mapping and skin acceptance are **UNKNOWN**. |
| `FMNavigationManager`, `PanelHistoryManager`, `GameWorldPanel` | Type/method/field names in `FM.UI.dll`. | **CONFIRMED** names exist; responsibility implied by names is **HYPOTHESIS** until call/reference or runtime evidence links them. |
| Player, squad, match, club, competition and analytics references | Named `FM.UI.*Reference` and data-handler types in metadata. | **CONFIRMED** static names. Do not call these screen classes or infer that these areas all use UIDocument/UIElements. |

## 5. Potential skinning opportunities

“Existing skin mechanism” below refers to the project’s documented skin-folder/USS/theme route. A separate bundle route exists in the app but changes game bundles; it is not treated as a skin-file capability. No opportunity below was tested in game during Stage 2A.

| Opportunity | What evidence supports | Relation to skin files | Status, in-game test, unknowns |
|---|---|---|---|
| Colours and backgrounds | Existing USS/token editing is documented; Gate B traced 71 tokens and 10 literal colours for its target. UIElements API names include `backgroundColor` and `backgroundImage`. | **Existing route:** token and stylesheet edits. | **SUPPORTED** for the measured skin workflow. No per-property/game acceptance test in this stage; affected screens and state-dependent wins remain unknown. |
| Borders and outlines | UIElements metadata has border color/width/radius and text-outline property names; serialized stylesheets exist. | USS may carry declarations, but metadata alone does not show FM’s rules use them or that they are accepted through the skin route. | **HYPOTHESIS** for additional elements/properties; not tested in game. Existing project evidence does not classify every outline/border property as supported. |
| Typography and fonts | Gate B’s measured inputs include 2 font assets; metadata names include `fontSize`, Unity font properties, text alignment/outline. | Font replacement and style edits are documented in the project; scope is constrained to existing asset/style hooks. | **SUPPORTED** for known font/token workflows; broad font styling/property compatibility is **UNKNOWN**. No game test here. |
| Spacing, sizing, alignment, positioning, visibility | UIElements metadata lists margins, padding, width/height, alignment, position, display, and visibility; serialized VisualTreeAssets and stylesheet rules are present. | Some values may be stylesheet declarations; structural geometry is also serialized layout data and may require the separate bundle route. | **HYPOTHESIS** for skin-file coverage beyond existing documented operations. No proof that arbitrary layout edits can be expressed in a skin file or accepted in game. |
| Icons and images | Gate B directly measured 4 image objects for its screen target; README/project docs describe image editing; icon and image bundles are tracked separately in the build comparison. | Existing skin image replacement is documented; image assignment sites and screen coverage vary. | **SUPPORTED** for established image replacement workflow; new image slots/assignments are **UNKNOWN**. No per-screen game check in this stage. |
| Component states | Metadata has class/pseudo-state related `VisualElement` members; Gate B explicitly notes its offline cascade does not apply runtime state selectors. | Existing USS selectors may describe states, but runtime state activation and selector matching were not observed. | **HYPOTHESIS**; not tested. The offline renderer’s state output is not runtime evidence. |
| Tables and lists | `StreamedTable` and `StreamedTableView` expose row/header/factory assets and column/view configuration names; UnityPy reports separate table-factory and table-view asset families in project notes. | USS could style existing table elements; changing row templates/configuration may require bundle/data-asset work. | **SUPPORTED** that tables have reusable metadata/config surfaces; exact skin-file editability and per-screen table mapping are **UNKNOWN**. No game test. |
| Reusable templates | `VisualTreeAsset` declares template, slot, clone, and instantiate APIs; Gate B measured 5 template references and 8 layouts for one target. | USS may style instantiated elements where selectors match; changing template structure/slot composition is not established as a skin-folder operation. | **SUPPORTED** for serialized templates in the measured bundle evidence; runtime reuse and skin-safe structural changes remain **UNKNOWN**. |
| Screen composition | Existing bundle evidence includes compositions, cells, optional slots and placement bindings. Gate B measured 1 composition, 5 bindings, and 6 optional slots for its target. | These are serialized composition assets, separate from the established USS/token route. Bundle patching is not a skin file. | **CONFIRMED** as serialized configuration in the measured target; in-game composition behavior and compatibility of edits were not tested here. |

## 6. Confirmed versus unverified findings

### CONFIRMED

- REA 6.9.0 is connected in the current chat; its live capability report identifies the Windows host, tool catalog, provider availability, and no currently open binary target.
- Retained build-C IL2CPP metadata decodes as version 39 and contains the recorded Unity UIElements API and FM/SI type/member names. Exact hashes and Evidence identity are in section 2.
- Existing UnityPy/Gate B evidence records serialized styles, templates, layout nodes, composition data, tokens, fonts, and images for the specific Team Instructions at Large target.
- Existing project documentation describes a supported skin-folder route and separately identifies the bundle route as game-file changing. README also marks the bundled ready-made themes as not yet checked in game.

### SUPPORTED

- UIElements offers a broad styling API surface; the project’s serialized stylesheet/token evidence and documented USS skin workflow make colours, some typography, and known image replacements the strongest evidence-backed skin-file opportunities.
- FM-specific table, navigation, panel, and tactics component names are present in metadata. Some names and method declarations support further targeted static investigation, especially `FMTacticsPanel` and the stylesheet configuration types.

### HYPOTHESIS

- Panel- or binding-driven stylesheet selection may affect states/screens, suggested by `PanelDrivenStylesheetConfig` and `BindingSelectableStylesheetConfig` member names.
- Additional USS layout properties, state styling, table layout, or template composition may be skin-customizable if the shipped sheets, selector reach, and game loader accept the edits.
- The FM-specific custom tactics panel may draw portions of the pitch and bind tactical data, suggested by its declared method names.

### UNKNOWN

- Which UI architecture each player-profile, squad, tactics, match, navigation, club, competition, and statistics screen uses; whether each uses UIElements, serialized UXML, another renderer, or a mixture.
- Runtime tree composition, actual call paths, method invocation, style precedence after runtime state changes, custom element creation, and class inheritance.
- Whether any additional property or structural edit is accepted by the current game through skin files, and whether existing skin behavior is verified against the current build.
- Current vanilla status of build C until Steam verification and re-hashing against the recorded manifest.

### NOT SUPPORTED by this investigation

- Claims that type presence proves a method executes, a class owns a screen, a property is skin-editable, or FM27 supports arbitrary code-driven UI changes.
- Claims that all listed screens share the same UI architecture.
- A complete native call graph, pseudocode reconstruction, or runtime UI observation.

## 7. Limitations of the investigation

- Build C (`27.1.0.2505117`) is explicitly provisional vanilla, verify pending. The recorded input hashes identify the analyzed files but do not prove they are the current or verified install.
- The retained REA evidence is static metadata. The binary/metadata pairing was structurally matched; it is not cryptographic build authentication. Generic method instances were not requested. No method bodies, call graph, or native pseudocode were analyzed.
- The current live REA session has no open target and no retained records in its memory. The report uses the existing immutable Evidence JSON and project documentation; it does not represent a new metadata run.
- Serialized bundle findings are limited to existing project evidence. Gate B’s detailed graph is one composition at one breakpoint; build-C comparison is provisional. No REA Unity-bundle scan or recursive asset closure was performed.
- No runtime capture, game launch, edit application, or in-game visual check was performed. Existing documentation itself labels some themes and breakpoints unverified or estimated.
- Type and member names can be misleading. In particular, data-reference classes are not screen classes, and an API setter does not establish which serialized or runtime sources control its value.

## 8. Recommended next investigation

1. After the owner confirms Steam verification, create a new read-only, build-qualified snapshot and record a manifest plus SHA-256 for `GameAssembly.dll`, `global-metadata.dat`, and the relevant UI bundles. Keep build C provisional until these match the verified install.
2. Use the available IL2CPP metadata views to inspect a small, evidence-led set of candidate classes: `FMTacticsPanel`, stylesheet configuration types, `FMNavigationManager`, and table components. Resolve exact fields/properties/method signatures and member relationships where the metadata permits; record unresolved relationships rather than inferring them.
3. Reconcile those candidates with existing UnityPy serialized assets for one named target at a time. Record bundle/CAB/PathID, template/style references, and sheet selectors separately from IL2CPP metadata. Start with a screen already covered by Gate B or a precisely identified tactics/match asset.
4. If native xrefs or pseudocode are necessary, configure an already-approved native provider in a separate setup task; do not treat the metadata address table as a call graph. If runtime evidence is required, plan a bounded, read-only capture with explicit effects and a verified build before observing anything.
5. Only after static/runtime linkage is established, define a narrow in-game skin-file edit check for one property and one screen. Record the exact input, output, game build, rollback, and observed result. Keep renderer/calibration baselines unchanged.

**Stage boundary:** this report stops at Stage 2A. It does not authorize or begin Stage 2B.
