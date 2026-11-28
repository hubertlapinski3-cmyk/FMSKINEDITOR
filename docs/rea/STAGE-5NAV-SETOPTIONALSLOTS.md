# SetOptionalSlots writer and its first runtime test (2026-11-20)

Two variants, one launch each, built from stock set C, installed transactionally and rolled back. Game
`27.1.0.2505117`, client **2560x1440** (verified exactly), Information Display Small / Text Scaling Larger.
The m_bottom slot rule is **measured here for `SquadComposition-Large` at this setting**; other regions and
settings are estimated, and the `m_right` region used by Golden Boy is **untested**.

## Writer

New operation `SetOptionalSlots` (add/remove/reorder promoted for the measured `m_bottom` case; other regions
remain candidates) with three sub-ops, all editing only `m_optionalSlices`:

- `add-slot`: reuses an existing description + configuration from the composition's own set, appends a slice to
  the named region, and **extends `m_instantiationOrder` with the new element index**.
- `remove-slot`: removes a slice and its element index (higher indices shift down).
- `reorder-slot`: reorders the region's slice list and reassigns each slice's `m_location.y` from the cumulative
  heights in the new order (not a fixed 0/2/4 step); the grid cells and design bottom are untouched.

The writer also extends `m_instantiationOrder` with the new element index (and keeps it consistent on remove).
**This is structural consistency with the stock composition; a decisive test (Prompt 2, Variant B at the visible
row 14 with the order entry omitted) showed it is not required at runtime (Prompt 2 control, transaction 20261120T171540Z-ec4e6974); the writer extends it for structural consistency.** Variant A's earlier replacement of
Loans was caused by the invalid small-client run, not by the order.

## Variant A — Happiness as a fourth bottom slot after Loans

Built package `a3fbf192…` (bundle `ui-tileslayouts_assets_all.bundle`), AddCell-style candidate override recorded.
m_bottom after the write: `SquadHierachy(y0), MedicalCentre(y2), Loans(y4), Happiness(y6)`,
`m_instantiationOrder [3,4,1,6,0,2,5,7,8]`; grid cells byte-identical, design bottom 10.

Prediction: H row 10, M row 12, L row 14, **Happiness row 16 → hidden**.

Measured (after a valid exact-2560x1440 run): **8 hosts** — the five grid cells plus **SquadHierachy 2160.2,
918.0, 311.5×147.5; MedicalCentre 1082.0; Loans 1246.1**. Happiness has no host. **Prediction passed.**

**Invalid early attempts (corrected).** The first variant A attempts are **not measurements**: they ran at a
smaller client with the same layout offset as the discarded 1385 px run (the Advice header at about y 137 against
about 122) and showed a half-built screen (empty Training week, bare Tactics markers). That layout has a 15-row
grid, which also explains why Loans disappeared there; it is not evidence about `m_instantiationOrder`. The
recorded run enforced an exact 2560×1440 client (16 rows, Advice header at the normal offset) and is the only A
measurement used.

## Variant B — Happiness in place of Loans

Built package `5d16dc85…`, candidate override recorded. m_bottom: `SquadHierachy(y0), MedicalCentre(y2),
Happiness(y4)`; Loans removed.

Prediction: H row 10, M row 12, **Happiness row 14 visible**, Loans gone.

Measured: **8 hosts** — five grid cells plus SquadHierachy 2160.2, 918.0; MedicalCentre 1082.0;
**Happiness 2160.2, 1246.1, 311.5×147.5**. Slot texts: `HAPPINESS`, `0 Unhappy players`, `33 squad players`.
**Prediction passed.**

## Safety (both variants)

- Variant A transaction `20261120T151427Z-a12b8603`; variant B `20261120T152222Z-043d712d`; both completed and
  **rolled back**.
- After each rollback: bundle `56966660…`; **590 aa files + 3 controls byte-identical** to the pre-apply
  inventory; `install.recovery_scan` empty.
- Quit clean via the 0.2.16 menu path (16.1–16.2 s), no kill. Save `589CCF3D…` unchanged; safety compare
  `differences {}` with only the expected session counter.
- Nothing installed now; game closed.

## Status and promotion

**SetOptionalSlots add-slot, remove-only and reorder-slot are promoted for `m_bottom` on
`SquadComposition-Large` at 2560x1440 Small**, the measured case (remove-only and reorder proven by the Part 2
launches; add/replace by Test E). They build without a candidate override and the build review records the
effect. Other regions and settings remain estimates, and **`m_right` remains untested** (the region Golden Boy
used).

The Part 2 instantiation-order control (same add without extending `m_instantiationOrder`) did not show
Happiness, but that proves nothing: Happiness starts at row 16, which the 16-row grid clips whether or not the
order entry matters, so the row-16 control decided nothing. **Prompt 2 decided it**: Variant B at the visible
row 14 with the new index omitted from `m_instantiationOrder` showed Happiness with its texts, 8 hosts. The
extension is not required at runtime (Prompt 2 control, transaction 20261120T171540Z-ec4e6974); the writer extends it for structural consistency.

The build review names the selected preview size and says when an added slot will not appear, e.g.
**“adding optional slot Happiness starts at row 16; the grid's last row is 15 (needs a taller grid) at
2560x1440 Small”**.
The preview size/setting comes from the project session's saved preview settings, defaulting to the measured
2560x1440 Small.

## Prompt 2 — decisive order control (2026-11-20)

Variant B (remove Loans, add Happiness at y4, row 14) built from stock set C with the Happiness index omitted
from `m_instantiationOrder`. Offline: the order `[3,4,1,6,0,2,5]` covers every other element exactly once, and
the leaf diff against the valid variant B package (`5d16dc85…`) is only
`/m_optionalSlices/m_instantiationOrder[len]`. Control bundle `fa7cb6fa…`.

Prediction committed before launch (`test-order-control-prediction.txt`, commit `344f71a`): if order is not required,
H10/M12/Happiness14 with texts and 8 hosts; if required, H10/M12, no Happiness, row 14 empty, 7 hosts.
Measured at exact 2560x1440, grid 16 rows, Advice header y 122.1: **H10, M12, Happiness at row 14 with
`HAPPINESS` / `0 Unhappy players` / `33 squad players`, 8 hosts**. **Verdict: not required at runtime (Prompt 2 control, transaction 20261120T171540Z-ec4e6974); the writer extends it for structural consistency.**
Transaction `20261120T171540Z-ec4e6974`; rollback restored 590 aa + 3 controls byte-identically, save
`589CCF3D…` unchanged, `differences {}`, recovery scan empty.

Evidence pointer: `docs/rea/evidence/stage-5nav/test-slots-pointer.txt`.
