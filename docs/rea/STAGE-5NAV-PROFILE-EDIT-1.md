# Stage 5NAV: profile edit 1 (FItness m_maxSize 4x4 to 6x4)

Date 2026-11-21. One change: the SC2 package (bundle sha256 `86763d1a...79b9d2`) on `PlayerReportOverviewComposition-Large`. Dortmund save, one launch, Waldemar Anton's PlayerReport. Predictions: `docs/rea/evidence/stage-5nav/profile-edit-1-predictions.txt` (commit `c5a0bca`). Run record: `docs/rea/evidence/m1-run.json`. Rects are UI units.

## Result: outcome B (no effect)

Grid 30 x 13, content rect [15.6, 273.4, 2468.8, 1074.2]; the screen was fully built (tree not partial, 7 hosts). Every host matches prediction B (the stock layout of H2 and I2) within 0.8 px; prediction A fails by about 164 px from FItness on (FItness stays 4 wide; the bottom band stays at columns 0, 4, 8, 12, 16, 24).

| host | rect | column | row | delta vs B (px) | delta vs A (px) |
|---|---|---|---|---|---|
| PlayerAttributesBlock | [28.3, 286.1, 2443.4, 803.7] | 0.0 | 0.0 | 0.7 | 0.7 |
| TacticalEffectiveness | [28.3, 1105.5, 311.5, 230.5] | 0.0 | 9.99 | 0.7 | 0.7 |
| FItness | [356.4, 1105.5, 311.5, 230.5] | 4.0 | 9.99 | 0.8 | 164.5 |
| PlayerForm | [683.6, 1105.5, 312.5, 230.5] | 7.99 | 9.99 | 0.5 | 164.0 |
| PlayerTrainingOverview | [1011.7, 1105.5, 312.5, 230.5] | 11.99 | 9.99 | 0.5 | 163.9 |
| PlayerSeasonStats | [1339.8, 1105.5, 640.6, 230.5] | 15.99 | 9.99 | 0.6 | 163.8 |
| CareerStats | [1996.1, 1105.5, 311.5, 230.5] | 24.0 | 9.99 | 0.5 | 163.5 |

The measured name at the first bottom slot is TacticalEffectiveness; the prediction names it Happiness (same slot). Hosts are matched by position.

## How to read B

Player.log held `CRC Mismatch. Provided 3949995c, calculated 4384dda6 from data. Will not load AssetBundle 'aa\StandaloneWindows64\ui-tileslayouts_assets_all.bundle'`. Every Stage 3 replaced-bundle launch logs this line, and in Stage 3 the modified bundle was still used afterwards (retry without CRC). This run did not check the loaded m_maxSize directly, so B means: with this bundle installed, the layout did not change. Two explanations remain open and are not separated by this run: (1) the edited bundle was loaded and the game ignores an m_maxSize enlargement on this composition (the layout rule's growth step is then not driven by m_maxSize here); (2) the edited bundle was not loaded. The next step is a control: a one-field edit known to show (a position move on this composition) in the same install path.

## Install and safety

Transaction `20261121T182030Z-1a49b361` (completed, then `rolled_back`); installed sha256 `86763d1a94f170cb1c3839c13d04129087e1e02bad56bad6def41d463279b9d2`; after rollback the bundle is stock `5696666...`. 590 aa files + 9 control entries identical to the baseline; recovery scan: no unfinished transactions. Quit: ForceQuitGame(0), 6.6 s, clean. Safety diff: the snapshot was taken after the install, so its only game-file difference is the bundle going back to stock; the other differences are the expected session counter and cfg header line; the Dortmund save hash is unchanged (589ccf3d...).

## M1b: what the running game holds (2026-11-21, plugin 0.2.38, `docs/rea/evidence/m1b-run.json`)

Same package, same install path, one launch; `grid-read` on PlayerReport before and after measuring (identical both times). Layout again B (every host within 0.8 px of stock).

- Composition set `PlayerReportOverviewCompositionSet` (instance 32084); active breakpoint Large; active composition `PlayerReportOverviewComposition-Large`, instance id **-5268** (a runtime object), reflow HorizontalFirst.
- **IsCustom = true. Source = `PlayerReportOverviewComposition-Large`, instance id 32038** (a different, non-runtime object).
- FItness as the game reports it: m_location (2, 6, 2, 2), m_minSize 2x2, **m_maxSize 4x4**. The edit would make it 6x4.
- Every cell's m_maxSize: PlayerAttributesBlock 100x100, TacticalEffectiveness 4x4, FItness 4x4, PlayerForm 4x4, PlayerTrainingOverview 4x4, PlayerSeasonStats 8x4, CareerStats 4x4.
- Verdict by the rule given: **not loaded** (FItness reads 4x4). Player.log again held the usual CRC line.

What this does and does not show: the ACTIVE composition does not carry the edit. It is a custom copy (IsCustom, negative instance id) made from Source 32038. Two things remain open and one more read separates them: (a) the bundle was not loaded; (b) the bundle was loaded, but the profile uses a custom layout (kept in settings or the save) that replaces the bundle's values, so Source 32038 may well read 6x4. The next read is Source's own GridComponents (RT2: `grid-read` extended to describe `Source` as well as the active composition). If Source reads 6x4, the custom layout overrides the bundle; if it reads 4x4, the bundle was not loaded.

Install `20261121T185034Z-14d4f36d` completed then rolled back; bundle stock again; 590 aa files + controls identical; recovery scan clean; quit ForceQuitGame(0) 5.3 s.

## M1c: where the edit stops (2026-11-21, plugin 0.2.39, `docs/rea/evidence/m1c-run.json`)

Same package, one launch; `grid-read` on SquadScreen (before the profile), then on PlayerReport before and after measuring (identical). Layout again B.

- **Verdict: bundle loaded, custom copy overrides it.** Source (instance 32038, IsCustom false) reads FItness **m_maxSize 6x4**; the live, active composition (instance -5268, IsCustom true) reads **4x4**. The edit reached the game; something builds the profile's live composition over it.
- Source's other maxima: PlayerAttributesBlock 100x100, Happiness 4x4, PlayerForm 4x4, PlayerTrainingOverview 4x4, PlayerSeasonStats 8x4, CareerStats 4x4.
- Source against active (profile): FItness maxSize 6x4 vs 4x4; **TacticalEffectiveness present in active, absent in Source; Happiness absent in active, present in Source** (the tile swap the profile's own dropdown makes); isCustom true vs false. No other field differs.
- **Squad is also a custom copy** (SquadComposition-Large, instance -4960, IsCustom true, Source instance 28508) but its only difference from Source is the isCustom flag: its cells are the Source's. So copying is normal for every grid and is not by itself what blocks an edit. The profile's copy differs in content (a swapped tile and the stock FItness maximum), so something supplies stored or rebuilt cell data for the profile.
- `GridLayoutManager.CustomCompositionDirectoryPath` exists as a member (SI.Bindable); its value has not been read. That is the first thing to read next (a directory of saved custom compositions would explain both differences).
- Install `20261121T202759Z-5fe7cd70` completed then rolled_back; bundle stock; 590 aa files + controls identical; recovery scan clean; quit ForceQuitGame(0) 5.8 s; save hash unchanged.
