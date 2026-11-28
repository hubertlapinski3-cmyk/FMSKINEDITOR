# Profile tabs: clickable ancestors, actions and candidate panels (L1)

Read-only from the H2/I2 trees, the layout dump and the existing IL2CPP evidence. No launch, no decompiler.

## Tab table

The labels are unnamed `SIText` children of `secondary-navigation-tab-text` elements in `OverviewTitleBar`
(panel asset `OverviewTitleBar`). The first clickable ancestor:

| label | ancestor name | type | classes | path |
|---|---|---|---|---|
| Overview | (none) | SIButton | sibutton navigatable HasSIClickable sitext-hover-cursor navigation-_navigation-dropdown-menu_item_base-default margin-horizontal-global-gap-none align-items-center secondary-navigation-padding-box no-margin flex-no-shrink-class | P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/0/0/0/0/0 |
| Personal | (none) | VisualElement (`SelectionField`) | si-dropdown__selection-field HasSIClickable | P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/1/0/0/0/1/0/0 |
| Contract | (none) | VisualElement (`SelectionField`) | si-dropdown__selection-field HasSIClickable | P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/2/0/0/0/0/0/0 |
| Transfer | (none) | VisualElement (`SelectionField`) | si-dropdown__selection-field HasSIClickable | P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/3/0/0/0/0/0/0 |
| Development | (none) | VisualElement (`SelectionField`) | si-dropdown__selection-field HasSIClickable | P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/4/0/0/0/0/0/0 |
| Performance | (none) | VisualElement (`SelectionField`) | si-dropdown__selection-field HasSIClickable | P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/5/0/0/0/0/0/0 |
| Career | (none) | VisualElement (`SelectionField`) | si-dropdown__selection-field HasSIClickable | P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/6/0/0/0/0/0/0 |
| Comparison | (none) | SIButton | sibutton navigatable HasSIClickable sitext-hover-cursor navigation-_navigation-dropdown-menu_item_base-default margin-horizontal-global-gap-none align-items-center secondary-navigation-padding-box no-margin flex-no-shrink-class | P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/7/0/0/0/0 |
| More | SecondaryTabDropdownButton | SIDropdown | secondary-navigation-tab-dropdown align-items-center navigatable-no-cursor HasSIClickable | P1/0/3/0/0/0/0/2/0/1/1/0/0/2/0/0/0/0 |

