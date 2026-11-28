# Expanding-rule regression check against measured screens (J3)

Offline check of the J2 rule (`place_expanding` for every `m_reflowMode 0` composition) against the screens
already measured in the game. No launch, no code change.

## Reflow-1 compositions (14)

| composition | screen |
|---|---|
| ClubFinancesCardGridComposition-Large | none (no layout reference) |
| ClubSupportersCardGridComposition-Large | ClubSupportersCard |
| CompetitionStagesCardStagesCupGridComposition-Large | none (no layout reference) |
| InternationalPortalInBetweenCamps-Large | PortalScreen |
| InternationalPortalInCamp-Large | PortalScreen |
| InternationalPortalInMajorCompetitionComposition-Large | PortalScreen |
| InternationalPortalKnockedOutComposition-Large | PortalScreen |
| Portal-Large | PortalScreen |
| PortalUnemployed-Large | PortalScreen |
| SquadComposition-Large | SquadScreen |
| TacticalPlannerTeamInstructionsTabComposition-Large | TacticalPlannerTeamInstructions |
| TeamReportOverviewTabGridComposition-Large | TeamReportSite |
| TrainingOverviewGridComposition-Large | TrainingScreen |
| TransferHistoryCardGridComposition-Large | TransferHistoryReport |

## Measured screens

| screen | composition | setting | reflow | report |
|---|---|---|---|---|
| Portal | Portal-Large | 2560x1440 Small | **1** | STAGE-5H (Portal section) |
| Squad | SquadComposition-Standard | 1440x900 windowed, Large UI | **0** | STAGE-5H Test A / Stage 3G (grid 18x11, design-position layout) |
| Squad | SquadComposition-Large | 2560x1440 Small | **1** | STAGE-5NAV-0.2.16 TEST-C, -CD, -D, and E |
| PlayerReport | PlayerReportOverviewComposition-Large | 2560x1440 Small | **0** | H2, I2 |

Portal and Squad Large are reflow 1 and keep the packing rule — unaffected by J2.

## Per-host comparison

### PlayerReport — PASS

Preview `profile_hosts` (grid 30x13) against H2/I2: all seven within 0.8 px (PlayerAttributesBlock 0.7,
TacticalEffectiveness 0.7, FItness 0.8, PlayerForm 0.5, PlayerTrainingOverview 0.5, PlayerSeasonStats 0.6,
CareerStats 0.5). **PASS.**

### SquadComposition-Standard at 1440x900 Large UI — FAIL

The committed Test A layout is the design-position screen: right column x=12 (Tactics 12,0,4x4; Training
12,4,4x2; Atmosphere 12,6,4x2), HumanActions 0,0,12x1, FirstTeamOverview 0,1,12x7 on an 18x11 grid at the
67.1/14.4 pitch (stride 81.5). The J2 expanding rule predicts:

| host | measured/expected (Test A) | predicted by J2 | delta |
|---|---|---|---|
| HumanActionsControlPanelBlock | 12, 12, 963.6 x 67.1 | 12, 12, 1452.6 x 311.6 | huge |
| Tactics | 990, 12, 311.6 x 311.6 | **1479, 12**, 311.6 x 311.6 | x +489 (col 18, outside the 18-col grid) |
| FirstTeamOverview | 12, 93.5, 963.6 x 556.1 | 12, 338, 1452.6 x 556.1 | y +244.5, w +489 |
| Training | 990, 338, 311.6 x 148.6 | **12, 908.5**, 311.6 x 148.6 | x -978, y +570.5 (row 11, outside the 11-row grid) |
| Atmosphere | 990, 501, 311.6 x 148.6 | **12, 1071.5**, 311.6 x 148.6 | x -978, y +570.5 (row 13) |

**FAIL.**

## Which part of the rule breaks

- **Width growth:** `HumanActionsControlPanelBlock` has `m_maxSize 100x100`; the rule grows it to the full 18
  columns, pushing `Tactics` to col 18, off the grid.
- **Packing order / band definition:** the rule groups cells by serialized `y`; Standard's cells share `y=0`
  (HumanActions and Tactics) and `y=4/6` (Training/Atmosphere), so the “attributes-like full-width” branch is
  applied to a band that also contains Tactics.
- **Row sharing / anchoring:** the extra rows are shared across four bands, putting Training at row 11 and
  Atmosphere at row 13 on an 11-row grid; the bottom band anchoring is not what the measured screen does.
- Not the trigger: `m_reflowMode` alone does not distinguish Standard (reflow 0, fixed design positions) from
  PlayerReport (reflow 0, expanding). The expanding rule is measured only on PlayerReport and is unsafe for
  Standard.

Conclusion: J2's rule is correct for the PlayerReport screen but contradicts a measured reflow-0 screen
(SquadComposition-Standard). It must be restricted or made conditional before any profile edit test relies on the
preview for other screens.
