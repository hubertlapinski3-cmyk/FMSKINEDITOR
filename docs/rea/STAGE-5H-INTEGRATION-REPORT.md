# Stage 5H report: offline installation, persistence, runtime-test preparation (2026-11-18)

**Status: preparation complete for test A; nothing was installed into the live game and the game was not
launched. Waiting for the owner's approval of test A.** Tests B and C are prepared as plans with their
blockers (see part 3).

## 0. Fixes before 5H (the owner's four points)

1. **Preflight now proves the install path.** A scratch installation built from archived set C satisfies the
   identity check: `<scratch>/fm_Data/manifest.dat`,
   `<scratch>/fm_Data/StreamingAssets/aa/{catalog.bin,catalog.hash,settings.json}`, and
   `<scratch>/fm_Data/StreamingAssets/aa/StandaloneWindows64/*.bundle` (the whole aa set). The chain ran fully:
   preflight `ready: true` with **`catalog_crc_mismatch` as a required confirmation and warning carrying the
   Stage 3G caveat**, apply completed, rollback restored every file byte for byte, recovery scan clean. See
   part 1 and `docs/rea/evidence/stage-5h/offline-chain.json`.
2. **Every stock overlap is listed.** `build5g.stock_overlaps()` scans all compositions: **31 stock overlaps
   in 20 compositions** on C (full list in `docs/rea/evidence/stage-5h/stock-overlaps.json`; examples: Team
   Instructions Large between `PhasesAndTeamInstructions` cells 2/3; Squad Atmosphere Large; several FMC
   recruitment/transfer compositions). **The rule is stated:** a stock overlap is reported, never an error —
   an overlap is an error only when one of its cells was **moved by the session**. Stage 3E's "an overlap
   drops a tile" means these stock cases are their own finding (the game may resolve them through conditions
   or optional slots, or the geometric model is incomplete).
3. **ReplaceAsset is routed through the Simple-mode picture writer** (`texture`/`icon`/`svg`): it writes the
   picture and its rule into the skin folder, changing no game file. It is refused only when the project has
   no image payload, the writer has no place for the wallpaper, or an icon/SVG has no source catalogue to
   resolve its classes — with that reason. A build test writes a real wallpaper through the route.
4. **A C calibration reference is pinned** in `docs/evidence/phase9-c-calibration-20261118/`:
   `calibration-report.json` `bd48f4ed06ff9af198ff73ce934a530e9d82039b3cb35a1123bd3cb4d2ebc353`,
   `calibration-report.md` `bd854bb273576a4129763a009990709762a18a38f429a908aaa3a8fcd32cfe66`, totals
   **631/79/404**, labelled a **C baseline**, not an accuracy claim (the fixtures were captured on B). The B
   reference remains the accuracy baseline; a test re-runs both gates.

**Studio:** 238 tests. The build panel has its own tests — routes/reasons, refusals, buildability vs
installation readiness, cell comparison, affected referrers, integrity, Install link, and **building sends no
session-changing call**. The two game-state tests added in part 0 assert only the preview call and slot
visibility as returned.

**Order corrected:** **A** (the tile move), then **B** (the sheet edit), then **C** (the resize). **AddCell is
not one of the three** — it would be a fourth runtime test, only after C.

## 1. Offline end to end on the scratch installation

`docs/rea/evidence/stage-5h/offline-chain.py` → `offline-chain.json`:

1. Squad Standard opened in the Playground backend (engine against the scratch game folder).
2. A MoveNode authored through `playground.build_operation` (the gate passed; the backend built the record).
3. The session saved and reloaded with the same operation id and one applied operation.
4. The build ran on archived set C: cell layer `ok: true`, target `ui-tileslayouts_assets_all.bundle`.
5. **Preflight:** `ready: true`, no blocked conditions, **required confirmation `catalog_crc_mismatch`**,
   warning `catalog_crc_mismatch` with the Stage 3G caveat.
