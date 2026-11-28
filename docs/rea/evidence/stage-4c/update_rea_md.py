p = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\rea.md"
s = open(p, encoding="utf-8").read()
s = s.replace("# REA handoff - Stage 3 complete (2026-11-18)", "# REA handoff - Stage 3 complete, Stage 4A-4C complete (2026-11-18)", 1)
add = r'''
## Stage 4 (production bundle editing): status

Plan and decisions: `docs/rea/STAGE-4A-ARCHITECTURE.md`. Owner decisions in force: D1 SQLite for registry and graph (JSON for manifests); D2 no automatic backup pruning, explicit cleanup that preserves backups referenced by installation records; D3 install any inventoried bundle that has a verified source copy; D4 tile overlap is a validation error with a recorded override; D5 catalog patching design-only (no code); D6 `studio/` is the only UI.

| Sub-stage | State | Report |
|---|---|---|
| 4A audit and architecture | done | `STAGE-4A-ARCHITECTURE.md` |
| 4B installation profile, bundle inventory, asset registry | done | `STAGE-4B-INVENTORY-REPORT.md` |
| 4C dependency graph and screen view | done | `STAGE-4C-DEPENDENCY-GRAPH-REPORT.md` |
| 4D typed editing and selective rebuild, 4E catalog/CRC/manifest reporting, 4F install/journal/rollback, 4G Studio views | not started | (proposed in 4A section 8) |

New code (all read only): `skin_editor/gameinstall.py` (profile), `inventory.py` (scan), `registry.py` (SQLite per install under `<workspace>/inventory/<install_id>/registry.sqlite`, schema 2), `depgraph.py` (edges, resolution, uses/used_by/reachable/affected), `graphview.py` (UiDocument-style projection); additions to `bundles.py` (`crc32_uncompressed`, `bundle_header`, `open_readonly`), `api/jobs.py` (cancellable jobs), `engine.py` and `api/methods.py`. Engine API (JSON-RPC, CLI `python -m skin_editor rpc ...`): `install.profile_get/select`, `inventory.scan/status/list/get`, `registry.search/get`, `graph.build/status/uses/used_by/reachable/affected/screen`. No Studio view exists yet (4G).

Checked on the installed game, read only (scratch workspace): 585 bundles all valid, 378,672 assets indexed in 26 s (repeat 0.02 s); graph over all bundles in 22 s, 196,199 edges (195,163 resolved, 771 ambiguous, 265 unresolved, 0 failed). Panel `SquadScreen` to layout, inline sheet, `SquadTileCompositionSet`, six compositions and the five Standard tile layouts all reproduce Stage 2D by data, each with the serialized field path.

Baselines now: backend `.\.venv\Scripts\python.exe -m unittest discover -s tests` = 594 tests OK, 42 skipped (use exactly this command; `-t .` or the system Python gives spurious errors); Studio `npm test` = 19 files, 166 tests; Studio production build and lint baseline not re-recorded since 4A (lint has warnings only).

Working-tree rules for Stage 4: the earlier uncommitted work is protected and was verified byte-identical after 4B and 4C (`docs/rea/evidence/stage-4b|4c/protected-files-before|after.txt`): `skin_editor/render/{assets,guids,layouts,sheets}.py`, `skin_editor/uidoc/{build,model,composition,inventory}.py`, `skin_editor/uxml.py` (its only change is the `Layouts` cache key using `asset_hash.sha256_file`), `tests/test_uidoc.py`, `skin_editor/asset_hash.py` (untracked; tracked `uxml.py` imports it, so they must be committed together). 4D will edit `uxml.apply_patches`/`check_patches` (outside the dirty block) and must not disturb that block. Never reset, stash, revert or reformat these.

Facts learned in Stage 4 worth keeping: loading a bundle by path leaves Windows file handles open (a later delete or replace fails), so all inventory/graph reads use `bundles.open_readonly` (bytes); `fm_Data\StreamingAssets\aa` holds 585 `*.bundle` files plus catalog files, `manifest.dat` is one level up in `fm_Data`; existing guard tests require the API table regenerated (`python -m skin_editor methods --markdown`), method names of the form `group.name_with_underscores`, and plain-words rules for engine error texts (`skin_editor/plain.py`).

Open before 4D (owner): an `unknown` affected-bundle result should block a build unless the edit kind resolves it; confirm overlap enforcement lives in the composition adapter.
'''
marker = "## Key evidence locations"
assert marker in s and "Stage 4 (production bundle editing)" not in s
s = s.replace(marker, add.lstrip("\n") + "\n" + marker, 1)
s = s.replace("- Reports and JSON: `docs/rea/STAGE-3[A-G]-*.md`, `docs/rea/stage-3*-*.json`.", "- Reports and JSON: `docs/rea/STAGE-3[A-G]-*.md`, `docs/rea/stage-3*-*.json`, `docs/rea/STAGE-4[A-C]-*.md`.", 1)
s = s.replace("- Raw evidence: `docs/rea/evidence/stage-3[a-g]/`", "- Raw evidence: `docs/rea/evidence/stage-3[a-g]/`, `docs/rea/evidence/stage-4[a-c]/`", 1)
open(p, "w", encoding="utf-8").write(s)
print("rea.md updated")
