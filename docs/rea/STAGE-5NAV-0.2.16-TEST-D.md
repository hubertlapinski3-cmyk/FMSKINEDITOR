# Test D (Happiness AddCell), 0.2.16: writer PASS, geometry prediction FAILED

Run: 2026-11-20, one game session against the disposable Dortmund save. Plugin `0.2.16-scan-nav`
(`B5287630…`), game `27.1.0.2505117`, client 2560x1440 windowed, Information Display Small / Text Scaling
Larger (unchanged; never opened).

## What was built

- Project `scanner-test-d` (live workspace, marked `TEST-D.md`); one AddCell in `SquadComposition-Large`:
  **Happiness**, description `SquadHappinessTileDescription` (`8895524265953504165`), configuration index **2**
  (4x4, asset `SquadHappinessTile_4x4`), design `x=16, y=12, w=4, h=4`, element id **Happiness**.
- **The element id was unused in the composition** before the build: not in the grid
  (Atmosphere, Tactics, Training, HumanActionsControlPanelBlock, FirstTeamOverview), not in the optional slices
  (SquadHierachy, MedicalCentre, Loans), not in the placement bindings. The writer enforces this check and the
  test pins it (a taken id is refused).
- The description is already a member of the composition's own `m_gridElementSet` (`SquadTileSet`,
  `-8528409162356502204`), so **the set was not changed**; the writer adds the cell and its placement binding.
- Built from archived stock set C through `build5g` + `patcher.write_package`:
  **941,705 bytes, sha256 `6287076E75FDC5B4B26E324ECAF5464FF150DE82339FEBECC8C4048245BE6D27`**.
  The two test-only overrides are recorded in `package.json`, `build-5g-report.json` and `build-manifest.json`
  (AddCell allowed; design grid relaxed for rows 12-15).
- Offline cell layer: object set 4198/4198; `check_ops []`; **exactly one added cell** at index 5 with location
  16,12,4x4, configuration size 4x4 and asset GUID `ee9c1eef…`; one added placement binding; the five existing
  cells byte-identical; the grid element set unchanged; leaf diff only `/m_gridComponents[len]` and
  `/m_placementBindings[len]`.

## Install and close

Preflight ready with exactly `catalog_crc_mismatch` + `manifest_mismatch`; applied in transaction
`20261120T134307Z-70adb950`; installed bytes verified `6287076E…`; rolled back. After rollback the bundle is
`56966660…`; **590 aa files and the 3 catalog/manifest controls are byte-identical to the pre-apply inventory**
(only the target's mtime changed). `install.recovery_scan`: no unfinished transactions. Quit was the 0.2.16
primary menu path in 16.1 s, no kill. Save hash unchanged (`589CCF3D…`). The only expected launch change is the
automatic session counter; the safety compare reports `differences {}`.

## Runtime: the cell renders, but not where predicted

Measured at 2560x1440 after loading the Dortmund career and opening Squad:

| cell | measured rect |
|---|---|
| Tactics | 2160.2, 97.7, 311.5 x 311.5 |
| Training | 2160.2, 425.8, 311.5 x 311.5 |
| Atmosphere (stock, 2 rows) | 2160.2, 753.9, 311.5 x 147.5 |
| HumanActionsControlPanelBlock | 28.3, 97.7, 2115.2 x 66.4 |
| FirstTeamOverview | 28.3, 179.7, 2115.2 x 1213.9 |
| **Happiness** | **2160.2, 918.0, 311.5 x 311.5** |

The five existing cells are unchanged. **Happiness content is visible, not an empty state**: texts include
`HAPPINESS`, `0 Unhappy players`, `Player` and `Happiness` (screenshot confirmed). Player.log carried the
expected `CRC Mismatch … Will not load AssetBundle 'aa\StandaloneWindows64\ui-tileslayouts_assets_all.bundle'`
line and the game used the modified bundle.

**Visible optional tiles (correction, 2026-11-20).** Stock has the three bottom optional tiles SquadHierachy
(row 10), MedicalCentre (row 12) and Loans (row 14). The added cell sets the composition's **design bottom to 16**
(serialized y=12 + 4 rows), so the bottom region starts at row 16: all three slots are outside the 16-row grid and
**none is shown**. The cell layer and the five grid cells are unchanged, but the visible optional tiles changed;
the earlier measurement said "none shown" without having measured the slot hosts. The tree has no
SquadHierachy/MedicalCentre/Loans hosts in this state.

**The prediction failed.** The build serialized `y=12`, but the game placed the cell at **y=918.0 (row 10)**,
not `1081.7` (row 12); height 311.5 rather than 311.4. Rows 10-11 are therefore **not empty** — the new cell
occupies rows 10-13. The runtime evidently does not honour an out-of-grid row literally: it packs the cell
directly under the stock 2-row Atmosphere (the next free row, 10), i.e. it reflows or clamps the right column.

This has a consequence for the intended C+D compatibility: the build keeps `y=12`, but one run cannot tell
whether the runtime **stacks** the column (in which case a combined skin with C's 4-row Atmosphere would put
Happiness at row 12, as intended) or **clamps to the design edge** (row 10, which would overlap C's cell). The
combined case is **not proven**; it needs a combined build, or a second single-cell run with different preceding
heights.

## Build-review placement options (2026-11-20)

For an AddCell the review now shows the requested placement and the aligned placement that hides the fewest
optional tiles, each with its design bottom and hidden slots. For this stock+D case:

| option | row | design bottom | optional slots |
|---|---|---|---|
| requested | 12 | 16 | hides SquadHierachy, MedicalCentre, Loans |
| **lowest impact** (default) | **10** | **14** | hides MedicalCentre, Loans; **keeps SquadHierachy** |

(The rows are the ones the runtime packs; a requested row the runtime would move is still refused unless the
owner chooses the aligned alternative.) The build report, package and Playground panel carry
`addcell_placement_options`.

## Verdict

The **AddCell writer works end to end**: one cell is added at the cell layer with its existing description and
configuration, the object set is unchanged, it renders with real content, and the whole install rolls back
byte-identically. The single-run position is explained by the packing rule: the runtime compacts the column
instead of honouring row 12 literally. The combined C+D run (see `STAGE-5NAV-0.2.16-TEST-CD.md`) proves that
rule and promotes AddCell for aligned column-end placements; a placement the runtime would move is refused with
the packed row named.

Evidence pointer: `docs/rea/evidence/stage-5nav/test-d-pointer.txt`.
