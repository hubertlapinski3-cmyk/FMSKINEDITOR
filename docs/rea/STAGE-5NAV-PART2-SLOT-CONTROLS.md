# Part 2: remove-only, reorder and the instantiation-order control (2026-11-20)

Three valid launches, one change each, exactly 2560x1440 windowed, Information Display Small, Dortmund save
only. Each was built from stock set C, installed transactionally, launched, measured from a full-size
screenshot, rolled back and checked (590 + 3, save and preference/config hashes). Predictions were committed
first (`docs/rea/evidence/stage-5nav/test-part2-predictions.txt`, commit `6575c6c`).

Every valid run verified: client 2560x1440, **grid 16 rows**, **Advice header y 122.1** (the header control;
the Advice text box top is 111.3). Runs outside those bounds were discarded.

| launch | change | prediction | measured result | verdict |
|---|---|---|---|---|
| 1 | remove-only Loans from `m_bottom` | H row 10, M row 12, Loans absent; 7 hosts | exactly that; 7 hosts (5 grid + H/M) | **PASS** → remove-only promoted |
| 2 | reorder: swap SquadHierachy and MedicalCentre (`[MedicalCentre, SquadHierachy, Loans]`) | M row 10, H row 12, L row 14; 8 hosts | exactly that; 8 hosts | **PASS** → reorder promoted |
| 3 | instantiation-order control: A3 add (Happiness fourth bottom slot, y6) **without** extending `m_instantiationOrder` (stays `[3,4,1,6,0,2,5,7]`) | Happiness starts at row 16 → hidden; H/M/L at 10/12/14; 8 hosts | exactly that; 8 hosts, no Happiness | not required at runtime (Prompt 2 control, transaction 20261120T171540Z-ec4e6974); the writer extends it for structural consistency |

## Writer correction found by launch 2

The first launch 2 build reordered the slice list but left each slice's `m_location.y` unchanged, so the game
still showed H10/M12/L14. The writer now reassigns the offsets in the new order (`y = 0, 2, 4...`), and the
re-run measured M10/H12/L14 as predicted. That first attempt is **not** a valid launch-2 measurement; it
confirmed that the row comes from `m_location.y`, not from the list order.

## Launch 3 caveat — this run cannot decide the question

Happiness at row 16 is clipped by the 16-row grid, so its absence is predicted **whether or not**
`m_instantiationOrder` matters. The prediction was identical in both worlds and the control therefore decides
nothing. The extension is not required at runtime (Prompt 2 control, transaction 20261120T171540Z-ec4e6974); the writer extends it for structural consistency. The decisive experiment is Prompt 2: Variant B (Happiness
replaces Loans at the visible row 14) with only the new order entry missing.

The control bundle's order stayed the stock array `[3,4,1,6,0,2,5,7]`.

**Prompt 2 later decided this**: the same Variant B at the visible row 14, with the Happiness index omitted,
rendered Happiness with its texts and 8 hosts; the runtime extension is therefore **NOT REQUIRED**.

## Promotion after Part 2

- **remove-only and reorder-slot are promoted** for `m_bottom` on `SquadComposition-Large` at 2560x1440 Small.
- add-slot and replace remain promoted from Test E.
- Other regions and settings (including `m_right`) remain candidates/estimates.
- "If the add half of a replace is undone in the Studio, the remaining remove-only edit is still buildable for
  the measured m_bottom case; outside that case (e.g. `m_right`) it falls back to candidate and does not build
  without an explicit test override." The fallback test uses `m_right`.

## Safety, every launch

Rollbacks restored `56966660…`; **590 aa + 3 controls byte-identical** to the pre-apply inventory;
`install.recovery_scan` empty; save `589CCF3D…` unchanged; the only expected change is the session counter.
Transactions: remove `20261120T160316Z-eda10928`, reorder (valid) `20261120T161306Z-ddc29cd8`, control
`20261120T161706Z-6c58dd01`.

Bundle hashes: remove `c4672f1b…`, reorder `90cb8e4c…`, control `80459464…`.
