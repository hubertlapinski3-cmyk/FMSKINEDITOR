# Test C+D (resize + add together), 0.2.16: PACKING confirmed; AddCell promoted for aligned placements

Run: 2026-11-20, one game session against the disposable Dortmund save. Plugin `0.2.16-scan-nav`
(`B5287630…`), game `27.1.0.2505117`, client 2560x1440 windowed, Information Display Small / Text Scaling
Larger (unchanged; never opened).

## 1. Offline field read: the rule is packing

`SquadComposition-Large` (`4181126630784745451`), archived stock set C:

| field | value |
|---|---|
| `m_reflowMode` | **1** |
| `m_axisGrowModeVertical` | 0 |
| `m_axisGrowModeHorizontal` | 0 |
| `m_contentAlignment` | 0 |
| `m_layoutMode` | 0 |
| `m_layoutPreset` | empty (0x0) |

`global-metadata.dat` carries the same class family's members: `FindPlacement`, `ApplyAxisGrowMode`,
`GetSizeWithGrowMode`, `CompactMode`, `CompactModeChanged`, `AnyGridComponentMoved`, `shifts`, `visited`,
`toVisit`, `ReflowOrderMode` (`HorizontalFirst`/`VerticalFirst`), `LockedX`/`LockedY`. That is a compaction/
reflow implementation, and `m_reflowMode = 1` switches it on. The rule implied is **packing: each column is
compacted vertically, cells placed consecutively in order** — not clamping to the design edge. The Test D
single-cell result (serialized row 12 rendered at row 10, directly under the stock 2-row Atmosphere) is what
packing predicts. The field evidence is outside the repo (`stage-5i/test-cd/fields.json`, `FA7E9544…`).

Both predictions were committed before the launch (`docs/rea/evidence/stage-5nav/test-cd-prediction.txt`,
commit `15068c9`).

## 2. Combined run

One package from archived stock set C with both operations in `SquadComposition-Large`:

- `ResizeNode`: Atmosphere 16,8,4x2 → 4x4, max 4,4 (buildable since Test C; no override).
- `AddCell`: **Happiness** (`SquadHappinessTileDescription`, config 2, 4x4) at x=16, y=12, 4x4; element id
  checked unused across grid, optional slices and placement bindings.
- AddCell and rows 10-15 design-grid overrides recorded in package/report/manifest. Built payload
  **941,704 bytes, sha256 `0D10D3C2F839505764241E9A4CD1BEF13BB3320F3C7A49DE7FF4D48EDEE85346`**.
- Offline: object set 4198/4198, `check_ops []`, one resize + one add only; 5 existing cells byte-identical;
  one added cell + one placement binding; `m_gridElementSet` unchanged.

Preflight ready with exactly `catalog_crc_mismatch` + `manifest_mismatch`; applied in transaction
`20261120T140347Z-094f9693`; installed bytes verified; rolled back.

### Measured (2560x1440)

| cell | rect |
|---|---|
| Tactics | 2160.2, 97.7, 311.5 x 311.5 |
| Training | 2160.2, 425.8, 311.5 x 311.5 |
| Atmosphere | **2160.2, 753.9, 311.5 x 311.5** |
| HumanActionsControlPanelBlock | 28.3, 97.7, 2115.2 x 66.4 |
| FirstTeamOverview | 28.3, 179.7, 2115.2 x 1213.9 |
| Happiness | **2160.2, 1082.0, 311.5 x 311.5** |

The **packing prediction passed**: Atmosphere occupies rows 8-11 (311.5 high), Happiness starts at row 12
(1082.0 vs predicted 1081.7, +0.3 px), gap 16.6, **no overlap**. The clamping prediction (Happiness row 10,
overlapping) did not occur. Happiness content is real (`HAPPINESS`, `0 Unhappy players`, `Player`, `Happiness`).
Player.log printed the expected CRC Mismatch and the game used the bundle. Quit was the 0.2.16 menu path in
16.2 s, no kill.

**Visible optional tiles changed (measured).** Stock shows SquadHierachy row 10, MedicalCentre row 12, Loans
row 14. With C+D the design bottom is 16, so all three bottom slots start at row 16 and **none is shown**. The
five grid cells are unchanged; the three optional tiles are hidden. This was measured in the stock baseline and
the C/D/C+D trees; the earlier "none shown" statement was an unmeasured assumption (`STAGE-5NAV-STOCK-SLOT-BASELINE.md`).

Safety: save `589CCF3D…` unchanged; rollback restored `56966660…`; 590 aa files + 3 controls byte-identical to
the pre-apply inventory; recovery scan empty; only the expected session counter changed (`differences {}`).

## 3. Preview and promotion

**Preview now models the rule.** `render.screen.pack_rows()` groups cells by column (x, width), orders them by
their serialized row (then cell index) and lays them out consecutively, each keeping its height. It is used by
`Assembler.place` for the screen canvas and the 5F preview; session resizes and added cells are applied before
packing. For the C+D project the preview and screen canvas now show Atmosphere at row 8 height 4 and Happiness
at row 12, matching the game. The bottom optional slices are placed by `place_slice()`: they start at the grid's
**design bottom** and stack by their serialized offsets, and a slice beyond the 16-row grid is reported in
`optional_slots_hidden` rather than drawn. Against the four states this reproduces stock (H10/M12/L14), C
(H12/M14, Loans hidden), D and C+D (all hidden). Unit tests pin all four.

**Build review names the optional tiles affected.** `optional_slot_effects` is written into the build report,
package and manifest and shown in the Playground's build panel. For C+D it says: resizing Atmosphere moves
SquadHierachy to row 12 and MedicalCentre to row 14 and hides Loans; adding Happiness then hides SquadHierachy
and MedicalCentre (and moves the already-hidden Loans to row 20) at the measured 16-row grid.

**AddCell is promoted, narrowly.** It is buildable when the runtime's packed row equals the requested row — i.e.
the added cell already sits where packing puts it (the C+D case, append at the end of a column). The build
review refuses a placement the runtime would move, naming the packed row ("the runtime packs this added cell to
row 10, not the requested row 12"), and still refuses duplicates, a size other than the configuration's own,
overlap, and a non-end cell index. The combined session rebuilds **without any AddCell override** and produces
the same `0D10D3C2…` payload. ResizeNode stays buildable for enlargement with the configuration unchanged,
as decided after Test C.

Scope: the packing rule is proven for `SquadComposition-Large`'s right column and inferred from the serialized
reflow fields for the same composition family; AddCell on compositions where the preview cannot compute a
packed position is not claimed. The model is shown, not assumed: an unaligned placement is refused rather than
silently moved.

## Verdict

**PASS.** The open position rule is now known (packing), modelled in the preview, and enforced at build.
AddCell is promoted for aligned column-end placements; unaligned placements stay refused with the packed row
named. The optional bottom tiles are part of the model: the reports now state that the five grid cells stayed
unchanged while the visible optional tiles moved/hid (C: Loans hidden; D and C+D: all three hidden), and the build
review lists those effects. Evidence pointer: `docs/rea/evidence/stage-5nav/test-cd-pointer.txt`.