Overview and Comparison are direct SIButtons. Personal..Career are items inside the collapsed
`SecondaryTabDropdownButton` (their ancestor is the dropdown's SelectionField), so they need an option selection,
not a click on the label. More is the dropdown itself.

## Action per tab

- Overview, Comparison: the existing `click` action on the SIButton (path + `expect` text fragment, which matches
  the descendant SIText). It uses `SIButton.SimulateButtonClick`; no bare ClickEvent. Found (the plugin already
  dispatches SIButton).
- Personal, Contract, Transfer, Development, Performance, Career: `SIDropdown.TrySetSelectedValue` with the exact
  option text, the same mechanism the promoted More overflow uses. Missing: a nav-policy entry/role for this
  OverviewTitleBar dropdown; the existing `moreOverflow` points at `SecondaryTabDropdownButton` inside
  `SecondaryNavigationBar`, not this profile bar.
- More: opening the dropdown is not a navigation target; no panel. No action needed for L2.

## Candidate panels/compositions

| tab | candidate panel | composition set / 2560 composition | evidence |
|---|---|---|---|
| Overview | PlayerReport | PlayerReportOverviewCompositionSet / PlayerReportOverviewComposition-Large | found (panel join; measured H2/I2) |
| Personal | PlayerReportPersonal | PlayerReportPersonalCompositionSet / PlayerReportPersonal-Large | found (panel join) |
| Development | PlayerReportDevelopmentProgressReportCard | PlayerReportDevelopmentProgressReportCardGridCompositionSet / -Large | found (panel join) |
| Performance | PlayerReportPerformance | PlayerReportPerformanceCompositionSet / PlayerReportPerformance-Large (other variants: AI, LoanOut, InSquad) | found (panel join) |
| Contract | unknown | unknown | inferred: no `*Contract*` PlayerReport panel in ui-panelids; likely a card/sub-view (PlayerContractCard is a card) |
| Transfer | unknown; `PlayerReportTransferStatusModalDialog` is a dialog, not this tab | unknown | inferred |
| Career | unknown; `CareerStatsCard` is a card inside PlayerReport | unknown | inferred |
| Comparison | unknown; `OnThePitchComparisonCard` is a card | unknown | inferred |


## L1b correction: each dropdown tab has its own SIDropdown

L1's first six entries all used the More dropdown path `…/2/0/0/0/0`. That was wrong: the common name
`SecondaryTabDropdownButton` hides six separate dropdowns, one per collapsed tab. The tab labels are the
selected labels of those dropdowns, not options of More.

| label | own SIDropdown name | type | path |
|---|---|---|---|
| Personal | SecondaryTabDropdownButton | SIDropdown | P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/1/0/0/0/1/0 |
| Contract | SecondaryTabDropdownButton | SIDropdown | P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/2/0/0/0/0/0 |
| Transfer | SecondaryTabDropdownButton | SIDropdown | P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/3/0/0/0/0/0 |
| Development | SecondaryTabDropdownButton | SIDropdown | P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/4/0/0/0/0/0 |
| Performance | SecondaryTabDropdownButton | SIDropdown | P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/5/0/0/0/0/0 |
| Career | SecondaryTabDropdownButton | SIDropdown | P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/6/0/0/0/0/0 |

Why L1 was wrong: it stopped at the first clickable SelectionField and then used the More dropdown
(`…/2/0/0/0/0`) as a single shared anchor. "Personal" etc. do not appear as options of More in the captures; the
More popup was never opened, and the only text captured under each dropdown is its selected tab label.

Options per tab (from the captures): none captured — the dropdown choice lists/popups were not open. Each tab is
“not in capture”; the only text is the selected label (`Personal` … `Career`). The revised entries therefore use
`"option": "read at runtime"` rather than guessing.

## Revised proposed entries (not added to nav-policy.json)

```json
"profileTabs": [
 {"id":"PlayerReport/Overview","role":"profile-tab","panel":"OverviewTitleBar","handler":"SIButton","element":"","text":"Overview","anchor":"P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/0/0/0/0/0","opens":"PlayerReport"},
 {"id":"PlayerReport/Personal","role":"profile-tab","panel":"OverviewTitleBar","handler":"SIDropdown","element":"SecondaryTabDropdownButton","text":"Personal","anchor":"P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/1/0/0/0/1/0","option":"read at runtime","opens":"PlayerReportPersonal"},
 {"id":"PlayerReport/Contract","role":"profile-tab","panel":"OverviewTitleBar","handler":"SIDropdown","element":"SecondaryTabDropdownButton","text":"Contract","anchor":"P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/2/0/0/0/0/0","option":"read at runtime","opens":"unknown"},
 {"id":"PlayerReport/Transfer","role":"profile-tab","panel":"OverviewTitleBar","handler":"SIDropdown","element":"SecondaryTabDropdownButton","text":"Transfer","anchor":"P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/3/0/0/0/0/0","option":"read at runtime","opens":"unknown"},
 {"id":"PlayerReport/Development","role":"profile-tab","panel":"OverviewTitleBar","handler":"SIDropdown","element":"SecondaryTabDropdownButton","text":"Development","anchor":"P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/4/0/0/0/0/0","option":"read at runtime","opens":"PlayerReportDevelopmentProgressReportCard"},
 {"id":"PlayerReport/Performance","role":"profile-tab","panel":"OverviewTitleBar","handler":"SIDropdown","element":"SecondaryTabDropdownButton","text":"Performance","anchor":"P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/5/0/0/0/0/0","option":"read at runtime","opens":"PlayerReportPerformance"},
 {"id":"PlayerReport/Career","role":"profile-tab","panel":"OverviewTitleBar","handler":"SIDropdown","element":"SecondaryTabDropdownButton","text":"Career","anchor":"P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/6/0/0/0/0/0","option":"read at runtime","opens":"unknown"},
 {"id":"PlayerReport/Comparison","role":"profile-tab","panel":"OverviewTitleBar","handler":"SIButton","element":"","text":"Comparison","anchor":"P1/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/7/0/0/0/0","opens":"unknown"}
]
```
