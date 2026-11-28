# Stage 5 addendum: the Golden Boy 1.0.6 diff against stock set C (2026-11-18, tool corrected and verified)

**Read-only.** The skin's ten bundle files are third-party work: they live outside the repository
(`%USERPROFILE%\Downloads\1 Game Files`, overridable with `FM27SE_GOLDENBOY`), are never committed, never
referenced by tests or fixtures, and no part of their content is copied into FM Skin Studio output. This report
records **structure** - identifiers (element ids, layout GUIDs and names, path ids), field names,
binding-remapper mapping paths, and per-sheet rule counts; never colours, text or art. Script:
`evidence/stage-5join/goldenboy-diff.py`; structured result: `evidence/stage-5join/goldenboy-diff.json`;
independent verification of the owner's five facts: `evidence/stage-5join/goldenboy-verify.py`.

## The tool was wrong and is now verified against the owner's own reading

The owner read five facts from the skin's files independently. The first version of the diff tool MISSED three
of them, for three concrete reasons, each fixed and each now reproduced:

1. **Cells were matched by (element_id, index)** - an inserted cell shifts every later index, so moved cells
   were miscounted as removals+additions. Now matched by (element_id, occurrence), which survives insertion.
2. **The skin-side layout decode was rooted at the STOCK folder** - every shape comparison compared the stock
   with itself. Now rooted at the skin's folder (`PlayerHierarchyTile_2x2`: shape 9 -> 7, rewritten).
3. **The remapper MAPPINGS were not captured**: the parse record keeps only scalar attributes and a remapper's
   mapping is the non-scalar `Mappings` list. The mappings are now read from the raw element tree
   (`{from, to.m_path}` pairs). They are binding paths - structure, not content.

Verification (`goldenboy-verify.py`, run against the freshly produced JSON, aggregates recomputed
independently): **ALL FIVE FACTS REPRODUCED.**

1. PASS `PlayerReportOverviewComposition-Large`: a `KitsBlock` cell ADDED at x=16, y=0, 2x2; `PlayerSeasonStats`
   moved to x=4, y=0, 6x2 with `m_maxSize` raised to (6, 2) (stock: (8, 6) 8x2 with max (8, 4)).
2. PASS `KitsBlockDescription` GAINED a 2x2 configuration pointing at GUID `4691c5777d8369f43a5dca544c9530df`
   - resolved through the stock index: **PlayerHierarchyTile_2x2**. (The second changed description:
   `MyProfileCoachingInfoVerticalBlockDescription` gained a 4x2 configuration pointing at
   `MyProfileCoachingInfoVerticalBlock`.)
3. PASS `PlayerHierarchyTile_2x2` is among the 45 rewritten layouts (shape 9 -> 7), with remapper mappings to
   `player.team` and `player.ReportTeam.Club`.
4. PASS `AlwaysAppliedStyleSheet`: 5,620 -> 5,731 rules (+111), inside the +638 total; the total broken down
   by sheet below.
5. PASS "object set unchanged": in every bundle the object set is equal and no path id is missing or extra -
   the skin repurposes existing layouts instead of adding new ones.

The tool matters beyond this diff: `bundlediff.compare` is the same three-layer check the build manifest
carries for FM Skin Studio's own builds, and the per-object readers here are the same decodes. The three bugs
above were bugs in the diff TOOLING, not in the bundlediff layer itself (the byte/object/structure layers were
correct throughout); the fixes live in this script and in nothing else.

## The three layers, per bundle

| Bundle | byte identical | object set equal | changed objects |
|---|---|---|---|
| ui-backgrounds_assets_.bundle | no | yes | 2 (raw/texture objects) |
| ui-mainmenu-assets_assets_all.bundle | no | yes | 1 (raw) |
| ui-styles_assets_common.bundle | no | yes | 3 (MonoBehaviour) |
| ui-styles_assets_default.bundle | no | yes | 7 (MonoBehaviour) |
| ui-textures_assets_all.bundle | no | yes | 4 (raw) |
| ui-tileslayouts_assets_all.bundle | no | yes | 14 (MonoBehaviour) |
| ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle | no | yes | 427 (MonoBehaviour) |
| ui-visualtreeassets_assets_globalvisualtreeassetpreload.bundle | no | yes | 100 (MonoBehaviour) |
| ui-visualtreeassets_assets_introvisualtreeassetpreload.bundle | no | yes | 2 (MonoBehaviour) |
| ui-visualtreeassets_assets_matchvisualtreeassetpreload.bundle | no | yes | 47 (MonoBehaviour) |

