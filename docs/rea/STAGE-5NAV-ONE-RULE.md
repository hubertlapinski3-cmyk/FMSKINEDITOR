# One layout rule for the measured screens (AA1, offline)

Code: `skin_editor/render/one_rule.py` (`place_rule`, `columns_rule`, `rows_rule`), harness `tools/fm_one_rule.py` (output `one-rule.json` in the C3 session folder), tests `tests/test_one_rule.py`. Not wired into the preview. Measured screens: the 8 multi-tile profile pages (C3), `SquadComposition-Large` (C3 SquadScreen tree; runtime-added hosts SquadHierachy, MedicalCentre, Loans are not cells and are excluded) and `PlayerReportOverviewComposition-Large` (H2/I2). PASS = every host within 1.5 px (x, y, w, h).

## Findings that changed the inputs

- **No negative x.** The −2,133 px in the Z1 tables was a *delta* (predicted − measured): the right-hand tiles were predicted at column 0/30 instead of 26. The real defects in `place_expanding`/`place_growth` (`skin_editor/render/screen.py`, the per-band `xpos` loops): each band restarted at column 0 and ignored the cell's design x, and a full-width cell pushed its neighbour to column 30 of a 30-column grid (off the grid). Both now take x and width from `one_rule.columns_rule` (design x plus the growth of the cells to the left); the profile Overview output is unchanged (`tests/test_preview_profile.py` passes).
- **Y1 correction:** the contract card is `PlayerContractUserOwnedNoWorkPermitGridComposition-Large` (cells Playing Time 4x4, PlayerCoachReport, Contracts; no PlayerWorkPermit), not the UserOwned variant Y1 listed: it matches the measured hosts exactly (Playing Time col 26 row 0, 4x4; CoachReport row 4; Contracts row 6). `fm_panel_compositions.py` now breaks ties by fewest cells without a host. Still a candidate (the panel has no `screen_grids` row).
- `m_maxSize` 0 means no growth (InjuryHistory and Contract Negotiation tiles keep their size).
- V4 is fed from the layout map's `tile_description_configs` (tallest configuration of the cell's description(s)); the layout dump's `tiles` list only the design-size config.

## Matrix (composition x variant; PASS or FAIL with failing hosts)

V1-V4 are the AA1 spec (columns left to right). **V5** and **+C2** are additions found from the failures: V5 = V1 with the rows left over after flooring going to the tallest band (not the largest remainder); C2 = the extra columns are shared equally per grid row by the cells that can grow (not left to right).

| composition | V1 | V2 | V3 | V4 | V5 | V1+C2 | V2+C2 | V3+C2 | V4+C2 | V5+C2 |
|---|---|---|---|---|---|---|---|---|---|---|
| CoachReportCardGridComposition-Large | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| ContractNegotiationPromisesGridComposition_Large | PASS | PASS | PASS | FAIL (1) | PASS | PASS | PASS | PASS | FAIL (1) | PASS |
| InjuryHistoryCardGridComposition | PASS | PASS | PASS | FAIL (4) | PASS | PASS | PASS | PASS | FAIL (4) | PASS |
| PersonBiographyCardGridComposition-Large | FAIL (2) | FAIL (2) | FAIL (2) | FAIL (2) | FAIL (2) | PASS | PASS | PASS | FAIL (2) | PASS |
| PlayerContractUserOwnedNoWorkPermitGridComposition-Large | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| PlayerReportFitnessCardGridComposition-Large | PASS | PASS | PASS | FAIL (1) | PASS | PASS | PASS | PASS | FAIL (1) | PASS |
| PlayerReportPersonal-Large | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| PlayingTimeCardGridComposition-Large | PASS | PASS | PASS | FAIL (1) | PASS | PASS | PASS | PASS | FAIL (1) | PASS |
| SquadComposition-Large | FAIL (2) | PASS | FAIL (2) | PASS | PASS | FAIL (2) | PASS | FAIL (2) | PASS | PASS |
| PlayerReportOverviewComposition-Large | PASS | FAIL (7) | FAIL (7) | PASS | PASS | PASS | FAIL (7) | FAIL (7) | PASS | PASS |
| **passes** | 8 | 8 | 7 | 5 | 9 | 9 | 9 | 8 | 5 | 10 |

