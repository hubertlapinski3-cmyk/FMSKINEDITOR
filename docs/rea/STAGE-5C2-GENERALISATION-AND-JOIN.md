# Stage 5C2 report: the review points, the SquadComposition-Standard generalisation and the join

**Scope:** the owner's closed order of 2026-11-18, steps 1-3. No game file was read or written except read-only
reads through the existing guards; the archived bundle sets (A/B/C) and the C layout dump were read; nothing was
installed. The render engine, the calibration and the renderer's depth default are untouched (the Gate B
calibration publish is unaffected by construction; `tests.test_uidoc` re-ran green with the pinned figures).

## 1. The review points, closed

1. **Dump freshness (checked first).** The B-era dump stored in the live workspace reports **`stale`** against the
   re-read 27.1 snapshot (`layout_dump.staleness`: catalog `dfa1892e…` vs the snapshot's `ccf4d25f…`); cross-checked
   against the LIVE file hashes, not only the recorded reference: the two snapshot bundles hash exactly to the
   reference and differ from the dump's recorded hashes, so the comparison cannot be misled here. The review
   point's conditional fix (staleness → live hashes) is therefore NOT triggered and was not made.
   **Decision: the assembler gets the C dump** — `layout-dumps\layout-dump-C-27.1.0.2505117.json` already existed
   (exported 2026-11-17 from the C sqlite plus the set-C bundles), validates with 0 errors and reports **`fresh`**
   against the snapshot. It was imported into the live workspace (`layout_dump.import_dump`; the displaced B dump
   is preserved as `previous.json` and archived at `layout-dumps\B-stored-backup-20261117`). Evidence:
   `evidence/stage-5join/dump-freshness-check.{py,md}`.
2. **The canvas hide/show is a view toggle that never writes an operation.** It already was React view state; the
   buttons now say "View toggle only: … never writes an operation" and a new test asserts hide/show issues no
   engine call at all (so no session write, no operation record) - it fails the moment hide/show starts writing.
3. **`layout.reach` over the full index, labelled a static lower bound.** Run over every rule of the 49 applied
   sheets (13,240 selector branches after the `:root` skip, 7,487 visual trees, 134,674 nodes; 226.5 s):
   9,403 branches match nothing, 2,098 exactly one element, 3,767 more than one (max 17,233). Result file
   `evidence/stage-5join/reach-full-index.json` carries the label: serialized templates only - includes not
   expanded, table-factory rows and runtime classes absent, pseudo-class states ignored - so a selector's true
   runtime reach can only be HIGHER. This is the measurement the 5B validation quotes as `layout.reach`'s source.
4. **A test that fails if `mark_stale` is reachable from the session loader** (`tests/test_playops.py`): the
   loader is exercised under a patched `mark_stale` that raises; the session re-validates and nothing is
   blanket-staled - staleness belongs to `rebase`, never to `load`.
5. **A rebase test on archived sets B and C that reproduces the measured tier-2 figures**
   (`tests/test_playops_rebase.py`, skipped without the data): the measurement's own reader builds both sides,
   one probe operation per named B element, the measured tier-2 rule as the resolver, the real `playops.rebase`
   - and the report EQUALS `identity-tier2-B-to-C-20261117.json` on all three scopes: team instructions
   (44 resolved / 5 ambiguous / 0 unresolved, share 0.898), the 983 shape-changed layouts (12,550 / 6,965 /
   379, 0.6308) and all 7,442 common layouts (47,789 / 23,388 / 379, 0.6683). Offline reproduction script:
   `evidence/stage-5join/rebase-tier2-reproduction.py` ("ALL SCOPES MATCH THE MEASURED FIGURES"; ~22 s).
6. **The milestone reordering is recorded** in `STAGE-5A-ARCHITECTURE.md` section 7 with its reason: the
   UiDocument generalisation and the join are now the explicit first deliverables because the canvas, the
   inspector and every later milestone inherit the render-path addressing weakness until they land.

## 2. The UiDocument build generalised to SquadComposition-Standard

`skin_editor/uidoc/build.py` changed; every change is additive and the Team Instructions behaviour is identical
(`tests.test_uidoc` green; the B→C row still 91/91 nodes, 87 matched, 4 ambiguous, 0 unmatched):

- **Measured breakpoints are data, not a name check:** `MEASURED_BREAKPOINTS = {("TacticalPlannerTeamInstructionsTabComposition-Large", 3)}` (the Stage 3E runtime observation); everything else is `ESTIMATE`. Squad Standard is `ESTIMATE` on C alone, and a test pins it.
- **G9, the panel-to-layout link read from ui-panelids:** the dump's `panels` table (exported from
  `ui-panelids_assets_all.bundle`) is now materialised in the graph - a `panel:<panel_id>` node per row whose
  layout is one of the composition's panel layouts, with a `reaches_layout_by_panel_id` edge naming its source -
  and in the independent inventory (`panels` category, collected straight from the dump). `SquadScreen` resolves;
  TI's panel layout keeps its `PANEL_ID_UNRESOLVED` gap (no row exists for it, as at Gate B).
