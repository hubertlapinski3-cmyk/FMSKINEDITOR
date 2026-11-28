# Stage 4G report: Studio integration

## 1. Scope and safety statement

**No backend module was changed** (the dirty-file record confirms: this stage's edits are entirely under `studio/` plus this report). The real game installation was never written or launched; the new views were driven only against mocked RPC in tests. All 590 files under `aa\` remain byte-identical to the pre-Stage-4D inventory (re-verified by full hash after the stage), and the eleven protected backend files are byte-identical before and after (`evidence/stage-4g/protected-files-before|after.txt`, `fc` clean). The legacy `install.bundles` / `backup.*` routes and their UI (the Build panel, "Put it in the game") are untouched and remain the Simple-mode story; the new views are Advanced-mode additions. No Stage 5 work was started.

## 2. Views and workflows implemented

Two new Advanced views, wired into the existing tab-letter navigation (no restructuring, no new navigation model):

**A — Assets and dependencies (`Explore.tsx`, nav key "A", read-only).**
- **Installation profile**: the selected installation's path, game build, Steam build id, installation identity, the profile's problems, and a clear stale-identity warning when `install.profile_get` reports drift; inventory status (bundles by state, asset count, last scan) and the catalog line (records parsed, CRC-status annotation time, a stale-identity badge).
- **Asset inventory and search**: `registry.search` by name and type; the results table shows name/type/bundle/PathID; empty and no-match states are explicit.
- **Asset detail**: `edit.read` through the typed adapter - the adapter's name, evidence status, structured summary and limitations, or the explicit "no adapter owns this object type" answer (never an invented capability).
- **Dependency exploration**: `graph.uses`, `graph.used_by` and `graph.affected` (always as the value-edit kind the adapters actually support) with resolved / ambiguous / unresolved resolution badges, reasons shown, ambiguous candidates all listed, and derived edges labelled.
- **Typed adapters**: the full `edit.adapters` table - properties, limitations and the evidence status of each adapter, so unsupported capabilities are visibly unsupported.
- Read-only jobs (inventory scan, graph build) run through the job system with the shared busy indicator.

**B — Install into the game, transactional (`Install.tsx`, nav key "N").**
- **Build review**: `build.review` shows the plan (adapters, sections, snapshot membership, notes), the Stage 4D findings (including a tile-overlap error as a hard refusal), and buildability displayed SEPARATELY from installation readiness.
- **Preflight**: `install.preflight` state (ready / blocked / needs confirmation), blocked conditions listed (never confirmable), warnings with the **Stage 3G caveat shown wherever a catalog CRC mismatch is presented** ("observed, not guaranteed - not a promise"), the per-file operation table with target states, and per-bundle catalog + manifest integrity statuses with the full distinction set (match = green, mismatch = red, missing/ambiguous/unsupported/not-checked = neutral warning states - a missing record is never a match).
- **Explicit confirmations**: each required confirmation is its own checkbox; the Install button stays off until every one is checked, and `install.apply` receives exactly the checked list.
- **Installation**: `install.apply` as a job with the shared progress overlay; the destructive action is behind a `confirm()` that says what is backed up and how recovery works; a failed job shows the plain sentence, a cancelled job says plainly that the transaction is recorded unfinished and points at the recovery list.
- **Transaction history**: `install.history` with recovery-required transactions first; `install.transaction` detail shows per-file operation states, verification results, original/installed hashes and the verified backup reference; a completed transaction offers its own explicit rollback.
- **Recovery**: `install.recovery_scan` (read-only) lists unfinished transactions with the journalled progress (N of M files replaced), conflicts, the recommendation, and the safe actions; Roll back / Resume / Needs-a-person are explicit buttons - Resume is disabled unless the scan proved it safe - each behind its own confirmation dialog and each routed through `install.recover` with exactly one recorded action.

## 3. Backend API methods consumed

`install.profile_get`, `catalog.status`, `inventory.status`, `inventory.scan` (job), `graph.build` (job), `registry.search`, `edit.adapters`, `edit.read`, `graph.uses`, `graph.used_by`, `graph.affected`, `build.review`, `install.preflight`, `install.apply` (job), `install.history`, `install.transaction`, `install.rollback` (job), `install.recovery_scan`, `install.recover` (job), plus the shared `jobs.get` polling and `app.explain` for plain-words failures. No backend method was added, changed or bypassed; the frontend adds no validation of its own beyond disabling buttons the backend would refuse anyway (the backend stays authoritative - the disabled state is derived from the backend's own preflight result).

## 4. Components and navigation changes

New files: `studio/src/Explore.tsx`, `studio/src/Install.tsx`, `studio/src/Explore.test.tsx`, `studio/src/Install.test.tsx`. Edited: `App.tsx` (two `View` union members, two nav buttons "A"/"N", two `Guard`-wrapped renders - the existing crash guard, so a view error never blanks the window), `index.css` (a small addition: the results table, status chips and the recovery/transaction rows; all existing styles reused otherwise). The views follow the existing conventions exactly: `rpc()` from `engine.ts`, `say()` into the output log, `sayOf`/`sayOfJobError` for plain-words errors, the shared busy overlay, `data-testid` hooks, and `key`-based remounting. Simple mode is unchanged.

## 5. Tests and quality-gate results

**`npm test` (tsc -b + vitest): 21 files, 191 tests passed** - the previous 166 plus 25 new (11 in `Explore.test.tsx`, 14 in `Install.test.tsx`), all against mocked RPC responses and fixtures, none touching a real installation:

- profile selection, build/Steam id/identity display, stale identity and profile problems, a refused profile read (plain sentence, not a blank screen);
- inventory search with filters (the parameters actually sent are asserted), the empty state;
- adapter listing with properties, limitations and evidence; an unadapted asset says exactly that;
- dependency exploration: resolved/ambiguous/unresolved badges, reasons shown, every ambiguous candidate kept, the affected-bundle query always sent as a value edit;
- build review: buildability vs installation readiness separate, a tile-overlap finding rendered as the build refusal it is;
- preflight: ready enables install; a hard block disables it with no confirmation offered; mismatch warnings require their explicit confirmations with the Stage 3G caveat, and install stays off until every one is checked; a refused preflight shows the plain sentence;
- integrity status distinctions asserted per status chip;
- apply: only the checked confirmations are sent (asserted on the wire); the confirm dialog itself must be agreed to (no call when refused); a failed job shows the plain failure, a cancelled job says the transaction is recorded unfinished;
- history and transaction detail: per-file operations, verification, original → installed hashes, the verified backup reference;
- recovery: the assessment (progress, conflicts, recommendation), Resume disabled when not proven safe, an explicit recover action goes through the job with exactly its recorded action, and a completed transaction's rollback is confirm-gated.

**Production build**: `npm run build` succeeds (first run since 4A; the bundle builds clean). **Lint**: warnings only - three new warnings of the kinds the existing baseline already carries (`set-state-in-effect` in Install.tsx, matching App.tsx/Tiles.tsx; `only-export-components` for the exported `statusClass` helper in Explore.tsx, matching Render.tsx). **Backend**: no backend code changed; the full backend suite was re-run as final insurance - **694 tests OK, 42 skipped** (the 4F baseline, unchanged).

## 6. Known limitations

- The two views are Advanced-mode only; Simple mode keeps the native "Put it in the game" story (deliberate - the Simple surface makes no claims about game files).
- The Install view reads the project's LATEST build (as `patcher.latest_build` defines it); a specific older package cannot be selected for transactional install from the UI yet.
- The Explore view shows the first 50 search results per query (the API is paged; no paging UI yet).
- Job polling is the shared `jobs.get` pattern (no SSE subscription in the new views; the existing views poll too).
- Recovery "Resume" and the completed-transaction "Roll back" are the only actions surfaced per transaction; `install.transaction` details cover the rest (per-file hashes, backups, errors) read-only.

## 7. Deferred functionality

- Selecting an arbitrary package (not just the latest build) for a transactional install.
- An explicit, safeguarded backup-cleanup screen (Stage 4F deferred the backend cleanup operation; nothing to build a view on yet).
- A catalog-integrity browser per bundle beyond the status chips (the counts and per-bundle statuses are in `inventory.list`, which the existing Checklist/packages view does not yet surface in the new design).
- Paging in the asset search results.

## 8. Protected work and game files

Confirmed: all eleven protected backend files byte-identical before and after; no backend source changed at all this stage; all 590 `aa\` game files byte-identical to the pre-4D inventory; `catalog.bin`, `catalog.hash` and `manifest.dat` untouched; the legacy install routes unchanged and still tested. `rea.md` is updated with the completed Stage 4 handoff.
