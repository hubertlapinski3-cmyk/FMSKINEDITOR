# Review point: layout dump freshness before the finding-5 join work (2026-11-18)

Checked before any UiDocument generalisation work, because a stale dump invalidates the join's later numbers.

## The check

- The live workspace (`%USERPROFILE%\AppData\Local\FM27SkinEditor`) holds the re-read 27.1 snapshot (Stage 4G):
  reference catalog `ccf4d25f06156f55e54a3548a6a2bb2d`, 67 reference bundle hashes.
- The B-era `fmlayout-index/2` dump stored as `layout/current.json` (game_build `27.0.1.2503222`,
  catalog `dfa1892e861eef5fd9c26d5c909a552f`) reports **`stale`**, not fresh
  (`layout_dump.staleness`: the dump's catalog hash differs from the snapshot's reference).
- Cross-check with the live file hashes, not only the recorded ones: the two bundles the snapshot actually
  holds (`ui-styles_assets_common`, `ui-styles_assets_default`) hash to exactly the reference values and DIFFER
  from the dump's recorded hashes (`21a642f5...` vs `8a95687e...`, `28d4f719...` vs `44f92ef5...`). So the
  recorded-reference comparison and the live files agree; the B dump cannot pass as fresh against the re-read
  C snapshot by either route.

## The review point's conditional

"If the B-era dump still reports fresh ... fix the staleness comparison to use the live hashes." It does not:
`staleness()` correctly refuses it (status `stale`, catalog mismatch). The conditional fix is not triggered;
no change was made to `layout_dump.staleness`. (For the record: `staleness` compares against the snapshot's
RECORDED reference hashes; if a snapshot were re-read without re-recording the reference, the comparison could
be misled - that state does not exist here, and the two changed bundles were verified against the live files.)

## The assembler decision

- A C dump already exists: `Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json`
  (exported 2026-11-17 from the C sqlite index plus the set-C bundles; 7,487 layouts, 134,674 elements,
  1,834 compositions incl. `SquadComposition-Standard`, 5,050 tiles).
- It validates with **0 errors** and reports **`fresh`** against the re-read C snapshot (catalog matches;
  every one of its 18 source bundles is present in the 67-bundle reference with an equal hash).
- Decision: **the assembler gets the C dump.** No rebuild was needed; reading composition bundles directly for
  cells is NOT added (the dump is the derived assembly input, cross-checked cell by cell at export time, and
  the uidoc build already reads the composition's serialized bundle object directly for optional slices,
  placement bindings and instantiation order). The C dump was imported into the live workspace
  (`layout_dump.import_dump`; the B dump it displaced is preserved as `previous.json` and archived at
  `Documents\FMSKINSTUDIO\layout-dumps\B-stored-backup-20261117`), so the Studio's staleness status and the
  screen assembler read 27.1 data.

Script: `dump-freshness-check.py` (read-only on the game; writes nothing outside the workspace's layout folder
and this evidence folder).
