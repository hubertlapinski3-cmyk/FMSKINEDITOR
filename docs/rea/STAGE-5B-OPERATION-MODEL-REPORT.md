# Stage 5B report: the Skin Operation model and the Playground session

**Scope:** the backend operation model only - no canvas, no engine API surface yet (that arrives with the first view that consumes it, 5C/5E), no game file read or written, no change to any protected file (`evidence/stage-5b/protected-files-before.txt` matches the 4G record byte for byte). All tests run on synthetic records in temporary folders.

## 1. What was implemented

`skin_editor/playops.py` (the 5A section 5 design, implemented as written):

- **Operation records** (`fm-playop/1`): `kind`, the UiDocument target (`screen`, `logical_id`, `structural_key`, locator with bundle/CAB/PathID, `render_pos`), `original` (value + evidence class + provenance, never invented), `new`, note, timestamps, and the operation's own `validation`. Operation ids are collision-safe (a timestamp alone is NOT unique - two operations can be created in the same millisecond, which the first draft got wrong and the tests caught; ids now carry random entropy and are addressed by id for undo/redo/supersession).
- **Validation = translate-or-refuse.** Every kind the schema accepts either translates onto an existing writer or is refused with the precise reason: `ReplaceToken` -> token overrides (`token_patch`); `SetColor`/`SetStyle`/`SetSpacing`/`SetVisibility` -> a scoped rule (`patcher.patch_sheet` + the structural gate), with kind-specific property policy (SetColor only colour props, SetSpacing only margin/padding/border widths, SetVisibility only visibility/display, all values through the project's own `check_value`/`check_selector`); `MoveNode` -> ONLY a composition cell (the placement edit, `tiles.apply_ops`, with the D2 overlap gate named as running at review/build time - never re-implemented here); `ReplaceAsset` -> an image swap (the 4D texture adapter's format limits explicitly deferred to build). `ResizeNode`, `ReorderNode` and a generic element move are **refused** with the exact 5A reason ("no supported writer changes an element's size or sibling order; the game derives element geometry from its configs and layout") - they may be previewed in the Playground later, but they can never silently pass validation. Unknown kinds are refused.
- **Supersession, not silent conflicts:** a newer operation on the same (kind, target, property) marks the older `superseded` with `superseded_by`; both records say so.
- **Undo/redo/revert:** the ordered operation list is the history; `undo` marks the newest applied operation reverted (nothing is deleted), `redo` unmarks (a superseded record refuses and points at the newer edit), `revert_all` is the same mechanism over everything.
- **The projection bridge:** `project_onto` turns the effective operations into the EXISTING project-model fragments (token_overrides, scoped_rules, image_swaps, placement geometry records) - the one bridge through which both the render overlay (immediate feedback) and the existing build pipeline consume Playground edits. Idempotent per session (fragments are rebuilt from the operation list, never accumulated).
- **Session persistence:** `<project folder>/edits/playground.json`, schema `fm-playsession/1` - a new OPTIONAL file the existing project readers ignore; the skin project format (`fm-skin-project/1`) is untouched. Atomic write (tmp + `os.replace`). `load` RE-VALIDATES every applied operation and names the offender on refusal; `export` carries provenance and validation; `mark_stale` marks operations whose session was built against a different game build (never silently applied), using the 5A identity scheme.

## 2. What was reused / extended / is missing

**Reused unchanged:** the project model's own validators (`project.check_value`, `check_selector`), the verified property table (`token_patch.PROP_TABLE`), the placement-edit geometry shape, and the 5A architecture's translation table verbatim. **Extended:** nothing existing was edited - `playops.py` is a new module; the reserved `user_operations` field of the UiDocument stays as the future join point. **Missing (deliberately, per the plan):** the engine RPC surface, the canvas, gestures and the preview engine - 5C onward.

## 3. Tests performed

`tests/test_playops.py`, 11 tests, all green: every kind serialises and round-trips; each translatable kind names its fragment and writer; MoveNode translates only for a cell and names the D2 gate; every unsupported kind refuses with the exact message; bad shapes (bad token, bad value, kind/property mismatches, negative geometry, wrong asset kind) are refused, never repaired; supersession is explicit; undo/redo/revert keep the full history; the projection builds the exact project fragments and is idempotent, and a reverted operation leaves them; the session round-trips through the file and a hand-corrupted operation is refused BY NAME on load; stale provenance marks rather than applies; export carries provenance. One real bug was caught by these tests and fixed: operation ids were not collision-safe (two operations in one millisecond shared an id, which broke redo-by-id).

## 4. Quality gates

`tests/test_playops.py` green (11 tests); `tests/test_uidoc.py` (protected) green and untouched (21 tests); the full backend suite is running as this report is written and its result is recorded in `rea.md` (expected: the 5A baseline plus 11). No Studio file changed, so `npm test` is not affected this milestone.

## 5. Files changed

Created: `skin_editor/playops.py`, `tests/test_playops.py`, this report, `evidence/stage-5b/protected-files-before.txt`. Modified: `rea.md`. Nothing else.

## 6. Safety verification

No game path is read or written by the module (its only I/O is the session file under a workspace project folder); no protected file touched; no existing API, format or test weakened. Refused operations can never become buildable through this model.

## 7. Known limitations

- Validation checks the operation's own shape and target policy; the plan-level checks (tile overlap, dependency impact, snapshot membership) run where they already live - the 4D `buildplan.review` - and the translation records say so.
- `ReplaceAsset` defers the writable-format and Crunch/mips limits to the build (the 4D texture adapter owns them).
- No engine methods yet (by plan); the session file is only read/written by this module until 5C/5E wire it.
- Cross-build staleness is by recorded game build; a finer per-target re-resolution against a new build's UiDocument comes with 5H's rebase work.

## 8. Next milestone

5C - the visual canvas: pan, hover/parent outlines, bounding boxes, clipping/overlap diagnostics, visibility toggling, the hierarchy panel with two-way selection sync and the provenance inspector, built on the existing Render stage and its evidence flags.
