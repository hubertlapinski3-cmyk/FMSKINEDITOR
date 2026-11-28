# LT1 plan v3 — bad-file tolerance, navigation probes and engine disagreements, one launch

Written by REA-WIN-4 (Y6), corrected by LT1 v3 Part A (A1–A5). **Not run here.** The launch itself is the separate LT1 prompt and goes through the approved scanner with `ensure_client`, on the disposable Dortmund save only. `grid-read` is how each case is observed; it is not a scanner prohibition. Only screens reached in earlier launches are used: player profile Overview, Squad, Portal, the Recruitment bottom bar and competition stages.

Preconditions: `stage5-local` has REA-WIN-4; plugin `0.2.41-scan-nav` is built with a recorded sha256 (Y5); the CustomGridCompositions folder is inventoried and backed up before any write. The two owner files are `a2c95aa7…` = `PlayerReportOverviewComposition-Large` and `8372412d…` = `CompetitionStagesBottomTileComposition`. "Generated" means the file is absent at preflight and is produced from the bundle with the CL3 B1 path (`custom_layouts.load_composition` + `custom_layouts.generate`); its restore is delete-and-confirm-absent. Writer-side `validate_before_write` is bypassed only where stated (C5), by writing the bytes raw.

Order: navigation probes → C1 → C2 → C3 → C4 → C5 → C6 (bad JSON last, because the reader has no try/catch and can throw) → ForceQuitGame(0). One case file in place at a time; navigate, grid-read, screenshot, copy new Player.log exception lines, restore and verify before the next case.

## Navigation probes (before C1)

- Probe A: `open-subtab 3051211776` — Club Profile. Record active panel name, screenshot and grid-read composition.
- Probe B: `open-subtab 5585921` — Finances. Same observations.

Both use the Y5 tool; `objectUniqueID` defaults to the current id. A probe that refuses (PanelID not found, or resolved id `0xffffffff`) is recorded, not retried with an invented value.

## File cases

