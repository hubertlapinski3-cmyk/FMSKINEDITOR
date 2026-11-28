# Stage 5E-5I addendum report: the Golden Boy evidence applied (2026-11-18)

**Scope:** the ADDENDUM to the stage 5 plan (Golden Boy evidence, 2026-11-18), implemented on top of the
completed 5C2/5D work and the 5E gestures. Read-only on the third-party skin; the skin's files stay outside the
repository (`%USERPROFILE%\Downloads\1 Game Files`) and no part of their content enters FM Skin Studio output.

## 1. Step 1's new read-only task: the Golden Boy diff

The skin's ten 27.1 bundles were diffed against the archived stock set C with the Stage 4 three-layer
`bundlediff` (`docs/rea/STAGE-5-GOLDENBOY-DIFF.md`, script + structured JSON under `evidence/stage-5join/`).
The first version of the diff tool had three bugs (cells matched by index instead of by element id; the
skin-side layout decode rooted at the stock folder; the remapper MAPPINGS not read from the raw element tree) -
caught by checking the tool against the owner's independent reading of the skin's files, fixed, and now
**all five of the owner's facts reproduce** (`goldenboy-verify.py`: "ALL FIVE FACTS: REPRODUCED"). Corrected
headline: the object SET is unchanged in every bundle; 605 changed objects - 8 compositions (16 cells ADDED,
6 removed, 35 `m_location` changes, 23 `m_maxSize` changes, 4 `m_minSize` changes), 357 layouts decoded
(45 rewritten; BindingRemapper elements 435 → 458, the MAPPINGS changed in 23 layouts), 229 inline/stylesheet
objects (638 rules appended, 0 removed; `AlwaysAppliedStyleSheet` +111), 7 raw texture/asset objects, and 2
tile descriptions each GAINING one configuration (KitsBlockDescription +2x2 → PlayerHierarchyTile_2x2;
MyProfileCoachingInfoVerticalBlockDescription +4x2 → MyProfileCoachingInfoVerticalBlock). Structure and counts
only. The same comparison tooling checks our own builds, so the tool fix matters beyond this diff.

## 2. Step 2's two new reads in the composition reader

`uidoc/composition.py` gained `read_descriptions`: every cell's `m_minSize`/`m_maxSize` and each tile
DESCRIPTION's full configuration list - sizes, type, the AssetRef GUID and the same-bundle Asset PPtr - read
from the composition's bundle, with an explicit record for anything unreadable. `uidoc/build.py` materialises
them: `composition.cell_configurations` on the document, and in the graph a `tile_description` node per
description with `has_tile_description` edges and a `references_layout` edge for EVERY layout a configuration
points at (GUID-resolved or same-bundle PPtr; an unresolvable reference is a named gap,
`DESCRIPTION_LAYOUT_REFERENCE_UNRESOLVED`). The independent inventory collects the same category and the same
layout references straight from the bundle, so the participating set and the graph STILL agree in both
directions (`tests.test_uidoc_squad` green; the Gate B figures unchanged - 91/91, 87 matched, 4 ambiguous, 0
unmatched). The engine's `uidoc.join` now carries `cell_configurations`.

## 3. Step 5's reclassification: resize and add-tile are candidates