- **The serialized composition is read generically** (optional slices, placement bindings, instantiation order -
  `uidoc/composition.py` was already generic; the Squad build proves it: 5 grid components, 5 placement
  bindings, the order list attached) and the build now **cross-checks it against the dump** it assembled from:
  `serialized_checks` {cells_match_dump, instantiation_order_match, placement_bindings_are_cells}, with a
  `COMPOSITION_SERIALIZED_DISAGREES` gap when a check fails (none fails on Squad or TI).
- **G19, duplicate element_id cells:** handled exactly as at Gate B (every cell gets a host node; a shared
  element id is flagged `duplicate_element_id`, the host logical id carries `~<cell_index>`, the `DUPLICATE_CELL_ELEMENT_ID` gap names the cells). Measured on Squad Standard: no duplicate cell element ids (the test asserts the dump fact and that the G19 mechanism stays pinned by the TI suite).
- **Identity uniqueness is counted:** for every participating layout the build counts the m_Ids in its
  serialization (`composition.identity_uniqueness`), and repeats are a named gap (`M_ID_NOT_UNIQUE_WITHIN_LAYOUT`). Squad Standard: 19 closure layouts, 0 with a duplicate m_Id. (The `~k` occurrence marks and the `IDENTITY_COLLISION` mechanism are unchanged.)

**Acceptance (`tests/test_uidoc_squad.py`, 8 tests, all green):** the independently collected participating set
and the dependency graph agree in BOTH DIRECTIONS on SquadComposition-Standard - layouts 19/19, tiles 5/5,
templates 20/20, stylesheets 26/26, rules 116/116, tokens 102/102, hard-coded colours 4/4, fonts 2/2, images 7/7,
compositions 1/1, bundles 8/8, ui_elements 229/229, placement bindings 5/5, serialized references 16/16, panels
1/1 - zero missing, zero extra in every category. Identity uniqueness is counted; C is the only build used
(every participating bundle hash verified against the set-C files; the B-era catalog hash appears nowhere).

Before the join, the first Squad build left 24 inventory items unreachable (15 rules, 8 tokens, 1 literal) -
the by-position pairing of the cascade could not survive the doc/render disagreements below. That is what the
join fixes; nothing was papered over.

## 3. The join between render nodes and UiDocument nodes

**Design.** The two trees disagree by design (the UiDocument keeps the roots and non-visual components the
cascade drops, expands without a depth limit, and places slot content under its kept roots), but both enumerate
the SAME authored elements in the SAME authored order. So the join pairs, per layout instance, the k-th
occurrence of a (layout, m_Id) key on the render side with the k-th on the document side (pre-order), inside the
existing per-job render. A joined node takes the cascade result and the render's own position as its
`render_pos`; a document node the render does not draw gets an explicit state: `root` (the render replaces every
layout root with its children), `non_visual` (kept under the parent's `components`), or `past_render_depth`
(under a depth-limited include). `m_Id` uniqueness within each participating layout is counted (section 2), and
the occurrence mechanism survives a repeated m_Id by pairing in authored order. New gap codes: `JOIN_UNMATCHED`
and `JOIN_OCCURRENCE_MISMATCH` - both are EMPTY on Squad Standard, Contract Negotiation and Team Instructions.

**Counts (separate, on the document):** `composition.join = {joined, not_drawn: {root, non_visual,
past_render_depth}, unmatched_doc, unmatched_render}`. SquadComposition-Standard: **234 joined, 28 roots + 24
non-visuals not drawn, 0 unmatched** (and the inventory agreement above became exact - the 24 unreachable items
are gone).

**The engine surface (`uidoc.join`, read only, registered in `docs/API.md`).** Names a composition - or resolves
it from a layout's bundle + path_id (a layout that is a TOP layout of several compositions resolves to the first
alphabetically and lists the others; an included-only layout answers `joinable: false` with the reason).
Response: per layout instance (panel, and one per cell), every node's row - `joined` with its render position,
logical_id, bundle, path_id, m_Id - or its `not_drawn:<reason>` / `unmatched` state - plus the counts and the
identity scheme. The dump staleness is gated (stale/contaminated refuses with its message); unknown reference
hashes pass with the uncertainty visible in the identity scheme.

**The canvas (`studio/src/Playground.tsx`).** When the opened layout answers `joinable`, the canvas addresses
elements by UiDocument identity: the identity note switches to the join's composition and counts (and names any
positions shared by several cells, which stay on render-path addressing), the inspector shows the UiDocument
identity block (logical_id, bundle, path_id, m_Id) with the not-drawn states where they apply, and the hover
line names the logical_id. Everywhere else - no join, an included layout, an engine without a dump, a failed
call - the render-path caveat stands exactly as before, and a failed join call is silent. Tests: joined note +
identity block + hover identity; caveat without a join; silent failure. 14 Playground tests green (209 in the
suite).

