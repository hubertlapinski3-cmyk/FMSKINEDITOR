# RC-FIX7 plan (no code in this task)

Scope: the five items the owner listed after publishing 1.6.0-rc.3, plus three follow-ups found while
shipping it. Each step states the evidence to start from, the change, and how it is accepted. Nothing here
is implemented yet.

## 1. Close the 22 Nov install transaction safely

Evidence (read this session):
- `backups\9762c3bb3aaf8a94\20261122T203634Z-b85d3802\transaction.json`: `state: completed`, four ops,
  every op `already_installed` with `actual_sha256 == expected_sha256`.
- The app still reports `state rollback_failed` (the inventory registry row disagrees with the transaction
  file), so `installtx.preflight` refuses with "an earlier installation transaction ... is unfinished".

Plan:
1. Run `install.recovery_scan` (read-only) and record its per-file assessment and `safe_actions`.
2. Show the owner that report and the transaction file side by side; ask for the action explicitly.
3. Only after approval call `install.recover`. Prefer the action the scan proves safe. Because every op
   was a no-op, rollback restores byte-identical files; `resume` is never the right action here.
4. Re-run `install.recovery_scan` and confirm the transaction is settled and Apply is unblocked.
5. Never launch the game or Steam Verify as part of this.

Accepted when: the scan reports no unfinished transaction, the four bundle hashes are unchanged, and the
install page no longer shows the stale warning.

## 2. Refresh the install profile for 27.1.1

Evidence: the recorded profile still says Steam build `26620374`, catalog `7e83abcb…`; the game is build
`26797085`, catalog `bc824c38…` (27.1.1). This is why "the game folder no longer matches its profile"
appears.

Plan:
1. Read the current aa identity (catalog.hash, catalog.bin, settings.json) read-only.
2. Re-record the profile for the detected install (same install id), keeping the old profile row for
   history rather than overwriting it.
3. Verify `install.profile_get` shows the new build id and the drift list is empty.

Accepted when: Explore shows build 27.1.1/Steam 26797085 with no drift, and `tamper` stays `clean`.

## 3. Bundle-install warnings only in bundle contexts

Evidence: `installtx.preflight` raises `stale_installation_identity` and `incomplete_transaction`; the UI
shows them on the Install/Explore surfaces and they read as if they also block Custom Layouts.

Plan:
1. Keep the two checks in `installtx.preflight` unchanged (they are correct for installing bundles).
2. Tag those findings with their context (`bundle_install`) in the API result.
3. Render them only on the Install/Explore pages; Custom Layouts preflight/Apply shows only its own
   `layouttx` findings.
4. Add a UI test that a Custom Layouts Apply is not blocked by a `bundle_install` warning.

Accepted when: with a stale bundle transaction present, Custom Layouts Apply still works and the warning
is visible only on Install/Explore.

## 4. Fix the tint on Tactics Body

Evidence: `nav.tile_tokens` returns 7 tokens and 1 literal for the Tactics tile, but the tint filters
schematic nodes by name/classes and finds no node to paint, so nothing is tinted.

Plan:
1. Make `render_schematic_from_uxml` carry the same node identity the colour walk uses (stable key, not
   only the first six classes).
2. When a colour paints the tile root or a container with no child match, tint that container's box as a
   single node instead of nothing.
3. Keep the rule that a colour never tints the whole tile unless the engine says the root carries it.
4. Add a regression test with the real snapshot for Tactics (at least one tinted node) and a synthetic
   test for the no-match fallback.

Accepted when: selecting each Tactics token tints at least the nodes the engine lists, and the other
three tiles keep their current node sets.

## 5. Colours panel shows every entry, with the engine's count

Evidence: the panel renders `tokens.slice(0, 12)`, so a 24-token tile shows half.

Plan:
1. Remove the slice; render all tokens then all literals.
2. Show a header count computed from the arrays: "n colour tokens · m literals", matching the engine's
   `len(tokens)`/`len(literals)`.
3. Keep the empty state when both are zero.
4. Add a Studio test that a 24-token response renders 24 rows and the header reads 24.

Accepted when: Messages shows 24 tokens + 1 literal and the header matches, with no pagination hidden.

## Follow-ups found while shipping rc.3

- **Pre-push hook is over-broad.** It refuses any commit reachable from `stage5-local`, which includes the
  sanctioned release lineage; `release/1.6` had to be pushed with the owner's explicit authorization.
  Plan: allow `release/*` when the marker is absent and the branch tip is not `stage5-local`, while keeping
  all three refusals for other refs. Test the hook in a scratch clone.
- **Installer provenance** is now stamped (commit + build time in the sidecar, About and `app.state`);
  RC-FIX7 should record the stamp in the release asset name or notes as well.
- **Release notes encoding** was corrupted (UTF-16 with replacement bytes); rewritten as UTF-8 for rc.3.
  Keep future notes UTF-8 and add a check that the file decodes cleanly.
