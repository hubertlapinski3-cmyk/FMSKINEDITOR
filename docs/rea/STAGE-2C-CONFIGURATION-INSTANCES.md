# Stage 2C — Stylesheet configuration instances

Investigation date: 2026-11-18  
Source: archived set-C AssetBundles under `%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-C-ccf4d25f\StandaloneWindows64`. No game files were changed and the game was not launched.

## 1. Executive summary

The full set-C AssetBundle scan found **three concrete `FM.UI.BindingSelectableStylesheetConfig` instances** and **no `FM.UI.PanelDrivenStylesheetConfig` instance** by serialized script identity. The three binding-selectable objects contain 17 `StyleSheetRef` entries across their data rows; those entries use 10 unique GUIDs, and every GUID resolves through an AssetBundle container to a named stylesheet object.

The PanelDriven type has no `MonoScript` entry in the set-C MonoScripts bundle, and the scan found no MonoBehaviour with its expected `m_panels` or `m_panelIDs` fields. Thus no serialized panel-driven data was available to connect a particular panel to a shared sheet. The binding-selectable instances also contain no panel ID field or direct SquadScreen reference.

For SquadScreen, the chain therefore stops between its panel definition and any configuration instance. The separate direct path from the panel definition to its VisualTreeAsset and empty `inlineStyle` sheet remains confirmed by Stage 2B; it is not a shared stylesheet selection link.

## 2. Search scope and bundle coverage

The scan covered all **537 `*.bundle` files** in the set-C `StandaloneWindows64` archive (4,215,696,670 bytes total), including the 44 previously selected UI bundles and the non-UI bundles. UnityPy enumerated **260,558 serialized object records**, including **45,706 MonoBehaviour records** whose typetrees were read, and **528 MonoScript objects**. There were **0 bundle-load errors** and **0 MonoBehaviour typetree errors**.

The full set-C manifest is `%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-C-ccf4d25f\MANIFEST.json`. The additional `globalobjects_assets_all.bundle` and MonoScripts bundle were hash-checked against this archived set-C manifest; they are outside Stage 2A.1’s 44-bundle comparison to the current Steam installation. Findings below are therefore attributed to the archived set-C baseline and are not a claim that every additional bundle was current-installation matched.

### Serialized type identity method

The set-C bundle `f87a5c426c04c02c5c32c1ef21ae2ad6_monoscripts.bundle` contains MonoScript records with `m_Namespace`, `m_ClassName`, `m_AssemblyName`, and `m_PropertiesHash`. For a concrete component, its serialized `MonoBehaviour.serialized_type.old_type_hash` was matched to the MonoScript `m_PropertiesHash`, then corroborated by its serialized `m_Script` PPtr resolving through the external CAB reference to that MonoScript PathID. Object names and field shape were not used as type identity.

The bundle contains a `FM.UI.BindingSelectableStylesheetConfig` MonoScript (assembly `FM.UI`, PathID `3516199494633267052`, properties hash `8281d46c040148eb42e10c121a2b847f`). It contains **no** `FM.UI.PanelDrivenStylesheetConfig` MonoScript. Across all 45,706 MonoBehaviours, 15,400 serialized type hashes did not match any of the 528 bundled MonoScript property hashes. Those unmatched records were not attributed to either requested type by name or field resemblance.

## 3. Configuration instances found

All three concrete instances have a verified script identity: namespace `FM.UI`, class `BindingSelectableStylesheetConfig`, assembly `FM.UI`. Each `m_Script` reference is `{m_FileID: 1, m_PathID: 3516199494633267052}` and resolves through the MonoScripts CAB `CAB-fc8152feac56ad0820e6a5a36e9b5092`.

| Serialized object name | Bundle / SHA-256 | CAB / PathID | Type identity |
|---|---|---|---|
| `MatchCompetitionStylesheetConfig` | `globalobjects_assets_all.bundle` / `26cc39c17b267c7bb6b126e8e7ecf4206ba10de758b5f991427a6b89500feb5d` | `CAB-1e7757cf82b35ce8ff523c97d850601a` / `-3433514445913930008` | **CONFIRMED** as `FM.UI.BindingSelectableStylesheetConfig` by script PPtr and type-hash match |
| `TransferDeadlineDayStylesheetConfig` | same bundle and SHA-256 | same CAB / `-497914075620475493` | **CONFIRMED** as `FM.UI.BindingSelectableStylesheetConfig` by script PPtr and type-hash match |
| `MatchWCCompetitionStylesheetConfig` | `ui-styles_assets_.bundle` / `1ca70c0d77d357b9b0f079f1ecf7ecc885123387517569df33b5146d22eea987` | `CAB-e5fc96f80d62dcd1dc7df6a5cd21a4a4` / `8390209347735627751` | **CONFIRMED** as `FM.UI.BindingSelectableStylesheetConfig` by script PPtr and type-hash match |

The object name is a serialized label; the type conclusion comes from the MonoScript identity described above. `globalobjects_assets_all.bundle` is 145,051 bytes. `ui-styles_assets_.bundle` is 1,908 bytes.

