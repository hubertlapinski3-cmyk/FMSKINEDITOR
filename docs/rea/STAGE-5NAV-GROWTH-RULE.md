# One growth rule for both measured screens (J5)

Offline test of the hypothesis “free space goes only to cells whose `m_maxSize` exceeds their design size” as a
separate `Assembler.place_growth`, not wired into the preview. J4's restriction stays because the hypothesis does
not fit SquadComposition-Large.

## Measured cases

| composition | test | host count |
|---|---|---|
| SquadComposition-Large | stock, C, D, CD, E (same stock geometry; E adds optional slots) | 5 grid hosts + up to 3 optional |
| PlayerReportOverviewComposition-Large | H2, I2 | 7 |

Measured Squad geometry (2560x1440 Small, TEST-C/TEST-CD/TEST-D): Tactics 2160.2, 97.7, 311.5x311.5; Training
2160.2, 425.8, 311.5x311.5; Atmosphere 2160.2, 753.9, 311.5x311.5; HumanActionsControlPanelBlock 28.3, 97.7,
2115.2x66.4; FirstTeamOverview 28.3, 179.7, 2115.2x1213.9.

## PlayerReport — PASS

| host | measured | predicted | delta |
|---|---|---|---|
| PlayerAttributesBlock | 28.3, 286.1, 2443.4, 803.7 | 27.6, 285.4, 2444, 804 | 0.7 |
| TacticalEffectiveness | 28.3, 1105.5, 311.5, 230.5 | 27.6, 1105.4, 312, 230 | 0.7 |
| FItness | 356.4, 1105.5, 311.5, 230.5 | 355.6, 1105.4, 312, 230 | 0.8 |
| PlayerForm | 683.6, 1105.5, 312.5, 230.5 | 683.6, 1105.4, 312, 230 | 0.5 |
| PlayerTrainingOverview | 1011.7, 1105.5, 312.5, 230.5 | 1011.6, 1105.4, 312, 230 | 0.5 |
| PlayerSeasonStats | 1339.8, 1105.5, 640.6, 230.5 | 1339.6, 1105.4, 640, 230 | 0.6 |
| CareerStats | 1996.1, 1105.5, 311.5, 230.5 | 1995.6, 1105.4, 312, 230 | 0.5 |

All within 1.5 px.

## SquadComposition-Large — FAIL

`place_growth` at 30x16:

| host | measured | predicted | delta | result |
|---|---|---|---|---|
| HumanActionsControlPanelBlock | 28.3, 97.7, 2115.2x66.4 | col 0 row 0, 30x6 (2444x476 px) | width +329, height +410 | FAIL |
| Tactics | 2160.2, 97.7, 311.5x311.5 | col 30 (off-grid), 1x6 | x +300, off-grid | FAIL |
| FirstTeamOverview | 28.3, 179.7, 2115.2x1213.9 | col 0 row 6, 30x13 | y +~310, height mismatch | FAIL |
| Training | 2160.2, 425.8, 311.5x311.5 | col 0 row 19 (off-grid) | x/y far | FAIL |
| Atmosphere | 2160.2, 753.9, 311.5x311.5 | col 0 row 23 (off-grid) | x/y far | FAIL |

Why: the rule lets `HumanActionsControlPanelBlock` (max 100x100) grow to the full 30 columns and 6 rows, pushing
the fixed right column off the grid; it also packs the fixed Tactics/Training/Atmosphere cells to the left instead
of keeping them in the right column, and its row sharing moves Training/Atmosphere to rows 19/23 on a 16-row grid.
The measured Squad screen grows only `FirstTeamOverview` vertically, keeps the right column fixed at x26, and
keeps Training/Atmosphere at their design rows 4/8. The simple “max > design” rule does not encode that.

## Outcome

The hypothesis fits PlayerReport but fails SquadComposition-Large. The preview keeps J4's restriction
(`MEASURED_EXPANDING = {PlayerReportOverviewComposition-Large}`); `place_growth` is a separate, unwired function.
