# Stage 5E report: the editing gestures and the session

**Scope:** milestone 5E of the reordered plan, then the ADDENDUM (Golden Boy evidence) applied on top - see
`STAGE-5E-ADDENDUM-REPORT.md` for the addendum-specific parts (the candidates, the routes, 5I). No game file
was written; the engine reads the stock game's layout bundles through the existing guards.

## 1. The session (the 5B history, wired)

Engine RPCs on the 5B model (`skin_editor/engine.py`, the session lives in the project folder as
`edits/playground.json`, legacy single-file projects are refused by name): `playground.session` (the operations
with their validation and states, the effective projection, the counts), `playground.add_operation` (an
`fm-playop/1` record as `uidoc.classify` produced it - validated again on entry, supersession recorded, the
session saved atomically), `playground.undo` / `playground.redo` / `playground.revert`. The Studio inspector's
"classified edit" gains "record this edit (undoable)", and the hierarchy panel carries the HISTORY bar
(applied/total, undo, redo, revert). Nothing about the 5B model changed: validation, supersession, undo/redo
and the projection are the model's own.

## 2. The screen mode and the gestures

The Playground gains a mode switch (layout / screen). Screen mode lists the compositions that hold tiles
(`playground.screens`, from the imported dump), draws the picked composition's cells on the 82-px grid
(`render.screen`'s own assembler constants: padding 12, stride 82, gap 16), and opens the editing gestures:

- **Tile drag snaps to the grid stride** (the pointer delta is rounded to whole grid units) and the backend
  overlap gate runs AS THE TILE MOVES: `playground.validate_move` answers per candidate position, the tile
  turns green/red in place and the refusal (the overlapping cell, its region, or a block) shows AT THE TILE. A
  valid drop records a `MoveNode` operation (cell, element id guard, snapped geometry) and the history updates.
- **Resize is a candidate gesture** (addendum): the corner handle resizes in grid units with the same live gate
  (`resize: true` - the same D2 overlap check, the dump's limits as warnings because the writer edits
  `m_maxSize` with the edit); a valid drop records a `ResizeNode` carrying `max_size`, its note saying
  preview-only until the resize runtime test passes.
- **Add-tile is a candidate gesture** (addendum): "add tile" opens a picker of the composition's tile
  descriptions and configuration indexes (the addendum's step 2 reads, through `uidoc.join`'s
  `cell_configurations`), a click on a free grid position is gated by `playground.validate_add` (uniqueness,
  overlap, description/configuration existence), and a valid place records an `AddCell` reusing that
  description and configuration - preview-only until the add-tile runtime test passes.
- **Reorder and non-tile moves stay preview-only**: a hierarchy drag or a layout-canvas drag shows the exact
  refusal at the gesture point for a moment and records nothing.

## 3. Tests

Backend `tests/test_playground_session.py` (7, data-gated, green; the engine runs entirely on a temporary
`FM27SE_WORKSPACE` - the dump and the reference manifest are COPIES, the project and the session are created
there, and nothing is written to the live workspace): the session starts empty and records an operation with
supersession; a bad operation is refused and never stored; undo/redo/revert on the 5B history; the move gate
passes a free move and blocks overlaps (region named), locked cells and no-change moves; the resize gate passes
a free resize despite the size change and blocks the overlap; the add gate enforces uniqueness, overlap and the
description/configuration; a legacy single-file project is refused by name. `tests.test_playops.py` grew the
candidate-kind tests (19, green).

Studio `Playground.test.tsx` (26, green): the screen mode draws the tiles and shows the history; a tile drag
snaps one stride, the gate runs as it moves, and a valid drop records the MoveNode with the exact snapped
geometry; an overlapping drag shows the refusal at the tile and records nothing; the candidate resize records a
ResizeNode with `max_size` and the preview-only note; the add-tile flow records an AddCell reusing the picked
description; undo goes through the session; a classified edit is recorded as an operation.

## 4. Quality gates (at the time of writing)

Studio `npm test`: 22 files, **221 tests**; `npm run build` green; `tsc` clean. Backend: the full suite result
is recorded in `rea.md`. `docs/API.md` regenerated.

## 5. Files changed

Backend: `skin_editor/engine.py` (the session RPCs, the gates, the screens list), `skin_editor/api/methods.py`,
`skin_editor/plain.py`, `docs/API.md`. Studio: `studio/src/Playground.tsx`, `studio/src/Playground.test.tsx`.
Tests: `tests/test_playground_session.py` (new). Docs: this report, `rea.md`, the evidence under
`docs/rea/evidence/stage-5join/`.

## 6. Safety verification

No game file written; the workspace writes are the session files under a project folder (the tests use a
temporary workspace exclusively), the report/evidence files, and the API doc. The gestures only ever write
through the session (the 5B model re-validates every record); the gates are read-only; the build path is
untouched until 5G.

## 7. Known limitations

- The screen canvas draws the composition's tile hosts (boxes with their names), not the tile contents; the
  per-tile content render is 5F's preview work.
- The add-tile flow places a 2x2 cell; the size follows the picked configuration at build time (the writer, 5I).
- The drag gestures use the mouse; touch is out of scope for the Studio.
- `playground.validate_move`'s resize branch reports the dump's limits as warnings because the writer edits
  them; the review/build gate re-checks the final geometry.

## 8. Next milestone

5F - the preview: resolution-driven composition switching by measured width, hover/pressed states from the
sheets' pseudo rules matched with :enabled, and runtime content as labelled placeholders.
