# m_right survey — archived stock set C

Read-only survey of the archived stock build C (`bundle-sets-20261117\set-C-ccf4d25f`, catalog
`ccf4d25f06156f55e54a3548a6a2bb2d`, `27.1.0.2505117`). No game launch, no install, nothing in the game folder
touched.

Method:

- compositions read with the serialized reader (`skin_editor.uidoc.composition`) and
  `skin_editor.render.compositionset.scan` over every `ui-*.bundle`;
- the screen join is `layout_scan._read_layouts`'s `grid_refs` (`Bindings.m_gridCompositionSet` and
  `GridCompositionSets[*].m_gridCompositionSetBindings`), matched to layout ids/panel names, not name guessing;
- the design grid is `screen.Assembler.design_size` (extent of the composition's cells);
- selection is `preview.select_breakpoint(dump, set, 2560, "Small UI", sets)` (the preview's measured-width rule:
  2560 uses the `-Large` variant; the Information Display setting only labels availability).

**Count: 18 compositions in set C have a non-empty `m_optionalSlices.m_right`.**

| composition | screen (panel id) | selected at 2560x1440 Small | slices | conditions |
|---|---|---|---|---|
| ClubSiteBottomTilesComposition-Large | ClubSiteBlock | yes | 3 | none |
| CompetitionStagesCupBottomTileComposition | StagesBlock | no (Standard selected) | 3 | none |
| FeedbackCardRecruitmentGridComposition-Large | none (no layout references the set) | yes | 3 | none |
| FeedbackPerformanceTilesBoardGridComposition | FeedbackPerformanceBlock | yes | 5 | none |
| FullTimeTeamReportGridComposition-Large | none (no layout references the set) | yes | 2 | none |
| FullTimeTeamReportHumanGridComposition-Large | none (no layout references the set) | yes | 2 | none |
| HalfTimeTeamReportGridComposition-Large | none (no layout references the set) | yes | 2 | none |
| HalfTimeTeamReportHumanGridComposition-Large | none (no layout references the set) | yes | 2 | none |
| MatchExperienceGridComposition-Large | MatchDataViewTemplate, PenaltyShootoutPanel, HomeTeamInfoMatchDataView_Phone, OverviewPrototype | yes | 2 | none |
| MatchExperienceGridComposition-Large-NoLeague | PenaltyShootoutPanel, OverviewPrototype | no (Standard-FMC selected) | 2 | none |
| MatchExperienceHumanGridComposition-Large | PenaltyShootoutPanel, OverviewPrototype | yes | 2 | none |
| MatchExperienceHumanGridComposition-Large-NoLeague | PenaltyShootoutPanel, OverviewPrototype | no (Standard-NoLeague selected) | 2 | none |
| OverviewTabGridComposition-Large | none (no layout references the set) | yes | 2 | none |
| PastMatchTeamReportGridComposition-Large | PastMatchTeamReport | yes | 1 | none |
| PlayerSearchReportGridCompositionBottomBarLarge | PersonSearchMainContentBlock, PersonSearchMainContentBlock_MinRes | no (Standard-FMC selected) | 2 | none |
| RecruitmentTransferWindowCardGridComposition-Large | TransferWindowCard | yes | 1 | none |
| SquadYouthSetupReportOverviewGridComposition-Large | SquadYouthSetupReportBlock | yes | 1 | none |
| TacticalPlannerTeamInstructionsTabComposition-Large | TacticalPlannerTeamInstructions | yes | 3 | `game.IsFantasyDraftGame` (inverse) on ClubTeamReport and DataHub; Captains none |

## Details

All bundles are `ui-tileslayouts_assets_all.bundle` and breakpoint key `3` except where noted.

### ClubSiteBottomTilesComposition-Large

- set: `ClubSiteBottomTilesCompositionSet`, key 3; bundle `ui-tileslayouts_assets_all.bundle`
- design grid: 20 x 2
- slices:
  - `TeamFacts` — description `TeamFactsTileDescription` (`-6585019791564536299`), config 4x2; location x0 y0 4x2; no binding
  - `ClubStats` — description `ClubStatsTileDescription` (`804940186290198791`), config 4x2; location x4 y2 4x2; no binding
  - `ClubHistoryRecords` — description `ClubHistoryRecordsTileDescription` (`-8197417982966085475`), config 4x2; location x4 y0 4x2; no binding

### CompetitionStagesCupBottomTileComposition

- set: `CompetitionStagesCupBottomTileCompositionSet`, key 3
- design grid: 12 x 2; preview at 2560 selects `CompetitionStagesCupBottomTileComposition-Standard`
- slices:
  - `StatsSuspensions` — `StatsSuspensionsTileDescription` (`-6050984072145799514`), config 4x2; x0 y0 4x2; no binding
  - `CompetitionSiteStatsInjuryTable` — `CompetitionSiteStatsInjuryTableTileDescription` (`8629413008302631132`), config 4x2; x4 y0 4x2; no binding
  - `CompetitionSiteInsAndOuts` — `CompetitionInsAndOutsTileDescription` (`-2623749942378417000`), config 4x2; x7 y0 4x2; no binding

### FeedbackCardRecruitmentGridComposition-Large

- set: `FeedbackCardRecruitmentGridCompositionSet`, key 3; design grid 20 x 9; no layout references the set
- slices:
  - `ScoutAssignments` — `RecruitmentScoutAssignmentsTileDescription` (`-1887418271482857662`), 4x2; x0 y7 4x2; no binding
  - `RecruitmentBudgets` — `RecruitmentBudgetsTileDescription` (`4113553140105478280`), 4x2; x4 y7 4x2; no binding
  - `RecruitmentObjectives` — `RecruitmentObjectivesTileDescription` (`-6586573680158013816`), 4x2; x8 y7 4x2; no binding

### FeedbackPerformanceTilesBoardGridComposition

- set: `FeedbackPerformanceTilesBoardGridCompositionSet`, key **0**; design grid 8 x 2
- slices:
  - `FirstTeam` — `SquadFirstTeamTileDescription` (`4009900239504513551`), 4x2; x0 y0 4x2; no binding
  - `PlayerSearch` — `RecruitmentPlayerSearchTileDescription` (`-4147941277941003106`), 4x2; x4 y0 4x2; no binding
  - `ClubInfo` — `ClubInfoTileDescription` (`2755048566621421870`), 4x2; x8 y0 4x2; no binding
  - `Tactics` — `OnThePitchTacticsTileDescription` (`-549059308546553030`), 4x2; x12 y0 4x2; no binding
  - `Supporters` — `ClubSupportersTileDescription` (`-9172006177740957598`), config 4x4; x16 y0 4x2; no binding

### FullTimeTeamReportGridComposition-Large

- set: `FullTimeTeamReportGridCompositionSet`, key 3; design grid 20 x 10; no layout references the set
- slices:
  - `AwayTeamPassMap` — `AwayTeamPassMapTileDescription` (`-7283601885498801864`), 4x2; x0 y8 4x2; no binding
  - `AwayTeamShotMapTileDescription` — `AwayTeamShotMapTileDescription` (`-6842277188922385162`), 4x2; x4 y8 4x2; no binding

### FullTimeTeamReportHumanGridComposition-Large

- set: `FullTimeTeamReportHumanGridCompositionSet`, key 3; design grid 20 x 10; no layout references the set
- slices: identical to FullTimeTeamReportGridComposition-Large (`AwayTeamPassMap` x0 y8 4x2; `AwayTeamShotMapTileDescription` x4 y8 4x2), no bindings

### HalfTimeTeamReportGridComposition-Large

- set: `HalfTimeTeamReportGridCompositionSet`, key 3; design grid 20 x 10; no layout references the set
- slices: `AwayTeamPassMap` (`-7283601885498801864`) 4x2, x0 y8; `AwayTeamShotMapTileDescription` (`-6842277188922385162`) 4x2, x4 y8; no bindings

### HalfTimeTeamReportHumanGridComposition-Large

- set: `HalfTimeTeamReportHumanGridCompositionSet`, key 3; design grid 20 x 10; no layout references the set
- slices: identical to HalfTimeTeamReportGridComposition-Large, no bindings

### MatchExperienceGridComposition-Large

- set: `MatchExperienceGridCompositionSet`, key 3; design grid 20 x 8
- slices:
  - `AwayTeamPassMap` — `AwayTeamPassMapTileDescription` (`-7283601885498801864`), 4x2; x0 y6 4x2; no binding
  - `AwayTeamShotMapTileDescription` — `AwayTeamShotMapTileDescription` (`-6842277188922385162`), 4x2; x4 y6 4x2; no binding

### MatchExperienceGridComposition-Large-NoLeague

- set: `MatchExperienceGridCompositionSet-NoLeague`, key 3; design grid 20 x 8; not selected at 2560 (`MatchExperienceGridComposition-Standard-FMC` is)
- slices: same two as MatchExperienceGridComposition-Large, no bindings

### MatchExperienceHumanGridComposition-Large

- set: `MatchExperienceHumanGridCompositionSet`, key 3; design grid 20 x 8
- slices: `AwayTeamPassMap` 4x2 x0 y6; `AwayTeamShotMapTileDescription` 4x2 x4 y6; no bindings

### MatchExperienceHumanGridComposition-Large-NoLeague

- set: `MatchExperienceHumanGridCompositionSet-NoLeague`, key 3; design grid 20 x 8; not selected at 2560
- slices: same two, no bindings

### OverviewTabGridComposition-Large

- set: `OverviewTabGridCompositionSet`, key 3; design grid 20 x 9; no layout references the set
- slices:
  - `StaffTransferActivityTiles` — `StaffTransferActivityTileDescription` (`7442716017720512297`), 4x2; x0 y7 4x2; no binding
  - `JobBoard` — `JobBoardTileDescription` (`5306499094932061676`), 4x2; x4 y8 4x2; no binding

### PastMatchTeamReportGridComposition-Large

- set: `PastMatchTeamReportGridCompositionSet`, key 3; design grid 20 x 10
- slices:
  - `AwayTeamPassMap` — `AwayTeamPassMapTileDescription` (`-7283601885498801864`), 4x2; x0 y8 4x2; no binding

### PlayerSearchReportGridCompositionBottomBarLarge

- set: `PlayerSearchReportBottomBarGridCompositionSet`, key 3; design grid 20 x 2; not selected at 2560
  (`PlayerSearchReportGridCompositionBottomBarStandard-FMC` is)
- slices:
  - `RecruitmentFeedback` — `RecruitmentFeedbackTileDescription` (`-4654666575199159812`), 4x2; x0 y0 4x2; no binding
  - `TransferRoomIn` — `RecruitmentTransferRoomInTileDescription` (`3317090353274250694`), 4x2; x4 y0 4x2; no binding

### RecruitmentTransferWindowCardGridComposition-Large

- set: `RecruitmentTransferWindowCardGridCompositionSet`, key 3; design grid 20 x 10
- slices:
  - `Clauses` — `RecruitmentClausesTileDescription` (`4797357099470353860`), 4x2; x0 y0 4x2; no binding

### SquadYouthSetupReportOverviewGridComposition-Large

- set: `SquadYouthSetupReportOverviewGridCompositionSet`, key 3; design grid 20 x 10
- slices:
  - `YouthSquad` — `YouthSquadTileDescription` (`4367218015838899839`), config 4x5; location x0 y8 4x4; binding present with empty
    `m_optionalConditions` and empty `m_optionalConfigConditions`

### TacticalPlannerTeamInstructionsTabComposition-Large

- set: `TacticalPlannerTeamInstructionsTabCompositionSet`, key 3; bundle `ui-tactics_assets_all.bundle`; design grid 20 x 9
- slices:
  - `ClubTeamReport` — description path `-4859405567768119315`, config 4x2; x0 y0 4x2; binding conditions
    `[{"m_path": {"m_path": "game.IsFantasyDraftGame"}, "m_inverseCheck": 1}]`
  - `DataHub` — description path `-541733676374805413`, config 4x4; x0 y2 4x4; same `game.IsFantasyDraftGame` inverse condition
  - `Captains` — description path `1746906528494015472`, config 4x2; x0 y6 4x2; no binding

## Chosen baseline

**SquadYouthSetupReportOverviewGridComposition-Large** (screen `SquadYouthSetupReportBlock`, reached from the
Dortmund save by the promoted `Squad` tab then the promoted `SquadScreen/Youth Setup` sub-tab, both already in
`inspector/nav-policy.json`). It is selected by the preview at 2560x1440 with Information Display Small, and its
single `m_right` slice (`YouthSquad`) has empty placement conditions, so a stock baseline needs no game-state
assumptions beyond the ordinary career already used by the preview.

Caveats: the six compositions with no layout reference are not placed by any panel in set C (their sets are read
from the bundles but no `m_gridCompositionSet` reference exists), so they cannot be launched as a screen baseline
without a route; the match/report compositions need a match or report context that the Dortmund save does not
provide at rest.
