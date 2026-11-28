# MATCH-NEXT: Why Match Capture Stalled at 1/24 and Smallest Next Attempt

## Summary

Across `MATCH1`–`MATCH5` (14 launches total), match screen coverage stayed at **`1 / 24`** (`FullScreenTeamSelection`, captured at `Small`, `Medium`, and `Large`; `MatchPreferencesCard` is intentionally skipped as an action/settings modal, leaving `22` unreached sweep targets).

In `MATCH5` (`20261127T075148Z`), the harness reached the `206aed28` match scene on `9th Jan` (`Borussia Dortmund vs 1. FSV Mainz 05`, `0` days advanced) and entered live first-half play (`12:06` and `30:58` on the match scoreboard), proving that launching via Steam, loading Dortmund, progressing `SquadNumbersTool` via its default modal confirmation, and calling `set-info-display` inside the match scene all work cleanly without touching saves. All `22` remaining panels failed for structural routing and phase-gating reasons described below.

---

## 1. `NavigateByElement` Element-Name List vs `allow.subPanels`

In `MATCH5` (`f306b4c`), the 23 match `PanelID` names were added to `allow.subPanels` in `inspector/nav-policy.json`. That did **not** make `navigate {"id": "<PanelID>"}` open them or click any UI trigger, because `Panels.Navigate` (`inspector/plugin/Panels.cs:222–279`) runs two distinct stages:

1. **Panel allow-list gate + live registry lookup (`Panels.cs:224–270`):**
   - `AllowList.PanelVerdict(id, before)` (`AllowList.cs:168–201`) checks `MainTabs`, `MainPanels`, and `SubPanels`. Adding the 23 names to `allow.subPanels` allowed execution past line 226.
   - `PanelRuntime.FindPanelId(pm, id)` (`Panels.cs:243`) searches **only** `pm.Panels` (already-instantiated `SI.Bindable.Panel` entries in `PanelManager`). None of the 22 unreached match panels were instantiated in `pm.Panels`, so `FindPanelId` returned `null`. (Unlike `OpenSubtab`, `Panels.Navigate` does **not** fall back to `FindObjectsOfTypeAll<PanelID>()` or `Addressables.LoadAssetAsync<PanelID>`.)
2. **Element fallback (`NavigateByElement`, `Panels.cs:278, 402–409`):**
   - When `FindPanelId(pm, id)` returns `null`, `Panels.Navigate` falls through to `NavigateByElement(id, ...)`.
   - `NavigateByElement` resolves allowed click targets solely from:
     - `AllowList.ElementNamesForPanel(id)` (`AllowList.cs:107–148`): hardcoded switch mapping only `Portal` -> `PortalButton`, `Squad` -> `SquadButton`, `Tactics`/`TacticalPlannerTool` -> `TacticsButton`, `Recruitment` -> `RecruitmentButton`, `Training` -> `TrainingButton`, `Club` -> `ClubButton`, `ClubTactics` -> `ClubTacticsButton`, `LoadCard`, `Back`, and `Continue`.
     - `AllowList.IsAllowedElementName(id)` (`AllowList.cs:127–137`): checks `mainTabElements`, `backElements`, `continueElements`, `dropdownElements`, and `loadCards` — **never** `subPanels`.
   - Consequently, every `navigate {"id": "<MatchPanel>"}` call faulted with:
     `not_allowed: '<MatchPanel>' is not an exact allow-listed element name`.
   - Adding panel names to `allow.subPanels` added **zero** click targets (`mainTabElements`, `backElements`, `continueElements`, `dropdownElements`, `loadCards`, `tabs`, `profileTabs`, and `textLinks` were all unchanged).

---

## 2. Which Phases `open-subtab` Was Actually Tried In

In `MATCH5` (`20261127T075148Z`), `tools/match1_capture.py` called `open-subtab` (`GameWorldTabsAndBookmarksModule.OpenSubtab(pid, objectUniqueID=-1, true)`) in **three** passes (`69` calls / `138` log lines in `LogOutput.log`):

1. **Pass 1 — Pre-kickoff tunnel cutscene (labelled `live_play` in `match1-results.json`):**
   - `_extract_match_clock` matched a static string `'26:13'` in panel text, so `wait_live_match_clock` timed out (`ok=False, c1='26:13', c2=None`) while the screen was still on `CutsceneCrossFade` + `ContinuePanel` showing the **`Kick Off >>`** button (`phase-live-play.png`).
   - All `23` panels were tried via `open-subtab`. Only `FullScreenTeamSelection` (`907004928`, the sole match panel registered in `globalnavigation` under `PreMatchTacticsSubtabs`) opened.
   - Because `_close_view_only()` only ran `if trig.startswith("uix3:")` (`match1_capture.py:552`), `FullScreenTeamSelection` was **left open** on top of the match view (`Cancel | Undo | Confirm Changes` bar visible) for the rest of the session.
