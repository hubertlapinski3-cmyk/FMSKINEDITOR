# Stage 5A - Visual Playground architecture and reconstruction audit

**Scope:** audit and design only. No code, test, project file or game file was changed in this milestone; the only new file is this report. The game was not launched; the live installation was only read. The working tree's protected uncommitted work is untouched.

Status vocabulary (Stage 4A): **Confirmed** (works and is tested), **Partial**, **Proposed** (not built), **Unsupported**, **Runtime-proven**, **Static inference**.

## 1. Evidence reviewed

`rea.md`; `docs/API.md`; `docs/UIDOCUMENT-AUDIT.md` (Gate A audit; the requested path exists - no substitution needed) and `docs/UIDOCUMENT-GATEB.md`, `docs/UIDOCUMENT.md`; Stage 2 reports `STAGE-2A-UI-INVESTIGATION.md`, `STAGE-2A1-BUILD-VERIFICATION.md`, `STAGE-2B-STYLESHEET-SELECTION.md`, `STAGE-2C-CONFIGURATION-INSTANCES.md`, `STAGE-2D-SQUADSCREEN-STYLING-MAP.md`; Stage 3 reports 3A-3G (incl. the 3D addendum); Stage 4 reports 4A-4G. Implementation read: `skin_editor/uidoc/{model,build,composition,inventory,cli}.py`, `skin_editor/render/*` (layouts, guids, assets, cascade, layers, screen, sheets, html, delivered, fixtures, measure, service), `skin_editor/{layout_dump,layout_view,placement,uxml,tables,tiles,images,token_patch,project,buildplan,adapters,manifest,installtx,catalog,registry,depgraph}.py`, `studio/src/{Render,RenderScreens,LookAtIt,Tiles,Updates,Explore,Install,PutInGame}.tsx`, the render fixtures under `tests/fixtures/render`, and the existing tests for each. Nothing named in the brief was missing; no substitution was needed.

## 2. What already exists (the audit's headline)

The Playground is NOT a green-field feature. Most of Layer A and the drawing half of Layer B already exist and are tested:

| Piece | State | What it gives the Playground |
|---|---|---|
| **Reconstruction engine** `render/` | Confirmed (the "Look at it" view; 21 Studio test files; the render fixtures with measured captures) | the full offline cascade: layout expansion by GUID, template resolution, sheet order, per-element matched rules in cascade order, computed declarations with the `mapped / partial / unmapped / unknown` evidence flags, tokens and var chains, fonts/images resolved to objects, the screen assembler (composition → cells → tile hosts → layouts), deterministic "delivered" sample text from captures, a capped tree with lazy branch opening |
| **Screen assembly** `render/screen.py` | Confirmed | a whole composition on a grid (the SquadScreen family): cells placed with the game's own stride/gap constants, tile layouts reached per cell, `render.screen` draws it |
| **UiDocument** `uidoc/` | Confirmed (Gate B; `tests/test_uidoc.py`) | the STRUCTURAL model Layer A asks for: `UiNode` with `logical_id` (layout GUID + structural path + `~k` occurrence mark), `locator` (bundle, CAB, PathID, `m_Id` - a within-build locator only), `computed_style` (the cascade's own result), `sources` (field → where it was read from), the typed `Graph` with `read_from`/`assumed` edges, `Gap` diagnostics with audit-gap numbers, `semantic_map`/`user_operations` **already reserved and deliberately empty** |
| **Identity scheme** | Confirmed (audit sections 1-2, Gate B section 11) | within-build identity is strong (`m_Id` distinct across 91 elements; layout GUID unique 7467/7467); cross-build identity is NOT (`m_Id` re-minted; rule indices unstable) - the model records this in `identity_scheme` |
| **The existing Studio Render view** `Render.tsx` | Confirmed | an interactive stage already: zoom (0.25x-2x), element selection with an explain panel (matched rules, origins with file/line, inline/inherited sources, override-to-project button), markers for unknown/partial properties, the capped-tree opening, project overlay (scoped rules + layout patches + tile moves APPLIED to the render), and an explicit "What this render does not know" list |
| **Project edit model** `project.py` | Confirmed | the existing supported edit kinds: token overrides, literal swaps, scoped rules (append/replace/remove), class renames, image swaps (texture/svg/icon), placement edits (move-cell), layout patches (set-classes/set-inline/set-attr with element guards), table patches |
| **Typed build pipeline** 4D | Confirmed | adapters, the typed plan with D1/D2 policy, selective rebuild, three-layer diffs, schema 2 manifest |
| **Integrity reporting** 4E, **transactional install** 4F, **Studio install/recovery views** 4G | Confirmed | catalog/manifest statuses, preflight/confirmations, journal, rollback, recovery |
| **Render fixtures with captures** `tests/fixtures/render` | Confirmed | measured screens (bounds, delivered text) for calibration and deterministic preview data |

## 3. Evidence classification (already defined; the Playground inherits it)

Layer A's "distinguish direct / derived / computed / inferred / unknown / runtime-dependent" already exists and must not be reinvented: the render's per-property flags (`mapped`, `partial`, `unmapped`, `unknown` - the amber/red corner markers in the Studio), the uidoc edge flags (`read_from`, `assumed`), the node `sources` dicts, and the render's standing notice ("an approximation, never the game's renderer"). The Playground's rule: a value the cascade computed is **"computed by the reconstruction engine"**, never "verified runtime style"; runtime information (active composition at a given window width, hover state, bound data) is **runtime-dependent** and shown as such. The one runtime-proven fact (a composition position edit appearing in game, Stage 3G) stays labelled with its single-scenario caveat wherever the Playground shows installation impact.

## 4. Gap analysis - what is genuinely missing

| Requirement (brief section) | Exists | Missing |
|---|---|---|
| Layer A model | `UiNode`/`Graph`/`Gap` + cascade results | a serialisable **editable screen session** that joins the UiDocument tree with the render's drawn boxes and the project's pending edits; the bridge from `logical_id` to the render's `render_pos` exists (`UiNode.render_pos`) but no editor consumes it |
| Canvas: zoom, select, markers, capped tree | the Render stage | **pan** (scroll only), **hover outlines**, **parent/child highlighting**, **bounding-box overlays**, **clipping/overlap diagnostics on the canvas**, **visibility toggling**, multi-select |
| Hierarchy panel | none (the render has a layout browser, not a tree) | the whole tree panel with two-way selection sync |
| Element inspector | the explain panel (read-only, cascade-focused) | an **editable** inspector: structure, provenance (bundle/CAB/PathID/GUID), per-property evidence, edit fields |
| Visual editing gestures | none | drag/resize/reorder/hide/recolour as canvas gestures; snapping; immediate re-render |
| Skin Operations | **nothing exists** - `user_operations` is a reserved empty field, by design | the whole Layer C: schema, validation, undo/redo, serialisation, projection onto the supported edit kinds |
| Preview states | state selectors are *parsed and skipped* by the cascade (counted, tested) | a state preview engine (normal/hover/...) - only where selector evidence exists |
| Dynamic content placeholders | `delivered.py` pairs capture text deterministically (fixture-only) | labelled placeholders beyond the calibrated fixtures |
| Playground project persistence | skin projects exist (`fm-skin-project/1`) | a Playground session file (operations, preview settings, reconstruction references, validation status) - a new optional project file, the `user_operations` reserve is its natural home |

## 5. The central architecture decision: operations PROJECT onto the existing edit kinds

A Skin Operation is a **structured, provenance-carrying record** that projects onto the ONE edit vocabulary the backend can actually build. This is the honest core of the design: the Playground must not invent edit capabilities the pipeline does not have. The mapping (each row cites the existing writer that 4D's adapters already wrap):

| Operation | Translation | Writer | Safety class (4D `edit_kind`) | Status |
|---|---|---|---|---|
| `ReplaceToken` | project `token_overrides` | `token_patch.SheetPatcher` | value | translatable today |
| `SetColor`, `SetStyle`, `SetSpacing` (a property on an element) | a scoped rule on the element's sheet (append/replace), selector built from the element's own classes/hierarchy evidence | `patcher.patch_sheet` + gate `check_edits` | value | translatable today; the sheet comes from the cascade's own matched-rule origin |
| `SetVisibility` (hide/show) | a scoped rule (`visibility` is a verified prop id) or a layout patch `set-inline` where the element is layout-patchable | scoped rule / `uxml.apply_patches` | value | translatable today |
| `MoveNode` (a **tile cell**) | the stored placement edit → move-cell op | `tiles.apply_ops` | value; **D2 overlap validation applies** | translatable today (positions only; sizes/configs refused - a cell's size derives from its configs) |
| `ReplaceAsset` (texture/svg/icon) | the project image swap | `images.apply_swaps` / atlas route | value | translatable today for the writable formats the 4D texture adapter declares |
| `MoveNode` (a non-tile element), `ResizeNode`, `ReorderNode` | **no writer exists** for arbitrary element geometry or sibling order | - | - | **refused with a precise explanation** ("the game derives this element's geometry from its config/layout; no supported writer changes it"). The canvas may still VISUALISE a hypothetical change as a preview-only overlay, clearly labelled not-buildable |
| anything else | - | - | unknown | refused; never silently passed |

Every operation carries: `op_id`, `kind`, `target` (screen, `logical_id`, `structural_key`, locator bundle/CAB/PathID, the render position for canvas sync), `original` (value + its evidence class + its provenance), `new`, `dependencies` (bundle, source asset), `validation` (4D plan findings), `safety` (the 4D `edit_kind` plus structural/identity/reference classification), `created/modified`. The `skin:` safety screen reuses `build.review` (buildability vs installation readiness) and `graph.affected` unchanged. **Operations are the source of truth for the Playground session and are projected into the project model for both the render overlay (immediate feedback) and the build (final output).**

## 6. Reconstruction accuracy and geometry (what the canvas may claim)

- The cascade is an **offline approximation**: sheets applied in the render's sheet order, flexbox laid out by the browser. The screen assembler uses the game's own constants (stride 82, gap 16, padding 12) measured from data; per-element boxes come from the offline layout, **not** from the game - the render's standing notice stays on every canvas.
- Fonts resolve to an object and a name, drawn with a stand-in (`render/html.py`); textures drawn where decodable; everything else is a labelled placeholder.
- The calibrated fixtures (with captures) provide the only measured bounds; a Playground screen of a calibrated composition can show "measured" boxes next to "approximated" ones - the fixture set is the honest ceiling of geometry claims.
- Runtime-state facts stay labelled: the active composition depends on window width (Stage 3E); nothing static proves runtime visibility or instantiation (Stage 2D).

## 7. Milestones (the brief's 5B-5H, adjusted only where this audit found a concrete reason)

**MILESTONE REORDERING (recorded 2026-11-18, owner review of 5B/5C).** The original order below kept the
finding-5 work implicit ("5D/5E are gated on the join"). The owner's closed order makes it explicit and puts it
FIRST, before the inspector: (1) the open review points (dump freshness and the assembler's C dump, the canvas
hide/show pinned as a view-only toggle, `layout.reach` measured over the full index as a static lower bound, a
loader guard against the deprecated `mark_stale` blanket, a rebase reproduction of the measured tier-2 figures on
archived sets B and C); (2) the UiDocument build GENERALISED to `SquadComposition-Standard` - the gate for
everything after it, with its own acceptance: the independently collected participating set and the dependency
graph agree in both directions on Squad Standard, identity uniqueness is counted, and C is the only build used;
(3) the (bundle, path_id, m_Id) join between render nodes and UiDocument nodes, with counted joined / not-drawn /
unmatched and an explicit not-drawn state; only then (4) 5D inspector, (5) 5E gestures, (6) 5F preview, (7) 5G
build integration, (8) 5H end to end. Reason: the 5C canvas is honestly labelled an inspection surface because
its addressing is render paths; every later milestone (editable inspector, authored operations, build routing)
inherits that weakness until the UiDocument generalisation and the join land, so they must land first. The
deliverables of 5D-5H below are unchanged; only their order and their prerequisite are.

| Milestone | Deliver | Exit criteria |
|---|---|---|
| 5B Operation model (backend) | `skin_editor/playops.py`: schema, serialise/deserialise, validate (translate-or-refuse per the table above), project-onto-project, undo/redo history; the session file `edits/` in the project folder (a new optional file; `projfmt.read` ignores unknown files - schema versioned `fm-playground/1`) | unit tests: every operation kind serialises, validates or refuses with the table's exact reason; a session reloads and re-validates; unsupported kinds never pass |
| 5C Canvas | extend the Render stage into the Playground: pan, hover/parent outlines, boxes, clipping/overlap diagnostics, visibility toggling, the hierarchy tree panel with two-way sync, the provenance inspector (from the UiDocument) | vitest with a fixture render: selection sync both ways, zoom/pan/fit, hidden elements visible in the tree, diagnostics distinguish errors from limitations |
| 5D Inspector | the editable inspector on the existing explain panel's evidence: structure, styles, colours, tokens, provenance, per-property evidence class | every displayed property shows its class; a shared-source colour explains its impact (the cascade already reports token chains) |
| 5E Visual editing | drag (tile cells and refuse-with-explanation otherwise), recolour, spacing, visibility, inspector edits - each gesture creating an operation; undo/redo/revert; save/reload | jsdom tests: each gesture produces the exact operation; undo/redo round-trips; switching screens never discards operations (the session holds them) |
| 5F Preview engine | resolution/aspect controls (the render's w/h + the composition's own area), UI states where selector evidence exists (hover rules are parsed; the preview is deterministic), labelled placeholders for runtime content beyond the calibrated fixtures | resolution change re-renders deterministically; states show only evidenced rules; placeholders always labelled |
| 5G Build integration | operations → project model → the EXISTING `buildplan`/adapters/manifest path; affected-bundle display via the plan; the 4G Install view consumes the result unchanged | a session's operations build through the real pipeline on copied fixtures; refused operations never reach a build; the package and integrity report appear as in 4D-4G |
| 5H Integration | end-to-end workflow tests, project import/export/rebase-staleness detection (operations whose provenance no longer resolves are marked, never silently applied), documentation, the runtime-validation plan (owner-run only) | the definition-of-done list walked end to end on fixtures; all existing suites green |

## 8. Risks and owner decisions before 5B

1. **Canvas fidelity expectations:** the offline layout will not match the game pixel-for-pixel; the brief's "as accurately as the available source data permits" is interpreted as the existing render fidelity, with the approximation notice always present. The alternative (a full Unity-like layout engine) is not proposed.
2. **Non-tile geometry edits are refused, not faked:** the operation schema may carry `ResizeNode`/`ReorderNode`, but the pipeline rejects them; the UI shows them as preview-only, never buildable. This is deliberate and follows 4D's "do not expose unsupported editing as implemented".
3. **State previews rest on parsed-but-unexercised selectors:** hover rules exist in the sheets; whether the game's runtime honours them identically is untested (static inference). Previews will be labelled as such.
4. **Session persistence lives beside the skin project** (`fm-skin-project/1` untouched; a new optional `edits/playground.json`). Cross-build rebase only re-validates and marks stale operations (the identity scheme says element `m_Id`s are re-minted across builds; `structural_key` is the cross-build comparison the model already provides).
5. No new registry, graph, renderer or installer is created; every list in section 14 of the brief is respected by construction.

**5A is complete.** The next milestone is 5B (the operation model), which is backend-only and fully testable before any canvas work begins.
