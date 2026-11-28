# FS1 Sweep Plan ? Fullscreen 2560x1440, Information Display Small, Text Scaling Larger

Extracted read-only from bundle copies (`bundle-sets-20261117/set-C-ccf4d25f/StandaloneWindows64/ui-globalnavigation_assets_all.bundle` + `ui-panelids_assets_all.bundle`).

## Summary

- Total entries across the 12 `globalnavigation` `*Subtabs` lists: **255** (**150** unique `PanelID.m_id` targets).
- Unique `globalnavigation` by context (all 150): club=121, player=0, competition=5, none=24.
- Active `globalnavigation` targets: club=120, player=0, competition=5, none=14.
- Skipped total: **11** (**4** action-like: `meeting`, `offer`, `holiday`; plus 7 debug/match-only).
- Additional player-context targets via the Waldemar Anton `text-link` route + `current-ids`: **5** `PlayerReport*` PanelIDs.

## Context Routes

1. **club (`objectUniqueID = 907` / Squad/Club `current-ids`):** Navigate `ClubScreen` (`objectUniqueID=907`) and `SquadScreen` (`current-ids`), then sweep club/team/nation subtabs via `open-subtab` + `list-open` + `grid-read` + `screenshot`.
2. **player (Waldemar Anton route -> `current-ids`):** On `SquadScreen`, invoke `invoke-text-link` (`text="Waldemar Anton"`), read `current-ids`, then sweep `PlayerReport*` PanelIDs via `open-subtab` / `profile-tab`.
3. **competition (Bundesliga route -> `current-ids`):** From `PortalScreen` (`Comp 1` / `CompetitionFixturesTool` -> `current-ids`), sweep competition subtabs via `open-subtab`.
4. **none (`allowNone: true`):** Sweep context-free `globalnavigation` subtabs (`oid_path == ''`) via `open-subtab`.

## Group: club (121)