2. **Pass 2 — Live 1st-half play at `12:06` (mislabelled `half_time` in `match1-results.json`):**
   - One `match-continue` call clicked `Kick Off >>` and started live play, and `match1_capture.py:561` slept only `3.0 s` instead of waiting for half-time (`45:00`). `phase-half_time.png` shows the live match clock at **`12:06 BVB 0 - 0 M05`** behind the still-open `FullScreenTeamSelection` overlay.
   - All `22` unreached panels were retried via `open-subtab` during live play (`LogOutput.log` lines 213–246). Every call resolved its `PanelID` (`FindObjectsOfTypeAll`), called `GameWorldTabsAndBookmarksModule.OpenSubtab(pid, -1, true)`, and returned `activePanel=MatchLoadingScreen` after `500 ms` (`sourceScreen=MatchLoadingScreen`).
3. **Pass 3 — Live 1st-half play at `30:58` (mislabelled `post_match` in `match1-results.json`):**
   - Two further `match-continue` + `3.0 s` sleeps left the match in the 1st half (`phase-post_match.png` shows **`30:58 BVB 0 - 0 M05`**).
   - All `22` unreached panels were retried a third time via `open-subtab`, again returning `activePanel=MatchLoadingScreen`.
4. **Never reached:** Actual half-time (`45:00`) and actual full-time / post-match (`90:00+`) were **never** reached because the phase loop did not wait on match state or clock progression, and the uncovered 3D match HUD was never inspected after kickoff because `FullScreenTeamSelection` remained open.

Why `open-subtab` returned `MatchLoadingScreen` even during live play (`12:06` and `30:58`): `GameWorldTabsAndBookmarksModule` is the career `globalnavigation` subtab router; once the game transitions from career (`b592599d`) into `MatchScene` (`206aed28`), `mod.m_currentOpenPanel.Value` stays `MatchLoadingScreen`, and `mod.OpenSubtab` ignores the `22` panels that have `in_globalnavigation = no`.

---

## 3. Per-Screen Failure Breakdown (All 22 Unreached Sweep Panels)

Every panel below resolved its `PanelID` asset in `OpenSubtab` (`3` via `FindObjectsOfTypeAll`, `19` via `Addressables`), failed `navigate(id)` at `NavigateByElement` (`not an exact allow-listed element name`), and returned `activePanel=MatchLoadingScreen` from `GameWorldTabsAndBookmarksModule.OpenSubtab(pid, -1, true)` in pre-kickoff (`00:00`) and live 1st-half play (`12:06`, `30:58`):

