# UPD1 Report — FM27 Update `27.1.1.2511875` (`2026-11-24`)

## U0. Build Identification & Stock Baseline
- **Old build:** `27.1.0.2505117`, `catalog.hash = ccf4d25f06156f55e54a3548a6a2bb2d`
- **New build:** `27.1.1.2511875 (fm27-rel-04-update1 6000.3.18f1-custom)`, `fm.exe` FileVersion `6000.3.18.9883062`, ProductVersion `6000.3.18f1-custom (96cdb67fb884)`, `app.info = Sports Interactive / Football Manager 27`, Steam app `4530370` `buildid = 26797085`, `catalog.hash = bc824c385acb3bc352c9e5844c19aadc`.
- **Changed files (19):** `manifest.dat` (removed), `fm.exe`, `GameAssembly.dll`, `catalog.bin`, `catalog.hash`, `aa/catalog.bin`, `aa/catalog.hash`, `globalobjects_assets_all.bundle`, `ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle`, `ui-visualtreeassets_assets_globalvisualtreeassetpreload.bundle`, plus 9 character hair bundles (`art-characters-female-hair_assets_hairmediumfemale_06.bundle`, `art-characters-male-hair_assets_hairlongmale_{07,09,11}.bundle`, `art-characters-male-hair_assets_hairmediummale_03.bundle`, `art-characters-male-hair_assets_hairshortmale_{05,08,10,12}.bundle`).
- **Genuine Steam update:** Yes (`appmanifest_4530370.acf` `buildid=26797085`, `LastUpdated=1795529093`, mtimes `2026-11-24 15:04:29`–`15:04:50`).
- **New stock record:** `docs/rea/evidence/stage-3e/stock-build-26797085-bc824c385acb.json` (`590` aa files + control files).

## U1. S1 Data & Bundle Diff
- **S1 scored on old build `27.1.0.2505117`:** `M1` `141` scored (`140` pass, `1` mismatch), `M2` `141` scored (`139` pass, `2` mismatch), `M3` `139` scored (`138` pass, `1` mismatch) — `143` unique editable compositions measured.
- **`ui-tileslayouts_assets_all.bundle`, `ui-panelids_assets_all.bundle`, `ui-globalnavigation_assets_all.bundle`, `ui-styles_assets_common.bundle`, `ui-styles_assets_default.bundle`:** byte-identical (`0` changed/added/removed compositions, `0` style changes, `0` nav changes).
- **`globalobjects_assets_all.bundle` (`skin_diff`):** `2` changed assets (`TextAsset short version`, `TextAsset version`); `0` compositions/UXML/styles/nav changed.
- **Carry-over:** All `143` S1 measured compositions carried over (`0` needing re-measure).
- **Owner files (`CustomGridCompositions`):** all 5 files (`CompetitionStagesBottomTileComposition`, `PlayerReportOverviewComposition-Large`, `SquadComposition-Large`, `SquadComposition-Small`, `CompetitionHub9CompsGridComposition-Large`) resolve cleanly on `27.1.1.2511875`.

## U2. Engine Re-check (`GameAssembly.dll` `27.1.1.2511875`)
- Rebuilt `method_map.json` via `LibCpp2IL` (`143,695` methods).
- Checked `158` cited methods from `docs/LAYOUT-COORDINATES.md`, `rea_rule.py`, and reader/validator findings (`0` missing).
- Shifts: `5` methods identical RVA (`<= 0x3ef040`), `5` `GameWorldTabsAndBookmarksModule` methods shifted `-0x170` (`-368`), `148` `FM.UI` / `SI.UI` / `SI.Bindable` / `System.IO` methods shifted `-0x100` (`-256`).
- Decompiled all `158` methods via Ghidra 12.2 headless (`-noanalysis`): `0` behaviour changes (`158` identical/equivalent after normalizing shifted symbol addresses). `0` engine math changes made.

## U3 & U5. Plugin `0.2.47-scan-all` & Owner Files Live
- BepInEx regenerated `BepInEx/interop/` cleanly on launch (`15:05:19`).
- `PanelManager singleton is unavailable` on the first post-patch launch was a startup timing race (calling `load-named-save` before `StartScreen` opened); waiting for `list-open` panels > 0 fixed it.
- Rebuilt `FM27Inspector.dll` `0.2.47-scan-all` (`32B5EF5A50FB7331765F151E5385DA176DC38072BEFB0EBB2B374EDA2A12D70E`), `74/74` contract tests pass.
- Verified live on `27.1.1.2511875`: `get-display` (`2560x1440` fullscreen `panelScale=1.024` `bp=Large`), `open-subtab`, `list-open`, `grid-read` all work; `SquadScreen` (`SquadComposition-Large`, `isCustom=True`), `PlayerReport` (`PlayerReportOverviewComposition-Large`, `isCustom=True`), and `CompetitionSite` (`isCustom=True`) loaded cleanly.

## U4. Studio v1.5 Update Flow & 1.5.1 Fix
- Tested in isolated workspace (`upd1-test-ws`): before reread, `update_status` reports `state="catalog_changed"`, `block_bundle_install=true`, and `install.refuse_if_updated` refuses installs; Game Layouts (`custom_layouts_list`) opens; `reread_after_update` + `profile.scan` + `layout_scan.read_and_import` cleanly re-reads `bc824c385acb` (`27.1.1.2511875-bc824c385acb`, `1834` compositions) and restores work.
- **1.5.1 fix on `stage5-local`:** `skin_editor/layoutspace.py`, `skin_editor/render/preview.py`, and Studio (`Breakpoint.tsx`, `GameLayouts.tsx`, `LayoutCanvas.tsx`) now support build-tagged measurement files across all three `2560x1440 fullscreen` profiles (`Small`, `Medium`, `Large`).