| List | Parent | Label | PanelID | `m_id` | Binding Path | Status |
|---|---|---|---|---:|---|---|
| `RecruitmentSubtabs` | - | Player Database | `PlayerSearchReport` | `3173313024` | `human.team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | - | Scouting | `RecruitmentPlayerRecommendationsCard` | `3638344704` | `human.team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Scouting | Recruitment Focus (Club) | `RecruitmentFocusTool` | `1786106624` | `human.Team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Scouting | Recruitment Focus (Nation) | `RecruitmentFocusNationalTool` | `491150848` | `human.Team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Scouting | Assignments | `RecruitmentScoutAssignmentsCard` | `2414990592` | `human.Team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Scouting | Scouting Range | `ScoutingRangeCard` | `2363450624` | `human.Team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Scouting | Scouting Priorities | `RecruitmentScoutPrioritiesCard` | `4113948160` | `human.Team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Scouting | Not Interested List | `NotInterestedCard` | `3028710912` | `human.Team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | - | Planner (Club) | `RecruitmentSquadPlannerReport` | `3689735168` | `human.team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Planner (Club) | Current Best XI | `BestXICard` | `1447766784` | `human.team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Planner (Club) | Contracts | `RecruitmentContractsCard` | `756655104` | `human.Club.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | - | Planner FMC (Club) | `SquadDepthCard` | `1148358912` | `human.team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | - | Planner (Nation) | `RecruitmentSquadPlannerInternationalReport` | `2286250752` | `human.team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | - | International Squad Reg | `InternationalSquadRegistrationTool` | `761096192` | `human.team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | - | International Finals Squad Reg | `SquadRegistrationCard` | `2254266112` | `human.team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | - | National Shortlist | `NationalShortlistTool` | `4253857792` | `human.team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | - | Transfer Room | `TransferRoomOutTool` | `3291442688` | `human.club.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Transfer Room | Transfer Room In | `TransferRoomInTool` | `3849794560` | `human.club.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Transfer Room | Agent Offers | `RecruitmentAgentOffersCard` | `3936553472` | `human.team.UniqueId` | SKIP (action-like (offer)) |
| `RecruitmentSubtabs` | - | Transfers | `RecruitmentTransferActivityTool` | `1361953024` | `human.club.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Transfers | Transfer Window | `RecruitmentTransferWindowCard` | `2703606784` | `human.club.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Transfers | Transfer History | `RecruitmentTransferHistoryReport` | `776329728` | `human.Team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Transfers | Recruitment Objectives | `RecruitmentObjectivesCard` | `447295488` | `human.club.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Transfers | Clauses | `RecruitmentClausesCard` | `3407932416` | `human.Club.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Transfers | Recruitment Feedback | `RecruitmentFeedbackCard` | `2096086272` | `human.Team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Transfers | Draft Allocations | `DraftAllocationsCard` | `427107840` | `human.club.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | - | Club Shortlist | `RecruitmentShortlistTool` | `811968000` | `human.team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | - | Staff Recruitment | `StaffSearchReport` | `3400157696` | `human.team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Staff Recruitment | Staff Transfer Activity | `StaffTransferActivityCard` | `221703168` | `human.Club.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Staff Recruitment | Staff Shortlist | `StaffShortlist` | `1952458496` | `human.Team.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Staff Recruitment | Staff Adverts | `JobCentreCard` | `3247718912` | `human.UniqueId` | SWEEP |
| `PortalSubtabs` | - | Calendar | `CalendarTool` | `1208069888` | `human.Team.UniqueId` | SWEEP |
| `PortalSubtabs` | Calendar | Training (Tab) | `CalendarToolTrainingTab` | `1689642752` | `human.Team.UniqueId` | SWEEP |
| `PortalSubtabs` | Calendar | Fixture Schedule (Tab) | `CalendarToolFixturesTab` | `837367296` | `human.Team.UniqueId` | SWEEP |
| `PortalSubtabs` | News | Competitions Hub | `NewsCompetitionHubSite` | `2001025792` | `human.Team.UniqueId` | SWEEP |
| `PortalSubtabs` | - | Career | `MyCareerMyProfileCard` | `2078922496` | `human.UniqueId` | SWEEP |
| `PortalSubtabs` | Career | My Contract | `MyCareerMyContractCard` | `2793790976` | `human.UniqueId` | SWEEP |
| `PortalSubtabs` | Career | My Relationships | `MyCareerMyRelationshipsCard` | `2414898432` | `human.UniqueId` | SWEEP |
| `PortalSubtabs` | Career | Principles | `DynamicsManagerPrinciplesCard` | `1804289383` | `human.team.UniqueId` | SWEEP |
| `PortalSubtabs` | Career | My History | `MyCareerMyHistoryCard` | `3671413248` | `human.UniqueId` | SWEEP |
| `PortalSubtabs` | Career | Managerial Stats | `NonPlayerReportCareerManagerialStatsTabbedCard` | `3930416128` | `human.UniqueId` | SWEEP |
| `PortalSubtabs` | Career | Managerial Vacancies | `JobMarketReport` | `3932303360` | `human.UniqueId` | SWEEP |
| `SquadSubtabs` | - | First Team | `TeamSquadReport` | `1381513472` | `human.team.UniqueId` | SWEEP |
| `SquadSubtabs` | First Team | Tactics | `TacticalPlannerTool` | `195478016` | `human.Team.UniqueId` | SWEEP |
| `SquadSubtabs` | First Team | Captains | `SquadCaptainsCard` | `528516096` | `human.Team.UniqueId` | SWEEP |
| `SquadSubtabs` | First Team | Medical Centre | `MedicalCentreCurrentInjuriesReport` | `1331635968` | `human.team.UniqueId` | SWEEP |
| `SquadSubtabs` | First Team | Discipline | `DisciplineTool` | `451121664` | `human.Team.UniqueId` | SWEEP |
| `SquadSubtabs` | First Team | Squad Numbers | `SquadNumbersTool` | `2549231360` | `human.Team.UniqueId` | SWEEP |
| `SquadSubtabs` | First Team | Internationals | `SquadInternationalsTool` | `1273483520` | `human.Club.UniqueId` | SWEEP |
| `SquadSubtabs` | Youth Team 1 | Dynamics | `YouthReportSiteYouthDynamicsCard` | `1387113728` | `human.team.teamcontainer.HighestLevelYouthTeam.UniqueId` | SWEEP |
| `SquadSubtabs` | Youth Team 1 | Individual Training | `TeamIndividualTrainingTool` | `83254784` | `human.team.teamcontainer.HighestLevelYouthTeam.UniqueId` | SWEEP |
| `SquadSubtabs` | Youth Team 1 | Mentoring | `MentoringCard` | `624636928` | `human.team.teamcontainer.HighestLevelYouthTeam.UniqueId` | SWEEP |
| `SquadSubtabs` | Youth Team 1 | Training Intensity | `TrainingIntensityCard` | `1279670081` | `human.team.teamcontainer.HighestLevelYouthTeam.UniqueId` | SWEEP |
| `SquadSubtabs` | Youth Team 1 | Coach Assignments | `TrainingCoachAssignmentsTool` | `2224038656` | `human.team.teamcontainer.HighestLevelYouthTeam.UniqueId` | SWEEP |
| `SquadSubtabs` | Youth Team 1 | Staff | `ClubAllStaffTool` | `1204137728` | `human.team.teamcontainer.HighestLevelYouthTeam.UniqueId` | SWEEP |
| `SquadSubtabs` | - | Dynamics | `SquadAtmosphereCard` | `4287093760` | `human.team.UniqueId` | SWEEP |
| `SquadSubtabs` | Dynamics | Hierarchy | `SquadHierarchyTool` | `3285910016` | `human.team.UniqueId` | SWEEP |
| `SquadSubtabs` | Dynamics | Social Groups | `SquadSocialGroupsCard` | `575271936` | `human.team.UniqueId` | SWEEP |
| `SquadSubtabs` | Dynamics | Happiness | `SquadHappinessTool` | `3334350336` | `human.team.UniqueId` | SWEEP |
| `SquadSubtabs` | Dynamics | Squad Feedback | `SquadFeedbackCard` | `2560554240` | `human.Team.UniqueId` | SWEEP |
| `SquadSubtabs` | Dynamics | Promises | `SquadPromisesCard` | `1692401920` | `human.Team.UniqueId` | SWEEP |
| `SquadSubtabs` | Dynamics | Targets | `SquadTargetsCard` | `3857317376` | `human.Team.UniqueId` | SWEEP |
| `SquadSubtabs` | - | Dynamic FMC | `SquadDynamicsReport` | `1957747793` | `human.team.UniqueId` | SWEEP |
| `SquadSubtabs` | Dynamic FMC | Squad Mindsets | `DynamicsSquadMindsetCard` | `2469308860` | `human.Team.UniqueId` | SWEEP |
| `SquadSubtabs` | - | Loans | `SquadLoansCard` | `1351523679` | `human.club.UniqueId` | SWEEP |
| `SquadSubtabs` | - | Youth Setup | `SquadYouthSetupReport` | `4045698048` | `human.club.UniqueId` | SWEEP |
| `SquadSubtabs` | Youth Setup | Youth Candidates | `YouthReportSiteYouthCandidatesTool` | `2092456704` | `human.Club.UniqueId` | SWEEP |
| `SquadSubtabs` | - | Youth Setup (Int) | `InternationalSquadYouthSetupReport` | `1407063808` | `human.team.NationalTeamContainer.UniqueId` | SWEEP |
| `TrainingSubtabs` | - | Training Schedule | `TrainingScheduleCard` | `3728036352` | `human.team.UniqueId` | SWEEP |
| `TrainingSubtabs` | - | Tactical Effectiveness | `TacticalEffectivenessCard` | `3754068480` | `human.team.UniqueId` | SWEEP |
| `TrainingSubtabs` | - | Next Match Preparation | `MatchPreparationCard` | `2121320192` | `human.team.UniqueId` | SWEEP |
| `TrainingSubtabs` | Medical Centre | Risk Assessment | `MedicalCentreRiskAssessmentReport` | `3979388416` | `human.team.UniqueId` | SWEEP |
| `TrainingSubtabs` | Medical Centre | Recently Returned | `MedicalCentreRecentlyReturnedReport` | `2766066688` | `human.team.UniqueId` | SWEEP |
| `TrainingSubtabs` | Medical Centre | PlayerSummary | `MedicalCentrePlayerSummaryCard` | `2331347200` | `human.team.UniqueId` | SWEEP |
| `TrainingSubtabs` | Medical Centre | Season Summary | `MedicalCentreSeasonSummaryCard` | `3273582080` | `human.team.UniqueId` | SWEEP |
| `NationSubtabs` | - | Profile | `NationSite` | `1504632576` | `human.team.nation.UniqueId` | SWEEP |
| `NationSubtabs` | Profile | News | `NewsNationSite` | `3720554342` | `human.Team.Nation.UniqueId` | SWEEP |
| `NationSubtabs` | Profile | Clubs List | `NationSiteClubsListCard` | `1132544768` | `human.Team.Nation.UniqueId` | SWEEP |
| `NationSubtabs` | Profile | Competitions | `NationCompetitionsCard` | `2106909952` | `human.Team.Nation.UniqueId` | SWEEP |
| `NationSubtabs` | Profile | Transfers | `NationSiteTransfersCard` | `1195951872` | `human.Team.Nation.UniqueId` | SWEEP |
| `NationSubtabs` | Profile | National Team Ranking | `NationsRankingsCard` | `2045746432` | `human.team.Nation.Continent.UniqueId` | SWEEP |
| `NationSubtabs` | Profile | Award Winners | `NationAwardWinnersCard` | `2254747392` | `human.Team.Nation.UniqueId` | SWEEP |
| `NationSubtabs` | - | Performance Feedback | `FeedbackCard` | `2079575296` | `human.Team.UniqueId` | SWEEP |
| `NationSubtabs` | - | Staff FMC | `StaffReportCard` | `551420928` | `human.Team.TeamContainer.UniqueId` | SWEEP |
| `NationSubtabs` | - | Responsibilities | `StaffResponsibilitiesCard` | `3128627712` | `human.team.TeamContainer.UniqueId` | SWEEP |
| `NationSubtabs` | - | History | `ClubHistoryCard` | `356773888` | `human.Team.TeamContainer.UniqueId` | SWEEP |
| `NationSubtabs` | History | Honours | `ClubHistoryHonoursCard` | `3755238400` | `human.Team.TeamContainer.UniqueId` | SWEEP |
| `NationSubtabs` | History | History Records | `ClubHistoryRecordsCard` | `2658229504` | `human.Team.TeamContainer.UniqueId` | SWEEP |
| `NationSubtabs` | History | Landmarks | `ClubHistoryLandmarksCard` | `2635223808` | `human.Team.TeamContainer.UniqueId` | SWEEP |
| `NationSubtabs` | History | Manager History | `ManagerHistoryCard` | `387845632` | `human.Team.TeamContainer.UniqueId` | SWEEP |
| `ClubSubtabs` | - | Club Profile | `ClubProfileCard` | `3051211776` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Club Profile | News | `NewsTeamSite` | `3722354342` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Club Profile | Club Info | `ClubInfoCard` | `2423941888` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Club Profile | Facts | `TeamFactsCard` | `1473531648` | `human.Team.UniqueId` | SWEEP |
| `ClubSubtabs` | Club Profile | Stats | `ClubStatsCard` | `2453327104` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Club Profile | Facilities | `ClubFacilitiesCard` | `1261674240` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Club Profile | Affiliates | `ClubAffiliatesCard` | `3709978112` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | - | Club Vision | `ClubVisionCard` | `2362315008` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Club Vision | Board | `ClubBoardCard` | `3313366528` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | - | Supporters | `ClubSupportersCard` | `536859648` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | - | Finances | `ClubFinancesCard` | `5585921` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Finances | Summary | `ClubFinancesSummaryCard` | `1036018688` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Finances | Income | `FinancesIncomeCard` | `1025498598` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Finances | Expenditure | `FinancesExpenditureCard` | `3643682816` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Finances | Wages | `FinancesWagesCard` | `1837234432` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Finances | Sponsorship | `FinanceSponsorshipsIncomeCard` | `1465386240` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Finances | Projections | `FinancesProjectionsCard` | `1718185728` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Finances | Debts and Loans | `FinancesDebtsAndLoansCard` | `1561592576` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Finances | FFP | `FFPCard` | `1008705024` | `human.team.UniqueId` | SWEEP |
| `ClubSubtabs` | Finances | League Specific | `FinancesLeagueSpecificCard` | `2623035648` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Finances | Transfer Budgets | `RecruitmentTransferBudgetsCard` | `3145537024` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Finances | Wage Budgets | `RecruitmentWageBudgetCard` | `3946954240` | `human.club.UniqueId` | SWEEP |
| `ClubSubtabs` | Finances | Scouting Budgets | `RecruitmentScoutingBudgetCard` | `365823488` | `human.Team.UniqueId` | SWEEP |
| `ClubSubtabs` | Club History | All-Time Best XI | `ClubHistoryBestXICard` | `1836008022` | `human.club.UniqueId` | SWEEP |
| `TacticsSubtabs` | - | Set Pieces | `OnThePitchSetPiecesTool` | `2263778048` | `human.Team.UniqueId` | SWEEP |
| `TacticsSubtabs` | - | Penalities | `OnThePitchPenaltiesTool` | `1533303040` | `human.Team.UniqueId` | SWEEP |
| `TacticsSubtabs` | - | Opposition Instructions | `OnThePitchOppositionInstructionsTool` | `4119577600` | `human.Team.UniqueId` | SWEEP |
| `TacticsSubtabs` | Opposition Instructions | Opp Report (Club) | `TeamReportSite` | `242408448` | `human.team.NextMatchOpponent.UniqueId` | SWEEP |
| `TacticsSubtabs` | Opposition Instructions | Team Report Priorities | `RecruitmentTeamReportPrioritiesCard` | `307324928` | `human.Team.UniqueId` | SWEEP |
| `TacticsSubtabs` | - | Tactics Feedback | `TacticsFeedbackCard` | `2396966656` | `human.Team.UniqueId` | SWEEP |
| `TacticsSubtabs` | - | Data Hub | `Data Hub` | `2384599296` | `human.team.UniqueId` | SWEEP |

## Group: player (Waldemar Anton -> current-ids) (5)

| List | Parent | Label | PanelID | `m_id` | Binding Path | Status |
|---|---|---|---|---:|---|---|
| `PlayerProfile (Waldemar Anton)` | SquadScreen -> Waldemar Anton | Overview | `PlayerReport` | `2208093440` | `player (current-ids)` | SWEEP |
| `PlayerProfile (Waldemar Anton)` | PlayerReport | Personal | `PlayerReportPersonal` | `3677047808` | `player (current-ids)` | SWEEP |
| `PlayerProfile (Waldemar Anton)` | PlayerReport | Performance | `PlayerReportPerformance` | `3752957440` | `player (current-ids)` | SWEEP |
| `PlayerProfile (Waldemar Anton)` | PlayerReport | Development | `PlayerReportDevelopmentProgressReportCard` | `28472320` | `player (current-ids)` | SWEEP |
| `PlayerProfile (Waldemar Anton)` | PlayerReport | Fitness | `PlayerReportFitnessCard` | `1258693376` | `player (current-ids)` | SWEEP |

## Group: competition (Bundesliga / Division) (5)

| List | Parent | Label | PanelID | `m_id` | Binding Path | Status |
|---|---|---|---|---:|---|---|
| `RecruitmentSubtabs` | Transfers | Trade Value | `CompetitionEstimatedTradeValuesCard` | `556005888` | `human.Club.Division.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Transfers | Waiver List | `CompetitionWaiverListTool` | `2479473920` | `human.Club.Division.UniqueId` | SWEEP |
| `RecruitmentSubtabs` | Transfers | Draft History | `CompetitionSiteAboutDraftHistoryCard` | `2134809344` | `human.Club.Division.UniqueId` | SWEEP |
| `PortalSubtabs` | - | Competitions | `CompetitionsOverviewTool` | `3574631936` | `human.team.UniqueId` | SWEEP |
| `PortalSubtabs` | Competitions | Comp 1 | `CompetitionSite` | `420575744` | `human.team.currentcomp1.UniqueId` | SWEEP |