## Failures per variant (host, error direction = predicted minus measured)

### V1
- PersonBiographyCardGridComposition-Large: PersonBiography w +409.9 px (predicted larger/right/below); RetiredPlayerHistory x +409.6 px (predicted larger/right/below), w -409.7 px (predicted smaller/left/above)
- SquadComposition-Large: HumanActionsControlPanelBlock h +81.6 px (predicted larger/right/below); FirstTeamOverview y +82.2 px (predicted larger/right/below), h -81.9 px (predicted smaller/left/above)

### V2
- PersonBiographyCardGridComposition-Large: PersonBiography w +409.9 px (predicted larger/right/below); RetiredPlayerHistory x +409.6 px (predicted larger/right/below), w -409.7 px (predicted smaller/left/above)
- PlayerReportOverviewComposition-Large: PlayerAttributesBlock h -81.7 px (predicted smaller/left/above); Happiness y -82.1 px (predicted smaller/left/above), h +81.5 px (predicted larger/right/below); FItness y -82.1 px (predicted smaller/left/above), h +81.5 px (predicted larger/right/below); PlayerForm y -82.1 px (predicted smaller/left/above), h +81.5 px (predicted larger/right/below); PlayerTrainingOverview y -82.1 px (predicted smaller/left/above), h +81.5 px (predicted larger/right/below); PlayerSeasonStats y -82.1 px (predicted smaller/left/above), h +81.5 px (predicted larger/right/below); CareerStats y -82.1 px (predicted smaller/left/above), h +81.5 px (predicted larger/right/below)

### V3
- PersonBiographyCardGridComposition-Large: PersonBiography w +409.9 px (predicted larger/right/below); RetiredPlayerHistory x +409.6 px (predicted larger/right/below), w -409.7 px (predicted smaller/left/above)
- SquadComposition-Large: HumanActionsControlPanelBlock h +491.6 px (predicted larger/right/below); FirstTeamOverview y +492.2 px (predicted larger/right/below), h -491.9 px (predicted smaller/left/above)
- PlayerReportOverviewComposition-Large: PlayerAttributesBlock h +82.3 px (predicted larger/right/below); Happiness y +81.9 px (predicted larger/right/below), h -82.5 px (predicted smaller/left/above); FItness y +81.9 px (predicted larger/right/below), h -82.5 px (predicted smaller/left/above); PlayerForm y +81.9 px (predicted larger/right/below), h -82.5 px (predicted smaller/left/above); PlayerTrainingOverview y +81.9 px (predicted larger/right/below), h -82.5 px (predicted smaller/left/above); PlayerSeasonStats y +81.9 px (predicted larger/right/below), h -82.5 px (predicted smaller/left/above); CareerStats y +81.9 px (predicted larger/right/below), h -82.5 px (predicted smaller/left/above)

### V4
- ContractNegotiationPromisesGridComposition_Large: Contract Negotiation Promises Block h -491.9 px (predicted smaller/left/above)
- InjuryHistoryCardGridComposition: InjuryHistory h -655.8 px (predicted smaller/left/above); InjuryRiskTile y -656.2 px (predicted smaller/left/above); InjurySusceptibility y -656.2 px (predicted smaller/left/above); InjuryPlayerSummary y -656.2 px (predicted smaller/left/above)
- PersonBiographyCardGridComposition-Large: PersonBiography w +409.9 px (predicted larger/right/below), h -491.9 px (predicted smaller/left/above); RetiredPlayerHistory x +409.6 px (predicted larger/right/below), w -409.7 px (predicted smaller/left/above), h -491.9 px (predicted smaller/left/above)
- PlayerReportFitnessCardGridComposition-Large: PlayerReportFitnessFull h -491.9 px (predicted smaller/left/above)
- PlayingTimeCardGridComposition-Large: PlayingTime h -491.9 px (predicted smaller/left/above)

