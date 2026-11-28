# Stage 5D report: the editable inspector on joined nodes only

**Scope:** milestone 5D of the reordered plan. The inspector becomes EDITABLE - but only on nodes the
(bundles, path_id, m_Id) join has paired - and every classification it shows comes from the backend. No game
file written; the engine reads the stock game's layout bundles through the existing guards and the imported C
dump (staleness-gated).

## 1. What was built

**Backend (`skin_editor/engine.py`, read only):**

- `uidoc.inspect` - the editable surface of one JOINED node, addressed by logical_id or by render_pos on a top
  layout of the composition (a position shared by several cell instances is refused by name). It returns:
  every computed property with its EVIDENCE CLASS (`mapped`/`partial`/`unmapped`/`unknown`), its source (sheet,
  rule, inline, inherited) and token chain; which kinds the node accepts (colour / spacing / visibility);
  a selector proposal built from the element's own class, else its name, else its type, WITH ITS MEASURED REACH
  (`layout.reach` over the configured game's visual trees - the static lower bound, labelled as such, with the
  no-match and capped-template notes); and, when the colour comes through a token chain, BOTH ROUTES: through
  the token ("every user of the token changes, unmeasured here") versus through the scoped rule ("only what the
  selector matches, measured above"). Visibility properties carry the runtime-dependent caveat (26 of 58
  measured nodes carry learned runtime classes).
- `uidoc.classify` - validate a PROPOSED edit through the 5B model: the candidate operation is built HERE from
  the node's own identity (logical_id, structural_key, locator with bundle_sha256, guard, render_pos) and the
  original value's provenance is built HERE from the node's own computed declaration (bundle of the source
  sheet resolved through the render's sheet bank; inline sources recorded as inline) - the frontend never
  invents provenance. `playops.validate` then classifies: value vs scope by the measured reach, the route
  requirement for colours, the property policy per kind, and the exact refusal text on refusal. Nothing is
  written: the operation is returned, never added to a session.
- The dump staleness gate (stale/contaminated refuses with its message) guards both methods, and the
  plain-words table carries a sentence for every new refusal (`tests.test_plain` enforces the rule text against
  the literal raise).

**Studio (`studio/src/Playground.tsx`):**

- On a joined node, the inspector loads the editable surface: the properties table gains the evidence class it
  already showed plus the editable kind, and an EDIT section: the proposed selector with its measured reach, a
  scope warning when the reach is above one element, the runtime caveat where it applies, and one edit affordance
  per editable property.
- The editor collects the value and - for a colour - the ROUTE (scoped rule versus token, each with its
  one-line effect), then "check with the backend" calls `uidoc.classify` and shows the verdict VERBATIM: the
  refusal text, or the safety class (value / scope change), the writer, and the findings. No local decision is
  ever made: without a backend answer there is no verdict.
- Nodes without a join get no editor at all (the panel says "not joined on this screen - addressed by render
  path only"), and a failed inspect call is silent.

## 2. Tests

`tests/test_uidoc_inspect.py` (5, data-gated, all green): the inspector shows evidence classes and the measured
reach with its label; a token-carried colour shows both routes with their effects; the backend refuses a colour
edit without its route and the refusal names the requirement; a classified colour edit carries the route, the
scoped_rules fragment, the measured element count and the value/scope class; a not-drawn node is refused with
the "not drawn by the render" reason. The engine runs on a temporary `FM27SE_WORKSPACE`, read-only afterwards.

`studio/src/Playground.test.tsx` grew to 19 tests (all green): the joined editable surface with reach, scope
warning and caveat; the verbatim refusal; the classified verdict (scope class + writer + the exact payload sent:
kind, props, route); the token route sending `ReplaceToken` with the token the inspector named; and no editor on
an unjoined screen. Full Studio suite: 22 files, **213 tests**; build green.

## 3. Files changed

`skin_editor/engine.py` (`uidoc.inspect`, `uidoc.classify`, the shared `_uidoc_node`/`_uidoc_instances` helpers,
the sheet-bundle resolver), `skin_editor/api/methods.py` (two rows), `skin_editor/plain.py` (five sentences),
`docs/API.md` (regenerated, intro preserved), `studio/src/Playground.tsx`, `studio/src/Playground.test.tsx`,
`tests/test_uidoc_inspect.py` (new). Evidence: the join-RPC and inspector checks live in
`docs/rea/evidence/stage-5join/`.

## 4. Known limitations

- The measured reach comes from the visual trees only (the static lower bound); template expansion and
  table-factory rows can raise the true runtime reach - the label says so wherever the reach is shown.
- The inspector edits values as text (colour, spacing, visibility); a colour picker is a later nicety.
- `uidoc.classify` validates but does not persist: operations enter the session with 5E.
- The proposed selector uses the element's first class; the user can see the reach it buys before accepting it.

## 5. Next milestone

5E - the editing gestures: tile drag on the 82-unit grid with the overlap gate running as the tile moves,
inspector edits producing operations, preview-only resize/reorder/non-tile moves with the refusal at the point
of the gesture, and undo/redo/revert on the 5B history.