`skin_editor/playops.py`: `ResizeNode` and `AddCell` are CANDIDATE operations (safety class `candidate`,
translation marked `candidate: true` with the runtime test each one waits for). ResizeNode carries the cell and
the new `m_maxSize`; AddCell must REUSE an existing description and configuration (a new description is an
identity/reference change under D1'). `ReorderNode` and a generic non-tile move stay refused with their reason.
The backend checks run at gesture time and at review/build:
- `playground.validate_move` with `resize: true`: the same D2 overlap check without the move-only size block;
  the dump's limits become warnings because the writer edits `m_maxSize` with the edit.
- `playground.validate_add` (new): the new element id is unique within the composition, the new rectangle
  overlaps no cell, and the named description and configuration index exist (checked against the built
  document's `cell_configurations`).
- `playops.validate` re-checks the candidate at every `add_operation`, and the projection records the candidate
  flag and its payload.

Studio: the tile's corner handle now RESIZES in grid units with the live gate and records a `ResizeNode` on a
valid drop; an "add tile" mode picks a description and configuration, clicks a free grid position, is gated by
`validate_add`, and records an `AddCell`. Both say on screen that they are preview-only until their runtime test
passes. Reorder and non-tile moves keep their refusal at the point of the gesture.

## 4. Step 7's wording change (routing unchanged, reason updated)

`playops.route_of` states the routing by what has been PROVEN: token and scoped-rule (and asset) edits take the
skin-folder route by default (it changes no game file); tile geometry (MoveNode and the two candidates) takes
the bundle route (build.review → the schema 2 package → install.preflight with the Stage 3G caveat). The
statement that stylesheet bundle edits on 27.1 have never been tested is REPLACED by: third-party evidence (the
Golden Boy 1.0.6 diff, built for 27.1) indicates that style, layout, tile-layout and texture bundle replacements
load - but this project has not observed it. The bundle route for sheets stays blocked until this project's own
test (step 8 B) passes (`playops.route_blocked_for_sheets`).

## 5. Step 8: three separately approved tests

`docs/rea/STAGE-8-RUNTIME-TESTS-PLAN.md`: test A (the Squad Standard tile move, as planned), test B (one sheet
edit through the bundle route - closes the Stage 4 owner item), test C (one resize through m_maxSize on a
single tile, checked at the window width that activates its composition). One change per launch; each with the
full transactional install and rollback; every rollback ends with all 590 `aa\` files matching the stock
inventory.

## 6. Milestone 5I

`docs/rea/STAGE-5I-PLAN.md`: the writers for the newly evidenced kinds in order (resize by m_location +
m_maxSize; AddCell from an existing description and configuration; AddConfig on a tile description; then layout
tree and BindingRemapper edits after coordinating with `uxml.py` and documenting the known-good binding paths).
Reusing an existing layout's GUID for new content is an identity and reference change under D1': it blocks
until `graph.used_by` lists every other user in the build review, with any override recorded. The Golden Boy
case (PlayerHierarchyTileDescription in PlayerReportPersonalTileSet still pointing at the repurposed layout) is
the standing test case. Each writer becomes buildable only after its own owner-run runtime test.

## 7. Tests and quality gates

Backend: `tests.test_playops` 19 (the candidate kinds validated with their checks; ReorderNode and the generic
move stay refused), `tests.test_playground_session` 7 (the session RPCs on the 5B history; the move gate; the
resize gate; the add gate - uniqueness, overlap, description), `tests.test_uidoc` + `tests.test_uidoc_squad`
29 (the Gate B figures unchanged; the two new reads agree both ways), `tests.test_plain` green on the new
refusal sentences. **Full backend suite: 741 tests OK, 42 skipped** (the standing data-gated skips; one
intermediate run had a single failure in a live-data test that does not reproduce and reads the network - the
recorded run is clean). Studio: `Playground.test.tsx` 26; full suite **22 files, 221 tests**; build green.
`docs/API.md` regenerated (`uidoc.join` with `cell_configurations`, `playground.validate_add`, the resize flag).

## 8. Files changed

Backend: `skin_editor/playops.py` (candidate kinds, routes), `skin_editor/engine.py` (validate_add, the resize
gate, cell_configurations through the join), `skin_editor/uidoc/composition.py` (`read_descriptions`),
`skin_editor/uidoc/build.py` (the descriptions in the document and the graph), `skin_editor/uidoc/inventory.py`
(the independent category + layout references), `skin_editor/api/methods.py`, `skin_editor/plain.py`,
`docs/API.md`. Studio: `studio/src/Playground.tsx`, `studio/src/Playground.test.tsx`. Tests:
`tests/test_playops.py`, `tests/test_playground_session.py`. Docs: this report, `STAGE-5-GOLDENBOY-DIFF.md`,
`STAGE-8-RUNTIME-TESTS-PLAN.md`, `STAGE-5I-PLAN.md`, `rea.md`, and the evidence under
`docs/rea/evidence/stage-5join/`.

## 9. Safety verification

The Golden Boy files were only read (hashes, object digests, typetrees); nothing from them was written into the
repository except structure and counts. The game folder was read only through the existing guards. The
workspace writes are the report/evidence files and the test scratch folders; the live workspace was not touched
by any test (the engine tests run on a temporary `FM27SE_WORKSPACE`). No existing API, format or test was
weakened; the candidates are strictly MORE constrained than their refusal was (backend checks at gesture time
and at review/build, preview-only until the runtime test each one names).