| # | PanelID | `m_id` | `PanelID` Lookup Route | Specific Blocker Beyond `NavigateByElement` + `OpenSubtab` Router Mismatch |
|---:|---|---:|---|---|
| 1 | `CareerStatsInMatchCard` | `1284579557` | `Addressables` | In-match card (`globalnavigation=no`); also likely needs valid player/person `objectUniqueID` rather than `-1` |
| 2 | `ClubProfileInMatchCard` | `1731502336` | `Addressables` | In-match club card (`globalnavigation=no`); needs club `objectUniqueID` (`907`) and `PanelManager`/HUD trigger |
| 3 | `CompetitionInMatchCard` | `1957830912` | `Addressables` | In-match competition card (`globalnavigation=no`); needs competition `objectUniqueID` (Bundesliga) and `PanelManager`/HUD trigger |
| 4 | `CustomPortalPostMatchFindingsCard` | `110151168` | `Addressables` | Post-match portal card; post-match phase (`90:00+` -> career/post-match) was never reached |
| 5 | `CustomPortalPreMatchAnalysisCard` | `541807104` | `Addressables` | Pre-match portal card (`b592599d` pre-match flow); only probed after entering `206aed28` |
| 6 | `MatchDayInfoCard` | `2697387008` | `Addressables` | In-match HUD/info card (`globalnavigation=no`); not routed by `GameWorldTabsAndBookmarksModule` |
| 7 | `MatchDetailLevel` | `3953467904` | `Addressables` | Career/match detail level tool (`globalnavigation=no`); not a match secondary subtab |
| 8 | `MatchEventsCard` | `1768075520` | `Addressables` | In-match HUD card (`globalnavigation=no`); hidden behind unclosed `FullScreenTeamSelection` / needs `PanelManager` or HUD tab |
| 9 | `MatchMomentumCard` | `3856951296` | `Addressables` | In-match HUD card (`globalnavigation=no`); not routed by `GameWorldTabsAndBookmarksModule` |
| 10 | `MatchMomentumDH` | `3509268480` | `Addressables` | Data Hub match momentum card (`globalnavigation=no`); career Data Hub / post-match context |
| 11 | `MatchOppositionInstructionsTool` | `4119577601` | `FindObjectsOfTypeAll` | Loaded in match memory (reachable from match `Instructions` top-bar button), but `OpenSubtab` does not open match-bar overlays |
| 12 | `MatchPenaltiesTool` | `1533303045` | `FindObjectsOfTypeAll` | Loaded in match memory (tactics/penalties overlay), but not routed by `OpenSubtab` |
| 13 | `MatchPreparationMessageCard` | `2723527168` | `Addressables` | Pre-match inbox/portal card (`b592599d`); only probed inside `206aed28` |
| 14 | `MatchPreviewCard` | `3078516736` | `Addressables` | Pre-match preview card; only probed after `Go To Match` transition |
| 15 | `MatchSetPiecesTool` | `2263778041` | `FindObjectsOfTypeAll` | Loaded in match memory (tactics/set-pieces overlay), but not routed by `OpenSubtab` |
| 16 | `MatchStatsCard` | `607949824` | `Addressables` | In-match HUD stats card (`globalnavigation=no`); not routed by `GameWorldTabsAndBookmarksModule` |
| 17 | `MatchTactics` | `1648771639` | `Addressables` | In-match `Tactics` top-bar panel (`globalnavigation=no`); requires `PanelManager.Open` or exact match-bar button |
| 18 | `NationalTeamContainerProfileInMatchCard` | `3808679936` | `Addressables` | National-team in-match card; Dortmund vs Mainz 05 is a club Bundesliga fixture (no national-team context) |
| 19 | `PassMapsMatch_Card` | `3551049216` | `Addressables` | In-match / Data Hub pass-map card (`globalnavigation=no`); not routed by `OpenSubtab` |
| 20 | `PlayerFormInMatchCard` | `1442498766` | `Addressables` | In-match player card (`globalnavigation=no`); needs player `objectUniqueID` and `PanelManager`/HUD trigger |
| 21 | `PlayerSeasonStatsInMatchCard` | `2606046808` | `Addressables` | In-match player card (`globalnavigation=no`); needs player `objectUniqueID` and `PanelManager`/HUD trigger |
| 22 | `PlayersInvolvedInMatchesPortalCard` | `1343295232` | `Addressables` | Career portal loan/international match-involvement card (`b592599d`); not a live `206aed28` match screen |

*(For completeness: #23 `FullScreenTeamSelection` (`907004928`) was reached across `Small`/`Medium`/`Large`, and #24 `MatchPreferencesCard` (`4041448448`) is skipped by policy as a preferences/settings modal.)*

---

## 4. Smallest Change for a Future Attempt

Do **not** launch until both plugin and harness have these minimal, targeted changes:

1. **Resolve unloaded `allow.subPanels` in `Panels.Navigate` (`Panels.cs:243`) or add a read/open `PanelManager.Open(pid)` path:**
   - When `AllowList.PanelVerdict(id, before)` already approves a panel in `allow.subPanels` and `PanelRuntime.FindPanelId(pm, id)` misses `pm.Panels`, resolve the `PanelID` via `OpenSubtab.FindPanelIdAll` / `OpenSubtab.FindPanelIdAddressables(guid)` and call `pm.Open(panelId, null, id)` (closing via `pm.Close(panelId)` or `Cancel` after view-only capture), instead of falling through to `NavigateByElement` or `GameWorldTabsAndBookmarksModule.OpenSubtab`.
   - Pass real entity IDs (`club=907`, `player=Waldemar Anton`, `competition=Bundesliga`) for entity-scoped `*InMatchCard` panels when `pm.Open` / context binding requires them.
2. **Fix match phase & overlay handling in `tools/match1_capture.py`:**
   - Restrict `_extract_match_clock` to the match scoreboard element (ignoring static 24-hour timestamps like `26:13` / `15:30`) so kickoff (`Kick Off >>`) is clicked and `00:01+` is confirmed before live-play probing.
   - Always close `FullScreenTeamSelection` (`Cancel` / `pm.Close`) after capturing it so the live 3D match HUD is uncovered, and run `discover` once on the uncovered HUD + at real half-time (`45:00`) and full-time (`90:00`) rather than sleeping `3.0 s` after `match-continue`.
   - Probe pre-match portal cards (`CustomPortalPreMatchAnalysisCard`, `MatchPreparationMessageCard`, `MatchPreviewCard`) **before** clicking `Go To Match`, and `CustomPortalPostMatchFindingsCard` **after** full-time.

---

## 5. Launch Budget Estimate

**`3` launches total** (`1` read-only discovery/dry-run launch across pre-match -> live HUD -> HT -> FT to confirm which of the 22 open cleanly via `pm.Open` vs promoted HUD tab buttons, `1` full `Small`/`Medium`/`Large` capture launch, and `1` spare).
