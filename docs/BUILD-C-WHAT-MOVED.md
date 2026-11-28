# Bundle set C against set B: what moved (Part 3 and 3b, 2026-11-17)

**Every C result here is provisional vanilla, verify pending.** Set C is the live game folder after a Steam update of 2026-11-17 (game build `27.1.0.2505117`, read from the game itself: the inspector's `fm_status` `game` field and the AutoDev startup line `game build key: 27.1.0.2505117|59904984`, 59904984 being the size of `GameAssembly.dll`). None of its bundles equals a hash this app ever recorded installing, except two background bundles that are byte-identical in set B, but that is negative evidence only. The owner will run Steam's file verify; when that is reported, the live folder is re-hashed against the set-C manifest and any cross-build number below is reopened if a hash differs. Set B (`27.0.1.2503222`, the AssetRipper folder `%USERPROFILE%\Downloads\asetr\Ripped`) is the reference build for all calibration evidence and for the layout dump.

All numbers are measured by read-only scripts over the two sets (hashes and copies in `%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117`, manifests per set). Measured findings stand alone; a publisher claim without a matching measured change is not confirmed.

## Dated Steam verification update (2026-11-17)

The owner confirmed Steam file verification. A read-only comparison found that the current installation's `GameAssembly.dll`, `global-metadata.dat`, `catalog.hash`, and 44 selected UI bundles match set C by SHA-256 (bundle sizes also match). Therefore the Stage 2A metadata inputs and these selected UI assets are **MATCH** to the Steam-verified installation. The original provisional wording above records the status when this comparison was produced; it remains a limitation for bundle entries outside the selected 44 and for files not checked. See [the verification report](rea/STAGE-2A1-BUILD-VERIFICATION.md) for full paths, hashes, and the per-bundle results. No runtime behavior is inferred.

## Part 3: the layout dump for C
- `build_index.py` (FM27_LayoutMCP) run against C into a NEW file `layout-C-27.1.0.2505117.sqlite` (156,385,280 bytes); `layout-vanilla.sqlite` (B's index, sha256 `64006C64...6DD0`) untouched and re-hashed equal.
- `layout_export.build_dump` called directly (not `layout.export_index`, which imports into the workspace) with `game_build` `27.1.0.2505117`, written to `layout-dump-C-27.1.0.2505117.json` (33,780,607 bytes, sha256 `0ca98fa1dde29d4f9087ba30ef0a9c1b25bff85a89fb0b9c93ef3a0fd22915f9`). Cross-check against the composition bundles: 1834 compositions, 5439 cells, 0 mismatches. `meta.source.catalog_hash` `ccf4d25f...`.
- B's stored dump `workspace/layout/current.json` was backed up first (`layout-dumps/B-stored-backup-20261117`) and its sha256 `ECC46C66...A21443` is identical before and after.
- `python -m skin_editor check-layout`: valid. Counts per section: layouts 7487, elements 134674, includes 14648, panels 624, tiles 5050, compositions 1834, cells 5439, cell_configs 5275, areas.map 56, areas.anchors 4, elements_with_runtime_classes 0. (B's dump: 7467, 135434, 14658, 623, 4980, 1823, 5410, 5287.)

## Part 3b: what moved

### Bundles (B to C by sha256 of the archived manifests)
249 of 534 bundles changed; C adds 3 (`shaders_assets_ball2d`, `character2dtext`, `fmunlit`); none removed.

| Class | Changed |
|---|---|
| UI layout (`ui-visualtreeassets_*`) | 6 (all six layout bundles) |
| UI style (`ui-styles_*`) | 7 (1x, 2x, 3x, 4x, common, default, match) |
| UI image (`ui-icons*`, `ui-iconspriteatlases*`, `ui-textures`, `ui-backgrounds*`, `ui-managercreationimages`) | 11 (icons 1x to 4x and common, sprite atlases 1x to 4x, textures, managercreationimages) |
| All others | 225: 209 not UI (art, shaders, scenes, stadiums, gamemodules, ...), 15 other `ui-*` (calendar, credits, datacollections, dynamiccardcollections, globalnavigation, managercreation, match, panelids, settings, staticdataentries, tablefactories, tableviews, tactics, tileslayouts, visualfunctions), 1 font (`ui-fonts_assets_production`) |

### Layouts, matched by layout GUID
B 7467 layouts, C 7487. Common GUIDs 7442; added 45; removed 25. For the common GUIDs the layout's `path_id` moved for 0.

| Content class (compared node by node: preorder shape of type, name, classes, inline style, template alias; then each node's scalar attributes) | Layouts |
|---|---|
| identical content | 1087 |
| only new attributes added (all default-looking additions, see below) | 5332 |
| shape changed (a node, name, class, inline style or template added, removed or changed) | 983 |
| an attribute value changed or removed | 40 |

`m_ContentHash` differs in 1191 layouts (983 shape, 40 value, 151 attribute-additions, 17 identical content), and is the same in 5181 layouts that gained attributes, so `m_ContentHash` is not a complete change detector. The attribute additions are serialization additions, mostly `SquashToFit` (22,356 nodes), `bindingPath`, `EventID`, `text`, `emojiFallbackSupport` and similar text-component fields. Element `m_Id` sets are identical in all 6251 layouts whose hash is the same and in none of the 1191 whose hash differs. Template includes (`m_Usings`) changed in 79 layouts. 45 layouts added, for example `LowResolutionModePreferencesBlock`, `PreferencesFirstBoot`, `IGEAttributesGroup`, `DugoutEventIgnorePopup`, `TacticalShoutConsiderationListRow`, `TacticalTweakSwapWingsPlayerRow`, `TrainingWeekImpacts`; 25 removed, for example `CalendarFixtureRow` and its `_MinRes/_StandardRes/_MaxRes` variants, `OverviewRightSide_4x8`, `LatestScores_4x8`, `NationFlag_Medium_Cell`. Compositions: 1823 to 1834 (12 added, `StaffMeetingCardGridComposition` removed); 51 of the common compositions changed (cells, config lists, optional slots, placement bindings); descriptions 1312 to 1313, 8 with changed config lists.

### Style sheets, matched by sheet name
78 sheets in both sets; none added or removed. Rules changed in 25 of them, for example `AlwaysAppliedStyleSheet` 5510 to 5620 (204 rules added, 94 removed), `FigmaGeneratedStyles` 3465 to 3564 (173, 74), `SIStyles` 629 to 632 (14, 11), `FMImages_*` 1434 to 1432 (1, 3), `MatchUIStyles` (match bundle) 171 to 171 (3, 3). Style tokens: 3903 to 3905 definitions; one token name added, `--colours-base-orange-strong-30` (defined twice); none removed; no value changed. Classes (names after `.` in selectors): 8274 to 8406, 145 added, 13 removed.

### Team Instructions
Two TI layouts changed between B and C (m_ContentHash):
- `TacticalPlannerPhasesPitches` (shape changed): the pitch element `FMTacticsWithPhases` gains the class `tactics-planner-pitch-grass`; its attributes `GrassWrapping` 0 to 1, `GrassStripesCount` 0 to 4, `PositionHeight` 18 to 22, and `PerspectiveFarWidthRatio` appears (0.0); three phase `SIText`s gain `SquashToFit` 0. Element count 18 to 18, every element id new.
- `TacticalPlannerTeamInstructionsBlock` (attributes added only): `SquashToFit` 0 on 5 `SIText`, `ResampleToSize` 0 on 2 `SIImage`; same shape, 25 to 25 elements, every element id new.
`TacticalPlannerTeamInstructionsPitchBlock` is identical; `TacticalPlannerTeamInstructions` (panel) gained attributes with the same content hash. The composition `TacticalPlannerTeamInstructionsTabComposition-Large` changed in its placement bindings only: `ClubTeamReport` and `DataHub` lose the condition `game.IsDuringMatch` (inverse) and keep `game.IsFantasyDraftGame` (inverse); the optional slots are unchanged.

**Verified against archived set B with the same serialized reader (2026-11-18, review follow-up):** the Gate A
audit read the B rip correctly; 27.1 DROPPED the condition. Reading
`TacticalPlannerTeamInstructionsTabComposition-Large` from set B (`ui-tactics_assets_all.bundle`, path
`389868929744452623`) gives `ClubTeamReport` and `DataHub` both conditioned on `game.IsDuringMatch` (inverse)
AND `game.IsFantasyDraftGame` (inverse); the C reading gives both on `game.IsFantasyDraftGame` (inverse) only.
`Standard` and `Large-InMatch` keep both conditions in B and in C. **Established:** 27.1 dropped the
`game.IsDuringMatch` condition from the two bindings of the LARGE composition only. **The in-match BEHAVIOUR is
UNVERIFIED:** a separate `TacticalPlannerTeamInstructionsTabComposition-Large-InMatch` composition exists and
still carries both conditions, so the game probably selects that composition during a match and the Large
composition may never be active then — the dropped condition could have no visible effect. Only opening Team
Instructions during a match on build C can settle it. Evidence:
`docs/rea/evidence/stage-5join/conditions-check.py` / `conditions-check.json` (`team_instructions_b_vs_c`).

## The publisher's claims tested against the measured changes
Source of the claims: the official PC post "FM27 Update 27.1.0 Changelist" (Sports Interactive community team), as relayed in the owner's task of 2026-11-17; **a claim, not evidence**. This audit did not store or paraphrase more of the post than its UI-relevant items below. The FM27 Mobile 27.1.0 notes are a different product and are not a source.

| Claim (paraphrased) | Result | Object or reason |
|---|---|---|
| Information Display is available at 1080p and above | cannot be tested from the bundles | the availability rule is not a layout or style value. Related changes: `DisplayModePreferencesBlock` and `WindowModeResolutionPreferencesBlock` and `TextScalingPreferences` (shape), `LowResolutionModePreferencesBlock` (added), `ui-settings_assets_all` changed |
| Optional tile: Current Injuries | matching change found | `MedicalCentreCurrentInjuriesReportGridComposition-Large`: optional slots (bottom) `TrainingIntensity`, `FixtureSchedule`, `CoachAssignments` added |
| Optional tile: Transfer History | matching change found | `TransferHistoryCardGridComposition-Large`: optional slots `TransferWindow`, `RecruitmentObjectives`, `Clauses`; cells `RecruitmentFeedback`, `ClubSite`, `CompetitionSiteInsAndOuts` gain a max size |
| Optional tile: Transfer Room In/Out | matching change found | `TransferRoomInToolGridComposition-Large` (`AgentOffers`, `Shortlist`, `RecruitmentFocuses`), `TransferRoomOutToolGridComposition-Large` (`Contracts`, `SquadPlanner`) |
| Optional tile: Club Site | no matching change found | no optional slot added to a Club Site composition (related: the `ClubSite` cell of `TransferHistoryCardGridComposition-Large` gains a max size; layout `ClubSiteAboutClubTile_2x2` changed shape) |
| Optional tile: Player Report Personal | no matching change found | `PlayerReportPersonal-Large` changed two cells' max height (2 to 4), no optional slot added |
| Optional tile: Shortlists | matching change found | optional slot `Shortlist` in `TransferRoomInToolGridComposition-Large` |
| Optional tile: Youth Set Up | matching change found | `SquadYouthSetupReportOverviewGridComposition-Large`: optional slot (right) `YouthSquad`, layout mode changed |
| Optional tile: Overall and Recruitment Feedback | matching change found | `FeedbackCardRecruitmentGridComposition-Large` (right: `ScoutAssignments`, `RecruitmentBudgets`, `RecruitmentObjectives`), `FeedbackPerformanceTilesBoardGridComposition` (right: `FirstTeam`, `PlayerSearch`, `ClubInfo`, `Tactics`, `Supporters`) |
| Optional tile: Dynamics Overview | no matching change found | no changed composition is named Dynamics; `SquadAtmosphereCardComposition-Large` changed its bottom slots (`Promises, Targets` to `Targets, Targets, Feedback, Feedback`) but its relation to Dynamics Overview is not established |
| Slider for transparent attribute borders | matching change found (by name only) | classes `colour-picker-element__alpha-slider` and `...-dragger` added; layout `IGEAttributesGroup` added, `IGEAttributesRecordGroup` changed; the link to attribute borders is a name match, not shown |
| Tactics: default sort by position | cannot be tested from the bundles | the default sort is not a layout or style value; the table-view bundle changed but its sort fields were not examined |
| Tactics visualiser improvements | matching change found | `TacticalPlannerPhasesPitches` (class and grass attributes above), `tactics-visualiser-player-indicator-simple`; whether this is an improvement is not measurable |
| Role descriptions no longer cut off | matching change found | `RoleLabelwIcon` swaps `content-ellipsis`/`content-no-wrap` for `overflow-text-with-wrap`; `PlayerInstructionRoleDetailsBlock` gains `tactics-role-description-scroll`; `TacticOptionDescriptionRow` gains `overflow-text-with-wrap` |
| Faster In/Out of Possession tab switch | cannot be tested from the bundles | run-time behaviour |
| Shirt icons scaled in Opposition Instructions | matching change found | `TacticsPositionOppositionInstructions`: `tactics-simplified-position-indicator-kit` replaced by `...-kit-large` and `...-wide`; class `opposition-instructions-pitch-large` added |
| Dropdowns with centred text | matching change found | `align-items-center` added to `TacticalStylesDropdownRow`, `PlayerInstructionDropdownRow`, `PlayerInstructionRoleDropdownRow`, `TacticsUnpickedRoleSelectionDropdownRow`; whether the text itself is centred is not measured |
| Redesigned Match UI | matching change found | 33 layouts whose name starts with `Match` changed shape (35 under a wider Match/Dugout/MatchViewer name filter), `MatchCommentaryBar` value-changed, `DugoutEventIgnorePopup` added, `MatchStatsEventsInfoCarousel_4x4` removed, 7 `MatchExperience*` compositions changed cells, `MatchUIStyles` 3 rules added and 3 removed, 16 `dugout`/`match-dugout-*` classes added; "redesign" is the publisher's word, the measurement shows the extent only |
| Various UI performance improvements | cannot be tested from the bundles | run-time behaviour |

## Dated note on the plan's game fact (2026-11-17)
The Simple mode plan's game fact "Information Display locked per resolution" is a **build B fact** (27.0.1.2503222). For build C (27.1.0.2505117, provisional vanilla, verify pending) the publisher's claim that Information Display is available at 1080p and above is **untested**: the setting is not decided by any layout or style value in the bundles. The plan's history is not rewritten.

## Reopen conditions
When the owner reports Steam's file verify done: re-hash the live folder against `set-C-ccf4d25f/MANIFEST.json`, record the result here, and reopen any number above (and in `docs/UIDOCUMENT-GATEB.md`) if a hash differs.
