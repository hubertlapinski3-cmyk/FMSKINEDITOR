# Reachability checklist (test validity)

Test 2 scores only elements on screens you verified as reachable **without creating or modifying a save** (no new game, no online state).
Open each screen below in the game, note how you reached it, then fill `atlas/reachable.json` (template: `atlas/reachable.template.json`) and re-run
`python tools/atlas_select.py --reachable atlas/reachable.json`. Screens are the dump's root layouts (area or panel names); the number is how many
elements on that screen pass C0 to C4.

## Screens of the provisional scored list

- [ ] `AddNationsModal` (AddNationsModal)
- [ ] `AveragePositionsCard` (AveragePositionsMapBlock)
- [ ] `BudgetAdjustmentDialog` (BudgetAdjustmentDialog)
- [ ] `ContractBreakdownTool` (ContractBreakdownKeyInformationNonPlayerBlock)
- [ ] `ContractNegotiationTool` (ContractTermsBlock_FMC)
- [ ] `InterfaceColoursPreferencesCard` (AttributeColourSelectionTemplate)
- [ ] `OnlineLobbyBrowser` (OnlineLobbyBrowser)

## Other candidate screens, most eligible elements first (first 40)

- [ ] `FFPCard`: 15 eligible, bundles gameworld
- [ ] `BudgetAdjustmentDialog`: 13 eligible, bundles gameworld
- [ ] `FullScreenTeamSelection`: 7 eligible, bundles gameworld
- [ ] `RecruitmentFocusNationalTool`: 7 eligible, bundles gameworld, global
- [ ] `ClubSupportersCard`: 6 eligible, bundles gameworld
- [ ] `OnThePitchSetPiecesTool`: 5 eligible, bundles gameworld, global
- [ ] `ContractNegotiationTool`: 4 eligible, bundles global
- [ ] `OnlineCareerPreferences`: 4 eligible, bundles global
- [ ] `WhatsNewDialog`: 4 eligible, bundles global
- [ ] `AwardNewsCard`: 3 eligible, bundles gameworld
- [ ] `ContractBreakdownTool`: 3 eligible, bundles global
- [ ] `CustomPortalPlayerAndContractOfferInfoCard`: 3 eligible, bundles gameworld
- [ ] `CustomPortalPlayerInterestExpectationsCard`: 3 eligible, bundles global
- [ ] `Data Hub`: 3 eligible, bundles gameworld
- [ ] `GameCreationLoadingScreen`: 3 eligible, bundles global
- [ ] `GlobalSearchCard`: 3 eligible, bundles gameworld
- [ ] `PreferencesFMMenuCard`: 3 eligible, bundles global
- [ ] `RecruitmentFocusDialogStepOne`: 3 eligible, bundles gameworld, global
- [ ] `YouthReportSiteYouthCandidatesTool`: 3 eligible, bundles gameworld
- [ ] `AveragePositionsCard`: 2 eligible, bundles gameworld
- [ ] `CreateNewTacticIPFormationCard`: 2 eligible, bundles gameworld
- [ ] `CustomPortalPostMatchFindingsCard`: 2 eligible, bundles gameworld
- [ ] `DataLanguagePreferences`: 2 eligible, bundles gameworld
- [ ] `GameCreationClubSelectionCard`: 2 eligible, bundles global
- [ ] `MatchPreparationMessageCard`: 2 eligible, bundles gameworld
- [ ] `MessagesScreen`: 2 eligible, bundles gameworld
- [ ] `OnThePitchComparisonCard`: 2 eligible, bundles gameworld
- [ ] `PressConferenceAdditionalComments`: 2 eligible, bundles gameworld
- [ ] `RecruitmentPlayerRecommendationDetailsCard`: 2 eligible, bundles global
- [ ] `SquadHierarchyTool`: 2 eligible, bundles gameworld
- [ ] `TrainingMentoringDetailsCard`: 2 eligible, bundles gameworld
- [ ] `TransferOverviewReportCard`: 2 eligible, bundles gameworld
- [ ] `TransferStatusCard`: 2 eligible, bundles gameworld, global
- [ ] `AddNationsModal`: 1 eligible, bundles gameworld
- [ ] `BuyinProgressExpandedTable`: 1 eligible, bundles gameworld
- [ ] `ClubAffiliatesInfoModal`: 1 eligible, bundles gameworld
- [ ] `ClubFacilitiesCard`: 1 eligible, bundles gameworld
- [ ] `ClubFinancesSummaryCard`: 1 eligible, bundles gameworld
- [ ] `ClubHistoryBestXICard`: 1 eligible, bundles gameworld
- [ ] `ClubSite`: 1 eligible, bundles gameworld
