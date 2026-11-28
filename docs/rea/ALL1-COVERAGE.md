# ALL1 Coverage & Scoring Report

Measurements taken at `2560x1440` fullscreen, Text Scaling `Larger`, across all three Information Display levels (`M1 = Small`, `M2 = Medium`, `M3 = Large`), plus S2 in-match paused captures (`scene 206aed28c84736c4faa6bf3f20655240`).

- **S1 captures build:** `27.1.0.2505117` (carried over to `27.1.1.2511875` — `ui-tileslayouts_assets_all.bundle` is byte-identical and UPD1 U2 confirmed 0 behaviour changes in layout code).
- **S2 match captures build:** `27.1.1.2511875` (`fm27-rel-04-update1`, Steam build `26797085`).

## Matrix Expectations & Measured Runtime

| Entry | Info Display | ScaleDelta | Expected UI Scale | Measured UI Scale | Active Breakpoint | Default Content Rect | Default Grid |
|---|---|---:|---:|---:|---|---|---|
| M1 | Small (`2`) | `0.5` | `1.024` | `1.024` | `Large (3)` | `[15.6, 85.9, 2468.8, 1319.3]` | `30 x 16` |
| M2 | Medium (`1`) | `0.25` | `1.22488` | `1.2248803` | `Large (3)` | `[13.1, 71.8, 2063.9, 1102.9]` | `25 x 13` |
| M3 | Large (`0`) | `0.0` | `1.52381` | `1.5238096` | `Large (3)` | `[10.5, 57.7, 1659.0, 886.6]` | `20 x 11` |

## 1,815 Editable Compositions Coverage

- **Total compositions in dump:** `1,834` (`1,815` editable by file, `19` templates)
- **Measured (union across M1, M2, M3):** `143 / 1,815`
  - **M1 (`Small`):** `141` scored, `140` pass, `1` mismatch (`1` unmeasurable) -> `docs/rea/data/all1-m1.json` & `docs/rea/data/fullscreen-2k-measurements.json`
  - **M2 (`Medium`):** `141` scored, `139` pass, `2` mismatch (`1` unmeasurable) -> `docs/rea/data/all1-m2.json`
  - **M3 (`Large`):** `139` scored, `138` pass, `1` mismatch (`2` unmeasurable) -> `docs/rea/data/all1-m3.json`
- **Not reached (`1,672 / 1,815`):**
  - `not selected at any tested entry`: `992` (e.g. `Phone`, `FMC`, `Small`, `Standard` breakpoint/platform variants when `2560x1440` fullscreen stays at `Large (3)`)
  - `no navigation route`: `642` (sub-cards/modals requiring an unreached parent flow or multi-step wizard)
  - `panel skipped as an action`: `28` (dialogs, modals, meetings, negotiations, press conferences, team talks)
  - `only in match`: `10` (in-match sub-views not active at kickoff pause)

## Mismatches (> 1.5 px from REA)

| Entry | Composition | Cell | Delta `[x, y, w, h]` | Max (px) | Cause |
|---|---|---|---|---:|---|
| M1 | `3_Tiles_8x4-Expandable_2x4x2` | `Portal Card Template Element` | `[-0.1, 245.8, -0.5, 0.5]` | `245.8` | Nested subgrid 0 px padding; `FitHeightToContent` grew top tile to 5 rows instead of 8 |
| M1 | `3_Tiles_8x4-Expandable_2x4x2` | `RelatedInfoTitle` | `[0.0, 245.8, -0.1, 0.6]` | `245.8` | Nested subgrid 0 px padding; `FitHeightToContent` grew top tile to 5 rows instead of 8 |
| M2 | `3_Tiles_8x4-Expandable_2x4x2` | `Portal Card Template Element` | `[-0.2, 245.7, 0.1, 0.2]` | `245.7` | Nested subgrid 0 px padding; `FitHeightToContent` grew top tile to 5 rows instead of 8 |
| M2 | `3_Tiles_8x4-Expandable_2x4x2` | `RelatedInfoTitle` | `[0.0, 245.3, 0.3, 0.7]` | `245.3` | Nested subgrid 0 px padding; `FitHeightToContent` grew top tile to 5 rows instead of 8 |
| M2 | `SquadYouthSetupReportOverviewGridComposition-Large` | `Competitions`, `Loans`, `Facilities`, `YouthCandidates` | `[+0.2/+82/+163.8/+245.6, 0.3, +81.3..+82.1, -0.2]` | `245.6` | *Inferred:* at 25 columns (Medium), each of the 4 equal-width bottom tiles expanded by +1 column (`82 px`) relative to REA's 20-column proportional split |
| M3 | `3_Tiles_8x4-Expandable_2x4x2` | `Portal Card Template Element` | `[-0.1, 245.8, 0.3, 0.3]` | `245.8` | Nested subgrid 0 px padding; `FitHeightToContent` grew top tile to 5 rows instead of 8 |
| M3 | `3_Tiles_8x4-Expandable_2x4x2` | `RelatedInfoTitle` | `[0.0, 245.8, 0.0, -0.3]` | `245.8` | Nested subgrid 0 px padding; `FitHeightToContent` grew top tile to 5 rows instead of 8 |