## What changed, by the stage 5 edit kinds

**Compositions (8 objects):** **16 cells ADDED**, 6 removed, **35 `m_location` changes**, **23 `m_maxSize`
changes**, 4 `m_minSize` changes. (The first, incorrect, run reported 38/28/15/4 by miscounting moved cells as
removals+additions.) The named cases from the verification are in the JSON with every location and size.

**Tile descriptions (`ui-tileslayouts_assets_all.bundle`):** 2 descriptions changed, each GAINING one
configuration: `KitsBlockDescription` +2x2 -> `PlayerHierarchyTile_2x2`;
`MyProfileCoachingInfoVerticalBlockDescription` +4x2 -> `MyProfileCoachingInfoVerticalBlock`. No configuration
was removed; the description sets are otherwise identical between stock and skin.

**Layout trees (357 changed VisualTreeAssets decoded):** **45 rewritten** (preorder shape differs), 312
shape-equal (values changed inside the same structure). BindingRemapper elements: 435 in stock, 458 in the
skin; the MAPPINGS changed in **23** layouts.

**Appended rules (229 changed StyleSheet objects):** **638 rules appended, 0 removed.** Per sheet (summed over
each sheet's changed objects; the layouts' inline sheets all carry the object name `inlineStyle`, so they are
grouped per bundle):

| Bundle / sheet | stock rules | skin rules | delta |
|---|---|---|---|
| ui-styles_assets_default / AlwaysAppliedStyleSheet | 5,620 | 5,731 | **+111** |
| ui-visualtreeassets_..._gameworldvisualtreeassetpreload / inlineStyle (126 objects) | 2,281 | 2,563 | +282 |
| ui-visualtreeassets_..._globalvisualtreeassetpreload / inlineStyle (62 objects) | 527 | 772 | +245 |
| ui-visualtreeassets_..._matchvisualtreeassetpreload / inlineStyle (29 objects) | (no net change) | | 0 |
| ui-visualtreeassets_..._introvisualtreeassetpreload / inlineStyle (2 objects) | (no net change) | | 0 |
| ui-styles_assets_common / (3 sheet objects) | (no net change) | | 0 |
| **Total** | | | **+638** |

**Textures:** 4 raw objects in `ui-textures_assets_all.bundle` and 2 in `ui-backgrounds_assets_.bundle`
(plus 1 in mainmenu) - texture/asset replacement, the kind the 4D image adapters already handle.

## What this establishes for the plan (and what it does not)

- Third-party evidence that **style, layout, tile-layout and texture bundle replacements load on 27.1** (the
  skin is built for 27.1); this project has NOT observed it. The step 7 wording changes accordingly; the bundle
  route for sheets stays blocked until this project's own runtime test (8B) passes.
- **`m_maxSize` edits are a real, exercised writer** (23 changes, including the verified
  PlayerSeasonStats 8x4 -> 6x2) and **cell ADDITION reusing an existing description and configuration is a
  real, exercised writer** (16 additions; the verified KitsBlock case adds BOTH the cell and the description
  configuration it uses). Step 5's reclassification of ResizeNode and add-tile into candidate operations rests
  on this; 5I's writers follow it.
- **Appending rules to a layout's inline sheet is a real, exercised writer** (638 appended rules) - the
  per-node writer the 5B model refused for lack of evidence. It stays unexercised HERE; the 5I layout-tree and
  binding work coordinates with `uxml.py` before anything ships.
- The 45 rewritten layouts and 23 changed remapper sets are the existing layout-patch/binding surface; the
  PlayerHierarchyTile_2x2 case (a description pointing at a repurposed layout) is the 5I test case named in the
  plan, and the JSON carries its exact before/after (shape 9 -> 7; mappings player.team / player.ReportTeam.Club).

**No runtime test was run with the Golden Boy files.** Everything above is offline and read-only: no game
launch, no install, no in-game result exists. The three planned runtime tests (tile move, sheet edit through
the bundle route, resize through m_maxSize) use bundles FM Skin Studio builds itself, not Golden Boy's.

Nothing in the Golden Boy files is claimed as correct-by-example: the counts above establish that these writers
exist and are exercised by a shipped 27.1 skin, nothing more.
