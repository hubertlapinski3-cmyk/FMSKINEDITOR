# Stage 4F report: installation transactions, journal and rollback

## 1. Scope and safety statement

**The real Football Manager installation was never written, launched or verified against Steam during this stage.** Every test uses a mock installation and copied synthetic bundles in temporary directories (`tests/test_installtx.py`); the only reads of the real game were the unchanged-control hashes. Verified after the stage: all 590 files under `aa\` are byte-identical to the pre-Stage-4D inventory; `catalog.bin`, `catalog.hash` and `manifest.dat` are untouched; no catalog-write or integrity-bypass code exists anywhere (Stage 4E's design-only note stands). No Stage 4G work was started.

## 2. Repository state before and after

The dirty-file list was recorded before and after (`evidence/stage-4f/dirty-before|after.txt`): the pre-existing uncommitted work (docs, `render/*`, `uidoc/*`, `uxml.py`, `tests/test_uidoc.py`, the untracked Stage 4 modules) is exactly as it was, plus this stage's new files (`skin_editor/installtx.py`, `tests/test_installtx.py`) and the additive edits to `registry.py`, `engine.py`, `api/methods.py`, `plain.py`, `docs/API.md`. No reset, stash, revert or reformat occurred.

**Incident, recorded honestly:** during the first full-suite run, a new engine-level test called `game.select` through RPC on a fixture engine after its `FM27SE_WORKSPACE` redirection had expired, which overwrote the LIVE `%LOCALAPPDATA%\FM27SkinEditor\config.json` with the mock install's path (the full-suite gate caught it at once: `test_m3_exit` stopped skipping and failed, and nine further skips shifted). The game folder itself was never touched - only the Studio's own config file. The config was restored immediately (game_dir/aa_dir back to the real game, workspace_dir back to the live workspace), the test now sets `engine.info` directly and cannot write any config, and the restored state was verified (the suite's skip pattern is back to its baseline and the config is byte-checked unchanged by the re-run). The fixture hazard is recorded in `rea.md` so no future test repeats it.

## 3. Evidence reviewed

`rea.md`; the Stage 4A architecture (sections 6.8, 6.9, the 4F row of section 8, the risk table's backup-retention item); the 4B/4C/4D/4E reports; `docs/API.md`; the existing installer (`install.py`: `_write_set`'s hash-verified backup, `_copy`'s temp-file + `os.replace`, the re-hash, the restore-on-error path, `tamper_status`, `refuse_if_updated`, `install-log.jsonl`); `api/jobs.py` (cancellation semantics); the existing install tests (`test_install_guard.py`, `test_core.py`, `test_images.py`).

## 4. Existing installer functionality reused

Everything destructive reuses the existing foundations: hash-verified backups (the backup copy is hashed and compared before anything else happens), the temp-file + `os.replace` atomic replacement, the re-hash after every write, the refusal when the game is running, and the `install-log.jsonl` record (a completed transaction also appends to it, so the legacy tamper/skinned logic keeps seeing what this app wrote). `install.install` / `install.restore` / `backup.list` / `backup.restore` are **unchanged and still the engine's `install.bundles` / `backup.*` routes** - the transactional path is new API surface for 4G, coexisting with the legacy path (tested side by side on the mock installation). The journal lives in the SAME per-installation SQLite registry as the inventory and the graph (schema 3, additive tables; a 4B/4C-era database upgrades in place, tested).

## 5. Transaction state model

`created -> preflight -> preflight_passed -> backup_in_progress -> backups_verified -> installing -> verifying -> completed`; `preflight -> failed` (nothing was written; the blocked conditions are journalled); `installing/verifying -> rollback_required -> rolling_back -> rolled_back | rollback_failed`; and `manual_intervention` (an explicit recovery decision; nothing is modified). Every transition is a durable SQLite write; no state lives only in memory. A transaction is identified by `tx_id` (UTC + random hex), tied to `install_id`, the package id/dir/schema/project, the profile's game build, Steam build id, catalog SHA-256 and manifest SHA-256, with `created/updated` timestamps, the initiating operation, the approved overrides and the error/recovery fields. A transaction in any of the BUSY states (`backup_in_progress` ... `rollback_failed`, `manual_intervention`) blocks a new one: **no concurrent installation transactions**, and an unresolved `manual_intervention` or `rollback_failed` must be rolled back before anything else installs.

## 6. Journal schema

Registry schema 3 (additive; existing columns untouched): `transactions` (tx_id, install_id, package_id/schema/dir/project, game_build, steam_build_id, catalog_sha256, manifest_sha256, state, created/updated/completed utc, initiating, the full preflight result, the approved overrides, error, recovery) and `file_ops` (tx_id, op_index, rel_path, op, target_path, original_exists/original_sha256/original_size, backup_path/backup_sha256, staged_path/staged_sha256, expected_sha256, actual_sha256, state, replaced_utc, verify, rollback_state, error). Relative paths are the portable identity; `_resolve_target` re-resolves every absolute path and rejects absolute components, traversal, backslashes, non-flat names and anything resolving outside the installation root (never overridable). A human-readable `transaction.json` is written into the transaction's backup folder, but the database stays authoritative.

## 7. Preflight behaviour

`preflight(ws, profile, build_dir)` is READ ONLY (asserted by tree-hash comparison around it, directly and through the API). It loads the package with the 4E `read_package` (schema 1 and 2), reads the build report, refuses a failed structural gate, and returns `{ready, blocked, warnings, required_confirmations, file_operations, target_profile, package_identity, integrity_summary, diagnostics}`. Per file: safe-path resolution, the package file's presence and SHA-256, the target's existence and identity (`stock` / `already_this_package` / `installed_by_this_app` - from the legacy install log AND the journal - / `changed` / `missing`).

## 8. Package and installation identity validation

Blocked by default, never confirmable: stale installation identity (`gameinstall.drift`: catalog, catalog hash, manifest, executable size, unity version, install id), a stale game build (the package's `game_build` differs - two builds must not mix), an invalid/unsupported/incomplete package, a missing or corrupt package file, a failed gate, a duplicate output, an unsafe path, a missing target, and an unfinished earlier transaction. Blocked with an explicit, recorded resolution path: `changed_target` (the one overridable condition; the CURRENT state is backed up before replacement and the override is journalled and written into the `installs` record). Package vs profile identity (game build, Steam build id where known, catalog/manifest identities) is recorded in the transaction, and the preflight re-checks the profile against the folder as it is NOW.

## 9. Stage 4E integrity-warning handling

The package's integrity sections are reported per file with the states kept distinct: a catalog or manifest CRC **mismatch** is a WARNING requiring explicit confirmation (with the Stage 3G caveat text: observed, not guaranteed; the exact retry path was not observed); missing/ambiguous records, unsupported parsers, parse failures, stale identities and not-checked are plain warnings, never passes, never blocks. Only `catalog_crc_mismatch`, `manifest_mismatch` and `changed_target` are confirmable; anything else offered as a confirmation is refused outright ("unknown confirmations").

## 10. Backup creation and verification

Per file, before any replacement: copy to `backups/<install_id>/<tx_id>/files/<rel>` (temp + `os.replace` + fsync), hash, compare with the preflight original, journal `backup_verified` with the backup path and hash - the original stays untouched until the backup verifies. Backups are never pruned, never overwritten across transactions (the tx directory is unique), and a transaction that creates a file with no original journals `original_exists = 0` (rollback then removes it only if it still is the transaction's own output). The legacy `backups/<timestamp>` sets are untouched by the transactional path.

## 11. Atomic replacement implementation

Per operation: re-validate the target's current SHA-256 against the preflight value (a changed target is a conflict - stop, never overwrite), copy the package output to `.<name>.tx-<tx>.tmp` IN the target's directory (same filesystem), fsync, hash against the package SHA-256, journal the `staged` state BEFORE the replacement, `os.replace`, re-hash the target, journal `replaced` + the verification AFTER. There is no non-atomic fallback: if staging or replacement fails, the transaction rolls back. `os.replace` is atomic on NTFS; no claim is made beyond that (see limitations).

## 12. Multi-file transaction behaviour

Each file is one journalled operation with its own staged/verified state. A failure at ANY point (target changed, staged corruption, post-write hash mismatch, a simulated second-stage corruption in the tests) routes the whole transaction through `rollback_required -> rolled_back`, and the transaction is reported as rolled back only after every original is restored AND verified. A cancellation before a destructive step leaves a clearly journalled recoverable state (never completed); a cancellation after the first of several replacements was tested: the journal shows exactly one replaced file, the recovery scan offers rollback or resume, and rollback restored both files.

## 13. Rollback behaviour

Per file, idempotently: an already-restored file is only re-marked; the backup is verified (missing or corrupt -> `rollback_failed`, the file is NOT overwritten by a corrupt restore); a target that changed independently after installation is NEVER overwritten (`conflict`, `rollback_failed`, manual intervention); a file the transaction created is removed only if it still holds the transaction's output. Rollback of a COMPLETED transaction also works (explicit history rollback), updates the `installs` record's rollback status, and a rolled-back transaction stays rolled back when asked again.

## 14. Crash recovery behaviour

`recovery_scan` is READ ONLY: for every unfinished transaction it compares the journal against the actual hashes on disk and returns per-transaction conflicts, safe actions and a recommendation (`rollback` when nothing was written; `resume` or `rollback` when the mid-state is consistent; `complete` when every file is already replaced and verified; `manual` on any conflict). `recover` is an explicit action: `rollback`, `resume` (refused unless the scan-proved consistency holds; replaces only the files the journal says are still pending; a completed transaction is never accidentally re-installed), or `manual` (marks the state, modifies nothing, and still blocks new transactions until resolved). Recovery decisions were verified from a **fresh database connection** and from a **real separate process** (a `python -c` child re-opening the registry and reproducing the scan), and the operations are idempotent (repeat rollback, repeat resume).

## 15. Manifest `installs` array implementation

On completion the record (tx_id, install_id, game build, Steam build id, timestamp, status, per-file original/installed hashes and backup references, integrity warnings, approved overrides, rollback status) is appended atomically (tmp + `os.replace`) to `package.json` **when it is schema 2** (a schema 1 package is left untouched - its compatibility is not modified - and the reason is recorded) and to `build-manifest.json` (when present), with unknown fields preserved (tested). A rollback updates the record's `rollback` field. If the manifest cannot be read or written, the failure is recorded in the transaction's `recovery` field and the journal remains the authority: **the transaction history is never erased by a manifest failure** (tested with an unreadable build-manifest; the transaction still completed and package.json still received its record).

## 16. API and CLI changes

Seven methods (named parameters, schema-checked; `install.apply`/`install.rollback`/`install.recover` are cancellable jobs; `install.preflight`, `install.history`, `install.transaction`, `install.recovery_scan` are read-only calls): `install.preflight`, `install.apply` (`confirmations` is the explicit, narrowly scoped override list), `install.history` (with the recovery-required transactions listed first), `install.transaction`, `install.rollback`, `install.recovery_scan`, `install.recover` (action `rollback|resume|manual`). `install.status` and `install.backup_verify` from the brief's candidate list were deliberately NOT added - `install.history` + `install.transaction` carry both (substitution recorded). CLI: `python -m skin_editor rpc install.preflight '{"project": "..."}'` etc. `docs/API.md` regenerated (162 rows); plain-words rules added for every new refusal (the blocked conditions, the confirmations, stale builds, changed targets, unsafe paths, corrupt backups, no such transaction, manual intervention). Cancellation during a job is honoured only before a destructive step, leaves a journalled recoverable state, and the job is reported cancelled - never done.

## 17. Tests added and executed

`tests/test_installtx.py`, 30 tests, all passing on this machine, every one on mock installations in temporary directories with copied synthetic bundles:

- preflight (10): a valid package against stock targets; integrity mismatches as confirmable warnings with the Stage 3G caveat; integrity-less and schema 1 packages; broken packages (missing file, wrong hash, no package.json, unsupported schema); duplicate outputs; traversal and absolute paths; a stale game build and a stale installation identity (never confirmable); a missing target; a changed target (the one overridable condition); and preflight's read-only proof by tree hashes.
- apply (8): a successful multi-file install with verified backups, journal states, both `installs` arrays, unknown fields preserved and the legacy log entry; unapproved and unknown confirmations (nothing written); a stale build refusal; the game running; a changed target with its recorded confirmation (the CURRENT state was backed up); a mid-flight target change and a corrupted staged file (driven at the journaled boundary - both stop before replacing); a failure after the first of two replacements (a flaky second stage) ending `rolled_back` with both originals verified; a cancel before any replacement leaving a recoverable state that then blocks a second transaction; a cancel between replacements leaving a journalled mid-state that the scan assesses and a rollback restores; and a manifest-write failure that never erases the history.
- rollback (4): a completed transaction restored and verified with the `installs` record updated (and idempotent on repeat); a corrupt backup failing without overwriting; an independently changed target preserved; a transaction-created file removed only if it still is the transaction's output.
- recovery (6): interruption after the backup (rollback recommended, both originals intact); a mid-install interruption resumed to completion with the installs record written, and the completed transaction refusing a second resume; an independently changed target making the scan say `manual`, refusing resume, and the rollback leaving the user's change alone; the journal read back by a REAL SEPARATE PROCESS reproducing the state and the scan; recovery from a fresh connection; and `manual` intervention modifying nothing while still blocking new transactions until rolled back.
- engine (2): the whole surface over JSON-RPC (preflight read-only by tree hashes, apply as a job, history, transaction, rollback, the empty scan), and the LEGACY `install.bundles` route still working side by side.

## 18. Quality-gate results

Backend `.\.venv\Scripts\python.exe -m unittest discover -s tests` -> **694 tests OK, 42 skipped** (the 4E baseline of 664 + 30 new; the 42 are the pre-existing build-mismatch/environment-conditional skips). Studio `npm test` -> 19 files, 166 tests passed (unchanged; no Studio file was touched - 4G owns the views). `docs/API.md` regenerated (162 rows), guard tests green.

## 19. Protected-file verification

SHA-256 and line counts identical before and after for all eleven protected files (`evidence/stage-4f/protected-files-before|after.txt`, `fc` clean). `uxml.py` untouched; the `uxml.py` ownership boundary unchanged.

## 20. Game-installation integrity verification

All 590 files under `aa\` byte-identical to the pre-Stage-4D inventory (re-hashed file by file after the stage). No test wrote outside its temporary directory (the engine-level tests' writes are tree-hash-verified to their own mock installs).

## 21. Known limitations

- **No power-loss claim.** The journal's durability relies on SQLite commit semantics and the fsync on every staged/backup copy; actual power-loss or machine-crash behaviour was NOT tested (the interruption tests simulate the boundary states by driving the journaled steps and by a real separate process reading the journal).
- The multi-file replacement cannot be one filesystem transaction; recovery covers it, but a crash between replacements leaves a real mid-state (journalled, recoverable, tested).
- A garbage (non-bundle) file in the first alphabetical target slot degrades `gameinstall.describe_install`'s unity-version probe, which surfaces as a stale-identity block - honest but coarse: the tests tamper with valid bundle bytes.
- The `changed_target` override backs up and replaces the file's CURRENT state; it is deliberately narrow, but it exists (the never-overridable list is enforced by test).
- Cleanup of old backups/transactions is deliberately NOT implemented (retention is unconditional); a future explicit-cleanup operation remains work for a later stage.
- `resume` trusts the preflight record stored in the transaction; a resumed install does not re-run the full preflight (the profile drift is re-checked only through the recovery consistency checks, not `gameinstall.drift`).

## 22. Remaining risks

- Runtime behaviour of a replaced bundle remains evidenced only by Stage 3G; the transactional installer changes nothing about that claim and reports the mismatch warnings on every install.
- The `install.bundles` legacy route and the new `install.apply` route coexist; the Studio must pick one per surface (4G should use the transactional path; the legacy route remains for compatibility and is tested unchanged).
- A user manually restoring files under a busy transaction can force `rollback_failed`; the journal then requires explicit recovery, which is the designed behaviour, not a repair.

## 23. Stage 4G handoff

The Studio views can be built entirely from: `install.preflight` (ready/blocked/warnings/required_confirmations/file_operations/integrity_summary - one screen shows exactly what will happen and what must be confirmed), `install.apply` (a job whose result is the transaction view; confirmations are the recorded override list), `install.history` + `install.transaction` (the audit trail with per-file states and backup paths), `install.recovery_scan` + `install.recover` (the recovery screen with safe actions and recommendations), and the Stage 4B/4C/4E read-only surfaces for the inventory, graph and integrity columns. No frontend work was done in this stage.

## Capability table

| Capability | Status | Evidence | Limitations |
|---|---|---|---|
| Package preflight | Confirmed by automated tests | 10 preflight tests incl. read-only proof by tree hashes | preflight of the game folder depends on the profile probe (a garbage first bundle degrades it) |
| Installation identity validation | Confirmed by automated tests | stale build, stale catalog identity, busy-transaction tests | Steam build id is compared when the profile records one |
| Integrity warning handling | Confirmed by automated tests | mismatch -> confirmable warning with the Stage 3G caveat; missing/ambiguous/unsupported stay warnings | the caveat is one scenario's evidence, never a promise |
| Persistent journal | Confirmed by automated tests and actual process restart | fresh connection + a real separate process re-reading the journal | no power-loss test; SQLite/fsync durability assumed, not proven |
| Backup creation | Confirmed by automated tests | verified per file before any replacement | none |
| Backup verification | Confirmed by copied-file tests | corrupt/missing backup cases refuse to restore | none |
| Atomic replacement | Confirmed by automated tests | temp + fsync + os.replace, re-hash after every write | NTFS/`os.replace` semantics; no other filesystem tested |
| Multi-file transactions | Confirmed by simulated interruption | failure after the first of two replacements ends `rolled_back`, both originals verified | not one filesystem transaction; recovery covers the gap |
| Post-install verification | Confirmed by automated tests | a transaction is completed only after the final all-files pass | none |
| Rollback | Confirmed by automated tests | exact-restore verified, idempotent, conflicts preserved, created-file rule tested | none observed |
| Crash recovery inspection | Confirmed by automated tests and actual process restart | scan at three boundary states + the separate-process test | assessment quality depends on the journal's completeness |
| Crash recovery execution | Confirmed by simulated interruption | resume to completion, rollback after interruption, manual marking, all idempotent | power loss between file operations not tested |
| Manifest `installs` array | Confirmed by automated tests | append (schema 2 only), atomic, unknown fields preserved, rollback status update, write-failure keeps the journal | schema 1 packages are never modified |
| Transaction history API | Confirmed by automated tests | `install.history` / `install.transaction` over JSON-RPC | read-only |
| Backup history | Confirmed by automated tests | backup paths and hashes in every operation row; no pruning anywhere | explicit cleanup is future work |
| Protected-file verification | Confirmed | hashes identical before and after (all eleven files) | none |
| Game-installation integrity | Confirmed | all 590 `aa\` files byte-identical after the stage | none |

Evidence: `docs/rea/evidence/stage-4f/` (protected-file records, dirty lists). Tests: `tests/test_installtx.py`.
