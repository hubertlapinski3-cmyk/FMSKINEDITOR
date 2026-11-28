# Expanding trigger: what makes a reflow-0 composition expand (J4)

Offline, archived set C only. J2's rule was applied to all 1820 reflow-0 compositions; J3 showed it breaks
SquadComposition-Standard. J4 puts the pre-J2 rule back for everything except the measured profile and looks for
the real trigger.

## 1. Where the "measured/expected" Standard rectangles come from

They are **predicted only**, not screenshot-measured. `docs/rea/STAGE-5H-INTEGRATION-REPORT.md` lines 101-106
give the Standard cell list (design coordinates), the 18x11 grid and the 67.1/14.4 pitch (stride 81.5), and line
359 names the Stage 3G screenshot `the Crimson workspace\workspace\notes\ui-dumps\screens\stage5h-A-1440x900-231016.png`.
The report has no per-host screenshot rectangle table; the J3 "measured/expected" column was derived from those
design/pitch lines. There is therefore no measured per-host target for Standard.

## 2. Restriction code

`skin_editor/render/preview.py:281` `MEASURED_EXPANDING = {"PlayerReportOverviewComposition-Large"}`,
`:288` `expands()`, and `build_preview` uses `expanding = reflow == 0 and expands(composition)`. Every other
reflow-0 composition uses the pre-J2 `Assembler.place` packing rule and is labelled
`ESTIMATE (m_reflowMode 0 but no measured expansion; pre-J2 packing)`.

Tests: PlayerReport still 7/7 within 0.8 px; SquadComposition-Large unchanged; SquadComposition-Standard
matches the pre-J2 output exactly (Tactics 14,0,4x4; Training 14,4,4x2; Atmosphere 14,6,4x2;
HumanActions 0,0,14x1; FirstTeamOverview 0,1,14x10). All 37 preview tests pass.

## 3. Serialized field comparison

| field | PlayerReportOverviewComposition-Large | SquadComposition-Standard | SquadComposition-Large |
|---|---|---|---|
| panel grid element | unnamed `ScalableBindableGridLayoutElement.flex-grow-class` + `FixedAspectGridLayoutElement.si-tile-layout` | named `ScalableBindableGridLayoutElement#…dashboard-grid-layout` + same FixedAspect child | same named dashboard element |
| grid classes | flex-grow-class | flex-grow-class dashboard-grid-layout | flex-grow-class dashboard-grid-layout |
| set | PlayerReportOverviewCompositionSet | SquadTileCompositionSet | SquadTileCompositionSet |
| set breakpoints | 1,2,3,5 | 1,2,3,5 | 1,2,3,5 |
| m_layoutMode | 0 | 0 | 0 |
| m_layoutPreset | empty 0x0 | empty 0x0 | empty 0x0 |
| m_reflowMode | **0** | **0** | **1** |
| m_axisGrowModeHorizontal | 0 | 0 | 0 |
| m_axisGrowModeVertical | 0 | 0 | 0 |
| m_contentAlignment | 0 | 0 | 0 |
| m_allowedTags | [] | [] | [] |
| design grid | 20x8 | 16x8 | 20x10 |
| band cells max > design | **yes** (2->4 for four cells; 8x2 max 8x4) | **no** (every band cell max = design) | **no** (every band cell max = design) |
| HumanActions max | absent | 100x100 | 100x100 |
| FirstTeamOverview max | absent | 100x100 | 100x100 |
| cell count | 7 | 5 | 5 |

The only composition-level field that differs between Profile and Standard is `m_reflowMode`? No — both are 0.
The observable difference is **the band cells' max sizes**: only Profile's non-full-width cells may grow.

## 4. IL2CPP findings

**Found**: `SI.UI.GridComposition.AxisGrowModeHorizontal`, `AxisGrowModeVertical`, `GetSizeWithGrowMode`,
`ApplyAxisGrowMode`; `SI.UI.GridLayoutElementBase.SetExpandToContent`, `m_changeExpandToContentState`,
`<AxisGrowModeHorizontal>k__BackingField`, `<AxisGrowModeVertical>k__BackingField`;
`SI.UI.GridLayout.ResizeGridToFit`, `FitHeightToContent`; `SI.Bindable.GridSelector.m_stretchElements`;
`SI.Bindable.BindableGridLayoutElement.set_FitHeightToContent`.

**Inferred**: `GetSizeWithGrowMode`/`ApplyAxisGrowMode` consume the axis-grow fields (both 0 here, so they do not
explain the difference); `SetExpandToContent` and the per-cell `m_expandToContent` (all 0 here) are the likely
code path for per-cell growth; `m_stretchElements` may select which cells stretch.

## 5. Ranked hypotheses and deciding tests

1. **Per-cell growth capacity (max > design) is the trigger.** Profile's band cells have max 4x4/8x4 over a 2x2
   design; Standard/Large band cells have max = design. Deciding test: edit one Standard band cell's
   `m_maxSize` to 4x4 (single-field edit) and measure Standard at 1440x900 Large UI; expansion there means cell
   capacity decides.
2. **Panel grid class/name (`dashboard-grid-layout` vs unnamed) decides.** Profile's grid element is unnamed;
   Squad's is named and carries `dashboard-grid-layout`. Deciding test: measure another panel with the unnamed
   `ScalableBindableGridLayoutElement` that has expandable cells (or edit only that class in a scratch layout).
3. **A composition field other than reflowMode (axis-grow/layout preset/set variant) decides.** All three have
   axis-grow 0 and an empty preset, so this is the weakest; deciding test: find a reflow-0 composition with a
   non-zero `m_axisGrowMode*` and measure its screen, or flip one axis-grow field in a scratch composition.

Until one is decided, only PlayerReportOverviewComposition-Large expands in the preview; all other reflow-0
compositions use the pre-J2 packing rule and are labelled ESTIMATE.