6. `install.apply` with exactly that confirmation: **completed**.
7. The installed file's sha256 equals the package output: **true**.
8. `install.rollback`: `rolled_back`.
9. Every file byte-identical to the pre-apply state: **true** (541 files compared: 586 aa files in the live
   set; in the scratch set C, 537 aa files + catalog.bin, catalog.hash, settings.json, manifest.dat = 541
   files; the live baseline counts **586 aa files + 4 identity files = 590**, matching the owner's figure).
10. `install.recovery_scan`: **clean** (`transactions: []`).

Failure cases:

- **Interrupted apply, after staging and before replacement:** recovery scan showed the transaction in state
  `installing`, recommended rollback, `recover(..., "rollback")` returned `rolled_back`, and the scratch tree
  was byte-identical to the baseline. This exposed and fixed a real gap: an interrupted transaction left its
  staged temp file behind when the target had never been replaced; rollback now removes it
  (`skin_editor/installtx.py`).
- **Changed `catalog.hash`:** preflight blocked with `stale_installation_identity`
  (`catalog_hash_sha256_changed`).
- **Target bundle changed after the build:** preflight blocked with **`changed_target`**.

## 2. Project persistence

`docs/rea/evidence/stage-5h/persistence-check.py` → `persistence-check.json`:

- Save-as, export (zip), import and duplicate of a folder Playground project, each reloaded: the project's
  token/scoped-rule content, the session operations, the history and the preview settings are identical (the
  project's own name differs where the operation was save-as/import/duplicate, as intended).
- The preview settings now travel with the project: `playground.preview_settings` reads/saves resolution, UI
  setting, seed, state, the simulated toggle and the game states in the project's session; the Studio loads
  them when a project opens and saves them when they change. The evidence also proves the session JSON keeps
  them across save-as/export/import/duplicate.
- Rebase of a session authored against a set-B build onto set C: **1 matched, 1 ambiguous, 1 unresolved**,
  reported separately. Only the matched operation remains applied; both stale operations are refused at build
  by name with "stale/unresolved: state is 'stale' (not applied)".

## 3. Runtime test preparation (nothing installed)

### Test A — the Stage 3G swap at 1440×900 windowed, Large UI

The earlier single move (Atmosphere 12,6 → 12,8) is **withdrawn**: the prediction's arithmetic was wrong
(Training covers rows 4–5, so a tile at row 8 leaves rows 6 and 7 empty — a **two-row** gap, not one), and at
1440 the flexible FirstTeamOverview grows in the renderer, so that target is not clearly free at the rendered
size.

Test A is now the **Stage 3G Training ↔ Atmosphere swap** — two MoveNode operations in one session, which also
exercises the combined-session overlap gate (each move overlaps the other tile alone; together they are valid).
The expected screen is already known from Stage 3G, so a wrong result points at the Playground chain, not at
unknown game behaviour.

**Facts behind it (recorded in `prepare-runtime.json`):**

- Full `SquadComposition-Standard` cell list on C: Training 12,4,4×2 (max 4×2); Atmosphere 12,6,4×2 (max 4×2);
  Tactics 12,0,4×4; HumanActionsControlPanelBlock 0,0,12×1; FirstTeamOverview 0,1,12×7 (max 100×100).
- Grid at **1440×900, Large UI: 18 columns × 11 rows**; **pitch closed**: cell 67.1 + gap 14.4 = stride 81.5,
  so a two-row tile is 148.6 (2×67.1 + 14.4) and rows two apart are 163 (2×81.5) — matching the Stage 3G
  screenshot within a pixel. The conflict came from treating 67.1 as the stride. `(1440−24+14.4)/81.5 = 17.55 →
  18` columns, `(900−24+14.4)/81.5 = 10.93 → 11` rows. No calibration change.
- **Style sources in game:** `get_styles` applied sheet lists on the Tactics base container, a FirstTeamOverview
  table row (Kobel) and the HumanActions panel, at every ancestor level, contain only
  `AlwaysAppliedStyleSheet`, `LanguageDirectionLTRCombined`, `LanguageNameOrderGivenFirst`, `AnimationStyles`,
  `FMImages_2x`, `FMControllerIconsPC_2x`, `Bundesliga`. **No `FigmaStyleVariables`, `SIStyles` or `IGEStyles`.**
  The common bundle does not style these screens; style edits therefore change `ui-styles_assets_default.bundle`
  only. Evidence `style-sources-squad.json`.
- Rows 4
  and 6 are inside the grid. (Phase 9's "16×8" is the composition's design size, not the grid at 1440.)
- The gate on the withdrawn 12,8 target passes on the dump's design geometry (bounds not checked: the dump has
  no preset size), but **Stage 4D's overlap was a different composition**: its record names
  `SquadComposition-Large`, cell 0 Atmosphere 16,8 → 12,8, where FirstTeamOverview spans x=0..16, y=1..10 and
  the region x=12..16, y=8..10 overlaps exactly. The Standard cell list has no cell in that region
  (FirstTeamOverview ends at x=12), so there is no gate bug — only a different composition.
- **Inventory reconciled.** Re-running the Stage 3E inventory script (`evidence/stage-3e/inventory.py`)
  exactly reproduces **590 aa files**, byte-identical to the Stage 3E preflight inventory (no path differs, no
  hash differs). The 590 are the whole `fm_Data/StreamingAssets/aa` tree: **585 bundles + catalog.bin +
  catalog.hash + settings.json + AddressablesLink/link.xml + StandaloneWindows64/build-report.json**.
  `manifest.dat` is **outside** aa (`fm_Data/manifest.dat`) and is a separate control, as are GameAssembly.dll
  and fm.exe. Our earlier "586 + 4" mixed the platform folder with the aa tree; the baseline now records the
  **590 aa files + 3 external controls**, so "all 590 restored" means the same set before and after.

- **Package:** `%USERPROFILE%\Documents\FMSKINSTUDIO\stage5h-packages\A-squad-standard-swap-1440x900`
  (two operations; built from archived set C; `package.json` sha256 and bundle sha256 in `prepare-runtime.json`).
- **Route:** bundle; target `ui-tileslayouts_assets_all.bundle`; 5G cell check `ok: true`.
- **Selects:** Squad overview, `SquadComposition-Standard`, windowed, 1440×900, Large UI (Stage 3E measured
  Standard only at this combination).
- **Prediction (committed before any screenshot), in GRID terms:** Atmosphere starts at row 4 directly under
  Tactics; Training starts at row 6 directly under Atmosphere; no gap, no overlap; both visible; Tactics, the
  Human Actions panel and the First Team Overview unchanged. Pixel values are marked as **from the Stage 3G
  screenshot** (Atmosphere y ≈ 436, Training y ≈ 600, each 148 high) — they fit an 82 stride, which conflicts
  with the 67.1/14.4 pitch the renderer reports at 1440 (a two-row tile ≈ 120). **This pitch conflict is open**
  and goes on the list before the 5F preview's MEASURED pitch label is trusted; the 18×11 row count above is
  provisional for the same reason. Expected log line: `CRC Mismatch. Provided 3949995c, calculated <new>, ...
  ui-tileslayouts_assets_all.bundle`.
- **Package equals Stage 3G's bundle byte for byte:** sha256
  `9420942fee00dbf9852cc1def96933ed3787aadf41ad2af4623065fb10bcaa84` (Stage 3F/3G `composition-swap`). The
  test therefore confirms what Stage 3G observed; it does not exercise new bundle content.
- **Gate limit recorded:** the overlap gate checks collisions between cells, not whether a cell fits the grid
  the game shows (the grid is a run-time value; the dump has no preset size). Recorded in
  `docs/PLAYGROUND.md` and in the gate's warning text.
- **Rollback protection:** `installtx.rollback` refuses to overwrite a target changed after installation and
  reports `rollback_failed` with a `changed_target` conflict, leaving the user's file untouched. Pinned by
  `tests/test_installtx.py::TestRollback::test_an_independently_changed_target_is_never_overwritten` and the
  recovery test `TestRecovery::test_an_independently_changed_target_refuses_resume_and_conflicts_on_rollback`.

**What test A actually exercises (recorded before apply):** package A's bundle is **byte-identical** to the
Stage 3G test bundle (`9420942f…`), so the screenshot cannot reveal new bundle content. The run's real purpose
is the **4F transactional installer against the live installation for the first time** — Stage 3G used the
evidence script `install_one_bundle.py` — end to end: apply, screenshot as a sanity check, rollback, and the
590-file + 3-control comparison. If the picture differs from Stage 3G, the bundle is not the cause (its bytes
are equal): suspect the window mode, the UI setting or the screen that was opened.

**Session practicalities:** Steam must not update the game between apply and rollback — the new rollback
protection would then refuse to restore (Steam's "Verify integrity of game files" would be the way back), so do
not leave the game idle in Steam during the test window. Close the game completely after the screenshot report
and before rollback; the installer refuses to touch files while `fm` is running.
- **Preflight against the live installation (read-only):** `ready: true`, no blocked conditions,
  **`catalog_crc_mismatch` required and warned** with the Stage 3G caveat.
- **Baseline inventory:** **590 aa files + manifest.dat + GameAssembly.dll + fm.exe**, all sha256 recorded.
- **Backup plan:** installtx's verified per-file backups plus a dated full copy of the aa tree and the controls,
  checked against the baseline before installing.
- **Owner checklist:** close the game → the assistant installs the package → open Squad > Overview → screenshot
  the right-hand column including both Atmosphere and Training → copy every `CRC Mismatch` line (expect one for
  `ui-tileslayouts_assets_all.bundle`), any Addressables/catalog lines, and the last 30 lines of Player.log →
  report back; the assistant then rolls back and verifies the same 590 aa files plus the controls.

### Test B — one declaration value, through the Stage 4 bundle path: **BUILT, AWAITING APPROVAL**

**Writer (implemented):** handle `{bundle, sheet, normalised selector, occurrence, property, old}`; the rule
index is a within-build locator only. It replaces the **whole value list**, so **var() → literal** is supported.
Refuses zero/multiple resolutions, a changed old value/selector, or several declarations of the property in the
rule. Tests (`tests/test_declaration_writer.py`, 6): var→literal changes only that declaration; literal→literal;
every other rule identical by typetree and the colour table only grows with no entry changed; stale/ambiguous/
wrong-selector refusals; two bundle builds byte-identical with exactly one changed object; patcher applies and
records.

**Package:** `%USERPROFILE%\Documents\FMSKINSTUDIO\stage5h-packages\B-tactics-base-container`
(built twice through `patcher.build`; bundle sha256
`0b3be719e2641171ad254479d31ae9fcd016b23797a4501620cacf9d7fdf8de0`, identical in both builds).

**Edit:** `AlwaysAppliedStyleSheet` (`ui-styles_assets_default.bundle`), selector
`.layout-tile-tactics .layout-tile-base-container`, `background-color`, occurrence 0,
`var(--pitch-tile-default-background)` → **`#FF00FF`**. The test-only override is recorded in the project's
`declaration_edits`.

**Offline checks (all pass):**

- three-layer diff: exactly **one changed object** (`AlwaysAppliedStyleSheet`), object set equal;
- rule count **5620 → 5620**; exactly **one declaration diff** (that rule's `background-color`, pools grow to
  `[['#FF00FF', 1.0]]`);
- offline render, stock vs built: on Squad Standard, **one change** — the Tactics tile's
  `layout-tile-base-container`, `#03614F → #FF00FF`; nothing else on the screen;
- every reach layout shows the same single base-container change: TacticsTile_8x4 1,
  TacticsTeamShapeTile_Phone 1, TacticsInPossessionTile_Phone_4x4 1,
  TacticsInstructionsOutOfPossessionTile_Phone_4x4 1, **TacticsTile_4x4 1**,
  TacticsInstructionsInPossessionTile_Phone_4x4 1, TacticsTile_2x2 1, TacticsOutOfPossessionTile_Phone_4x4 1,
  TacticsTile_4x2 1; TacticsPhasePitchTile 0 (no base container under the class);
- two builds byte-identical; scratch preflight shows **both** `catalog_crc_mismatch` and
  `manifest_mismatch`, apply completed, installed bytes match, rollback byte-identical, recovery clean;
- live preflight (read-only) shows **both** warnings; live inventory **590 aa files + 3 controls**, unchanged.

**Prediction (committed before install):** on Squad Standard at 1440×900 Large UI, the **Tactics tile base
container** turns **#FF00FF**; nothing else on that screen changes. The other eight reach layouts (listed above,
TacticsPhasePitchTile excluded) show the same change on their Tactics base container. Decisive reading: the
**inspector's resolved `background-color` of that container = #FF00FF**. Expected log:
`CRC Mismatch` for `ui-styles_assets_default.bundle`. Preflight: both `catalog_crc_mismatch` and
`manifest_mismatch`.

**Owner checklist:** back up the career save (or use a throwaway); confirm **no skin selected in Preferences**;
stay out of online play; launch **windowed 1440×900, Large UI**; open Squad > Overview; screenshot; have the
inspector report the **active composition** and the **Tactics base container's resolved background colour**;
copy the `CRC Mismatch` line for `ui-styles_assets_default.bundle` before any relaunch; optionally open one other
reach screen; close the game completely.

**RESULT: SUCCESS — test B passes.** The Tactics tile base turned #FF00FF, the inspector's resolved colour is
#FF00FF, and Player.log carries the stylesheet bundle's CRC mismatch. **The stylesheet bundle value route works
on 27.1 from load**, which closes the Stage 4 owner item (value edits); the routing policy is left unchanged —
token and scoped-rule operations stay on the skin-folder route by default, and the bundle route for value edits
is now available as an option.

**Restoration:** after the owner closed the game, `install.rollback` (`20261119T195025Z-6773c69d`) returned
`rolled_back`; **all 590 aa files are byte-identical to the baseline**, the three controls match exactly, and
`install.recovery_scan` is clean.

**Observation (test B, live):** screenshot `stage5h-B-after-install-205337.png` — the Tactics tile base is
uniformly **magenta**; the pitch lines/players, the rest of the right column and the whole table are unchanged.
Inspector reading on the Tactics `layout-tile-base-container` (path
`P0/0/4/0/0/0/0/0/0/0/1/0/0/0/0/2/0/0/0/0/0/0/0/0/0`): **`background-color: #FF00FF`**, 312.1 × 312.1.
Player.log: `CRC Mismatch. Provided 9d526d63, calculated ebe1ff70 from data. Will not load AssetBundle
'aa\StandaloneWindows64\ui-styles_assets_default.bundle'`. This is the first successful **stylesheet bundle
value** change observed in the game. Rollback is pending the game being closed.

**Outcomes recorded in advance:** magenta + inspector `#FF00FF` → the stylesheet bundle value route works on
27.1 (closes the Stage 4 owner item); old colour + a CRC line → the bundle was rejected without fallback or a
runtime override — the inspector reading distinguishes them; game broken → quit and roll back immediately, and
if rollback refuses, Steam's Verify integrity is the way back.

**Safety note:** an evidence-script hardlink bug temporarily overwrote archived set C's
`ui-styles_assets_default.bundle` with the built file while preparing the render comparison. It was restored
from the live stock copy and all **537 manifest hashes of set C verify again**. The final build script copies
(never hardlinks) the bundle it overwrites.

### Test B2 — blocked by a scan contradiction; redesigned analysis

**Which scan was wrong:** the FIRST token scan (`candidates-B-token.py`) was wrong. It counted token definitions
only in the renderer's **applied root sheets** (default, AlwaysAppliedStyleSheet, ...). The B2 scan read **every
sheet of `ui-styles_assets_common.bundle`** (SIStyles, default, IGEStyles, **FigmaStyleVariables**,
UnityDefaultRuntimeTheme) and found the second definition of `--pitch-tile-default-background` in
**FigmaStyleVariables**. So “one definition” was an undercount; the token is defined in both bundles. The B
test itself is unaffected (it used the per-declaration writer, not a token override).

**Reach wording corrected:** `layout.reach` 0 is **unresolved**, never “not larger”. The B target's reach is the
**expanded-tree count: 9 base containers across 10 tactics layouts** (TacticsTile_4x4 is the Squad one), as
already recorded.

**B2 cannot be designed as requested with the current data:**

- Common-only tokens: **0**. Every token defined in `ui-styles_assets_common.bundle` (1,851) is also defined in
  the default bundle; no token is exclusive to common.
- Common sheets as winning declarations: the measured root applies only `default`,
  `AlwaysAppliedStyleSheet`, `LanguageDirectionLTRCombined`, `LanguageNameOrderGivenFirst`,
  `AnimationStyles` and the two 2x sheets — **none from `ui-styles_assets_common.bundle`**. A per-declaration
  edit of a common sheet rule therefore cannot be the winning declaration for a visible element in this build.
- A token override that edits both definitions turns magenta even if only default loads (test B already showed
  default loads), so it cannot prove the common bundle.

**Therefore no B2 package was built.** Proving the common bundle needs either (a) a screen/state where a common
sheet is actually applied and a visible element's winning declaration is in it, or (b) a measurement session at
the owner's real setting to establish which sheets/compositions are active there. The owner has requested that
session at **2560×1440, Small interface**; it is the next step before any B2 design.

**Routing decision status:** Part 1 (bundle-first policy) has **NOT been applied**. The code still defaults token
and scoped-rule operations to the skin-folder route; no `SetColor`/`SetSpacing` projection to per-declaration
edits, no project route option, and no policy record in `rea.md`/`PLAYGROUND.md` were added. Parts 3–5
(one-owner-per-bundle, combined build, update flow, sharing) are also not implemented.

### Owner setting measurement (2560x1440) — session in progress

Preferences (owner screenshot): **Screen Resolution 2560 x 1440; Mode Fullscreen; Information Display Small;
Text Scaling Large.** The two labels are separate: “Small” is the Information Display, while text scaling is
Large — recorded verbatim so later tests use the game’s own wording.

Squad overview measured live (inspector, read-only): **SquadComposition-Large**; panel width **2500**; grid
content 2468.8 x 1319.3; tile stride **82.0**, cell **65.4**, gap **16.6**; derived **30 columns x 16 rows**;
hosts Tactics/Training/Atmosphere at x2160.2 (Tactics y97.7, Training y425.8, Atmosphere y753.9, 311.5 wide),
HumanActionsControlPanelBlock and FirstTeamOverview at x28.3; **no optional slots shown** — **CORRECTION
(2026-11-20): this was a measurement miss, not a fact.** The filter looked only for the five known grid cell ids
and missed the optional-slot hosts. The stock baseline has **8 visible hosts**: the five above plus
SquadHierachy at row 10, MedicalCentre at row 12 and Loans at row 14 (`STAGE-5NAV-STOCK-SLOT-BASELINE.md`).
Evidence `measure-2560-small.json`.

The inspector's action tool is disabled (`AllowActions` false), so I cannot navigate the UI. Tactics, Portal
overview and the player profile need the owner to open them; each will be measured in the same session.

### Competition sheet found in the owner's save

`get_styles` reports **Bundesliga** applied on the Squad screen (the owner's save is Bundesliga). It lives in
**`ui-styles_assets_default.bundle`** and has 22 rules; it redefines four tokens:

`--bundesliga-family-bold` = `asset(18:1529816546287053603)`;
`--bundesliga-size-popup` = `var(--typography-size-15)`;
`--bundesliga-size-card` = `var(--typography-size-16)`;
`--bundesliga-size-scoreboard` = `var(--typography-size-18)`.

**None of the four tokens is a colour** — they are a bold font asset and three font sizes. A colour-token
override cannot be hidden by this sheet. Its 22 rules can still affect elements directly:

- **Typography/assets:** `:root` (the four tokens); `.bundesliga-licensed-bold*`,
  `.bundesliga-licensed-card/popup/scoreboard*`, `.bundesliga-font` (font definition); card/popup/scoreboard
  also set `font-size`; `.bundesliga-table-text-*` set sizes/weight; `.bundesliga-logo` sets a background image.
- **Colour directly:** only `.prematch-table-bundesliga` and `.prematch-lineup-bundesliga` set
  `background-color: var(--colours-bundesliga-prematch-dark)` (a token, not a literal).
- **Layout/scale:** `.bundesliga-body` (scale/opacity), `.bundesliga-lineup-player*` (sizes), the panel
  animation rule, and the two phone scaling rules.

So the warning in a token/rule reach is limited to elements matched by those selectors — mostly the scoreboard,
cards, pop-ups and the prematch table/lineup during Bundesliga matches.

**Competition context:** a per-project 5F preview setting (Bundesliga on/off), labelled preview data,
**off by default** — a project is not tied to a save, and a shared skin must not preview with Bundesliga fonts.
Changing a competition sheet's own definitions stays a separate explicit per-project choice, off by default.

### 1440 grid is an ESTIMATE

The 18×11 grid at 1440×900 (stride 81.5) is an **ESTIMATE**: it is computed from the window size with padding,
while the measured 2560×1440 Small grid area is **2468.8 × 1319.3 inside a 2560×1440 window**. The measured
30×16 grid is the measured point; the 1440 row/column count stays labelled ESTIMATE until measured.

### Player-profile correction

The player profile is **UNRESOLVED because the inspector's search covers only one panel tree** — the screen
behind the overlay (`Panel#SquadScreen` / `Panel#PortalScreen`). It is not evidence that
`PlayerReportOverviewComposition` is absent: Golden Boy's edits to that composition show it is a real grid
composition in the game. The reading is unresolved due to inspector coverage, not inferred.

### Portal at 2560×1440 Small

The grid holds only `Messages` and the three-tile right column (`ClubTeamReport`, `DataHub`,
`TransferBudget`); the middle content is outside the grid and needs **layout edits, not tile moves**.

### Test C — one resize through `m_maxSize`

**Preparation blocked by design:** ResizeNode is a candidate and stays preview-only until this test passes. A
resize package must come from the approved resize writer path. Setting, expected visible result, log lines
and checklist are recorded. **AddCell would be a fourth test, only after C.**

**Test A applied (owner-approved).** The full backend suite was re-run on the review commit first:
`Ran 804 tests in 278.500s / OK (skipped=42)`. The pre-apply baseline inventory (590 aa files + 3 controls) was
byte-identical to the pre-approval inventory. Preflight: `ready: true`, no blocks, exactly
`catalog_crc_mismatch` required and warned. Apply: **completed**, tx `20261118T220118Z-d0b84833`, installed
bundle sha256 `9420942f…` — equal to package A and to the Stage 3G bundle. **Stopped before rollback** and
**observation taken in the running game via the installed inspector (no assistant launch):**
screenshot `the Crimson workspace\workspace\notes\ui-dumps\screens\stage5h-A-1440x900-231016.png`
(1440×900). The right-hand column shows **Dynamics (the Atmosphere tile) directly under Tactics, Training below
it**, no gap and no overlap — the Stage 3G swap, as predicted. Player.log carries exactly:

```
CRC Mismatch. Provided 3949995c, calculated bb1e5719 from data. Will not load AssetBundle
'aa\StandaloneWindows64\ui-tileslayouts_assets_all.bundle'
```

The calculated CRC `bb1e5719` is the Stage 3F/3G bundle's uncompressed CRC.

**Result: SUCCESS.** After the owner closed the game, `install.rollback` (`20261118T220118Z-d0b84833`) returned
`rolled_back`; **all 590 aa files are byte-identical to the baseline** (0 differing, 0 extra), and the three
controls match exactly — `manifest.dat` `bb4db720…`, `GameAssembly.dll` `3f4a26c4…`, `fm.exe` `a8247abc…`.
`install.recovery_scan` is clean. Prediction and observation agree.

**Manifest finding (fixed after the run).** **Preflight is the authoritative comparison.** It now reads the
target installation's own `catalog.bin` and `manifest.dat` at install time and recomputes both statuses from
the package output; the build-time comparison remains as information only. A package built before a Steam
change to `manifest.dat` therefore cannot carry a stale comparison. Verified by resetting package A's statuses
to `not_checked` and re-running preflight: it still reports **both** warnings
(`test-A-preflight-authoritative.json`). `manifest.dat` does hold the tiles bundle: the search-based lookup
finds the stock bundle's whole-file CRC `2decd7bf` exactly once at offset 13,900. Test A's package was built
from the archived set-C source, which carries no `manifest.dat`, so the build marked the manifest check
`not_checked` — and preflight silently omitted that state. Nothing in-game changes (BuildVerifier only runs
with `--verify_build`), but the readiness report was incomplete. Fixed: the build now accepts the
installation's `manifest.dat`, looks up the SOURCE bundle's CRC and compares the OUTPUT's CRC against it
(`manifest_mismatch` when they differ), and preflight reports `manifest_not_checked` as a warning. Pinned by
`tests/test_build5g.py::ManifestIntegrity::test_a_replaced_bundle_with_a_manifest_entry_is_a_manifest_mismatch`
and `tests/test_installtx.py::TestEngineMethods::test_preflight_requires_both_crc_and_manifest_confirmations`.
Re-running preflight on package A with the live manifest now reports **both** `catalog_crc_mismatch` and
`manifest_mismatch`; the package bundle is unchanged.

**Test A journal note.** Test A was confirmed under the OLD preflight, with only `catalog_crc_mismatch`
(run `20261118T220118Z-d0b84833`). Its journal and result are accurate for the code that ran at the time; the
manifest comparison was added afterwards and does not retroactively change that transaction.

**Archive self-containment.** `manifest.dat` (sha256 `bb4db720d237e81530fc424fe7c762b355227f9f59258c1682282f7dd474b3ab`,
31,200 bytes) is now copied beside archived set C and recorded in the archive's `MANIFEST.json` under
`manifest_dat`, so archive builds carry their own control file instead of reading the live installation.

**"Back to stock" scope.** The verification compared the **aa tree (590 files) and the three controls**
(`manifest.dat`, `GameAssembly.dll`, `fm.exe`). It did **not** hash the BepInEx files: the screenshot came
through the installed inspector (BepInEx plugin 0.2.2), which was present before, during and after the test, as
in Stage 3G. The game is back to stock for the aa tree and controls; the inspector remains installed.

**Screenshot reading and mapping — observation vs inference.**
*Observed:* the screenshot shows the tile titled **DYNAMICS** directly under Tactics and **TRAINING** directly
under Dynamics, with no gap or overlap. (The agent opened the screenshot; the inspector was queried while the
game ran only for its status: plugin 0.2.2, build 27.1.0.2505117.)
*Inferred, not observed live:* the active composition being `SquadComposition-Standard` comes from the Stage 3E
selection rule for 1440×900 windowed Large UI; the rows (Atmosphere 4, Training 6) come from the serialized cells
of the built bundle. The tile-title mapping is from the dump: cell `Atmosphere` → `SquadAtmosphereTile_4x2`
(its visible title is DYNAMICS), cell `Training` → `TrainingTile_4x2`. The live tree was not queried after the
game closed; the row statement is an inference from the installed bytes and the selection rule.

What this run establishes: the **4F transactional installer works end to end against the live installation**
for the first time — preflight with the catalog CRC confirmation, apply, byte-verified install, rollback, full
restoration. Because the bundle is byte-identical to Stage 3G, the screenshot could only confirm the known
picture; it did, and the CRC line matches Stage 3G's (`3949995c` / `bb1e5719`).

## 4. Regression and documentation

- The existing suite covers Simple mode, the legacy `install.bundles` route and the Stage 4 transactional
  views; the full suite ran with 0 failures (tail below).
- `docs/PLAYGROUND.md` is the user guide: what can be shown, which edits can be built and through which route,
  which are preview-only and why, and what has and has not been seen working in the game.

## 5. Tests and gates (command tails)

- `tests/test_build5g.py`: **21 tests OK** (routing, ReplaceAsset route, stock overlaps, cell layer, injected
  change, determinism, both calibration gates, scratch preflight).
- Backend full suite before test B install (writer included):
  ```
  Ran 813 tests in 323.101s
  OK (skipped=42)
  ```
  (`tests/test_plain` + `test_preview_engine` and `test_installtx` and `test_build5g` were re-run after the
  last edits: 35 + 31 + 21 tests, all OK.)
- Studio: `Test Files 22 passed (22)` / `Tests 238 passed (238)`; build green.
- Calibration: **B reference** `638/80/410`, both files byte-identical; **C reference** `631/79/404`, both
  files byte-identical to the new pins.

## 6. Files changed

`skin_editor/build5g.py` (ReplaceAsset route, stock-overlap scan, catalog/manifest integrity per output),
`skin_editor/installtx.py` (staged-temp cleanup on idempotent rollback), `tests/test_build5g.py`,
`docs/evidence/phase9-c-calibration-20261118/` (new pin + README), `docs/rea/evidence/stage-5h/` (offline
chain, persistence, preparation, stock overlaps), `docs/PLAYGROUND.md`, this report, `rea.md`.

## 7. Safety

No game file was written; no `install.apply` ran against the live installation; the game was not launched.
All applies/rollbacks ran on the scratch installation. The live game was read only for the baseline inventory
and the read-only preflight.

## 8. Next

Await the owner's approval of **test A**. On approval: re-run preflight and the baseline inventory, apply with
the recorded confirmation, verify the installed bytes, stop while the owner launches the game and reports, then
roll back and verify all 590 files. One change per launch; a failed restoration stops everything. Tests B and C
follow only after A, and AddCell only after C.