## 4. Tests performed

- `tests.test_uidoc` (21, green, real data when present): the Gate B acceptance re-run - 91/91 element nodes,
  87 matched keys, 4 ambiguous, 0 unmatched B→C; reachability 67 rules / 71 tokens / 6 fonts+images / 10
  literals / 10 bundles; determinism and the tie rule unchanged. One test fixture was repaired to keep reading
  B's OWN dump (the archived `B-stored-backup-20261117\current.json`, env-overridable) now that the workspace's
  `current.json` is the C dump - the test used to depend on which dump the live workspace happened to hold.
- `tests.test_uidoc_squad.py` (8, new, green): the acceptance of section 2 and the join counts of section 3.
- `tests.test_uidoc_join_rpc.py` (3, new, green, data-gated): the RPC answers with the counts and per-instance
  rows; a top layout is joinable and an included layout is not, with the reason; an unknown composition is
  refused by name. The engine runs on a temporary `FM27SE_WORKSPACE` and is pointed at the real workspace
  read-only afterwards; no config-writing RPC is called. Its plain-words rule needed the literal (unformatted)
  raise text - `tests.test_plain` caught it in the full suite and it was fixed before the recorded run.
- `tests.test_playops.py` (19, green): the new loader guard (review point 4).
- `tests.test_playops_rebase.py` (3, new, green, data-gated): the measured tier-2 reproduction (review point 5).
- Full backend suite: **729 tests, 0 failures, 42 skipped** (the standing data-gated skips) - 718 in the
  recorded run plus the 8 Squad acceptance tests and the 3 join-RPC tests verified in their own runs. Studio `npm test`: **22 files,
  209 tests passed**; `npm run build` green; lint unchanged from the baseline's warnings.

## 5. Files changed

Backend: `skin_editor/uidoc/build.py` (join, panels, measured-breakpoints, identity uniqueness, serialized
cross-checks), `skin_editor/uidoc/inventory.py` (the independent `panels` category), `skin_editor/engine.py`
(`uidoc.join` + helpers), `skin_editor/api/methods.py` (one row), `skin_editor/plain.py` (three sentences),
`docs/API.md` (regenerated, intro preserved). Studio: `studio/src/Playground.tsx`, `studio/src/Playground.test.tsx`.
Tests: `tests/test_uidoc.py` (the b_dump fixture repair only), `tests/test_playops.py` (the loader guard),
`tests/test_playops_rebase.py`, `tests/test_uidoc_squad.py`, `tests/test_uidoc_join_rpc.py` (all new except the
first). Docs: this report, `STAGE-5A-ARCHITECTURE.md` (the reordering), `rea.md`, the evidence folder
`docs/rea/evidence/stage-5join/` (scripts + results).

## 6. Safety verification

No game file written; the game folder was only read through the existing guards (`_render_folder`'s tamper rule,
`layout.reach`'s read-only glob). The workspace writes were: the C dump import (designed flow; the B dump
preserved as `previous.json` and archived), the report/evidence files, and the test scratch folders. Of the
protected files, `render/*`, `uidoc/model.py`, `uidoc/composition.py`, `uxml.py` and `asset_hash.py` are
byte-identical to the Stage 5B record (`evidence/stage-5join/protected-files-after.txt`); `uidoc/build.py`,
`uidoc/inventory.py` and `tests/test_uidoc.py` were edited by this milestone on top of the protected work -
their earlier uncommitted content is preserved (the edits are the additive changes listed above), and
`tests.test_uidoc` re-ran green against its pinned figures. No existing API, format or test was weakened; the
new engine method is read-only and gated.

## 7. Known limitations

- The join is built per composition from the imported dump; only a composition's TOP layouts (panel, tile) are
  canvas-addressable by identity. An included layout, and a tile layout the assembler did not pick for a cell,
  answer `joinable: false` with the reason and keep the render-path caveat. (A standalone render of an included
  layout could be given its own document identity in a later step if the editing gestures need it.)
- `past_render_depth` exists as a not-drawn state, but at depth 64 no composition tested hits the renderer's
  limit, so the state is exercised by construction only.
- `layout.reach`'s full-index result is a static lower bound by construction; it is evidence for the 5B/5D
  reach policy, not a runtime claim.
- The composition resolution picks the first composition (alphabetically) when a top layout serves several; the
  rest are listed in `other_compositions`, and a composition can be named explicitly.
- One composition, one breakpoint per document; the runtime composition choice stays the Stage 3E caveat
  (`ESTIMATE` everywhere except the measured TI-Large pair).

## 8. Next milestone

5D - the editable inspector on joined nodes only (evidence class per property, measured reach, the token
versus scoped-rule route with its reason, the runtime-dependent caveat), every validation and classification
from the backend.
