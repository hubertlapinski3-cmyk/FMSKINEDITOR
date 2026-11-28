# 0.2.6-scan-nav: threading audit and navigation report

Build under test: `0.2.6-scan-nav`, source in `inspector/plugin`, built against the FM27 BepInEx interop.
The game was closed; this report is source analysis plus an offline build and contract tests. Nothing was
installed and no launch was attempted.

## A. Threading audit

The pipe is served by `PipeHost.ServeForever` on a Task thread. `PipeHost.Handle` only parses JSON, creates a
`WorkItem`, calls `RequestQueue.TryAdd` and awaits `item.Done` (`PipeHost.cs:78-99`, enqueue at `:92`). It never
calls `Tools.Run`, `Ui.*`, `PanelRuntime`, `VisualElement`, `SimulateButtonClick`, `Submit` or
`TrySetSelectedValue`. `InspectorTick.Update` is Unity's main thread; it marks the thread and calls
`RequestQueue.RunOne` (`RequestQueue.cs:177-184`). `RunOne` asserts the main thread (`:86`) and calls
`Tools.Run` (`:94`). `Tools.Run` asserts the main thread again (`Tools.cs:31`).

| Tool | Executes on | Evidence |
|---|---|---|
| `click` | main thread | `Tools.Run` `case "click"` (`Tools.cs:44`) -> `Actions.Click` (`Actions.cs:60`) -> `ClickCore` (`:68`) -> `DispatchClick` (`:94`). Reached only from `RunOne` (`RequestQueue.cs:94`). |
| `navigate` | main thread | `Tools.Run` `case "navigate"` (`Tools.cs:50`) -> `Panels.Navigate` (`Panels.cs:196`); its element walk (`Panels.cs:287`), `Ui.Roots()` (`:511`), `InvokeNavigation` (`:428`) and `TrySetSelectedValue` (`:443`) all run there. |
| `panel_tree` | main thread | `Tools.Run` `case "panel_tree"` (`Tools.cs:49`) -> `Panels.Tree` (`Panels.cs:121`), which calls `Ui.Roots()` (`:158`) and `WalkTree(panel, ...)` (`:168`). |
| `panels` text capture | main thread | `Panels.Index` (`Panels.cs:29`) calls `AddTexts` (`:53`, `:77`); `AddTexts` (`:874`) calls `WalkTexts` (`:888`), which reads `Ui.Text` and the hierarchy. |
| `panels` itself | main thread | `Tools.Run` `case "panels"` (`Tools.cs:48`) -> `Panels.Index` (`Panels.cs:29`), starting with `Ui.Roots()` (`:31`). |

**Conclusion: no tool touched UI objects from the pipe thread before this change.** The 0.2.5 crash was on the
main thread and was caused by the bare pooled `ClickEvent` fallback, not by a threading race. To make the
invariant enforceable, 0.2.6 adds `MainThread.Mark()` in `InspectorTick.Update` (`RequestQueue.cs:179`),
`MainThread.Assert("request queue")` in `RunOne` (`:86`) and `MainThread.Assert("tool " + tool)` in `Tools.Run`
(`Tools.cs:31`). A future off-thread call will fault `wrong_thread` instead of reaching the native layer.

## B. Navigation fixes

1. **Exact-match allow-list.** `AllowList.cs` uses equality on whole normalised names/ids. There is no
   substring search and no ancestor-token deny. The exact surface is: main tab elements PortalButton,
   SquadButton, TacticsButton, RecruitmentButton, TrainingButton, ClubButton; main panels PortalScreen,
   SquadScreen, TacticalPlannerTool, RecruitmentScreen, TrainingScreen, ClubScreen; sub-panel
   CompetitionFixturesTool; the exact player-row `NavigableLink` under `player-name-button-template` (profile
   panels PlayerReport, PlayerReportPersonal, PlayerReportPerformance,
   PlayerReportDevelopmentProgressReportCard, NonPlayerReport, NonPlayerReportPersonal); secondary-tab
   `SIDropdown#SecondaryTabDropdownButton` / `SIDropdown#NavTabDropdown`; BackButton/BackButtonWidget/Back and
   ContinueButton/ContinueButtonWidget/Continue; `quit` through `ForceQuitGame(0)`. The exact deny list names
   Preferences, PreferencesPanel, Online, Multiplayer, Workshop, Store, Community, Cloud, SaveGame, LoadGame,
   Settings, Options and the consequential panels/elements. It is applied to the element's own name/type/classes,
   never to an ancestor.
2. **No bare `ClickEvent`.** The fallback is removed. `DispatchClick` (`Actions.cs:94-150`) invokes only
   `SIButton.SimulateButtonClick`, `NavigableLink.Submit`, `NavigatableVisualElement.Submit` or the existing
   radio/toggle setter; anything else faults `no_handler` (`:148`). A target inside a `SIDropdown` faults
   `dropdown_requires_select` (`:102`).
3. **Player profile / secondary tabs.** `InvokeNavigation` (`Panels.cs:428`) activates a `NavigableLink` with
   `link.Submit()` and a `SIDropdown` with `TrySetSelectedValue(SI.Core.TypedValue.Create(option))`
   (`:443`, and the descendant path at `:483`). `navigate` accepts an optional `option` (`Panels.cs:204`) and a
   dropdown selection returns `via: "SIDropdown"` without waiting for a panel-open transition (`:354-365`).
   Both run on the main thread. If the game rejects the option or the dropdown cannot be made safe, the call
   fails rather than clicking it.
4. **Coverage.** `docs/rea/STAGE-5NAV-COVERAGE-0.2.6.md` classifies all 624 C-dump panel ids: 13 in scope and 611
   out of scope (`phone` 6, `fantasy_draft` 3, `intro` 23, `match` 54, `dialogs` 66, `tooltips` 1, other 458).
   `diagnostics.coverage` reports the same definition.

Kept: `ForceQuitGame(0)` quit, the 15 s caller rule, `panels` / `panel_tree` / text capture, and the
`AllowActions` gate.

## Build and tests

- Build: `dotnet build -c Release --nologo` in `inspector/plugin`; 0 warnings, 0 errors. Staged artifact:
  `inspector/staging/nav-0.2.6/FM27Inspector.dll`, 116,736 bytes,
  SHA-256 `13E81F0B2A8C013A1F17BF8C23CD0C1771399DD51629B71E0980197831D69B37`.
- Tests: `python -m unittest tests.test_inspector_plugin_scan_tools -v`; 17 tests, OK.

## Not verifiable without launching

- Whether `SIDropdown.TrySetSelectedValue("First Team")` accepts that exact choice string in this save, and
  whether the player-row `NavigableLink.Submit()` opens the expected profile panel without a native crash.
- Whether the exact main-tab element names are `PortalButton` etc. in every layout; only `SquadButton` is
  confirmed by the 0.2.5 run. `navigate {id: "SquadScreen"}` maps to `SquadButton`.
- Whether `CompetitionFixturesTool` can be opened by id in this build: the PanelManager registry was empty in
  0.2.5, and no exact nav element for it was observed.
- Live coverage: the 624-id classification is from the C dump by id, not a live enumeration of this save.
- The `MainThread.Assert` guard itself and the absence of a native crash can only be proven by three launches
  with the watchdog, which is the caller's step.