## Group: none (24)

| List | Parent | Label | PanelID | `m_id` | Binding Path | Status |
|---|---|---|---|---:|---|---|
| `RecruitmentSubtabs` | - | Overview (Club) | `RecruitmentScreen` | `445212160` | `(none)` | SWEEP |
| `RecruitmentSubtabs` | - | Overview (Int) | `NationalPoolScreen` | `3254644224` | `(none)` | SWEEP |
| `PortalSubtabs` | - | Overview | `PortalScreen` | `989379584` | `(none)` | SWEEP |
| `PortalSubtabs` | - | Messages | `PortalMessagesTool` | `3199626752` | `(none)` | SWEEP |
| `PortalSubtabs` | Calendar | Go On Holiday | `GoOnHolidayCard` | `135301632` | `(none)` | SKIP (action-like (holiday / time advance)) |
| `PortalSubtabs` | - | News | `NewsHomeSite` | `3720559105` | `(none)` | SWEEP |
| `PortalSubtabs` | News | For You | `NewsForYouSite` | `3720559106` | `(none)` | SWEEP |
| `PortalSubtabs` | News | Around The World | `NewsAroundTheWorldSite` | `3720559107` | `(none)` | SWEEP |
| `PortalSubtabs` | News | Transfer Hub | `NewsTransfersHubSite` | `3720559118` | `(none)` | SWEEP |
| `PortalSubtabs` | - | Player Database | `UnemployedPlayerSearchReport` | `300058171` | `(none)` | SWEEP |
| `DebugSubtabs` | - | - | `(unnamed)` | `2053913344` | `(none)` | SKIP (debug subtab (out of scope)) |
| `DebugSubtabs` | - | - | `(unnamed)` | `3802336768` | `(none)` | SKIP (debug subtab (out of scope)) |
| `DebugSubtabs` | - | - | `(unnamed)` | `2703700992` | `(none)` | SKIP (debug subtab (out of scope)) |
| `DebugSubtabs` | - | Expandable Example | `(unnamed)` | `3134896640` | `(none)` | SKIP (debug subtab (out of scope)) |
| `DebugSubtabs` | - | Optionals Example | `(unnamed)` | `3843141632` | `(none)` | SKIP (debug subtab (out of scope)) |
| `TeamMeetingSubtabs` | - | - | `TeamSpeakToDynamicCard` | `1840998144` | `(none)` | SKIP (action-like (meeting)) |
| `SquadSubtabs` | - | Overview (Club) | `SquadScreen` | `1355920640` | `(none)` | SWEEP |
| `SquadSubtabs` | - | Overview (International) | `InternationalSquadScreen` | `3249775616` | `(none)` | SWEEP |
| `TrainingSubtabs` | - | Overview | `TrainingScreen` | `305880064` | `(none)` | SWEEP |
| `PressConferenceSubtabs` | - | - | `PressConferenceCard` | `570690560` | `(none)` | SKIP (match/press context (PressConferenceSubtabs)) |
| `PrivateMeetingSubtabs` | - | - | `BoardMeetingDynamicCard` | `2701414400` | `(none)` | SKIP (action-like (meeting)) |
| `NationSubtabs` | - | Overview | `NationScreen` | `3806739968` | `(none)` | SWEEP |
| `ClubSubtabs` | - | Overview | `ClubScreen` | `3706171392` | `(none)` | SWEEP |
| `PreMatchTacticsSubtabs` | - | Overview | `FullScreenTeamSelection` | `907004928` | `(none)` | SKIP (match/press context (PreMatchTacticsSubtabs)) |
