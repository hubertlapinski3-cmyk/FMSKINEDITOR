# Stock Squad baseline with the optional-slot hosts (2026-11-20)

No install. Game `27.1.0.2505117`, client 2560x1440 windowed, Information Display Small / Text Scaling Larger,
Dortmund career loaded through the guard, Squad opened and settled. The game's bundle was stock
(`56966660…`) before and after; the save was restored and is unchanged (`589CCF3D…`).

## Every visible tile host (8, not 5)

| element id | rect | row | region |
|---|---|---|---|
| HumanActionsControlPanelBlock | 28.3, 97.7, 2115.2×66.4 | 0 | grid |
| Tactics | 2160.2, 97.7, 311.5×311.5 | 0 | grid |
| FirstTeamOverview | 28.3, 179.7, 2115.2×1213.9 | 1 | grid (flexes to row 16) |
| Training | 2160.2, 425.8, 311.5×311.5 | 4 | grid |
| Atmosphere | 2160.2, 753.9, 311.5×147.5 | 8 | grid |
| **SquadHierachy** | **2160.2, 918.0, 311.5×147.5** | **10** | optional slot (`m_bottom[0]`) |
| **MedicalCentre** | **2160.2, 1082.0, 311.5×147.5** | **12** | optional slot (`m_bottom[1]`) |
| **Loans** | **2160.2, 1246.1, 311.5×147.5** | **14** | optional slot (`m_bottom[2]`) |

Slot texts confirm identity: Hierarchy shows Leaders/Highly Influential/Influential/Others; Medical Centre shows
“4 players injured”, the injured names and “8 players at risk of injury”; Loans shows “5 Players” and its table.
Screenshot: `test-stock-squad-2560x1440.png`. Tree: `tree-SquadScreen-test-stock.json`.

## The rule, from the four states

The optional slices are all in `m_optionalSlices.m_bottom`, each 4×2, with serialized y offsets 0, 2, 4. The
grid's **design bottom** is the maximum serialized cell bottom (not the flexed FirstTeamOverview height, and not
the rendered row of an added cell). The `m_bottom*` region starts at that design bottom and adds each slice's
offset. A slice is instantiated only while it fits the measured 16-row grid.

| state | design bottom | Hierarchy | MedicalCentre | Loans |
|---|---|---|---|---|
| stock | 10 | row 10 | row 12 | row 14 |
| Test C (Atmosphere 4 rows) | 12 | row 12 | row 14 | would start 16 → **hidden** |
| Test D (Happiness at y=12, 4 rows) | **16** | would start 16 → hidden | 18 → hidden | 20 → hidden |
| Test C+D | 16 | hidden | hidden | hidden |

This is why rows 14–15 stayed empty under Happiness in Test D: the bottom region is anchored at the **design**
bottom (16), not at the rendered cell's packed bottom (14). The added cell's serialized y=12/h=4 set the design
bottom to 16 even though the game packed the cell up to row 10.

`m_instantiationOrder` is `[3, 4, 1, 6, 0, 2, 5, 7]`; in stock and C the eight hosts are children 0–7, the slots
being 5 (Hierarchy), 6 (MedicalCentre), 7 (Loans). The order decides instantiation sequence; the design-bottom
anchor decides whether a slot exists on screen. In D/C+D the added grid cell occupies child 5, but the slots are
not “replaced” by index: they are anchored below row 16 and are therefore not instantiated.

## Correction

The earlier Test C measurement sentence **“no optional slots shown”** was wrong: it filtered the panel tree for
the five known grid cell ids and missed the optional-slot hosts. The stock baseline has **8 visible tile hosts**
and the five previous reports’ “five cells unchanged” statements remain true for the grid cells, but the visible
optional tiles changed in C, D and C+D. The preview now uses `place_slice()` with this design-bottom rule and
reports hidden slots (`optional_slots_hidden`). The build report lists the slots an AddCell/ResizeNode hides or
moves (`optional_slot_effects`).

Evidence pointer: `docs/rea/evidence/stage-5nav/test-stock-pointer.txt`.