No concrete PanelDriven instance was identified. Its exact class name is absent from the 528-object MonoScript catalogue, and a full scan found zero MonoBehaviours with either `m_panels` or `m_panelIDs`, alone or alongside `m_stylesheetData`. Classification: **NOT FOUND** in this set-C AssetBundle scope. Unmatched MonoBehaviour script hashes remain an explicit limitation, not candidates assigned to PanelDriven.

## 4. Panel-driven configuration analysis

REA metadata Evidence `ev_0f1df19fcad97dca4dd52578df7c97027801e4b602647da2145caedb1f2de29d` from the verified `global-metadata.dat` identifies `FM.UI.PanelDrivenStylesheetConfig` at type index 2265. It declares `m_stylesheetData: SI.UI.RulesBasedStyleSheetConfigBase+StylesheetData[]`, `m_panels: AssetReferenceT<SI.Bindable.PanelID>[]`, and `m_panelIDs: uint[]`, plus the methods recorded in Stage 2B. This proves a static type/member declaration only.

There is no serialized instance to inspect in the scanned 537 bundles. Consequently:

- No `m_panels` PPtr was available to resolve to a `PanelID` object.
- No `m_panelIDs` numeric value was available to compare with panel definitions.
- No panel-driven `m_stylesheetData` row or stylesheet reference was available.
- No positional or keyed relationship among those fields can be established from this bundle scan.

The serialized PanelID records and the metadata declaration remain separate evidence branches.

## 5. Binding-selectable configuration analysis

The three verified instances serialize `m_binding` and `m_stylesheetData`. Their serialized field lists do not include `m_bindingKey`, `m_indexedStylesheetdata`, `m_currentValue`, or `m_hasBoundData`, despite those names appearing in the IL2CPP type declaration. Those fields were not treated as serialized data for these objects.

| Instance | Serialized `m_binding` paths | Stylesheet-data rows |
|---|---|---:|
| `MatchCompetitionStylesheetConfig` | `game.GameCurrentManager.NextManagedFixture.Competition.UniqueId` | 14 |
| `TransferDeadlineDayStylesheetConfig` | `human.HumanOptedInToTransferDeadlineDay` | 1 |
| `MatchWCCompetitionStylesheetConfig` | `game.GameCurrentManager.NextManagedFixture.Competition.UniqueId`; `game.CurrentGameYear` | 2 |

Every `m_stylesheetData` row contains its own `ExpectedValue` array and `StyleSheetRef` asset GUID. This directly pairs a row’s expected-value data with its serialized sheet reference. The objects do not serialize an explicit binding index/key on each row. In particular, the field layout alone does not prove that list positions map one-to-one to binding paths or show how multiple binding values are evaluated. No condition evaluation or active selection was observed.

### Serialized expected values and sheet GUIDs

For `MatchCompetitionStylesheetConfig`, 14 rows resolve to seven distinct sheet GUIDs:

| Expected value(s) | Resolved sheet |
|---|---|
| `[22]`, `[23]`, `[92030194]` | `Bundesliga` |
| `[12]`, `[13]`, `[14]`, `[1301427]`, `[1301429]` | `EFLChampionship` |
| `[11]` | `PremierLeague` |
| `[1301394]` | `UEFAChampionsLeague` |
| `[1301396]`, `[31051584]` | `UEFAEuropa` |
| `[1301397]` | `UEFASuperCup` |
| `[2000179924]` | `UEFAUWCL` |

For `TransferDeadlineDayStylesheetConfig`, `[1]` is stored beside the `TransferDeadlineDay` sheet reference.

For `MatchWCCompetitionStylesheetConfig`, `[1301385]` is stored beside `FIFAWC`, and `[1301385, 2026]` is stored beside `FIFAWC2026`.

These are **CONFIRMED serialized row contents**. Their runtime meaning and whether any row is selected are **UNKNOWN**.

## 6. Resolved stylesheet references

The three objects contain 17 serialized `StyleSheetRef` entries using 10 unique GUIDs. All **10/10 unique GUIDs** resolve through an AssetBundle `m_Container` entry to one StyleSheet object. There are **0 unresolved stylesheet GUIDs** in these instances.

All resolved objects are in `ui-styles_assets_default.bundle`, SHA-256 `44f92ef5b5bc0537e3821cbf963aab2fa25563e1b9695895337d26cc0fc914a7`, CAB `CAB-dd59d2df87468740f8e943f25099ef9a`:

| Stylesheet asset | PathID | GUID source |
|---|---:|---|
| `Bundesliga` | `1414006635091774945` | `3345c19162c3fb5498274230b1000eb2` |
| `EFLChampionship` | `4498040244368129969` | `ffc03703521f6624681a13365ed8966a` |
| `PremierLeague` | `-7498547748409194993` | `df329563b24d4f6f975c39642588d376` |
| `UEFAChampionsLeague` | `-3224545448518462071` | `d025a862bcf74c67b5b7ae2c05f9e9a6` |
| `UEFAEuropa` | `-4964436440049412664` | `573e4ff4e276488a904c56a8227a9b01` |
| `UEFASuperCup` | `8864047316477746425` | `54d3d75f3ca94db7a3ccb53936f57246` |
| `UEFAUWCL` | `-8894771285732462100` | `fe2293d681ee48d5a3c6593f2bb78654` |
| `TransferDeadlineDay` | `-6763243220519749214` | `2c36f30cad52d634cb4895743e02ba08` |
| `FIFAWC` | `2964067609373950743` | `aafae83fe3e94e15ad2dea31a8d70c27` |
| `FIFAWC2026` | `-4766775313400212402` | `a771e392423146f48335e0d6789067ce` |

The direct chain **configuration row → StyleSheet GUID → named StyleSheet asset** is **CONFIRMED**. It does not identify a panel or establish that the asset is active on any screen.

## 7. SquadScreen relationship analysis

Stage 2B established this independent serialized path:

`SquadScreen` panel definition (`m_id` `1355920640`, panel PathID `3231362464821714919`) → UXML GUID `191de70061e7d0448a95bb8ae4ec39ad` → VisualTreeAsset `SquadScreen` (PathID `-8846846942422787309`) → inline `StyleSheet` `inlineStyle` (PathID `3611671695009618707`, zero rules).

No edge from that `PanelID` to a configuration instance was found. None of the three BindingSelectable instances carries a panel reference, and no PanelDriven instance was found. The configuration rows’ references to competition or user-setting paths do not establish a SquadScreen relationship. The inline sheet path remains direct but separate from the shared stylesheet assets listed in section 6.

Therefore the requested chain **SquadScreen PanelID → configuration instance → shared stylesheet** is **NOT ESTABLISHED**. It breaks at **PanelID → configuration instance**; there is also no direct evidence from any of these configs to SquadScreen’s inline sheet.

## 8. Evidence-backed relationship map

| Source | Target | Evidence | Status |
|---|---|---|---|
| `BindingSelectableStylesheetConfig` MonoScript | Three serialized MonoBehaviours | MonoScript class/namespace/assembly, matching properties/type hash, and each object’s resolving `m_Script` PPtr | **CONFIRMED** identity |
| Each configuration `m_stylesheetData` row | Row’s StyleSheet GUID | Serialized `ExpectedValue` and `StyleSheetRef` fields | **CONFIRMED** direct row structure |
| Each unique StyleSheet GUID | Named StyleSheet object | Matching AssetBundle `m_Container` entry; bundle/CAB/PathID recorded above | **CONFIRMED** direct asset lookup |
| `PanelDrivenStylesheetConfig` metadata type | Any serialized instance | No matching MonoScript identity or panel-shaped object in scanned archive | **NOT FOUND** in scope |
| SquadScreen panel definition | SquadScreen VisualTreeAsset | Stage 2B panel UXML GUID and VTA bundle-container mapping | **CONFIRMED** direct serialized link |
| SquadScreen VisualTreeAsset | Its inline `inlineStyle` object | `inlineSheet.m_PathID` in that VTA’s CAB | **CONFIRMED** direct serialized link |
| SquadScreen panel definition | One of the three binding-selectable config instances | No direct serialized reference found | **NOT FOUND** in scanned scope |
| Binding-selectable config instance | Runtime-selected sheet or visible screen | No runtime observation | **UNKNOWN** |

The static configuration-to-sheet branch and the SquadScreen-to-inline-sheet branch remain separate; no complete panel-to-shared-sheet graph is implied.

## 9. Unresolved references and limitations

- No stylesheet GUID in the three identified instances was unresolved. No panel IDs or panel references were serialized on these instances.
- The scan covered the archived set-C AssetBundles, not every non-bundle Unity data file. Stage 2A.1 matched 44 selected UI bundles against the active owner-verified installation; the added `globalobjects` and MonoScripts bundles are identified by the set-C archive manifest only.
- `PanelDrivenStylesheetConfig` is present in IL2CPP metadata but absent from the 528 MonoScript records. The 15,400 MonoBehaviour records whose type hashes do not map to those MonoScript properties hashes remain unclassified; they were not labeled as target instances. No object-tree read failed.
- Binding configuration fields reveal serialized alternatives and references but not selection algorithm details, binding-to-row indexing, runtime evaluation, precedence, attachment, or screen effects.
- Asset GUID resolution identifies a serialized StyleSheet object. It does not prove the stylesheet is loaded, selected, or applied.
- SquadScreen’s zero-rule inline sheet and the separate configuration references do not establish its effective runtime cascade.

## 10. Recommended next investigation

Use a separate read-only investigation to locate the `PanelDrivenStylesheetConfig` MonoScript identity or registration source outside the scanned AssetBundles, then inspect any corresponding non-bundle Unity serialized data if available. For the binding configuration instances, determine whether existing metadata or project indexes explicitly encode binding-to-row correspondence. Keep those static links separate from any later, build-qualified runtime observation. Do not treat the three condition-bearing configurations as evidence that their conditions ran.

