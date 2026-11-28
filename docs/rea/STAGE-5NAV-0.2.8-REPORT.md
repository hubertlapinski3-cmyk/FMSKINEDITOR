# 0.2.8-scan-nav: club-only load-card guard and Manager post-load confirmation

Build under test: `0.2.8-scan-nav`, source in `inspector/plugin`, built against the FM27 BepInEx interop.
This was a **build-only** task: nothing was installed, launched or clicked. The game may have been open
throughout, and no game process was touched.

## What changed from 0.2.7-discovery

### 1. Load card is guarded on the club name only

The card only shows the club, the game date and `Last Saved`; it does not show the manager or the save name.
`nav-policy.json` now carries the flag:

```json
"clubOnly": true
```

`LoadCard.Guard` therefore requires only `clubMarker` (`Borussia Dortmund`) from the captured card text.
`managerMarker` (`Manager`) and `saveMarker` (`Manager - Borussia Dortmund`) remain in the policy as
expected values (and are still required when `clubOnly` is `false`). There is still no `Last Saved` timestamp
in the guard: the date changes with every save.

A card whose captured text lacks the club is refused before dispatch:

- fault kind `load_card_guard`;
- the message names the missing `club='Borussia Dortmund'` and the captured text;
- the card is **never clicked** (`Guard` runs before `MarkClicked` / any dispatch in both `Actions.ClickCore`
  and `Panels.NavigateClick`).

### 2. Post-load confirmation is the career's own Manager text

After a successfully dispatched load-card click the deferred wait (`LoadCard.AfterClick`) reads the live UI
text and confirms only when:

- the load card is gone (`requireLoadCardGone: true`), so the card's own text cannot confirm the load;
- the captured text contains `confirmAfterLoad`, which is now `["Manager"]` (title bar / manager profile).

Until then every other write action (`click`, `navigate`, `hover`, `press`, `scroll`) faults
`load_confirmation_pending`. `quit` remains available. `NavPolicy.Validate` refuses a policy whose
`confirmAfterLoad` does not contain `Manager`.

On the 60 s timeout the plugin:

- calls `ForceQuitGame(0)` via `Quit.RequestForced` with **no save call anywhere** in the path;
- logs and action-logs `load_mismatch` with the expected markers, `loadCardGone` and the text seen;
- faults `load_mismatch` and stops.

`diagnostics.loadCardGuard` now reports `clubOnly`, the three expected strings, `confirmAfterLoad`, `waitMs`
and the mismatch rule.

### 3. Version and policy

- `InspectorPlugin.Version` = `0.2.8-scan-nav`.
- `inspector/nav-policy.json` `version` = `0.2.8-scan-nav`, `loadCardGuard.clubOnly` = `true`,
  `confirmAfterLoad` = `["Manager"]`.
- `inspector/README.md` has a 0.2.8 section; 0.2.7 remains as history.
- Tests updated in `tests/test_inspector_plugin_scan_tools.py`.

## Build

`dotnet build -c Release --nologo` in `inspector/plugin`, tail:

```
  Determining projects to restore...
  All projects are up-to-date for restore.
  FM27Inspector -> %USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\inspector\plugin\bin\Release\net6.0\FM27Inspector.dll

Build succeeded.
    0 Warning(s)
    0 Error(s)

Time Elapsed 00:00:00.43
```

Artifact (in `inspector\plugin\bin\Release\net6.0`, **not installed, not staged over the game**):

- `FM27Inspector.dll` **151,552 bytes**, SHA-256 `DF9CC7F3C7AB45E0A8ED50C9D1F2CBB88E094E7B97DA1EEC5D76ED667CFA5C34`
- `nav-policy.json` **6,377 bytes**, SHA-256 `EB804C95DD9B05E9DA58129BB157000A3EA6A175AE909543B9139F3D0B40EE2C`
  (the repo file `inspector/nav-policy.json` has the same size and hash)

## Tests

`python -m unittest tests.test_inspector_plugin_scan_tools -v`, tail:

```
----------------------------------------------------------------------
Ran 25 tests in 0.008s

OK
```

New/updated coverage:

- build version `0.2.8-scan-nav` and policy version;
- club-only guard accepts `Borussia Dortmund` alone (with the game date and `Last Saved`) and refuses a
  card without it, naming the missing club; a strict (`clubOnly: false`) policy still needs all three;
- guard code checks the club unconditionally and manager/save only under `if (!g.ClubOnly)`;
- `load_card_guard` refusal happens before dispatch;
- post-load confirmation requires `Manager` and the load card to be gone;
- `load_mismatch` calls `ForceQuitGame(0)` **without saving** and reports the text seen;
- kept contracts: exact allow/deny lists, policy search order/fail-closed, policy source and sha256,
  `load_confirmation_pending` gates, no bare pooled `ClickEvent`, views/coverage, README 0.2.8.

## Not verified without a launch

- That this start screen's load card really carries the club text `Borussia Dortmund` (the guard now depends on
  that alone).
- That the loaded career's own captured text shows `Manager` within the 60 s wait.
- The three-launch proof, Phase 1 at 2560x1440 and any install remain the caller's steps (watchdog, no
  force-kill). No install or launch was made here.