| # | Composition / screen | Base | Exact bytes change | Prediction (label) | Observation | Restore |
|---|---|---|---|---|---|---|
| C1 | `PlayerReportOverviewComposition-Large` / player profile Overview | owner file `a2c95aa7…` | set one cell's `m_configDescriptionKeys[0]` to `DefinitelyNotATileKey` | key loop breaks at first unknown key; default description then source-rect fallback — tile changes or stock tile reappears (Confirmed mechanism / Inferred UI effect) | grid-read Source = custom (or bundle if rejected) + diffs; screenshot; new Player.log exception lines | byte-exact restore to `a2c95aa7…` |
| C2 | `PlayerReportOverviewComposition-Large` / player profile Overview | owner file `a2c95aa7…` (same file as C1; C1's byte-exact restore completes first) — **not generated** | remove the top-level `m_gridComponents` key (the placements field the reader checks at `+0x50`) | deserialised object has null placements → reader's explicit fail path → `CreateCustomCopy(source)` stock fallback (Confirmed structural / Inferred UI outcome) | grid-read Source = bundle + diffs; screenshot; exception lines | byte-exact restore to `a2c95aa7…` (not delete) |
| C3 | generated `SquadComposition-Large` / Squad | absent, generated from bundle (CL3 B1) | prepend UTF-8 BOM `EF BB BF` only | `File.ReadAllText` strips BOM; `FromJsonOverwrite` parses; layout loads (Confirmed read path / Inferred outcome) | grid-read Source = custom + diffs; screenshot; exception lines | delete and confirm absent |
| C4 | `CompetitionStagesBottomTileComposition` / competition stages | owner file `8372412d…` | pretty-print with newlines and add an unknown top-level key | BOM/whitespace/unknown-key tolerance is JsonUtility's — layout loads (Inferred) | grid-read Source = custom + diffs; screenshot; exception lines | byte-exact restore to `8372412d…` |
| C5 | generated `PlayerSearchReportGridCompositionBottomBarLarge` / Recruitment bottom bar | absent, generated from bundle (CL3 B1) | give two cells the same `(zone,x,y,w,h)` tuple; write raw, deliberately bypassing `validate_before_write` | first-match lookup/fallback wins; one tile duplicated or lost (Confirmed mechanism / Inferred visible outcome) | grid-read Source + diffs; screenshot; exception lines | delete and confirm absent |
| C6 | generated `Portal-Large` / Portal | absent, generated from bundle (CL3 B1) | truncate the JSON mid-object (cut the final bytes) | malformed JSON reaches `FromJsonOverwrite` with no try/catch → likely exception; may block UI (Inferred) | grid-read Source + diffs; screenshot; exception lines; if UI blocks, ForceQuitGame(0), record "blocked UI" and stop | delete and confirm absent |

### A1 corrections (static bundle verification, 2026-11-22)

- C2 was previously "generated / delete-restore", but `PlayerReportOverviewComposition-Large` is an existing owner file (`a2c95aa7…`); generation would overwrite it. C2 now uses that owner file with top-level `m_gridComponents` removed and a byte-exact restore. Generated cases are C3, C5, C6 only — all three names confirmed absent from the CustomGridCompositions folder (0/3 conflicts).
- C5's exact bundle `m_Name` is `PlayerSearchReportGridCompositionBottomBarLarge` (path id `4665413786170859231`, bp 3, 6 components); the old spelling `PlayerReportGridCompositionBottomBarLarge` does not exist in the bundle.
- All other case names are exact bundle `m_Name` matches (6/6 after these corrections). Evidence: `findings/LT1-A1-A2.md` in the derived folder.

## Part A additions

- **A2 probe ids:** both confirmed equal to `PanelID.m_id` by following `m_panelIDRef.m_AssetGUID` through `ui-panelids` (`w3_panelids_all.json`): `3051211776` → `ClubProfileCard`, `5585921` → `ClubFinancesCard`. No id corrections.
- **A3 plugin fallback:** `open-subtab` now tries `pm.Panels` first, then `FindObjectsOfTypeAll(Il2CppType.Of<PanelID>())`, logs the matched route and the `objectUniqueID` with its source screen; rebuilt sha256 `1684FA78095170789687B7760A8543675F2AAB4EC716FCC81788161F69E8DBC2`, 55 tests pass. Not deployed here.
- **A4 engine disagreement targets** (from `evidence/y4-parity-large.json`, pixel rects at 2560×1440 in `evidence/a4-targets-large.json`):
  1. `4_Tiles_2x4x4_2x4x2-Large` / Portal — `Portal Card Template Element`, one_rule `30 2 15 2`, REA `8 2 4 2`.
  2. `SquadYouthPerformanceComposition-Large` / Squad — `PerformanceTable`, one_rule `0 3 23 10`, REA `0 2 20 5`.
  3. `ClubBoardCardGridComposition-Large` / Club family (Finances probe screen) — `ClubVision`, one_rule `19 4 4 4`, REA `23 4 4 4`.
  Measure these in B5, preferably after the probes succeed for the third one.
- **A5 added-tile misses:** harness input differed — the added tile's prepared column was the raw JSON x=16 instead of BuildGraph's resolved x=26 after 20→30 strip growth; MinSize/MaxSize/features matched the description config. Fixed in the harness only; **rea_rule 27/27**. Engine logic unchanged.

Order in the launch: probes → A4 engine measurements → C1 to C5 → C6 last.

## LT3 Part A additions

- `open-subtab` 0.2.43: fixed the `KeyNotFoundException` by replacing 10 bare dictionary accesses with named faults, added `open-subtab <m_id> --dry-run` (resolves PanelID route and objectUniqueID without opening). sha256 `BD2A935FD3167FE6FE0A9DB5BE30539C5F3E446AA6706BD912B51328AC741D26`, 73 tests pass.
- Refreshed parity (current 27/27 engine): 347 agree / 65 disagree. Intersection with LT2 on-screen compositions is empty; fallback targets are the largest disagreements, led by `4_Tiles_2x4x4_2x4x2-Large` on Portal (`PanelID 989379584`).
- Proven C1/C2 route: Squad tab → `invoke-text-link {panel:"SquadScreen", element:"primary-text", text:"Waldemar Anton", linkId:0}` → PlayerReport/Overview. C4 PanelID `3954349056` (`CompetitionStagesCard`).

## Postflight acceptance

Final CustomGridCompositions hash set equals preflight; owner files match 2/2; every generated file absent; saves unchanged except the allowed session counter; cfg guard, 590 + 3 check and the protected-prefix checks pass. Every LT1 outcome is recorded as **Empirical** in `STAGE-LT1.md` and used to relabel the pre-write checks in `skin_editor/custom_layouts.py`.
