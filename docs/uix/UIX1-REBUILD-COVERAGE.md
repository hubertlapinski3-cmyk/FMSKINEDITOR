# UIX4 Schematic Coverage & UIX3 Calibration Record

## UIX3 Likeness Metric Calibration Result (Failed — Removed from Product)

The UIX3 pixel-likeness metric (`64x36` blurred luminance ZNCC + RGB L1 + edge-energy cosine) **failed calibration** because the negative and positive cross-profile ranges overlapped:
- Positive self (`346` pairs): `1.000 .. 1.000`
- Positive cross-profile (`346` pairs): `0.158 .. 0.972` (median `0.549`)
- Negative similar-size (`346` pairs): `0.152 .. 1.000` (median `0.373`, p90 `0.592`)

Accordingly, `close`, `rough`, and `poor` labels were removed from the UI, user guide, and shipped engine (`skin_editor/nav.py`). The diagnostic scorer was moved to `tools/likeness_diag.py` (developer-only, not shipped).

- **Developer note (`ALIGN1` rerun of `tools/likeness_diag.py` on aligned, non-blank crops — `350` pairs per control):**
  - Positive self (`M1` vs `M1`): `1.000 .. 1.000` (median `1.000`)
  - Positive cross-profile (`M1` vs `M2`): `0.333 .. 0.994` (p10 `0.679`, median `0.919`, p90 `0.987`)
  - Negative similar-size (`M1` vs `M1` different tile): `0.195 .. 0.934` (p10 `0.286`, median `0.455`, p90 `0.637`)
  - Fixing the misaligned/blank crops raised cross-profile median from `0.549` to `0.919` and removed the `1.000` blank-vs-blank ceiling, while cross-profile (`0.333 .. 0.994`) and negative (`0.195 .. 0.934`) ranges still overlap for dark text/table cards; `likeness_diag.py` remains developer-only.

## Blank & Duplicate Cut-Outs Fixed (`CROP1`)

- **Diagnosis of the `99` blank pairs (`stddev < 1.5` across `M1` `43`, `M2` `33`, `M3` `23`):**
  - **`95` rect offset:** `compute_tile_cutouts` linearly interpolated design-grid coordinates across `content_rect / grid` in unscaled UI units instead of applying REA runtime placement (`rea_rule.place_rule`), composition / nested-grid `0 px` padding + `16 px` cell spacing (`cell_px`), `FitHeightToContent` measured offsets (`3_Tiles_8x4-Expandable_2x4x2` in `PortalMessagesTool`), and UI-to-screen `scale` (`1.024` at Small, `1.2248803` at Medium, `1.5238096` at Large).
  - **`4` wrong screen shown:** `all1-M1-20261127T070331Z-999-NonPlayerReport.png` (an ad-hoc `MATCH4` capture showing `MyCareerMyProfileCard` during a match) overwrote `all1-M1-20261124T133126Z-422-NonPlayerReport.png` in `_index_captures`.
  - **`0` screen has no data** | **`0` tile truly plain** | **`13` overlays confirmed by eye**.
- **Post-fix recovery (`CROP1`):** `99 / 99` blank pairs recovered from existing ALL1 screenshots (`stddev >= 1.5`) without launching the game.
- **Active cut-out tiles (non-blank):** `350 / 350` at `M1` (`309 → 350`), `350 / 350` at `M2`, `349 / 349` at `M3` | **Schematic fallback tiles on captured screens:** `0` (`41 → 0`; all `350` tiles render as Schematics when the Schematic toggle is on or no captures folder is set).

## GV-FIX1 A4 — the 29 over-4 px crops, checked by eye (contact sheets `align1-diag/sheets/contact-over4-0*.png`)

Noticeable to a user: **9** — the five M3 `NewsCompetitionH/CompetitionBloc` crops (the green rect is offset by up to half a card against the Ligue 1 / Premier League / Serie A / Super Division cards), `M3 ClubScreen/Transfer History (+9,-2)`, `M3 RecruitmentScreen/TransferRoomOut (-12,-2)` and `M3 ClubScreen/Facilities (-12,-2)` (the End-Chat overlay is cut), and the three Large rows `SquadScreen/Atmosphere`, `SquadScreen/FirstTeamOverview`, `TrainingScreen/TrainingOvervie`, `TrainingScreen/FixtureSchedule` (all `+0,+6`, one row low). All nine sit on **overlays or nested compositions at Large**, the residual FitHeightToContent/nested-padding cases from the ALIGN1 report. **Listed as known** (not fixed): each needs its own nested-grid measurement, and they are cut-outs on screens a user sees with their own captures only. The random-30 sheet shows every other crop sitting cleanly.

## Match Capture Status (`MATCH4` / `MATCH5` - Paused in `CROP1`)

- **Match reached:** `9th Jan`, `Borussia Dortmund vs 1. FSV Mainz 05` (`0` days advanced; `SquadNumbersTool` progressed via `GenericModalDialog` `Yes`).
- **Screens reached:** `1/23` (`FullScreenTeamSelection` via `open-subtab(907004928)` across `Small`, `Medium`, `Large`; `set-info-display` works during match). Match section captured: `1/24`.
- **Paused & documented (`docs/rea/plans/MATCH-NEXT.md`):** `navigate(id=...)` fell through `PanelManager.Panels` to `NavigateByElement` (`not_allowed: not an exact allow-listed element name` because `NavigateByElement` checks `ElementNamesForPanel` / `IsAllowedElementName`, not `allow.subPanels`), while `open-subtab` routed through `GameWorldTabsAndBookmarksModule` (`activePanel=MatchLoadingScreen` for all `22` non-`globalnavigation` match panels across pre-kickoff and live 1st-half play).

## Schematic Renderer Coverage (UXML-to-Schematic)

- **Tiles rendered from stock UXML element tree:** `281 / 350`
- **Tiles falling back to name & size only (no matching UXML layout in stock index):** `69 / 350` (e.g. `FixtureTeamBody`, `ClubCoachingStaff`, `ClubRecruitmentStaff`, `ClubMedicalStaff`, `Youth Facilities`, `FinancesOverviewGraphs`, `CompetitionAboutRankingsBlock`, `CompetitionFixturesResultsBlock`)