### V5
- PersonBiographyCardGridComposition-Large: PersonBiography w +409.9 px (predicted larger/right/below); RetiredPlayerHistory x +409.6 px (predicted larger/right/below), w -409.7 px (predicted smaller/left/above)

### V1+C2
- SquadComposition-Large: HumanActionsControlPanelBlock h +81.6 px (predicted larger/right/below); FirstTeamOverview y +82.2 px (predicted larger/right/below), h -81.9 px (predicted smaller/left/above)

### V2+C2
- PlayerReportOverviewComposition-Large: PlayerAttributesBlock h -81.7 px (predicted smaller/left/above); Happiness y -82.1 px (predicted smaller/left/above), h +81.5 px (predicted larger/right/below); FItness y -82.1 px (predicted smaller/left/above), h +81.5 px (predicted larger/right/below); PlayerForm y -82.1 px (predicted smaller/left/above), h +81.5 px (predicted larger/right/below); PlayerTrainingOverview y -82.1 px (predicted smaller/left/above), h +81.5 px (predicted larger/right/below); PlayerSeasonStats y -82.1 px (predicted smaller/left/above), h +81.5 px (predicted larger/right/below); CareerStats y -82.1 px (predicted smaller/left/above), h +81.5 px (predicted larger/right/below)

### V3+C2
- SquadComposition-Large: HumanActionsControlPanelBlock h +491.6 px (predicted larger/right/below); FirstTeamOverview y +492.2 px (predicted larger/right/below), h -491.9 px (predicted smaller/left/above)
- PlayerReportOverviewComposition-Large: PlayerAttributesBlock h +82.3 px (predicted larger/right/below); Happiness y +81.9 px (predicted larger/right/below), h -82.5 px (predicted smaller/left/above); FItness y +81.9 px (predicted larger/right/below), h -82.5 px (predicted smaller/left/above); PlayerForm y +81.9 px (predicted larger/right/below), h -82.5 px (predicted smaller/left/above); PlayerTrainingOverview y +81.9 px (predicted larger/right/below), h -82.5 px (predicted smaller/left/above); PlayerSeasonStats y +81.9 px (predicted larger/right/below), h -82.5 px (predicted smaller/left/above); CareerStats y +81.9 px (predicted larger/right/below), h -82.5 px (predicted smaller/left/above)

### V4+C2
- ContractNegotiationPromisesGridComposition_Large: Contract Negotiation Promises Block h -491.9 px (predicted smaller/left/above)
- InjuryHistoryCardGridComposition: InjuryHistory h -655.8 px (predicted smaller/left/above); InjuryRiskTile y -656.2 px (predicted smaller/left/above); InjurySusceptibility y -656.2 px (predicted smaller/left/above); InjuryPlayerSummary y -656.2 px (predicted smaller/left/above)
- PersonBiographyCardGridComposition-Large: PersonBiography h -491.9 px (predicted smaller/left/above); RetiredPlayerHistory h -491.9 px (predicted smaller/left/above)
- PlayerReportFitnessCardGridComposition-Large: PlayerReportFitnessFull h -491.9 px (predicted smaller/left/above)
- PlayingTimeCardGridComposition-Large: PlayingTime h -491.9 px (predicted smaller/left/above)

### V5+C2
- none

## Result

No variant of the AA1 spec (V1-V4 with left-to-right columns) passes all 10 (best: 8). **V5 + C2 passes all 10.** Caveat: V5 and C2 were chosen after seeing these 10 screens, so 10/10 is a fit, not a prediction; it needs a screen it was not tuned on. Not wired into the preview.
