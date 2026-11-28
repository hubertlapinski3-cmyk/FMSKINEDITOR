# Stage 5C report: the Playground canvas

**Scope:** the Studio canvas of the Visual Playground (milestone 5C of the 5A plan) plus the 5B revision the owner's five findings required. No game file was read or written by any test; the engine's render results are mocked. The protected backend files are untouched (`evidence/stage-5b/protected-files-before.txt` unchanged).

## 1. The owner's five findings, applied

The findings were read as binding review comments on 5B and 5C, and the model was REVISED before the canvas shipped:

1. **Selector reach (finding 1)**: `playops.validate` now REFUSES a SetColor/SetStyle/SetSpacing operation whose scoped rule carries no MEASURED reach ({elements, layouts, screens, measured_by}); the measurement source named in the refusal is the engine's own `layout.reach` against the style and layout indexes. A reach above one element is classified **`scope`**, never `value`, and the validation findings say the user must see and accept it. `ReplaceToken` records its route (chosen + reason) and its scope is explicitly "every user of the token, unmeasured here"; a colour operation records whether it went through the token or the scoped rule and why - the two are not interchangeable. The single-node writer (the layout's inline sheet) is NOT claimed: it would go through the protected `uxml.py` and remains the open question it was.
2. **Runtime-dependent visibility (finding 2)**: every SetVisibility carries the caveat ("a sheet display/visibility rule can be overridden by inline styles set by code at runtime - on the measured Team Instructions screen 26 of 58 nodes carry learned runtime classes") and its translation records `effect_evidence: "runtime-dependent"`. It never claims a guaranteed outcome.
3. **Rebase in tiers (finding 3)**: `mark_stale` is demoted to a deprecated blanket and replaced by `rebase(session, resolve, game_build)` - a caller-supplied resolver (the new build's document index; the module never reads bundles) answers per operation `matched` (tier 1 logical id, or tier 2 the (layout GUID, type, name) guard), `ambiguous` (candidates listed) or `unresolved`; the report separates the three exactly as Gate B does, matched operations carry their new identity, and ambiguous/unresolved ones are marked stale with reasons, never applied. Every operation now requires the physical locator (bundle, bundle_sha256, path_id, m_id in the shape 5A defined) and a type/name/classes guard, and rule provenance is keyed **(bundle, sheet, selector, occurrence)** - a rule cited by index is refused ("rule indices are not stable across builds", 153 of 5510), a sheet cited by name without its bundle is refused ("'default' exists in more than one bundle").
4. **Composition-scoped moves (finding 4)**: MoveNode requires the `cell_element_id` guard (element ids are not unique - Team Instructions cells 2 and 3 share one) and carries both caveats: the window-width composition scope, and that the D2 overlap gate checks m_gridComponents only, so optional slices the game adds at runtime are outside it.
5. **The two disagreeing node sets (finding 5)**: applied to the canvas, not papered over. The Playground view addresses elements by RENDER PATH and says so on screen (`pg-identity-note`): the UiDocument keeps roots and non-visual components and expands without a limit, the render tree drops them and stops 3 includes deep, render positions count non-visual siblings, and layout names repeat - so a render path is NOT a stable operation address, and the reliable join is (bundle, path_id, m_Id) against a GENERALISED UiDocument, built and accepted so far only for Team Instructions at Large. Until that join ships, the canvas is honestly labelled an inspection and visualisation surface; operations authored from it carry the limitation.

## 2. What was implemented (the canvas)

`studio/src/Playground.tsx` (Advanced nav key "Y"), built on the existing Render view's exported machinery (`RenderBrowser`, `styleOf`, `labelOf`, the `RNode`/`RResult` shapes) and the existing design system:

- **The three-panel layout** the brief asks for: the hierarchy tree (expand/collapse, per-node evidence badges, collapsed-descendant counts), the central canvas, the element inspector, plus the layout browser in a fourth column.
- **Two-way selection sync**: clicking a canvas node selects the tree row; clicking a tree row selects the canvas node; the selection drives the inspector.
- **Hover done correctly**: a single delegated `mouseover` handler resolves the DEEPEST `[data-path]` node under the pointer. Per-node `onMouseEnter` could not do this - React fires enter on the ancestors too, and the last state write wins, so the OUTERMOST element would be "hovered" (found by a probe test, fixed in the component, asserted in the suite: the ancestors do not get the hover outline).
- **Parent/child highlighting** for the selected element (ancestor outlines), a **selected bounding box overlay** with the canvas coordinate line (labelled "offline layout, not the game's own geometry"), and a hover outline box.
- **Visibility toggling** that keeps the model: a hidden element is dimmed and dashed on the canvas, still listed in the tree, and comes back.
- **Zoom in/out/fit and pan** (drag the canvas background); the fit reads the container, the pan is a simple drag state.
- **The inspector**: structure (label, path, children, hide/show), the matched rules in cascade order, the per-property evidence table (status + token chains, exactly the flags the engine computes), and - the canvas's standing honesty - the approximation notice and the identity caveat on every open screen.
- **Diagnostics** that separate `error` (unresolved variables, unresolved includes) from `limitation` (unmapped/partial flags, empty-text placeholders, stand-in fonts, the render's own gaps list), clickable to the node they belong to.

## 3. What was reused / extended / is missing

**Reused unchanged**: the render engine and its whole evidence model (`render.layout`'s tree, cascade, computed declarations, flags, gaps, notice - the engine owns every decision, the view draws), `RenderBrowser` for layout picking, the `rstage`/`rnode` CSS and the existing Studio conventions. **Extended**: `App.tsx` by one view union member, one nav button and one Guard-wrapped render; `index.css` by the Playground panel styles. **Revised (per the findings)**: `playops.py` as section 1 describes. **Missing by plan**: visual editing gestures (5E), the preview engine (5F), build integration (5G) - and, before operations can be reliably authored from THIS canvas, the generalised UiDocument join of finding 5, which is now the named prerequisite for the next milestones.

## 4. Tests performed

`tests/test_playops.py` rewritten for the revised model - **18 tests, all green**: every translatable kind (with routes, guards and measured reach); reach above one is a scope change; no measured reach is refused; the runtime-dependent visibility caveat; sheets keyed by bundle and rules keyed by selector+occurrence (index and bare-name citations refused); the guarded MoveNode with both caveats; the tiered rebase (matched tiers 1 and 2, ambiguous with candidates, unresolved, the resolver's contract enforced, matched ops keeping their new identity); the deprecated blanket; supersession, undo/redo/revert, the projection (idempotent, with the bundle-keyed playground sheet), the session round-trip and load-time refusal by name.

`studio/src/Playground.test.tsx` - **9 tests, all green** against a mocked render result: open and draw with the approximation and identity notices; two-way selection sync; the deepest-wins hover with ancestors NOT outlined and the selected element's ancestors highlighted; hide/restore keeping the tree; zoom/pan/fit transform assertions (including the jsdom re-serialisation quirk); tree expand/collapse; diagnostics separating errors from limitations with click-to-node; the engine failure path.

## 5. Quality gates

Studio `npm test`: **22 files, 204 tests passed** (195 + 9). `npm run build`: green. Lint: warnings only, of the kinds the baseline already carries. Backend: the revised playops suite (18) plus the full suite running as this report is written; the result is recorded in `rea.md`.

## 6. Files changed

Created: `studio/src/Playground.tsx`, `studio/src/Playground.test.tsx`. Modified: `skin_editor/playops.py` (the findings revision), `tests/test_playops.py` (rewritten), `studio/src/App.tsx` (nav + view), `studio/src/index.css`, `docs/rea/STAGE-5B-OPERATION-MODEL-REPORT.md` (the revision section), this report, `rea.md`.

## 7. Safety verification

No game path read or written by any test; the canvas only calls the read-only render API; the operation model refuses more than before, never less; no protected file touched; the skin project format untouched.

## 8. Known limitations

- The canvas addresses by render path (finding 5) - the identity caveat is on screen, and the reliable (bundle, path_id, m_Id) join awaits the generalised UiDocument.
- The selected bounding box comes from the browser's offline layout; it is labelled as such.
- Clipping/overlap diagnostics are limited to what the cascade flags plus the render's gaps; the composition-level overlap surface (the 4F gate) is not yet drawn on this canvas.
- The findings' tier-2 key is implemented in the rebase mechanism but the new-build document index it needs is the caller's (5H/uidoc generalisation).

## 9. Next milestone

5D/5E are gated on the finding-5 join: the next backend work is generalising the UiDocument build beyond Team Instructions at Large and adding the (bundle, path_id, m_Id) join to the render result, so the inspector and the editing gestures can author reliably-addressed operations instead of render paths.
