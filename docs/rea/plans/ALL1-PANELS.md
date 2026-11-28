# ALL1 PanelID Catalogue (All 624 Game Panels)

Extracted read-only from `ui-panelids_assets_all.bundle` (624 `PanelID` assets, 624/624 matched `AssetBundle.m_Container` GUIDs) and `ui-globalnavigation_assets_all.bundle`.

- **Total PanelIDs:** 624
- **In `globalnavigation` lists:** 145 | **Outside `globalnavigation`:** 479
- **To sweep:** 509 | **Skipped (action-like / modal / settings / disabled):** 115
- **By context:** `club`=248, `competition`=40, `match`=24, `nation`=24, `none`=261, `player`=15, `staff`=12

| # | PanelID | `m_id` | GUID (`m_panelIDRef`) | Parent card / route | In `globalnavigation` | Context | Action | Skip reason |
|---:|---|---:|---|---|---|---|---|---|
| 1 | `AboutRulesCard` | `969729536` | `6972849a51b57ba449e99cb85fc9bc86` | - | no | `none` | SWEEP | - |
| 2 | `ActionPotentialUnhappinessWarningDialog` | `2714850816` | `66eb3a0ff1ae4bb4294ce76dad14c165` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 3 | `AddNationsModal` | `1164977920` | `6482d141964cd314c884595cf7aec8a5` | NationScreen (inferred) | no | `nation` | SWEEP | - |
| 4 | `AddOnLoadBrowser` | `136385024` | `9257d99702212e74d94996d98d379173` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 5 | `AddOnSaveBrowser` | `3273395712` | `70c636b0d01495e4681b1713e52e0bcc` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 6 | `AddRemoveLeaguesCard` | `3902243840` | `68afe790c4325ff4ca058d1fb7c177e7` | CompetitionScreen (inferred) | no | `competition` | SKIP | action-like (delete) |
| 7 | `AddRemoveLeaguesGameplayCard` | `716834816` | `ee5fc0b2ab5c4e940a8a7579d4f79a34` | CompetitionScreen (inferred) | no | `competition` | SKIP | action-like (delete) |
| 8 | `AddShortcutDialog` | `1870181632` | `15b22e4a17c588e4aa4b5beb87d49b09` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 9 | `AdvancedGame` | `3880693760` | `18ee296d6857b6b459a1fcb113b621d5` | - | no | `none` | SWEEP | - |
| 10 | `AdvancedSettingsCard` | `2903018496` | `524b855441b16fd4da87920458371d17` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 11 | `AgentFeedbackCard` | `935132672` | `59e717541fcf65944bc3d5db1a87fa2c` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 12 | `AgentReport` | `517345792` | `22ae184e137b6d7418e2350e29e14326` | - | no | `none` | SWEEP | - |
| 13 | `AgentReportOpinionsCard` | `283554304` | `a54c9a5c769974a4aae939d5ec79483a` | - | no | `none` | SWEEP | - |
| 14 | `AnalysisStaffCard` | `3592903680` | `7bab4b19bcd5c5144882686a1ccdd278` | StaffProfile / ClubStaff (inferred) | no | `staff` | SWEEP | - |
| 15 | `ArrangeFriendlyCard` | `3177615872` | `78a354d56ca929843bf55c2bdb4ec63e` | - | no | `none` | SWEEP | - |
| 16 | `AveragePositionsCard` | `481768448` | `b7ddb0639007ddf48b48488d5cdf5139` | - | no | `none` | SWEEP | - |
| 17 | `AwardNews` | `1738627840` | `565abc662d912c24599316f635f4f560` | PortalScreen (inferred) | no | `competition` | SWEEP | - |
| 18 | `BannedPlayersDialog` | `1089463557` | `04ca7806d4883894db4f1e46d5cbc966` | PlayerReport (inferred) | no | `none` | SKIP | action-like (dialog/modal) |
| 19 | `BestXICard` | `1447766784` | `5ae0022b8ce94d14cbfa717447ed678d` | RecruitmentSubtabs > Planner (Club) | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 20 | `BlankNewsPanelCard` | `1655664896` | `5c1cb0d57210e4c06916bda8856c5da6` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 21 | `BlockedPlayersDialog` | `1089463556` | `106360138af831e458f1e9c20f7f6e75` | PlayerReport (inferred) | no | `none` | SKIP | action-like (dialog/modal) |
| 22 | `BlockPlayerDialog` | `1089463555` | `d0a1137960343ff40954c178eb4a318d` | PlayerReport (inferred) | no | `none` | SKIP | action-like (dialog/modal) |
| 23 | `BoardMeetingDynamicCard` | `2701414400` | `6e1423b1bf6be394f94a8b4a21cc6348` | PrivateMeetingSubtabs | yes (PrivateMeetingSubtabs) | `club` | SKIP | action-like (meeting) |
| 24 | `BookmarksFloatingBlock` | `2018988099` | `46682806c2d6925498799468dfdfe725` | - | no | `none` | SWEEP | - |
| 25 | `BudgetAdjustmentDialog` | `1641593600` | `152f61c74d0f5e445a3c7390ef71d7b8` | ClubFinancesCard (inferred) | no | `none` | SKIP | action-like (dialog/modal) |
| 26 | `BuyinProgressExpandedTable` | `4269180416` | `d7f891f0c786b0947b2a7eda2b5e6f97` | - | no | `none` | SWEEP | - |
| 27 | `CalendarTool` | `1208069888` | `373351a1f7249424eb22205fc799d1b9` | PortalSubtabs | yes (PortalSubtabs) | `none` | SWEEP | - |
| 28 | `CalendarToolFixturesTab` | `837367296` | `cc93f9746a2f0204d8d5a7bcb3fb316f` | PortalSubtabs > Calendar | yes (PortalSubtabs) | `club` | SWEEP | - |
| 29 | `CalendarToolTrainingTab` | `1689642752` | `9925aa51dd9e78f438d92dc65b26d9cc` | PortalSubtabs > Calendar | yes (PortalSubtabs) | `club` | SWEEP | - |
| 30 | `CareerStatsCard` | `1252626688` | `8f1483f0f4303f242aab1cbda0835b34` | - | no | `none` | SWEEP | - |
| 31 | `CareerStatsDetailsCard` | `3499538944` | `e73c72043bd87574db37c6deb4d8ed3f` | - | no | `none` | SWEEP | - |
| 32 | `CareerStatsInMatchCard` | `1284579557` | `fd3ca97c96f347379f01c601d6f17438` | MatchScene 206aed28 (inferred) | no | `match` | SWEEP | - |
| 33 | `ChangePrimaryTrainedTacticFloatingBlock` | `1145131330` | `731e7e6cc0c4bc749b0b8fa4f0189f01` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 34 | `ChooseFolder` | `2024237312` | `7dc4c2b42eeb9b84c8b22eb26d96c030` | - | no | `none` | SWEEP | - |
| 35 | `ChoosePicture` | `563232768` | `ef17ee892ddcb8b4aa9403116e8c5c55` | - | no | `none` | SWEEP | - |
| 36 | `ClubAffiliatesCard` | `3709978112` | `08c2d1212edd2e4479a4e725a4d6bc85` | ClubSubtabs > Club Profile | yes (ClubSubtabs) | `club` | SWEEP | - |
| 37 | `ClubAffiliatesInfoModal` | `1414170880` | `bfd9862741eb21e4bb03dad8fbad705d` | ClubProfileCard (inferred) | no | `club` | SWEEP | - |
| 38 | `ClubAllStaffTool` | `1204137728` | `9ba550b513bf5144da547e7d87df80da` | NationSubtabs | yes (ClubSubtabs, NationSubtabs) | `club` | SWEEP | - |
| 39 | `ClubBoardCard` | `3313366528` | `faf77e4c3bf09ef4c8312e637c0018a8` | ClubSubtabs > Club Vision | yes (ClubSubtabs) | `club` | SWEEP | - |
| 40 | `ClubBudgetAdjustmentDialog` | `1161147136` | `c16a10db7d53a244c8862e289a5dc7ca` | ClubProfileCard (inferred) | no | `club` | SKIP | action-like (dialog/modal) |
| 41 | `ClubCoefficientsCard` | `3650983936` | `27337d970bd58e74ab927ecd2d9bd37a` | ClubProfileCard (inferred) | no | `club` | SWEEP | - |
| 42 | `ClubFacilitiesCard` | `1261674240` | `6ac245609970052488a498460d16d4f7` | ClubSubtabs > Club Profile | yes (ClubSubtabs) | `club` | SWEEP | - |
| 43 | `ClubFinancesCard` | `5585921` | `bfe8536ad46ef054cb5682ca44d91b0c` | ClubSubtabs | yes (ClubSubtabs) | `club` | SWEEP | - |
| 44 | `ClubFinancesSummaryCard` | `1036018688` | `169ca4bba6207da4bbb716d40c5533ee` | ClubSubtabs > Finances | yes (ClubSubtabs) | `club` | SWEEP | - |
| 45 | `ClubHistoryBestXICard` | `1836008022` | `548f5c9404388b547aa8032670de41d6` | ClubSubtabs > Club History | yes (ClubSubtabs) | `club` | SWEEP | - |
| 46 | `ClubHistoryCard` | `356773888` | `27c647efaf54667489a0bbd72e1677aa` | NationSubtabs | yes (ClubSubtabs, NationSubtabs) | `club` | SWEEP | - |
| 47 | `ClubHistoryHonoursCard` | `3755238400` | `0b247eb2c2afd93438be01e9923541e1` | NationSubtabs > History | yes (NationSubtabs) | `club` | SWEEP | - |
| 48 | `ClubHistoryLandmarksCard` | `2635223808` | `463b5915ad91a6f4ca98299d10654e86` | NationSubtabs > History | yes (NationSubtabs) | `club` | SWEEP | - |
| 49 | `ClubHistoryRecordsCard` | `2658229504` | `17cc0f45b28370041ab8add7270f1793` | NationSubtabs > History | yes (NationSubtabs) | `club` | SWEEP | - |
| 50 | `ClubInfoCard` | `2423941888` | `232d3c973cc917c4a88556e2d3463397` | ClubSubtabs > Club Profile | yes (ClubSubtabs) | `club` | SWEEP | - |
| 51 | `ClubNewsPanelCard` | `1626281728` | `1d17355612ce22446942932b6cd9c4f0` | ClubProfileCard (inferred) | no | `club` | SWEEP | - |
| 52 | `ClubPlayingTimesUpcomingSeasonCard` | `2630355200` | `e496def096de9594c9529f9b665c3e61` | ClubProfileCard (inferred) | no | `club` | SWEEP | - |
| 53 | `ClubProfileCard` | `3051211776` | `9d324a9fbee18304cb7dbac45ecc0ee9` | ClubSubtabs | yes (ClubSubtabs) | `club` | SWEEP | - |
| 54 | `ClubProfileInMatchCard` | `1731502336` | `70afd3ab18d9fed479f22a064d99f893` | ClubProfileCard (inferred) | no | `match` | SWEEP | - |
| 55 | `ClubScreen` | `3706171392` | `92399575743a8cb4885207bb0c24e75e` | ClubSubtabs | yes (ClubSubtabs) | `club` | SWEEP | - |
| 56 | `ClubSite` | `3146487296` | `0138dc731d8bd504d972f7a3168ce643` | ClubProfileCard (inferred) | no | `club` | SWEEP | - |
| 57 | `ClubStatsCard` | `2453327104` | `4cafec025b2c8b248a446a262333cedb` | ClubSubtabs > Club Profile | yes (ClubSubtabs) | `club` | SWEEP | - |
| 58 | `ClubSupportersCard` | `536859648` | `0bc05f9601b07db468b6ec7078a417db` | ClubSubtabs | yes (ClubSubtabs) | `club` | SWEEP | - |
| 59 | `ClubVisionCard` | `2362315008` | `eeeab88fa446f5147a744eefc51bf031` | ClubSubtabs | yes (ClubSubtabs) | `club` | SWEEP | - |
| 60 | `ClubVisionNegotiationCard` | `2599338752` | `0d1ba99975dd33042a3e17570a8bf1c2` | ClubProfileCard (inferred) | no | `club` | SKIP | action-like (negotiate) |
| 61 | `CoachingQualificationsCard` | `1439250688` | `08f13eb192751304696bf27154289e2d` | - | no | `none` | SWEEP | - |
| 62 | `CoachReportCard` | `807346176` | `1eac020a476e25b41aeb228f712d9695` | - | no | `staff` | SWEEP | - |
| 63 | `CollectiveWinBonusCard` | `4294602752` | `0867a86e474e7404d975f2a0ad339a79` | - | no | `none` | SWEEP | - |
| 64 | `ColourPickerDialog` | `422704712` | `704d4222b731b5442abfdc7dd3a297b5` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 65 | `CommercialSummaryCard` | `2397293312` | `6bbbce50c56880044b30056ef6701e70` | - | no | `none` | SWEEP | - |
| 66 | `CompetitionAboutPastWinnersCard` | `1950781696` | `0bb18e07a01f27e40b87c71d627917ad` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 67 | `CompetitionAboutRankingsCard` | `754174976` | `872c37deaaed80749a8616642a47ec3e` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 68 | `CompetitionAboutRecordsCard` | `2548005632` | `89a69714acbe1e940a9c421d89ed9134` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 69 | `CompetitionEstimatedTradeValuesCard` | `556005888` | `e1392e6c34e34b24b827963a5f1b91f6` | RecruitmentSubtabs > Transfers | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 70 | `CompetitionFixturesTool` | `4035196416` | `eeef0aaeed0e56a489fad1bd3e80849b` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 71 | `CompetitionInjuryListCard` | `3924833280` | `2d685e8689a020e4c9f7c4391e49f2a6` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 72 | `CompetitionInMatchCard` | `1957830912` | `5e73d66f61037a54eb86b679fdecfcda` | CompetitionScreen (inferred) | no | `match` | SWEEP | - |
| 73 | `CompetitionNewsPanelCard` | `3505729536` | `58401cb8403cb4d418f342b86d3ce1d4` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 74 | `CompetitionQualificationPlacesCard` | `1400146688` | `28df1e67964c510469a50d00f7d8fef4` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 75 | `CompetitionSeasonPreviewCard` | `2842938368` | `33cb544af48facf4786ff77b194640c5` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 76 | `CompetitionSite` | `420575744` | `851a9406c4fc6964c9db74baa71407b7` | PortalSubtabs > Competitions | yes (PortalSubtabs) | `competition` | SWEEP | - |
| 77 | `CompetitionSiteAboutAveragePointsCard` | `4016475136` | `f1102c5fbd5da124cbe1d575524b9ce4` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 78 | `CompetitionSiteAboutAwardWinnersBestTeamTableCard` | `1123399936` | `7cfa23ea3366a0c49a21410838533368` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 79 | `CompetitionSiteAboutAwardWinnersCard` | `1280160512` | `3753b600c679e4e4e90da82648a9fb29` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 80 | `CompetitionSiteAboutAwardWinnersDetailsCard` | `3972388864` | `780a4088f2248df4aa5949fca05664f5` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 81 | `CompetitionSiteAboutDraftHistoryCard` | `2134809344` | `0d50a882a2156174ebe13a0719182ccc` | RecruitmentSubtabs > Transfers | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 82 | `CompetitionSiteClubsCard` | `1401723136` | `69c1e6bb4e3d8c94a92e087fbe532475` | ClubProfileCard (inferred) | no | `competition` | SWEEP | - |
| 83 | `CompetitionSiteInsAndOutsTransfersCard` | `1183746816` | `9f28e068ad9fc8144b9995d3ead2eb77` | RecruitmentScreen (inferred) | no | `competition` | SWEEP | - |
| 84 | `CompetitionSiteManagerMovementsCard` | `1020894720` | `51eafd46f92c8d54c90cbf3bb1ee87c7` | StaffProfile / ClubStaff (inferred) | no | `competition` | SWEEP | - |
| 85 | `CompetitionSitePlayerStatsCard` | `1332753152` | `632c04f0ebd78a745a0bfd4ae1a288ac` | PlayerReport (inferred) | no | `competition` | SWEEP | - |
| 86 | `CompetitionSitePlayerStatsDetailsCard` | `3136769536` | `6583f361b834b144cb7eaff2b12b58df` | PlayerReport (inferred) | no | `competition` | SWEEP | - |
| 87 | `CompetitionSiteSquadRewardsCard` | `2659639552` | `73ca8d569263556418c378413951befb` | SquadScreen (inferred) | no | `competition` | SWEEP | - |
| 88 | `CompetitionSiteTeamStatsCard` | `1783263488` | `f31ea96e0821b3e42be5653d94ddb6bd` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 89 | `CompetitionSiteTeamStatsDetailsCard` | `2618234112` | `890a22237b0c5234ab0bfb211f29781a` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 90 | `CompetitionSiteTransferRumoursCard` | `4112342016` | `450bc0bd780107a429fa3aa28ba89a20` | RecruitmentScreen (inferred) | no | `competition` | SWEEP | - |
| 91 | `CompetitionsNationsListCard` | `1038556160` | `88a4d681b69f46540b3ec6afcce40970` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 92 | `CompetitionsOverviewTool` | `3574631936` | `ed5ea2b61dbc27843a5bdae84aefc91f` | PortalSubtabs | yes (PortalSubtabs) | `none` | SWEEP | - |
| 93 | `CompetitionsStatsSuspensionsCard` | `3448214016` | `c6bd53b160baac24e8bf3b227e043d1d` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 94 | `CompetitionStagesCard` | `3954349056` | `c705e9f71253e1c4a8e1259ced17f11a` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 95 | `CompetitionStatsInjuryTableCard` | `3921705472` | `1479155b6f97e5e49be5381322489837` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 96 | `CompetitionStructureCard` | `2858258432` | `a03bbdf2c7c064c4aafcf4ff6ddfefd0` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 97 | `CompetitionTransfersDraftTool` | `1460509952` | `cadbd6bf239a8fe44904a88a002e107b` | RecruitmentScreen (inferred) | no | `competition` | SWEEP | - |
| 98 | `CompetitionWaiverListTool` | `2479473920` | `00af432166161374eaa49bd6cad56f8b` | RecruitmentSubtabs > Transfers | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 99 | `ContentDownloadingDialog` | `3706575872` | `ea2719830717e6c44b105c3b06f8ffc3` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 100 | `ContentUpdateDialog` | `2378963200` | `1b4fed97303cc0f4b9d2c41090cbeea9` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 101 | `ContinentAwardWinnersCard` | `1687125760` | `0ba10f4ba7ec94c4fb1b840c84edf64c` | - | no | `competition` | SWEEP | - |
| 102 | `ContinentCompetitionsCard` | `1792075520` | `4e4129d243ed45848a640dfc9f078708` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 103 | `ContinentDetailsModal` | `3450150912` | `f4f06251469fdd740a62438cccb01208` | - | no | `nation` | SWEEP | - |
| 104 | `ContinentSite` | `3576095232` | `d40fa273084b496438c79ffa13dd76a4` | - | no | `nation` | SWEEP | - |
| 105 | `ContinentSiteClubsListCard` | `1446702848` | `9ea50ecc1da681b42938fe4bcc66ee22` | ClubProfileCard (inferred) | no | `nation` | SWEEP | - |
| 106 | `ContinentSiteNationAgreementsCard` | `4924928` | `9524461503a82ed459b0f19aedc7edb8` | NationScreen (inferred) | no | `nation` | SWEEP | - |
| 107 | `ContinentSiteTransfersCard` | `172618240` | `146a870e59cbb284d924f92fb8eed247` | RecruitmentScreen (inferred) | no | `nation` | SWEEP | - |
| 108 | `ContinueFlowModeCard` | `3547574784` | `08bc3f7e756bb754093ff74432cbb4f9` | - | no | `none` | SWEEP | - |
| 109 | `ContractAddOnActivatedNewsCard` | `2834501632` | `57cf1c1017d59c64a93a9c05760b36e9` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 110 | `ContractBreakdownTool` | `1720705792` | `0914c038ce03cd846b289bfe316499e4` | - | no | `none` | SWEEP | - |
| 111 | `ContractDetailsMLSWindow` | `2544914176` | `63a4cd763cd637b49ace792a824666f6` | - | no | `none` | SWEEP | - |
| 112 | `ContractExpiresNewsCard` | `2244376320` | `01270705d79f56543984bd8dcd28688c` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 113 | `ContractNegotiationTool` | `4026852864` | `1a1c7de8f627ae14c8f8442b59af0d8b` | - | no | `none` | SKIP | action-like (negotiate) |
| 114 | `ControllerIntroduction` | `1390397696` | `3ffbb96513c9dde458ab07d30c5066e5` | - | no | `none` | SWEEP | - |
| 115 | `ControllerMapCard` | `2261587200` | `7ecd7fc57fe185842937b10391d3fc16` | - | no | `none` | SWEEP | - |
| 116 | `ControllerStateChanged` | `829241856` | `faaa996b6c86f46d6bc8690d61f0aff3` | - | no | `none` | SWEEP | - |
| 117 | `ControlPanelAdviceFloatingBlock` | `2975458816` | `0f89a906ad145a04ca9e70c7b7f1eacd` | - | no | `none` | SWEEP | - |
| 118 | `ControlPanelResponsibilitesFloatingBlock` | `4064207360` | `677580e951938da4398bddb58d8fff48` | - | no | `none` | SWEEP | - |
| 119 | `ControlPanelScoutingRangeFloatingBlock` | `1404939008` | `e3e7271b0f1e20040beb2e5d06743e6e` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 120 | `ControlPanelTrainingPerformancesFloatingBlock` | `471778816` | `e5d1e14f1a7af0f44831f4ea6b4ad5d9` | TrainingScreen (inferred) | no | `club` | SWEEP | - |
| 121 | `CreateEditRecruitmentFocusTool` | `4263412736` | `8d5b0f2490894f94b8ef3cd452ea440e` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 122 | `CreateNewTacticIPFormationCard` | `239054848` | `e09c0881d7681fd46a9d0c9d954ccacc` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 123 | `CreateNewTacticOOPFormationCard` | `1279615744` | `25d4090ebaab24b4abfcfc765444580f` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 124 | `CreateNewTacticTacticalStyleCard` | `30557696` | `3bc4c27e4374f0b48aa0eba2c9c3ccab` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 125 | `CreateShortlistDialog` | `1156730624` | `9086b2f9e10f13049ac3b6d9d29dba4c` | RecruitmentScreen (inferred) | no | `club` | SKIP | action-like (dialog/modal) |
| 126 | `CreateTrainingScheduleTool` | `1744980224` | `01b00aefea438a944a31b5fb69bbc94c` | TrainingScreen (inferred) | no | `club` | SWEEP | - |
| 127 | `CreateTransferTargetsGroupDialog` | `2552944896` | `d242eb1950c3d8841903fd0809d7aa7f` | RecruitmentScreen (inferred) | no | `club` | SKIP | action-like (dialog/modal) |
| 128 | `CreditsCard` | `4218205184` | `48cae0eabd94bfe49aebb8ce504061be` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 129 | `CreditsFullscreenCard` | `3961458176` | `69d9368c67c7e644ebfebce7d576b1d0` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 130 | `CustomPortalClubSeasonAwardsCard` | `816332288` | `b183fa19ad30a684ea02bc0a43ac77f3` | ClubProfileCard (inferred) | no | `competition` | SWEEP | - |
| 131 | `CustomPortalCodeOfConductCard` | `3499737088` | `74718cdc209d95b43a5b17611f3b930e` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 132 | `CustomPortalContractAwardCompetitionBonusActivatedCard` | `2791892992` | `0bfcb5ad49d478b41883f0323d51e892` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 133 | `CustomPortalContractCompetitionBonusActivatedCard` | `4066928640` | `dcf7bb7168d7ec34aa14f51d671c26d0` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 134 | `CustomPortalFutureTransfersCancellationNeededCard` | `592340480` | `3cacf0026fe96d64f8d08ae98ebd8fc3` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 135 | `CustomPortalGroupUnhappinessCard` | `1904951040` | `20a80226b15806e488570861e0f8f9a3` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 136 | `CustomPortalImmediateTransferPopup` | `340883968` | `10bc22d6a5b737b46b8c4a7cc9787f56` | RecruitmentScreen (inferred) | no | `club` | SKIP | action-like (dialog/modal) |
| 137 | `CustomPortalInternationalScoutReportSingleMatch` | `2349348608` | `8867e66f35522064e89c68c211590a16` | RecruitmentScreen (inferred) | no | `nation` | SWEEP | - |
| 138 | `CustomPortalLoanNotableEventsCard` | `171257856` | `f009782f349049e44ba461e8edcb1975` | RecruitmentScreen (inferred) | no | `none` | SWEEP | - |
| 139 | `CustomPortalMinimumFeeReleaseClauseRoundupCard` | `3988242944` | `0d55ab9ef9a24af41956f20f2690e6de` | PortalScreen (inferred) | no | `none` | SKIP | action-like (release) |
| 140 | `CustomPortalMultipleStaffContractDecisionsCard` | `3683617792` | `ff75611517c3f1c4aabae1c8a85b071c` | StaffProfile / ClubStaff (inferred) | no | `staff` | SWEEP | - |
| 141 | `CustomPortalNegotiatePayoffCard` | `1404489472` | `124a14f535a45cd48a7eeb2d67152d26` | PortalScreen (inferred) | no | `none` | SKIP | action-like (negotiate) |
| 142 | `CustomPortalPerformanceAnalystCard` | `1500084480` | `d724edbc87333ff4fbf8f51c62a30b5d` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 143 | `CustomPortalPlayerAndContractOfferInfoCard` | `2249989376` | `eb499986971785340b656d25b46e0e2f` | PlayerReport (inferred) | no | `none` | SKIP | action-like (offer) |
| 144 | `CustomPortalPlayerInterestExpectationsCard` | `1352196864` | `1decf225f4b290f439ef10a7a2962aa0` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 145 | `CustomPortalPlayerInterestTransferExpectationsCard` | `396781568` | `6b2ed9ba598fefc46a93253fe449a31e` | PlayerReport (inferred) | no | `club` | SWEEP | - |
| 146 | `CustomPortalPlayerLoanBackOfferInfoCard` | `1202966784` | `2a3766e7d3063694e8f847bbe9d5ddb9` | PlayerReport (inferred) | no | `none` | SKIP | action-like (offer) |
| 147 | `CustomPortalPlayersRemovedFromListCard` | `3432695808` | `362a2357559808740bd4a24ab65cfb3a` | PlayerReport (inferred) | no | `none` | SKIP | action-like (delete) |
| 148 | `CustomPortalPlayerTransferOfferContractOfferInfoCard` | `3231088128` | `78ebe9716d0943d4985d8fcf755c0386` | PlayerReport (inferred) | no | `player` | SKIP | action-like (offer) |
| 149 | `CustomPortalPlayerTransferOfferInfoCard` | `2751356416` | `abe7286907bc97d42a7ff7423a77b5da` | PlayerReport (inferred) | no | `player` | SKIP | action-like (offer) |
| 150 | `CustomPortalPostMatchFindingsCard` | `110151168` | `5436f2f335fc2f841b90abdda5097e18` | MatchScene 206aed28 (inferred) | no | `match` | SWEEP | - |
| 151 | `CustomPortalPreMatchAnalysisCard` | `541807104` | `d99a9339f0015c7469f31b3f02344453` | MatchScene 206aed28 (inferred) | no | `match` | SWEEP | - |
| 152 | `CustomPortalScoutingCompetitionCalendarNewsCard` | `2522456320` | `cb8b8b4fae56d414a8d393978b9a6e37` | RecruitmentScreen (inferred) | no | `competition` | SWEEP | - |
| 153 | `CustomPortalScoutingFocusSuggestionCard` | `2542196480` | `137af37d974e9f4428a17beae121d7ed` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 154 | `CustomPortalScoutingFocusUpdateCard` | `1834501888` | `4ea6a1cba4ca1314d898aa87f6efbe9e` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 155 | `CustomPortalScoutReportSingleMatch` | `1925379328` | `2a47802f3c232f54eaf1355b8c3bce1b` | RecruitmentScreen (inferred) | no | `none` | SWEEP | - |
| 156 | `CustomPortalTeamConfidenceCard` | `98510336` | `987dd7bb24a9f7047a2d7c3ee7e125fe` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 157 | `CustomPortalTrainingPreviewCard` | `831092736` | `9126ab02e45695441ab46d3d56a7d36e` | TrainingScreen (inferred) | no | `club` | SWEEP | - |
| 158 | `CustomPortalTrainingReviewCard` | `3393140224` | `d3e533192e2d6be4a90a422073c4c4ce` | TrainingScreen (inferred) | no | `club` | SWEEP | - |
| 159 | `CustomPortalTransferBlockedDueToStaffLimitsCard` | `495058944` | `c406505ff430bd44cb54a406bb92b26f` | StaffProfile / ClubStaff (inferred) | no | `staff` | SWEEP | - |
| 160 | `CustomPortalTransferCompletedCard` | `508081152` | `c60d5b85f4283534f990b0e916233fa6` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 161 | `CustomPortalUpcomingMatchExpectationsCard` | `311328256` | `4aa5640837899b246936118be2af217c` | MatchScene 206aed28 (inferred) | no | `none` | SWEEP | - |
| 162 | `CustomPortalWelcomeToTheClubCard` | `484281344` | `b7c8312bf31f7244085c98d32e7eee38` | ClubProfileCard (inferred) | no | `club` | SWEEP | - |
| 163 | `Data Hub` | `2384599296` | `18d422cf9dec91e4cbacb588c83d7a48` | TacticsSubtabs | yes (TacticsSubtabs) | `club` | SWEEP | - |
| 164 | `DatabaseSelectionCard` | `3569343488` | `458874fa5bd71314289351ecda4141e3` | - | no | `none` | SWEEP | - |
| 165 | `DataLanguagePreferences` | `485785600` | `6a0ac92e9ba419f4b98b04c95ae3fbc6` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 166 | `DeleteTransferTargetsGroupConfirmDialog` | `2217737984` | `4e37c138b58dfa345a2fda2e037874e6` | RecruitmentScreen (inferred) | no | `club` | SKIP | action-like (confirm) |
| 167 | `DisciplineBansExpandedTableCard` | `3474128384` | `bd53ea316aadfc94c90840d1e96a22df` | - | no | `none` | SWEEP | - |
| 168 | `DisciplinePotentialBansExpandedTableCard` | `3059343872` | `c1916562191981348a59e48cdbcb3d62` | - | no | `none` | SWEEP | - |
| 169 | `DisciplineTool` | `451121664` | `1d20cdf2399f034488de49b4c6762090` | SquadSubtabs > First Team | yes (SquadSubtabs) | `club` | SWEEP | - |
| 170 | `DownloadCard` | `734691328` | `f2b42513e55ae4644b15305226671a87` | - | no | `none` | SWEEP | - |
| 171 | `DraftAllocationsCard` | `427107840` | `1cf3f138509b64d40b66f86a4399987f` | RecruitmentSubtabs > Transfers | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 172 | `DynamicsBespokeInductionStartCards` | `695269376` | `2ae3d8e977ca569448831e3f1f32da99` | - | no | `club` | SWEEP | - |
| 173 | `DynamicsHierarchyExpandedTable` | `1816070400` | `0687eb936873ee44f8482d25cd946d18` | - | no | `club` | SWEEP | - |
| 174 | `DynamicsIntroductionDynamicCard` | `2160189696` | `dcdc360c544e740498a9bf1aee9fc6e8` | - | no | `club` | SWEEP | - |
| 175 | `DynamicsManagerPrincipleInfo` | `2955468800` | `bb1e35a75e9978140bcd1d8028bdcd1e` | StaffProfile / ClubStaff (inferred) | no | `club` | SWEEP | - |
| 176 | `DynamicsManagerPrinciplesCard` | `1804289383` | `4b85dc7467a410242b868e120314a4df` | PortalSubtabs > Career | yes (PortalSubtabs) | `club` | SWEEP | - |
| 177 | `DynamicsSquadMindsetCard` | `2469308860` | `568d3c5be16a08049b0714c12879483f` | SquadSubtabs > Dynamic FMC | yes (SquadSubtabs) | `club` | SWEEP | - |
| 178 | `DynamicsTeamHierarchyCard` | `1681692777` | `abbcd7845f6ef5242bbfd182d2a11bf4` | - | no | `club` | SWEEP | - |
| 179 | `EditManagerPasswordDialog` | `3593182720` | `062ad7c5e64c496468303cea97d034ed` | StaffProfile / ClubStaff (inferred) | no | `none` | SKIP | action-like (dialog/modal) |
| 180 | `EndGameCard` | `2517540608` | `5a47f05cff955354a9a7380fb47a9e3c` | - | no | `none` | SWEEP | - |
| 181 | `EndOfDemoDialog` | `128592384` | `cc7e1093d501d67468041e3cc54289ba` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 182 | `ExternalNewsDynamicCard` | `3242678272` | `ac9c61958b043f4469837d2e1a0b3c3c` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 183 | `FavouredPersonnelCard` | `3538634752` | `91e25ae46a0405b4487a919d6a83a567` | - | no | `none` | SWEEP | - |
| 184 | `FeedbackCard` | `2079575296` | `06657ad388e5cc142aeb8a19707845ad` | NationSubtabs | yes (NationSubtabs) | `club` | SKIP | action-like (dialog/modal) |
| 185 | `FFPCard` | `1008705024` | `e9bd5d767058bef41872744b4ee925ed` | ClubSubtabs > Finances | yes (ClubSubtabs) | `club` | SWEEP | - |
| 186 | `FinancesDebtsAndLoansCard` | `1561592576` | `d8cf47faf7a0c7b47a27448402f3dd4f` | ClubSubtabs > Finances | yes (ClubSubtabs) | `club` | SWEEP | - |
| 187 | `FinancesExpenditureCard` | `3643682816` | `81dda3d073c0df4449d5d348caf4e2dc` | ClubSubtabs > Finances | yes (ClubSubtabs) | `club` | SWEEP | - |
| 188 | `FinancesIncomeCard` | `1025498598` | `abc847af1ae03a5468a4023cb2bd3881` | ClubSubtabs > Finances | yes (ClubSubtabs) | `club` | SWEEP | - |
| 189 | `FinancesLeagueSpecificCard` | `2623035648` | `f5cdd6202621df34392129863fb4ec76` | ClubSubtabs > Finances | yes (ClubSubtabs) | `club` | SWEEP | - |
| 190 | `FinanceSponsorshipsIncomeCard` | `1465386240` | `add9f9fcf9d3e1d4189f4e417425dd6b` | ClubSubtabs > Finances | yes (ClubSubtabs) | `club` | SWEEP | - |
| 191 | `FinancesProjectionsCard` | `1718185728` | `18e6d32667020874295117253b0e8a4a` | ClubSubtabs > Finances | yes (ClubSubtabs) | `club` | SWEEP | - |
| 192 | `FinancesWagesCard` | `1837234432` | `8e59ddbaf56c6eb4c8b117dfe2f92d1d` | ClubSubtabs > Finances | yes (ClubSubtabs) | `club` | SWEEP | - |
| 193 | `FirstContactZoneMapCard` | `896172235` | `11e36c5bb36917145951ecbeef81b613` | - | no | `none` | SWEEP | - |
| 194 | `FixtureInfoDialog` | `4108977664` | `1fc54823c5bb26e44b7a992e23e2ccad` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 195 | `FixturesAIClubTool` | `314785792` | `bf02c4f9c08fa3f458d42f8f5251a633` | ClubProfileCard (inferred) | no | `club` | SWEEP | - |
| 196 | `FixturesInternationalManagerShouldWatchCard` | `2383462656` | `6161f097dcb533845aca4a46caa0a04b` | StaffProfile / ClubStaff (inferred) | no | `nation` | SWEEP | - |
| 197 | `FMCDynamicsBespokeInductionStartCards` | `1808617728` | `c868f6f819d4f2248b0ce332600e0552` | - | no | `club` | SWEEP | - |
| 198 | `FMCTrainingBespokeInductionStartCards` | `2364793600` | `4f6555920a4e9954fbf8928e0e40f361` | TrainingScreen (inferred) | no | `club` | SWEEP | - |
| 199 | `FMFCForgottenPasswordCard` | `2316302592` | `d40dfe2ee46a893449c77b48be4f8215` | - | no | `none` | SWEEP | - |
| 200 | `FMFCJoinSquadCard` | `2280283904` | `5a252a94463145b4c894571e7f02a052` | SquadScreen (inferred) | no | `club` | SWEEP | - |
| 201 | `FMFCSignInCard` | `1306700032` | `3c971bc30f9b88e4a930689afb9cbaab` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 202 | `FMFCSignOutCard` | `317962240` | `e8dfa6b63b466564c9e3ec61940ced6e` | - | no | `none` | SWEEP | - |
| 203 | `FMFCSignUpCard` | `2302439168` | `6970bcbc7685d114096827c2516a2681` | - | no | `none` | SWEEP | - |
| 204 | `FMMenu` | `3147468288` | `7a50659a7e6a57e4b92d1652e3317517` | - | no | `none` | SWEEP | - |
| 205 | `FMMenuCard` | `579748864` | `f98740a00f6922b4d90906588bbce06c` | - | no | `none` | SWEEP | - |
| 206 | `FMMenuScreen` | `1031002624` | `79ef7ecc7fb7b934fba85bfdc2a47ff7` | - | no | `none` | SWEEP | - |
| 207 | `FormationCard` | `767847424` | `e776702f1b74ecb4c9c7102c7ee8831f` | - | no | `none` | SWEEP | - |
| 208 | `FormationEditCard` | `1928824064` | `7e8ab97231e6ffc4184deb4897b50f87` | - | no | `none` | SWEEP | - |
| 209 | `ForwardedNewsCard` | `2135502080` | `d659c048d9c94d246859cc3994208790` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 210 | `FullScreenTeamSelection` | `907004928` | `549f25385ddde9844a7e265cbfa9197f` | PreMatchTacticsSubtabs | yes (PreMatchTacticsSubtabs) | `match` | SWEEP | - |
| 211 | `GameCreationAdvancedSetupChooseTeamScreen` | `3702034432` | `c018cf9c2a02a7e448703f2f0f352ca0` | - | no | `none` | SWEEP | - |
| 212 | `GameCreationAdvancedSetupScreen` | `2774376960` | `bf9ff2261a2ee4f449b246536cfbfaf2` | - | no | `none` | SWEEP | - |
| 213 | `GameCreationAdvancedSetupTeamInfoScreen` | `917668352` | `1f0ad82fa9551184da09451b417ae5c1` | - | no | `none` | SWEEP | - |
| 214 | `GameCreationBackground` | `1687200000` | `7b4654053c40bc14bb42a702845fd6fb` | - | no | `none` | SWEEP | - |
| 215 | `GameCreationCloseConfirmWindow` | `1927302400` | `30933609e1e26114e8217c1281814a18` | - | no | `none` | SKIP | action-like (confirm) |
| 216 | `GameCreationClubSelectionCard` | `1203284224` | `986fdd35994107547951e35806655ab8` | ClubProfileCard (inferred) | no | `club` | SWEEP | - |
| 217 | `GameCreationCustomLeagueSetup` | `1181790976` | `c0521ba6b7c67e3498fcab5ca085d201` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 218 | `GameCreationDeleteManagerWindow` | `3924557312` | `e838e2812551935418a0ff7f57923f62` | StaffProfile / ClubStaff (inferred) | no | `none` | SKIP | action-like (delete) |
| 219 | `GameCreationGameSummaryScreen` | `2033604864` | `ccb253285a1d209498cf2443ce193660` | - | no | `none` | SWEEP | - |
| 220 | `GameCreationLoadDataBaseDialogScreen` | `3647651840` | `868cfd7a3bf087e429ced4f7cedadadf` | - | no | `none` | SWEEP | - |
| 221 | `GameCreationLoadingScreen` | `3576626688` | `a4d36a6547f697f468ff4f22bc5283fd` | - | no | `none` | SWEEP | - |
| 222 | `GameCreationManagerSelectionScreen` | `242156544` | `472506063b78f4e4b918ad38996c7eb3` | StaffProfile / ClubStaff (inferred) | no | `none` | SWEEP | - |
| 223 | `GameCreationQuickStart` | `1528967424` | `de12218902b3acf4fa27e76b1cb0117f` | - | no | `none` | SWEEP | - |
| 224 | `GameCreationQuickStartWorldCup` | `1528967425` | `ae2b6d2deca8dcc4f90069dae6cb25c1` | CompetitionScreen (inferred) | no | `none` | SWEEP | - |
| 225 | `GameCreationStartJourneyScreen` | `2951966208` | `eb6d48ac279cfb44faf45855b4ec891f` | - | no | `none` | SWEEP | - |
| 226 | `GameWorldBackground` | `1318413056` | `66d5afa508cd9a942a521cdb0189ae77` | - | no | `none` | SWEEP | - |
| 227 | `GenericConversationValueDialog` | `4131401216` | `1f81b7604b8289e4183a1c8a80a0bae1` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 228 | `GenericDynamicCard` | `686100480` | `a5d0fc6562121964d94cbd0d024bb5e2` | - | no | `none` | SWEEP | - |
| 229 | `GlobalSearchCard` | `1636233472` | `14f9276410b237a4e86d9fe9982ed05e` | - | no | `none` | SWEEP | - |
| 230 | `GlobalSearchFullResultsCard` | `387964928` | `a7a6ba6081840a143a76cb5a97fd8eba` | - | no | `none` | SWEEP | - |
| 231 | `GoOnHolidayCard` | `135301632` | `7ee51df42b0a89646a12ba40c2446ee5` | PortalSubtabs > Calendar | yes (PortalSubtabs) | `none` | SKIP | action-like (holiday) |
| 232 | `GoOnHolidayFloatingBlock` | `3771398656` | `556e00163ab34794dbe1c6854b99f77f` | - | no | `none` | SKIP | action-like (holiday) |
| 233 | `HallOfFameCard` | `3614452736` | `c09c1c201430c52499096b79f466cb7e` | - | no | `none` | SWEEP | - |
| 234 | `HallOfFameDetailsTableCard` | `2526144256` | `b829a41627680e241bde96b328954903` | - | no | `none` | SWEEP | - |
| 235 | `HeatMapsCard` | `2034442351` | `c2a5b0b8b76a30a4e83d77412dd32a0f` | - | no | `none` | SWEEP | - |
| 236 | `HeatMapsMatchCard` | `827611000` | `9ca008fa4a9a80247aa578ee0b74acfe` | MatchScene 206aed28 (inferred) | no | `none` | SWEEP | - |
| 237 | `HireAnIntermediaryCard` | `3151834624` | `0edc68cee0b260c41a2666592330fc5a` | - | no | `none` | SWEEP | - |
| 238 | `HomegrownStatusTool` | `1348612352` | `d6d62b01af5f2eb409ff5af5624f9687` | - | no | `none` | SWEEP | - |
| 239 | `HomeRibbon` | `3744011264` | `7af744fc094d38e4c9cd4cf5b9c29382` | - | no | `none` | SWEEP | - |
| 240 | `HomeRibbonBackButton` | `3458996736` | `f7c1c4e9a6d3781409411caf0d9a775c` | - | no | `none` | SWEEP | - |
| 241 | `IGEClubDetailsCard` | `3812950528` | `6377a7f27d79db44192ab175b495defd` | ClubProfileCard (inferred) | no | `club` | SWEEP | - |
| 242 | `IGEDatabaseSearchDialog` | `436705792` | `0b0f75faaeee43346a99a10d5a1cdac8` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 243 | `IGEGenericCard` | `2079225088` | `28b04d2d2b28c784d89bf500b490e778` | - | no | `none` | SWEEP | - |
| 244 | `IGEKitDetailsEditCard` | `629211648` | `d8307476a6750944fba2e1a2027f02f6` | - | no | `none` | SWEEP | - |
| 245 | `IGEKitEditorChangeKitStyleDialog` | `3203978240` | `87ff242234378934c938bf7d3a1ff026` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 246 | `IGEMovePersonClubSearchDialog` | `3224317952` | `cd2d065d039ab354aa913884b5ec339a` | ClubProfileCard (inferred) | no | `club` | SKIP | action-like (dialog/modal) |
| 247 | `IGEPanel` | `51228160` | `218148096e064454ca916bf8b74dfa84` | - | no | `none` | SWEEP | - |
| 248 | `IGEPanelCard` | `541038080` | `f153a6893acd3f3409e948254c61757f` | - | no | `none` | SWEEP | - |
| 249 | `IGEPersonalDetailsCard` | `3053309440` | `069c7332bffed354895e902f1fdc73c0` | - | no | `none` | SWEEP | - |
| 250 | `IGESetUpLoan` | `383044608` | `b3d24ee4fdbf04149bc8b092a8cde2af` | RecruitmentScreen (inferred) | no | `none` | SWEEP | - |
| 251 | `IGESetUpTransfer` | `2444434688` | `2c64e0a43d402e449bf2c5995514dc9c` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 252 | `IGEStaffChooseJobModal` | `2989306368` | `80dee67cc943db84d9bfa8d68b760e7d` | StaffProfile / ClubStaff (inferred) | no | `staff` | SWEEP | - |
| 253 | `IndividualTrainingDetailsTabbedCard` | `2094700800` | `f53f0727bbee4e946955acb46dbcab4c` | TrainingScreen (inferred) | no | `club` | SWEEP | - |
| 254 | `InjuryHistoryCard` | `1907333376` | `3be9d033704a18d498a87c7da962005f` | - | no | `none` | SWEEP | - |
| 255 | `InterfaceColoursPreferencesCard` | `1178068233` | `ef2cf11ad873fec4da201b52ad8b9346` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 256 | `InterfaceColoursPreferencesCard_Phone` | `1531761154` | `c906f9fd33fd4423bc8d1f6078c0ede6` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 257 | `InternationalSquadRegistrationTool` | `761096192` | `91a9220e2415edd4ba32f6cf89329646` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 258 | `InternationalSquadScreen` | `3249775616` | `cc6f71864d9e2b243bb8d8891af21863` | SquadSubtabs | yes (SquadSubtabs) | `club` | SWEEP | - |
| 259 | `InternationalSquadYouthSetupReport` | `1407063808` | `85fb092c7c97bc44990b122da157024c` | SquadSubtabs | yes (SquadSubtabs) | `club` | SWEEP | - |
| 260 | `InternationalYouthDevelopmentCard` | `953408000` | `f65505de2eadc3a4da90ce7a440f859d` | NationScreen (inferred) | no | `nation` | SWEEP | - |
| 261 | `Intro` | `511056896` | `0ff8b3387baa4a94d82da177886639c7` | - | no | `none` | SWEEP | - |
| 262 | `IntroPanelBackground` | `1318413057` | `00d0d355cbf1b7d4eac759d4e6acc1d5` | - | no | `none` | SWEEP | - |
| 263 | `InviteFriendsDialog` | `1089463553` | `bfc349099b779b7449d94968d62252af` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 264 | `JobAdvertResponseCard` | `2314220288` | `1f0ed46cc84b1cb4ea9b1b784ecddb81` | - | no | `none` | SWEEP | - |
| 265 | `JobCentreCard` | `3247718912` | `fd9dc01d3924aa744aefe07fdd8472c2` | RecruitmentSubtabs > Staff Recruitment | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 266 | `JobCentreReport` | `2658404608` | `84517dc70f27c9e45abb091466c729ef` | - | no | `none` | SWEEP | - |
| 267 | `JobMarketAdvertCard` | `3724919296` | `34874e22dd0d7104d9f0cac3acf1d45e` | - | no | `none` | SWEEP | - |
| 268 | `JobMarketReport` | `3932303360` | `5b0a6d8141dcf4d4d984c668a4a94404` | PortalSubtabs > Career | yes (PortalSubtabs) | `none` | SWEEP | - |
| 269 | `LatestScoresCard` | `1353923328` | `2641079d1ed9ab940afa86250108506b` | - | no | `none` | SWEEP | - |
| 270 | `LeagueDetailsModal` | `3571876352` | `7d534f171b563474ba3135f9c5a5aa05` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 271 | `LiveTableCard` | `1594606336` | `2f8f1b1e2ffe56b48b64516347b6b63f` | - | no | `none` | SWEEP | - |
| 272 | `LoadGameBrowser` | `2614051072` | `6d3fffe7a6f92aa4c9e463dde8895abd` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 273 | `LoadGameBrowserFullscreen` | `1929215744` | `d3a705a512a3d98429487ba6135b3bf3` | - | no | `none` | SWEEP | - |
| 274 | `LoadGameDetailsFloatingBlock` | `3272155648` | `6e7753fdd6c093242af0b9e312f921ad` | - | no | `none` | SWEEP | - |
| 275 | `LoadGameLoadingScreen` | `1234566789` | `a0379e841d640a94da10f1c362dea091` | - | no | `none` | SWEEP | - |
| 276 | `LoadPreviousSavesNoticeDialog` | `863538176` | `68115053676e2ce419be36f4a3a86b0a` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 277 | `LoanReportCard` | `2013136128` | `c8618f31e6dc0144095bbe71590be02c` | RecruitmentScreen (inferred) | no | `none` | SWEEP | - |
| 278 | `MainMenu` | `2510181632` | `e76ba0e7a42831f4b828e658c1c86598` | - | no | `none` | SWEEP | - |
| 279 | `MainMenuBackground` | `4280617472` | `374cc24a0371ecc4db74d9c86955ecce` | - | no | `none` | SWEEP | - |
| 280 | `ManagerEditCard` | `1285503744` | `cdb16ca97d267cd41ae620f37aaef1c9` | StaffProfile / ClubStaff (inferred) | no | `none` | SWEEP | - |
| 281 | `ManagerHistoryCard` | `387845632` | `dc0c7df06747c4f47bd4dfd4e06402be` | NationSubtabs > History | yes (NationSubtabs) | `club` | SWEEP | - |
| 282 | `ManagerHistoryDetailsCard` | `3920228352` | `1f7c2e157b4dffd4890bdb01e863d230` | StaffProfile / ClubStaff (inferred) | no | `staff` | SWEEP | - |
| 283 | `ManagerPrinciplesForcedScreenCard` | `516305920` | `9ad356ea7a01bdc4f9d3d1d3bedb74c0` | StaffProfile / ClubStaff (inferred) | no | `none` | SWEEP | - |
| 284 | `MatchDayInfoCard` | `2697387008` | `8b65ff065853ae346967ab4680a4851c` | MatchScene 206aed28 (inferred) | no | `match` | SWEEP | - |
| 285 | `MatchDetailLevel` | `3953467904` | `b69787f7344588646bcb1a37515590ac` | MatchScene 206aed28 (inferred) | no | `match` | SWEEP | - |
| 286 | `MatchEventsCard` | `1768075520` | `7382f94e7b1bf6b41a5552f45986a0b0` | MatchScene 206aed28 (inferred) | no | `match` | SWEEP | - |
| 287 | `MatchMomentumCard` | `3856951296` | `d77bc3920b1e93f42ae19229e0e227bb` | MatchScene 206aed28 (inferred) | no | `match` | SWEEP | - |
| 288 | `MatchMomentumDH` | `3509268480` | `65adeefba94d3cd4f99cd0a60dac0338` | MatchScene 206aed28 (inferred) | no | `match` | SWEEP | - |
| 289 | `MatchOppositionInstructionsTool` | `4119577601` | `ef792b403d0766445b4470df2c7d2487` | MatchScene 206aed28 (inferred) | no | `match` | SWEEP | - |
| 290 | `MatchPenaltiesTool` | `1533303045` | `91df20e302f19384389e3ae95b62e2cc` | MatchScene 206aed28 (inferred) | no | `match` | SWEEP | - |
| 291 | `MatchPreferencesCard` | `4041448448` | `62d8c6cdfedd05849878e029f4cea348` | MatchScene 206aed28 (inferred) | no | `match` | SKIP | action-like (dialog/modal) |
| 292 | `MatchPreparationCard` | `2121320192` | `7ee6eeaf97067694bbe45df3c0ce89f4` | TrainingSubtabs | yes (TrainingSubtabs) | `club` | SWEEP | - |
| 293 | `MatchPreparationMessageCard` | `2723527168` | `e42231552dbb26643ba434fcf93bc91b` | MatchScene 206aed28 (inferred) | no | `match` | SWEEP | - |
| 294 | `MatchPreviewCard` | `3078516736` | `ca3db2b94a68cd84f87322527f5c1f17` | MatchScene 206aed28 (inferred) | no | `match` | SWEEP | - |
| 295 | `MatchSetPiecesTool` | `2263778041` | `281c089749fd01040af344caaa79ad01` | TacticsScreen (inferred) | no | `match` | SWEEP | - |
| 296 | `MatchStatsCard` | `607949824` | `d46187686c6c763498dfab84fe9bdc7b` | MatchScene 206aed28 (inferred) | no | `match` | SWEEP | - |
| 297 | `MatchTactics` | `1648771639` | `0beec598d9263c5468727a625d0f9241` | TacticsScreen (inferred) | no | `match` | SWEEP | - |
| 298 | `MedicalCentreCurrentInjuriesReport` | `1331635968` | `441b97c2507a7674da333bd6ad56c0bd` | TrainingSubtabs | yes (TrainingSubtabs) | `club` | SWEEP | - |
| 299 | `MedicalCentreInjuryDetailFloatingBlock` | `2570183424` | `e4c56216d95c54d4b856d297171e76d0` | TrainingScreen (inferred) | no | `club` | SWEEP | - |
| 300 | `MedicalCentrePlayerSummaryCard` | `2331347200` | `7b0196c94a57da247a2118b08797a24a` | TrainingSubtabs > Medical Centre | yes (TrainingSubtabs) | `club` | SWEEP | - |
| 301 | `MedicalCentreRecentlyReturnedReport` | `2766066688` | `7538d68b93455274dad19399a50f9073` | TrainingSubtabs > Medical Centre | yes (TrainingSubtabs) | `club` | SWEEP | - |
| 302 | `MedicalCentreRiskAssessmentReport` | `3979388416` | `e6cc2ce45b6b1b04aa2cb7a86f231d4a` | TrainingSubtabs > Medical Centre | yes (TrainingSubtabs) | `club` | SWEEP | - |
| 303 | `MedicalCentreSeasonSummaryCard` | `3273582080` | `cd6b539f9abae114096061975297ce30` | TrainingSubtabs > Medical Centre | yes (TrainingSubtabs) | `club` | SWEEP | - |
| 304 | `MentalitiesEditCard` | `2982801408` | `61cd944f32e5c744bafa71b4ba4c125b` | - | no | `none` | SWEEP | - |
| 305 | `MentoringCard` | `624636928` | `d4f349f49047bdb47a53216fa71298f3` | TrainingSubtabs | yes (TrainingSubtabs) | `club` | SWEEP | - |
| 306 | `MessagesScreen` | `2955573248` | `348f23640712e754ea77d872460b1a76` | - | no | `none` | SWEEP | - |
| 307 | `MLSCombinePerformanceNewsCard` | `4163899904` | `c656d3a8e3911cd49ae3fe77be9777ab` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 308 | `MyCareerMyContractCard` | `2793790976` | `00f51e1cd2f1bfd46806c90cabb6da7f` | PortalSubtabs > Career | yes (PortalSubtabs) | `none` | SWEEP | - |
| 309 | `MyCareerMyHistoryCard` | `3671413248` | `bd082d34d96a1064b856111dce762324` | PortalSubtabs > Career | yes (PortalSubtabs) | `none` | SWEEP | - |
| 310 | `MyCareerMyProfileCard` | `2078922496` | `91b6526ebabc40047adb3280a897e0a0` | PortalSubtabs | yes (PortalSubtabs) | `none` | SWEEP | - |
| 311 | `MyCareerMyRelationshipsCard` | `2414898432` | `a22fd157f3577f440ba2149e57beef03` | PortalSubtabs > Career | yes (PortalSubtabs) | `none` | SWEEP | - |
| 312 | `NameTrainingScheduleDialog` | `2044423424` | `bd38f9d7a6eadaa4fb9ef775952429af` | TrainingScreen (inferred) | no | `club` | SKIP | action-like (dialog/modal) |
| 313 | `NationalPoolBespokeInductionStartCards` | `2283838208` | `d1bbc935b7b4d9549a1202fd65d67070` | NationScreen (inferred) | no | `nation` | SWEEP | - |
| 314 | `NationalPoolIntroductionDynamicCard` | `42504704` | `4459fb6dc49aa074db15c837d80378a1` | NationScreen (inferred) | no | `nation` | SWEEP | - |
| 315 | `NationalPoolScreen` | `3254644224` | `50332e732f67d22499601fc9583fb01a` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 316 | `NationalShortlistTool` | `4253857792` | `37a44d912503463468fa090f1b1b7268` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 317 | `NationalTeamContainerProfileInMatchCard` | `3808679936` | `04110c26959e1854c8e87288cf5f69e0` | NationScreen (inferred) | no | `match` | SWEEP | - |
| 318 | `NationalTeamSite` | `3238225408` | `2a23fdc391252e345bc7266d66258f52` | NationScreen (inferred) | no | `nation` | SWEEP | - |
| 319 | `NationAwardWinnersCard` | `2254747392` | `4d4ea8b2467186747b43cc73d1fe679b` | NationSubtabs > Profile | yes (NationSubtabs) | `nation` | SWEEP | - |
| 320 | `NationCompetitionsCard` | `2106909952` | `824a0a910af2d9249b31cdc55ab23a05` | NationSubtabs > Profile | yes (NationSubtabs) | `nation` | SWEEP | - |
| 321 | `NationDetailsModal` | `2429836032` | `0bbc5d1c67ec95b46b05708a3bee68f1` | NationScreen (inferred) | no | `nation` | SWEEP | - |
| 322 | `NationInfoCard` | `1572652288` | `f9c8f0046f8ed3242a4186a106aae067` | NationScreen (inferred) | no | `nation` | SWEEP | - |
| 323 | `NationPlayersReleasedNewsCard` | `1083010304` | `dd4afe583bf39aa45a84414387a3b4e5` | PlayerReport (inferred) | no | `nation` | SKIP | action-like (release) |
| 324 | `NationProfileCard` | `2457267968` | `07c121e6224a7b74e9b93fba86637211` | NationScreen (inferred) | no | `nation` | SWEEP | - |
| 325 | `NationScreen` | `3806739968` | `0d6197c2dbd384643ac9bd4bc4084b65` | NationSubtabs | yes (NationSubtabs) | `club` | SWEEP | - |
| 326 | `NationSite` | `1504632576` | `04f26799b76e98e4e816c0c3e2497dfc` | NationSubtabs | yes (NationSubtabs) | `club` | SWEEP | - |
| 327 | `NationSiteClubsListCard` | `1132544768` | `236c45c41b87bf34fae59d60426909f4` | NationSubtabs > Profile | yes (NationSubtabs) | `nation` | SWEEP | - |
| 328 | `NationSiteTransfersCard` | `1195951872` | `89569d6f4dd3bb74eb950b943365cec5` | NationSubtabs > Profile | yes (NationSubtabs) | `nation` | SWEEP | - |
| 329 | `NationsRankingsCard` | `2045746432` | `2de3730fcce8dac4bbf064e7fdf10fa7` | NationSubtabs > Profile | yes (NationSubtabs) | `nation` | SWEEP | - |
| 330 | `NewGame` | `2153525504` | `71e8f56164a11f246b402f8288259283` | - | no | `none` | SWEEP | - |
| 331 | `NewlyHomegrownPlayersCard` | `4268416512` | `1f917c46abd29f24f99c84314b15fc01` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 332 | `NewsAroundTheWorldSite` | `3720559107` | `a6a0681fcfe7abe418987a2ea526a452` | PortalSubtabs > News | yes (PortalSubtabs) | `none` | SWEEP | - |
| 333 | `NewsCompetitionHubSite` | `2001025792` | `78c347e766995994288c7bd1b37bbdb3` | PortalSubtabs > News | yes (PortalSubtabs) | `club` | SWEEP | - |
| 334 | `NewsCompetitionSite` | `3432559118` | `9c2de7b2af213d545ae4ed6947401cc4` | CompetitionScreen (inferred) | no | `competition` | SWEEP | - |
| 335 | `NewsContinentSite` | `3721239105` | `3df25ea68b87d624ab447346c0901686` | PortalScreen (inferred) | no | `nation` | SWEEP | - |
| 336 | `NewsForYouSite` | `3720559106` | `e6ddbb9d95d14444697f325810ff96e5` | PortalSubtabs > News | yes (PortalSubtabs) | `none` | SWEEP | - |
| 337 | `NewsHomeSite` | `3720559105` | `2d4ceb2449af95b49bfc0f89c6403627` | PortalSubtabs | yes (PortalSubtabs) | `none` | SWEEP | - |
| 338 | `NewsNationSite` | `3720554342` | `b3b1168b5b82ccf4dbbd1ad446be1b87` | NationSubtabs > Profile | yes (NationSubtabs) | `nation` | SWEEP | - |
| 339 | `NewsRoundupMessageCard` | `2046949632` | `f752115dc57e3a54499f3b74577e3ed3` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 340 | `NewsTeamSite` | `3722354342` | `f8aad6ae65e7fa244941df890f345f6b` | ClubSubtabs > Club Profile | yes (ClubSubtabs) | `club` | SWEEP | - |
| 341 | `NewsTransfersHubSite` | `3720559118` | `2ae9206a538795a41a9a45174b60aaf0` | PortalSubtabs > News | yes (PortalSubtabs) | `none` | SWEEP | - |
| 342 | `NonPlayerReport` | `3302208512` | `0ae42127e374d4a42acdcc948831ba15` | PlayerReport (inferred) | no | `player` | SWEEP | - |
| 343 | `NonPlayerReportCareerManagerialStatsTabbedCard` | `3930416128` | `68efd9db1cff14c4dac379345b44ce92` | PortalSubtabs > Career | yes (PortalSubtabs) | `none` | SWEEP | - |
| 344 | `NonPlayerReportOverviewHistoryCard` | `1230442240` | `3f75795d1c71ae640ba4f1562daa7049` | PlayerReport (inferred) | no | `player` | SWEEP | - |
| 345 | `NonPlayerReportPersonal` | `950812672` | `8a2adb990a15f0340918c8e443c425d9` | PlayerReport (inferred) | no | `player` | SWEEP | - |
| 346 | `NotInterestedCard` | `3028710912` | `96199c306acd78944ad7b227f5eaaa17` | RecruitmentSubtabs > Scouting | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 347 | `ObjectivesAndStatsTool` | `744514048` | `d5dbf2e12d6aca04e93f1f8b37050010` | - | no | `none` | SWEEP | - |
| 348 | `OnlineCareerPreferences` | `963683328` | `872e6d1c010914f49a970a16f5b937a1` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 349 | `OnlineCareerPreferencesFullScreen` | `963683329` | `40d7f8970b3aa3440a53a01b630f0e79` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 350 | `OnlineLobbyBrowser` | `1516612352` | `12a65f6f5ce76204f98836beac15a309` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 351 | `OnlineManagerAndGameStatus` | `3358084096` | `eca2da080fb88704bb047ca99daaf9c8` | StaffProfile / ClubStaff (inferred) | no | `none` | SKIP | action-like (dialog/modal) |
| 352 | `OnlineManagerAndGameStatusFullscreen` | `3668839424` | `e333b810c9a56eb44bbb05ca60718f17` | StaffProfile / ClubStaff (inferred) | no | `none` | SKIP | action-like (dialog/modal) |
| 353 | `OnlineMatchesInProgressCard` | `1240743168` | `3f8237f150367e6489930065e58d3b63` | MatchScene 206aed28 (inferred) | no | `none` | SKIP | action-like (dialog/modal) |
| 354 | `OnlineStartOrJoinReport` | `1579268864` | `38c070f04b842c44998137335abd359b` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 355 | `OnThePitchComparisonCard` | `1393861376` | `fc51c6d62789b934292cb9c5e1fe78b8` | CompetitionScreen (inferred) | no | `none` | SWEEP | - |
| 356 | `OnThePitchMatchSquadCard` | `3275757568` | `e76b8b020f935d54cbe51ac322cffebc` | SquadScreen (inferred) | no | `club` | SWEEP | - |
| 357 | `OnThePitchNextMatchExpectationsCard` | `610796032` | `12a41fc3b41be9143aa48b3309aedfa6` | MatchScene 206aed28 (inferred) | no | `none` | SWEEP | - |
| 358 | `OnThePitchOppositionInstructionsTool` | `4119577600` | `f3a5a1da7cb15294e8f54828aad36c42` | TacticsSubtabs | yes (PreMatchTacticsSubtabs, TacticsSubtabs) | `club` | SWEEP | - |
| 359 | `OnThePitchPenaltiesTool` | `1533303040` | `5a5e958112d5df14792774bdd0a43e1e` | TacticsSubtabs | yes (PreMatchTacticsSubtabs, TacticsSubtabs) | `club` | SWEEP | - |
| 360 | `OnThePitchPlayerComparisionCard` | `359590912` | `706b38bd8f86114409390e934682f277` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 361 | `OnThePitchSetPiecesTool` | `2263778048` | `f222c8c1e9d78bd4e88e70cc14affc4d` | TacticsSubtabs | yes (PreMatchTacticsSubtabs, TacticsSubtabs) | `club` | SWEEP | - |
| 362 | `OnThePitchShotMapGraphCard` | `3749633024` | `94b253b20227f914bb4b72dce5662de6` | - | no | `none` | SWEEP | - |
| 363 | `OnThePitchSpiderGraphCard` | `2570724096` | `aaa7d6e0010bf32478fc2ba3bc0839fb` | - | no | `none` | SWEEP | - |
| 364 | `OnThePitchxGGraphCard` | `1506576640` | `3d62f22515f47f842ab736b075dccd62` | - | no | `none` | SWEEP | - |
| 365 | `OppositionReportCard` | `3270305280` | `2e97063fbac371e4fbd51e6438825d81` | - | no | `none` | SWEEP | - |
| 366 | `OverviewTitleBar` | `1905439488` | `51c6c8d0b2b852e4daa8bf65106be423` | - | no | `none` | SWEEP | - |
| 367 | `PassMaps_Card` | `2190547712` | `b1bbc81ca5a233742bcbf84a8f70e014` | - | no | `none` | SWEEP | - |
| 368 | `PassMapsComparison_Card` | `2382283520` | `e8b45d4477ca01d4ba99a9390a05ddae` | CompetitionScreen (inferred) | no | `none` | SWEEP | - |
| 369 | `PassMapsMatch_Card` | `3551049216` | `f73c83994e8fb6f45ab469a16e25eed1` | MatchScene 206aed28 (inferred) | no | `match` | SWEEP | - |
| 370 | `PersonBiographyCard` | `3563386368` | `2401e8c72ff29a04798490e4a982d1a8` | - | no | `player` | SWEEP | - |
| 371 | `PersonNewsPanelCard` | `3849636864` | `3219b21501b379f43b1434281c7e373b` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 372 | `PersonNicknameDialog` | `1380537704` | `b154a9f1e7227f543818b53f1ef90910` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 373 | `PhoneDashboardHeaderNavigationTabs` | `3361210368` | `cf4a1cdf18e9acf4991bff38c92a568f` | - | no | `club` | SWEEP | - |
| 374 | `PitchPositionOptionsFloatingBlock` | `4264014336` | `04d2ed9740042a643821fb9a32bc23b9` | - | no | `none` | SWEEP | - |
| 375 | `PivotalMoment` | `2405344512` | `1848de987f66dd64e9c1026484169c2d` | - | no | `none` | SWEEP | - |
| 376 | `PivotalMomentAnswer` | `4021369344` | `f898e95a198bc9b4092abd9b1f0bac69` | - | no | `none` | SWEEP | - |
| 377 | `PlayerAndAgentMeetingDynamicCard` | `3241830400` | `7238bba692265f64d979fec3ab1bc046` | PlayerReport (inferred) | no | `none` | SKIP | action-like (meeting) |
| 378 | `PlayerBuyinHistoryCard` | `3818298368` | `b37304710de9f344690f32e0d8e56af1` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 379 | `PlayerContractCard` | `1691054848` | `c189a411fa71fde46b2950f12e96a2e8` | PlayerReport (inferred) | no | `player` | SWEEP | - |
| 380 | `PlayerDynamicsCard` | `1714636915` | `778d28f60bbb62948a0f5852d9b80e68` | PlayerReport (inferred) | no | `club` | SWEEP | - |
| 381 | `PlayerFormCard` | `1612365568` | `1cd5ef10be580394faca84b5c1cd42c7` | PlayerReport (inferred) | no | `player` | SWEEP | - |
| 382 | `PlayerFormInMatchCard` | `1442498766` | `9688f4c3af944beb929b9e254c719629` | PlayerReport (inferred) | no | `match` | SWEEP | - |
| 383 | `PlayerInstructionRoleEditCard` | `2831727104` | `cd0953831aea5754c81293bc76db4ae7` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 384 | `PlayerInstructionsCard` | `862320640` | `77c339d15a6eb4e40b75e2ce77ace433` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 385 | `PlayerInstructionsEditCard` | `1534020864` | `6ce525749c33b434295fe12948033c41` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 386 | `PlayerLoanDetails` | `4254401024` | `35963888f97c56b4489748f8f3dee8d7` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 387 | `PlayerMilestonesCard` | `3315954688` | `56d2983fe1e04cf4086f3521e340cec1` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 388 | `PlayerPerformanceDataCard` | `2904548864` | `d45125edfc5db1d449dc8f63406d3e47` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 389 | `PlayerPositionSuitabilityCard` | `2675892992` | `a93bf2640035aa14c9c0c5f7dc507ef7` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 390 | `PlayerPromiseDetailsCard` | `2458735872` | `947b219e9b3394143b0476305bf38c78` | PlayerReport (inferred) | no | `none` | SKIP | action-like (negotiate) |
| 391 | `PlayerRecommendationsAdvancedSettingsDialog` | `395118080` | `290471426de42034389f1cf391ad80e0` | PlayerReport (inferred) | no | `none` | SKIP | action-like (dialog/modal) |
| 392 | `PlayerReport` | `2208093440` | `77188c7bbd58fe54f9aa75e6d2c9a146` | PlayerReport (inferred) | no | `player` | SWEEP | - |
| 393 | `PlayerReportDevelopmentProgressReportCard` | `28472320` | `d6404305f3d48a2429b8a49e6e42a2ad` | PlayerReport (inferred) | no | `player` | SWEEP | - |
| 394 | `PlayerReportFitnessCard` | `1258693376` | `3b15df37038118348a79832759131394` | PlayerReport (inferred) | no | `player` | SWEEP | - |
| 395 | `PlayerReportPerformance` | `3752957440` | `7c62a62f1b26184428003661745ec880` | PlayerReport (inferred) | no | `player` | SWEEP | - |
| 396 | `PlayerReportPersonal` | `3677047808` | `51c42a30abc08b34dad7015cd000e405` | PlayerReport (inferred) | no | `player` | SWEEP | - |
| 397 | `PlayerReportTransferStatusModalDialog` | `2790441984` | `b3dc60bfc63556a429fe914ade7d2ce3` | PlayerReport (inferred) | no | `player` | SKIP | action-like (dialog/modal) |
| 398 | `PlayerSearchAttributeCard` | `3594028032` | `08215715dc1944d4594994f4785a5c01` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 399 | `PlayerSearchAttributeFiltersCard` | `2282605824` | `b0c50512f74acee47b3a0a60a76d1a97` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 400 | `PlayerSearchConditionCard` | `584018944` | `fd6a6d01289c3d148b68275c0f7470e8` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 401 | `PlayerSearchConditionFiltersCard` | `3651641344` | `5674c82bf46e0714398105bfcdac3c08` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 402 | `PlayerSearchReport` | `3173313024` | `bfe5117deac3c454f8970018733ac664` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 403 | `PlayerSearchTransferInterestDialog` | `3541756928` | `e2fc70be6d11b954399973487cbfb27f` | PlayerReport (inferred) | no | `club` | SKIP | action-like (dialog/modal) |
| 404 | `PlayerSeasonStatsCard` | `1607921920` | `7028abfbaa5650245946f7d0c796bed7` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 405 | `PlayerSeasonStatsInMatchCard` | `2606046808` | `cdb9644cb7f348b4a44921c824b2fde5` | PlayerReport (inferred) | no | `match` | SWEEP | - |
| 406 | `PlayerSelectionCard` | `350157824` | `10342a79f4d72b648941b25a239855f3` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 407 | `PlayersInvolvedInMatchesPortalCard` | `1343295232` | `2d5f0333a54d9ff41a53f800c656a995` | PlayerReport (inferred) | no | `match` | SWEEP | - |
| 408 | `PlayersMindsetsExpandedTable` | `1034683392` | `de135309c8adcb44b8bec84366cd045c` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 409 | `PlayerStatsReport` | `469685760` | `dc085ed5dab4a7c478fc45e7db3e93d0` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 410 | `PlayerStatusFlagsCard` | `1698687232` | `436c9da22fc1f4e4f888fe48f1b14455` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 411 | `PlayersWithValidMLSRights` | `2219740928` | `2aad68a073f3b8441a516f69557f52d7` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 412 | `PlayingTimeCard` | `2520925952` | `7fd411f3adec4664d83f787fa2f82f56` | - | no | `none` | SWEEP | - |
| 413 | `PortalMessagesTool` | `3199626752` | `b557c0aee6f6fcb4eb20a1212a26b388` | PortalSubtabs | yes (PortalSubtabs) | `none` | SWEEP | - |
| 414 | `PortalResponsibilitiesRoundupCard` | `4103790080` | `ff333b1945127ff43b05cd20b2b8386b` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 415 | `PortalScreen` | `989379584` | `2d1049f4571df444eb050b39a5b8aaec` | PortalSubtabs | yes (PortalSubtabs) | `none` | SWEEP | - |
| 416 | `PortalSuggestedLine-upCard` | `1255163648` | `70f432d6c03a61249ad574ccf06cdb28` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 417 | `PreferencesCard` | `1178068224` | `d91d7f3d3dd0cb242b6ffb35f5e4e205` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 418 | `PreferencesFirstBoot` | `3357292544` | `bb7fb272f9b14924290aecc7e84973a2` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 419 | `PreferencesFMMenuCard` | `915163648` | `dc59fd18e1eeb6f45ae85c1a3ee5900e` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 420 | `PreferencesFullscreenMenuCard` | `2432542976` | `3979c9c4a6e2bb5448121b2ac4285077` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 421 | `PressConferenceAdditionalComments` | `2271282944` | `10bbb89ef63c8a244b11889076dceeee` | - | no | `none` | SKIP | action-like (press conference) |
| 422 | `PressConferenceCard` | `570690560` | `604e98cb5fc1a1a488c50c5fe43bd7b3` | PressConferenceSubtabs | yes (PressConferenceSubtabs) | `none` | SKIP | action-like (press conference) |
| 423 | `PressConferenceDynamicCard` | `2729525760` | `18c6644a04baf6740a650888d778ea97` | - | no | `none` | SKIP | action-like (press conference) |
| 424 | `PressConferenceInviteCard` | `1184213760` | `39b01b6673614784fb9fc5b50a929ecb` | - | no | `none` | SKIP | action-like (press conference) |
| 425 | `PressConferenceSingleQuestionDynamicCard` | `3906752512` | `23e555eabab0ab14cb851ffe9e82fc31` | - | no | `none` | SKIP | action-like (press conference) |
| 426 | `PreviousMeetingsCard` | `2279443712` | `bc7f3c2860d3ddb4598df65b952d440f` | - | no | `none` | SKIP | action-like (meeting) |
| 427 | `PrivacyPolicy` | `1607373568` | `e7623dd03e3b7e145b5952887cf37382` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 428 | `ProcessingCard` | `941164544` | `0409276131328a74ead5611646f48c36` | - | no | `none` | SWEEP | - |
| 429 | `ProcessingOverlay` | `2692888064` | `0d0ce9b8aae262a4aba468c1f672ed5c` | - | no | `none` | SWEEP | - |
| 430 | `ProfanityApplicationProgressPanel` | `173002211` | `0cf6fd7290ec8a8429d38525d0353979` | - | no | `none` | SWEEP | - |
| 431 | `PromisesPopup` | `155431936` | `965f50478c615e143b80ae5120d43473` | - | no | `none` | SKIP | action-like (negotiate) |
| 432 | `QuickChatDynamicCard` | `1305168640` | `9c5015031b177e9478d98c067f66ca8d` | - | no | `none` | SWEEP | - |
| 433 | `RecruitmentAddTransferTargetCard` | `687878144` | `27b8aaac7696167438acc2cbfb7a9812` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 434 | `RecruitmentAgentOffersCard` | `3936553472` | `ab4a032f168f1404bba7507b09e1cc64` | RecruitmentSubtabs > Transfer Room | yes (RecruitmentSubtabs) | `club` | SKIP | action-like (offer) |
| 435 | `RecruitmentAgreementsCard` | `54150656` | `0e43575bde200d343bb1c0173857c1ff` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 436 | `RecruitmentBespokeInductionStartCards` | `3661393920` | `659872ea8d77cae43afb3dcc2cbf901c` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 437 | `RecruitmentClausesCard` | `3407932416` | `13766ffa5c7373840b9107ebea20da52` | RecruitmentSubtabs > Transfers | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 438 | `RecruitmentConditionsTool` | `2832222720` | `0a3aa6cffbfc42d4fb9a8add671fe327` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 439 | `RecruitmentContractsCard` | `756655104` | `2227772f742266144b68ed6c1017b17a` | RecruitmentSubtabs > Planner (Club) | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 440 | `RecruitmentDofTransferTargetCard` | `1147355392` | `eca9487376314f840ac7a1443879dcca` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 441 | `RecruitmentFeedbackCard` | `2096086272` | `e6f45f39a0976eb4c8601a6f99637e7c` | RecruitmentSubtabs > Transfers | yes (RecruitmentSubtabs) | `club` | SKIP | action-like (dialog/modal) |
| 442 | `RecruitmentFocusAssignScoutAnalystDialog` | `399819776` | `e7c08a2441ed7054eb326e0647aebb3d` | RecruitmentScreen (inferred) | no | `club` | SKIP | action-like (dialog/modal) |
| 443 | `RecruitmentFocusDetailsCard` | `2281443584` | `a27ae616a826dca438be703f42b4b7d0` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 444 | `RecruitmentFocusDetailsTool` | `650725888` | `be8edd50a47981d49891ad607fa48f5c` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 445 | `RecruitmentFocusDialogStepOne` | `4110682112` | `0ee5aea7e53ea5f45b841c12509bf108` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 446 | `RecruitmentFocusDialogStepTwo` | `2193688320` | `b9ce7d6b59733f94e83e66771f04ead3` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 447 | `RecruitmentFocusNationalTool` | `491150848` | `6b40cfc85b8cc5a4cb77383aeb5dc44f` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 448 | `RecruitmentFocusTool` | `1786106624` | `c914d186dea95f44a997f5d3609862c7` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 449 | `RecruitmentFocusUpdatePortalCard` | `485882880` | `919fd47b2cb4056418219bf56d0b1a89` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 450 | `RecruitmentIntroductionDynamicCard` | `2376835840` | `f5ca239fe37011f4b918aeea71b39ff6` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 451 | `RecruitmentObjectivesCard` | `447295488` | `d774da76c1083f447817c41a23c331bf` | RecruitmentSubtabs > Transfers | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 452 | `RecruitmentPlayerRecommendationDetailsCard` | `3210006016` | `29f25a3543459d84fad993a5142e392e` | PlayerReport (inferred) | no | `club` | SWEEP | - |
| 453 | `RecruitmentPlayerRecommendationsCard` | `3638344704` | `c6308dba088ce2b4faba8a570681ccf6` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 454 | `RecruitmentScoutAssignmentsCard` | `2414990592` | `5ccd19d87218c4a40b10dd2f612884da` | RecruitmentSubtabs > Scouting | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 455 | `RecruitmentScoutingBudgetCard` | `365823488` | `a9abacf7fd4c0f24baaf65b1c2cf9d57` | ClubSubtabs > Finances | yes (ClubSubtabs) | `club` | SWEEP | - |
| 456 | `RecruitmentScoutPrioritiesCard` | `4113948160` | `6bc226ccaa1b5cd46bdd9d7d05d503a2` | RecruitmentSubtabs > Scouting | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 457 | `RecruitmentScreen` | `445212160` | `fba8a55c175acc34d9b0eb9ea1eb6671` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 458 | `RecruitmentShortlistTool` | `811968000` | `6eb3e66627a5fe7469f9d179885acaa9` | RecruitmentSubtabs | yes (PortalSubtabs, RecruitmentSubtabs) | `club` | SWEEP | - |
| 459 | `RecruitmentSquadPlannerFullSquadViewCard` | `3788544512` | `ae47de4dc2570d74c9adcc1e3c65548a` | SquadScreen (inferred) | no | `club` | SWEEP | - |
| 460 | `RecruitmentSquadPlannerInternationalReport` | `2286250752` | `f7d2a5da1e4acae41a46c631b4e0a974` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 461 | `RecruitmentSquadPlannerReport` | `3689735168` | `32b8aab26a73bd84c90f1a32d9dff682` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 462 | `RecruitmentTeamReportPrioritiesCard` | `307324928` | `6e8ea46097c185d468f2723d4931e63b` | TacticsSubtabs > Opposition Instructions | yes (TacticsSubtabs) | `club` | SWEEP | - |
| 463 | `RecruitmentTransferActivityTool` | `1361953024` | `ab4d79ab8c8ef994d967c50b148bacb6` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 464 | `RecruitmentTransferBudgetsCard` | `3145537024` | `82e7ca1826bc7fe47a18861a62b45d69` | ClubSubtabs > Finances | yes (ClubSubtabs) | `club` | SWEEP | - |
| 465 | `RecruitmentTransferHistoryReport` | `776329728` | `7d082c85954edba46a6213e6ad4e93c2` | RecruitmentSubtabs > Transfers | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 466 | `RecruitmentTransferWindowCard` | `2703606784` | `3ce997dda731e61468b15e676a2e6819` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 467 | `RecruitmentWageBudgetCard` | `3946954240` | `e7ad9d416530bdf44855af0dcad43323` | ClubSubtabs > Finances | yes (ClubSubtabs) | `club` | SWEEP | - |
| 468 | `RecruitmentWorldKnowledgeCard` | `234225664` | `fa5320dfb6df3e94f855b9e60d05123f` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 469 | `RelinquishControlOfManagerDialog` | `2380473600` | `8c974588a4440e74ea841ccc56413667` | StaffProfile / ClubStaff (inferred) | no | `none` | SKIP | action-like (dialog/modal) |
| 470 | `RenameTransferTargetsGroupDialog` | `1991613696` | `0c7c45695e738e14eb3594f68c0b9417` | RecruitmentScreen (inferred) | no | `club` | SKIP | action-like (dialog/modal) |
| 471 | `ReportPlayerDialog` | `1089463554` | `4db1d0127065f804483553363216fc21` | PlayerReport (inferred) | no | `none` | SKIP | action-like (dialog/modal) |
| 472 | `RestoreUnsavedGameDialog` | `385593344` | `9af32a806e47c0245ab600691a899063` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 473 | `RetiredPlayerReport` | `358740480` | `f1505363dbc84ad478b12d495554806d` | PlayerReport (inferred) | no | `player` | SKIP | action-like (dialog/modal) |
| 474 | `SaveGameBrowser` | `15587329` | `008eea55baa5a3c49b3e446596ede765` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 475 | `SaveNeedsReconcileDialog` | `366431744` | `f7079fefaf2cbde4a8c79a939649d8f4` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 476 | `ScatterGraphCard` | `1082963200` | `4c5b3e8480f37f94a84ff2df0bb1e066` | - | no | `none` | SWEEP | - |
| 477 | `ScoutingFocusDialogStepOne` | `3834092032` | `dd62388916f7353428f7cc181bc60064` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 478 | `ScoutingRangeCard` | `2363450624` | `9005a99750b539947b692133937d8220` | RecruitmentSubtabs > Scouting | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 479 | `ScoutingReportCard` | `1482499840` | `ee224ed1cfda7fa479448c69cf1f572d` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 480 | `SeasonStatsMoreDetailsCard` | `2253551360` | `cc7463dcaa68d0648a7fd33fd4c5357b` | - | no | `none` | SWEEP | - |
| 481 | `SeasonSummaryNews` | `3813220864` | `7592fee50aad7914d8f021a5d3ffaafc` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 482 | `SeasonTeamPreviewCard` | `1935109746` | `6c0d17f2e57005b44830f2606d537ff2` | - | no | `none` | SWEEP | - |
| 483 | `SelectPenaltyTakersBeforeShootoutCard` | `1346792243` | `8e8ea940e1657134c8160de98f287b15` | - | no | `none` | SWEEP | - |
| 484 | `SetPieceBespokeInductionStartCards` | `575117824` | `53705b14df8b3a64fa45f23e74dd0993` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 485 | `SetPieceInstructionPopupCard` | `2510186752` | `ee4004786d059d94f8270e84c0880589` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 486 | `SetPiecePriorityListCard` | `2014865664` | `ac79fd9969a19c64fa70fcdb3e0d83ea` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 487 | `SetPieceRoutineFrequencyPopupCard` | `1799966976` | `9bdfbce20c75fcc4aa7c5691269bf9ed` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 488 | `SetPiecesIntroductionDynamicCard` | `1959232768` | `94f8dc6888c777244a3935fd2984df18` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 489 | `SetPiecesPlayerInformationCard` | `1406330624` | `d5034c0a2a31c754d8f5212edee72b70` | PlayerReport (inferred) | no | `club` | SWEEP | - |
| 490 | `SetPieceTakerPopupCard` | `1272969472` | `8777c97bf4a99474da2f673cbef57aa1` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 491 | `SetPieceWizardRadioOptionFloatingBlock` | `1357021440` | `ac429c9d830d062488a454093c2cd6b5` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 492 | `ShortcutsPreferences` | `3202480128` | `c55e1185771f6df409aaa536df4d2a69` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 493 | `SigningOfTheSeasonNewsCard` | `1186341632` | `9d033a8bf1e7b6d4188f57c6fc69f767` | PortalScreen (inferred) | no | `none` | SKIP | action-like (dialog/modal) |
| 494 | `SimilarPlayerSearchDialog` | `3557166080` | `693ba3735401dde41b2143a80618461b` | PlayerReport (inferred) | no | `none` | SKIP | action-like (dialog/modal) |
| 495 | `SimilarPlayerSearchDialogFMC` | `1999643392` | `ae9b577a91ef47c4e954034a4fde1761` | PlayerReport (inferred) | no | `none` | SWEEP | - |
| 496 | `SimpleFilterFloatingBlock` | `3834122752` | `1c049e261551d7f409db7ed5374fa46c` | - | no | `none` | SWEEP | - |
| 497 | `SpeakToModalPanel` | `4169387008` | `938fb48fa4f315e4db1a27a4ad56defc` | - | no | `none` | SWEEP | - |
| 498 | `SquadAtmosphereCard` | `4287093760` | `7d9c93953e66d3d468a7acd301e08618` | SquadSubtabs | yes (SquadSubtabs) | `club` | SWEEP | - |
| 499 | `SquadBespokeInductionStartCards` | `214491648` | `43df2260caab2fa4187ccb94b5aec460` | SquadScreen (inferred) | no | `club` | SWEEP | - |
| 500 | `SquadCaptainsCard` | `528516096` | `f60867965de3a7f4fbe75b641bee20af` | SquadSubtabs > First Team | yes (SquadSubtabs) | `club` | SWEEP | - |
| 501 | `SquadDepthCard` | `1148358912` | `69de6edcb6cc68749906f97d5876717d` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 502 | `SquadDynamicsReport` | `1957747793` | `d00b9b47310abf24382586f4b499a44a` | SquadSubtabs | yes (SquadSubtabs) | `club` | SWEEP | - |
| 503 | `SquadFeedbackCard` | `2560554240` | `01185d994697feb45b44c3254ded8282` | SquadSubtabs > Dynamics | yes (SquadSubtabs) | `club` | SKIP | action-like (dialog/modal) |
| 504 | `SquadHappinessTool` | `3334350336` | `236ce198f4ade4a4ea0f33b6fa94937c` | SquadSubtabs > Dynamics | yes (SquadSubtabs) | `club` | SWEEP | - |
| 505 | `SquadHierarchyTool` | `3285910016` | `5c93feb8d01d89840a52ec0ef3d8cf5f` | SquadSubtabs > Dynamics | yes (SquadSubtabs) | `club` | SWEEP | - |
| 506 | `SquadInformationCard` | `735689216` | `5bdb94514fbafab4a90f01d9bc8d78f4` | SquadScreen (inferred) | no | `club` | SWEEP | - |
| 507 | `SquadInternationalsTool` | `1273483520` | `65540f95134655b48b0857786150bf3b` | SquadSubtabs > First Team | yes (SquadSubtabs) | `club` | SWEEP | - |
| 508 | `SquadIntroductionDynamicCard` | `3021335040` | `96a89424c1c5ded4498c5b548f192036` | SquadScreen (inferred) | no | `club` | SWEEP | - |
| 509 | `SquadLoansCard` | `1351523679` | `6329caa4335143c44a1ede0337d12df7` | SquadSubtabs | yes (SquadSubtabs) | `club` | SWEEP | - |
| 510 | `SquadNumbersTool` | `2549231360` | `4b39af3b111fcfd4f84f4d1fa74ceaf9` | SquadSubtabs > First Team | yes (SquadSubtabs) | `club` | SWEEP | - |
| 511 | `SquadPromisesCard` | `1692401920` | `259b7b1ce5adce94187449760f6964d4` | SquadSubtabs > Dynamics | yes (SquadSubtabs) | `club` | SKIP | action-like (negotiate) |
| 512 | `SquadRegistrationCard` | `2254266112` | `2711315fec49f2e4cbcbcadd361774b2` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 513 | `SquadScreen` | `1355920640` | `17dc969bb3a64ee478862f101adb1a48` | SquadSubtabs | yes (SquadSubtabs) | `club` | SWEEP | - |
| 514 | `SquadSelectionRulesCard` | `1513116928` | `20d8fac6c883e0c49b63f175ed1c555b` | SquadScreen (inferred) | no | `club` | SWEEP | - |
| 515 | `SquadSelectionWarningNewsCard` | `748921856` | `d5da81ab822cc374d962f00cda89db7e` | SquadScreen (inferred) | no | `club` | SWEEP | - |
| 516 | `SquadSocialGroupsCard` | `575271936` | `f0783a3c26287104a9d968eb2f2f43ae` | SquadSubtabs > Dynamics | yes (SquadSubtabs) | `club` | SWEEP | - |
| 517 | `SquadTargetsCard` | `3857317376` | `9d0f5cf246d9daa41b3e9eeca00afa61` | SquadSubtabs > Dynamics | yes (SquadSubtabs) | `club` | SWEEP | - |
| 518 | `SquadYouthPerformanceReport` | `627723264` | `80bb01289cbbf7748b70ebae7ce8f477` | SquadScreen (inferred) | no | `club` | SWEEP | - |
| 519 | `SquadYouthPerformanceTableCard` | `3605364224` | `84476c54184f11f45a95266c5f102549` | SquadScreen (inferred) | no | `club` | SWEEP | - |
| 520 | `SquadYouthSetupReport` | `4045698048` | `fdc4ca40b0312734b9a99317f9d351d0` | SquadSubtabs | yes (SquadSubtabs) | `club` | SWEEP | - |
| 521 | `StaffAdviceAndReportsTool` | `461560320` | `c080a2653c7188d40b25fdfa04a196df` | StaffProfile / ClubStaff (inferred) | no | `staff` | SWEEP | - |
| 522 | `StaffCustomiseAdviceCard` | `4131819008` | `3d1c73fe760924543920b0d3a5344394` | StaffProfile / ClubStaff (inferred) | no | `staff` | SWEEP | - |
| 523 | `StaffMeetingCard` | `1969665280` | `8117945aee0beda4d858eddd7d7c98b7` | StaffProfile / ClubStaff (inferred) | no | `staff` | SKIP | action-like (meeting) |
| 524 | `StaffReportCard` | `551420928` | `37c948048a4f51d43ac2a616f3f92c65` | NationSubtabs | yes (ClubSubtabs, NationSubtabs) | `club` | SWEEP | - |
| 525 | `StaffResponsibilitiesBespokeInductionStartCard` | `3159402496` | `aca5c00ff70a0734abeeafa79aa21ae5` | StaffProfile / ClubStaff (inferred) | no | `staff` | SWEEP | - |
| 526 | `StaffResponsibilitiesCard` | `3128627712` | `5cb9ef71c6606fd488afd48f21597843` | NationSubtabs | yes (ClubSubtabs, NationSubtabs) | `club` | SWEEP | - |
| 527 | `StaffResponsibilitiesIntroductionDynamicCard` | `2773809152` | `ba5830b474ed1fd4d966483f39e7dcf4` | StaffProfile / ClubStaff (inferred) | no | `staff` | SWEEP | - |
| 528 | `StaffSearchFiltersCard` | `2768678912` | `df049551243c7154ca6bc588a9cd1303` | StaffProfile / ClubStaff (inferred) | no | `staff` | SWEEP | - |
| 529 | `StaffSearchReport` | `3400157696` | `a6331fde9dbe9fa47a9da59a7fc09715` | RecruitmentSubtabs | yes (PortalSubtabs, RecruitmentSubtabs) | `club` | SWEEP | - |
| 530 | `StaffShortlist` | `1952458496` | `77fca9c0bee0411469210ca2a2add147` | RecruitmentSubtabs > Staff Recruitment | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 531 | `StaffTransferActivityCard` | `221703168` | `5b1da81abc068404b903a010d4677b5d` | RecruitmentSubtabs > Staff Recruitment | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 532 | `StartJourneyBackground` | `3083133440` | `b8ac823290ecbcf44acd0ce55d79b908` | - | no | `none` | SWEEP | - |
| 533 | `StartOfSeasonExpectationsCard` | `1477985536` | `7ab760921f592c648a80ceb5fb73fb5d` | - | no | `none` | SWEEP | - |
| 534 | `StartScreenStore` | `2830434304` | `4624306998db96b43a2852e004682317` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 535 | `StartScreenTouchStore` | `1881009408` | `a01dfb57b8da94547af7d6307c110408` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 536 | `Store` | `3965959680` | `04ea73788d8be7742bbdb68625118016` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 537 | `StoreBoardOverrideCard` | `4236359680` | `f78b0109b7fba804393f98fb86f0292b` | - | no | `club` | SKIP | action-like (dialog/modal) |
| 538 | `StoreRecruitmentContractsCard` | `3703584768` | `550b93e833fdc894ea572685f1252e90` | RecruitmentScreen (inferred) | no | `club` | SKIP | action-like (dialog/modal) |
| 539 | `StoreRecruitmentShortlistCard` | `719531008` | `8133d90bff931d94aa040d8a7a942b61` | RecruitmentScreen (inferred) | no | `club` | SKIP | action-like (dialog/modal) |
| 540 | `StoreSquadLoansCard` | `1820646144` | `e0be521e8100cc440ae443c0de00c246` | SquadScreen (inferred) | no | `club` | SKIP | action-like (dialog/modal) |
| 541 | `SuggestedInternationalSquadNewsCard` | `2427634432` | `bf754baebf1159d4a8fc2e2426532d5d` | SquadScreen (inferred) | no | `nation` | SWEEP | - |
| 542 | `SuggestedLine-upCard` | `51299840` | `79dbde07780de644eab82d5a904c2c0c` | - | no | `none` | SWEEP | - |
| 543 | `SuitableVacantJobsCard` | `2211956992` | `a217802cc95e9284db0423d94328889a` | - | no | `none` | SWEEP | - |
| 544 | `TacticalEffectivenessCard` | `3754068480` | `8b68d3d4d01629248a8b097c02804991` | TrainingSubtabs | yes (TrainingSubtabs) | `club` | SWEEP | - |
| 545 | `TacticalMeetingCard` | `3529803776` | `39ce68073dc412f4a82c9442b15e8897` | TacticsScreen (inferred) | no | `club` | SKIP | action-like (meeting) |
| 546 | `TacticalPlanner_Phone` | `376391168` | `93797d5480d2ebf4bb151177bd3b54df` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 547 | `TacticalPlannerTacticalIntensityCard` | `3371963904` | `5c05652c66bea8149936bf0d5b77b9cd` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 548 | `TacticalPlannerTool` | `195478016` | `a69d2d19d0ea8054b82d191ecfea01be` | TacticsSubtabs | yes (TacticsSubtabs) | `club` | SWEEP | - |
| 549 | `TacticalStylesEditCard` | `3856387584` | `cdd35f93f1edf1841bebbf859923b623` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 550 | `TacticsAnalysisDetailsCard` | `490001920` | `1e3c6f495b8ead2458c108ef216faf04` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 551 | `TacticsBespokeInductionStartCard` | `1360673536` | `cc13370d18be8db4c8726a00a495e64a` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 552 | `TacticsEvaluationCard` | `2011921664` | `c9d27aaf8333c714b837c4046421fd6b` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 553 | `TacticsFeedbackCard` | `2396966656` | `a9fb5ab8073271e4e9ab55bdb9ffa4e8` | TacticsSubtabs | yes (TacticsSubtabs) | `club` | SKIP | action-like (dialog/modal) |
| 554 | `TacticsInPossessionCard_Phone` | `3590155264` | `68a8cad6626dc8a4099ab7758dadee75` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 555 | `TacticsIntroductionDynamicCard` | `2188087040` | `38de9885b3359f04894d8bff439266ab` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 556 | `TacticsManageTeamSelection` | `3804640768` | `d6e9c3a5a8ab23b4c97175ee642600bb` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 557 | `TacticsOutOfPossessionCard_Phone` | `2880481280` | `70138e819156cba4bb4c683027de6585` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 558 | `TacticsPhaseVisualizerCard` | `1168371968` | `25da5c8096da1894eac6f20711494f34` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 559 | `TacticsTeamShapeCard_Phone` | `2737245696` | `9d404bde5fb437741a2e9b91e734abba` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 560 | `TakeControlOfManagerDialog` | `1570641152` | `6dcaefa0574318942aa59487603d4da4` | StaffProfile / ClubStaff (inferred) | no | `none` | SKIP | action-like (dialog/modal) |
| 561 | `TeamFactsCard` | `1473531648` | `6ab5db851d581e64c810f2b26b46a6a6` | ClubSubtabs > Club Profile | yes (ClubSubtabs) | `club` | SWEEP | - |
| 562 | `TeamIndividualTrainingTool` | `83254784` | `41012275212b88b46957d71fc17c5876` | TrainingSubtabs | yes (TrainingSubtabs) | `club` | SWEEP | - |
| 563 | `TeamInstructions` | `2491792640` | `b823f64374b468d44adbb8bd6337818e` | - | no | `none` | SWEEP | - |
| 564 | `TeamMultipleTransferCompletedCard` | `279092736` | `99f1ee0992623a74db4e7450fddd48b4` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 565 | `TeamNewsPanelCard` | `1740363520` | `609596a7200a5f84e8d5c76e9b8bb041` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 566 | `TeamReportFormationAnalysis` | `4233921536` | `5f8dc9cba3b3cd54d95e015e1b7647bf` | - | no | `club` | SWEEP | - |
| 567 | `TeamReportGoalAnalysis` | `1168533248` | `f78fc266fee0bfa4d857467eceb4e13b` | - | no | `club` | SWEEP | - |
| 568 | `TeamReportSetPieceAnalysis` | `3220144640` | `4ed9ae771e5da81429ac89adc913bc1c` | TacticsScreen (inferred) | no | `club` | SWEEP | - |
| 569 | `TeamReportSite` | `242408448` | `b96211c5068254e4287314ac009797f1` | TacticsSubtabs > Opposition Instructions | yes (TacticsSubtabs) | `club` | SWEEP | - |
| 570 | `TeamReportSquadDepth` | `1222066432` | `73c92a4a9a1881640b63843a7ec91d50` | SquadScreen (inferred) | no | `club` | SWEEP | - |
| 571 | `TeamReportTeamAnalysis` | `403069440` | `c96dcfb35ffe9974ea5215f25cd54dc3` | - | no | `club` | SWEEP | - |
| 572 | `TeamSelectionErrorDialogScreen` | `3917107200` | `f576087f2ede22b43911d9b2bd206271` | - | no | `none` | SWEEP | - |
| 573 | `TeamSelectionInfoDialog` | `3687465472` | `6dc57974c6be6c84ab2e934c0dff4461` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 574 | `TeamSelectionTitleBar` | `1883068160` | `ec420be0184d8bb458dcdd4ed6a22ede` | - | no | `none` | SWEEP | - |
| 575 | `TeamSpeakToDynamicCard` | `1840998144` | `c6d80e3dd3c99c241baa24eddfd82901` | TeamMeetingSubtabs | yes (TeamMeetingSubtabs) | `none` | SWEEP | - |
| 576 | `TeamSquadReport` | `1381513472` | `7957386accba7b44d81ac248d04efbac` | SquadSubtabs | yes (SquadSubtabs) | `club` | SWEEP | - |
| 577 | `TeamSquadTableCard` | `271393792` | `495ef9411346f364b90dc0dec9edd705` | SquadScreen (inferred) | no | `club` | SWEEP | - |
| 578 | `TeamSquadViewCard` | `1949544192` | `54ffc0b5f9b25824caee1b27d0fbec58` | SquadScreen (inferred) | no | `club` | SWEEP | - |
| 579 | `TextOnlyWarningPopup` | `4252541440` | `5d77200b586a3c44ca23c338a67138b1` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 580 | `TouchStore` | `2507535104` | `299b04e5f3221074f830cb14a493c4c1` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 581 | `TouchStoreItemDataCard` | `2913276928` | `29a2ba8dbc141574c9c3bdf8ef96f522` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 582 | `Trade_Details_Card` | `2276834048` | `f91ecc64231cfea4d96b002a2555de4c` | - | no | `none` | SWEEP | - |
| 583 | `TradeOfferTool` | `792770560` | `2250413de9858d342951c2d7277d6ac6` | - | no | `none` | SKIP | action-like (offer) |
| 584 | `TrainingBespokeInductionStartCards` | `1406372096` | `6cd7b0a9b1626b244a481d11c27bea3a` | TrainingScreen (inferred) | no | `club` | SWEEP | - |
| 585 | `TrainingCoachAssignmentsTool` | `2224038656` | `b134c6823f6d1784c97dfd072102c8dc` | TrainingSubtabs | yes (TrainingSubtabs) | `club` | SWEEP | - |
| 586 | `TrainingDevelopmentReport` | `1969567609` | `cf6b6b4a01459c24d8754eb422d9b676` | TrainingScreen (inferred) | no | `club` | SWEEP | - |
| 587 | `TrainingFocusCard` | `1849768047` | `d5d29f7df361f7a42b214741ed7deb69` | TrainingScreen (inferred) | no | `club` | SWEEP | - |
| 588 | `TrainingIntensityCard` | `1279670081` | `6f6099935b22261459f76dc63f312b14` | TrainingSubtabs | yes (TrainingSubtabs) | `club` | SWEEP | - |
| 589 | `TrainingIntroductionDynamicCard` | `3821836800` | `35709c64bfe6fc643a436dd0f07908dc` | TrainingScreen (inferred) | no | `club` | SWEEP | - |
| 590 | `TrainingMentoringDetailsCard` | `3013977600` | `9635a98b9d789244689dadf2308b306c` | TrainingScreen (inferred) | no | `club` | SWEEP | - |
| 591 | `TrainingScheduleCard` | `3728036352` | `3e43159a575ac1540bfe2eff58faf4ce` | TrainingSubtabs | yes (TrainingSubtabs) | `club` | SWEEP | - |
| 592 | `TrainingScheduleSelectCard` | `4269030912` | `00a1c5fada13b484494b2b933e95d8d4` | TrainingScreen (inferred) | no | `club` | SWEEP | - |
| 593 | `TrainingScreen` | `305880064` | `ceb0e5333c8c69c448f04279129fdb38` | TrainingSubtabs | yes (TrainingSubtabs) | `club` | SWEEP | - |
| 594 | `TrainingSessionSelectCard` | `3071103488` | `cb1ccf943763d5b47a44529aa01f8543` | TrainingScreen (inferred) | no | `club` | SWEEP | - |
| 595 | `TransferActivityClausesAndOptionsDialog` | `2491528960` | `bd14193315dd82d4fa59dff4686ce086` | RecruitmentScreen (inferred) | no | `club` | SKIP | action-like (dialog/modal) |
| 596 | `TransferActivityDetailsCard` | `2382962944` | `4e109ffc466116244b663ae490c35120` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 597 | `TransferBreakdown` | `1690205952` | `663907f4e87c5db489575a2314dee4e3` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 598 | `TransferDebtTooltipCard` | `3131751424` | `c037e2285ec552845812c9e317317b24` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 599 | `TransferHistory_MLS_NWSL_Card` | `733127680` | `cca591ff243ba64469d790c8d6d1cdda` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 600 | `TransferModeCard` | `3496923648` | `f8c3c89f5c2a32d49a4522e7a88e33b6` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 601 | `TransferOfferClubTargetsCards` | `438443520` | `2ac0eb8d96c789c4dae60455d8e58088` | ClubProfileCard (inferred) | no | `club` | SKIP | action-like (offer) |
| 602 | `TransferOfferPlayerExchangeCard` | `3759301120` | `97eff12bd74aac24cb68d00ddd221595` | PlayerReport (inferred) | no | `club` | SKIP | action-like (offer) |
| 603 | `TransferOfferTool` | `2420308736` | `8d9d970ab49bd3c47a64135e6bcf8499` | RecruitmentScreen (inferred) | no | `club` | SKIP | action-like (offer) |
| 604 | `TransferOverviewReportCard` | `317426176` | `88194404f990bc544ac35c4e9cda00fe` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 605 | `TransferRoomAdvertCard` | `3840243712` | `47a49f4ce1392d8468e5721382d62ab4` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 606 | `TransferRoomFilterCard` | `1216061696` | `8afb94a863c96bf43b05ffa6db61ac14` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 607 | `TransferRoomInTool` | `3849794560` | `7733510c642db204da1f9cafc3793c29` | RecruitmentSubtabs > Transfer Room | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 608 | `TransferRoomOutTool` | `3291442688` | `840146e7fd2e49a4598c46942aeb1204` | RecruitmentSubtabs | yes (RecruitmentSubtabs) | `club` | SWEEP | - |
| 609 | `TransferStatus` | `2702149120` | `4e92c72ee28a583469674458c2a78141` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 610 | `TransferValueCard` | `482382336` | `f3bbf786975eb744d8909666f919ea59` | RecruitmentScreen (inferred) | no | `club` | SWEEP | - |
| 611 | `TrialDayInvitationNewsCard` | `2534533376` | `0ab1d4403c71fc947bde6e990ecad879` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 612 | `UnemployedPlayerSearchReport` | `300058171` | `2f9d77938910b014685b453f0b6ce976` | PortalSubtabs | yes (PortalSubtabs) | `none` | SWEEP | - |
| 613 | `Watermark` | `1949089023` | `a341fb2c902d85e4caa6c40358f5d663` | - | no | `none` | SWEEP | - |
| 614 | `WhatsNewDialog` | `3713307136` | `6fb551b7a60a56248b1dc9142cc4072e` | - | no | `none` | SKIP | action-like (dialog/modal) |
| 615 | `WorkPermitCard` | `3207914496` | `e79b49051144d8c488fb57831d6cd63c` | - | no | `none` | SWEEP | - |
| 616 | `WorkPermitStatusNewsCard` | `1699047168` | `6eff16806dff6464f86c2df5fab99a9a` | PortalScreen (inferred) | no | `none` | SWEEP | - |
| 617 | `xGStoryCard` | `1004247552` | `f214b8e4f99add54abe80089971fb2f7` | - | no | `none` | SWEEP | - |
| 618 | `XGTableCard` | `1650760448` | `88578040b9892634e84dd1092453b068` | - | no | `none` | SWEEP | - |
| 619 | `YouthReportSiteDevelopmentCard` | `2099349248` | `380b020871ac64c4e805fb0d4b3749ec` | - | no | `club` | SWEEP | - |
| 620 | `YouthReportSiteDevelopmentReservesTableCard` | `516570624` | `2f9d1e1d8c162d846bcc8163215cf679` | - | no | `club` | SWEEP | - |
| 621 | `YouthReportSiteYouthCandidatesTool` | `2092456704` | `e88d1df476224bc4aa5751e7ff122497` | SquadSubtabs > Youth Setup | yes (SquadSubtabs) | `club` | SWEEP | - |
| 622 | `YouthReportSiteYouthDynamicsCard` | `1387113728` | `1ebaf239acfff9f469dfd35b2a14b3a1` | SquadSubtabs > Youth Team 1 | yes (SquadSubtabs) | `club` | SWEEP | - |
| 623 | `YouthTeamSuggestionsPopUpCard` | `1174825216` | `05b817dcfa1d6fd47bc34a2b129f762d` | - | no | `club` | SWEEP | - |
| 624 | `ZoneMapCard` | `3879788032` | `7bcacde44f3f688468a9b668afb5e58b` | - | no | `none` | SWEEP | - |
