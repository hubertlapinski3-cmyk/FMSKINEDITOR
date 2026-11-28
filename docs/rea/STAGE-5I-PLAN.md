# Stage 5I plan: writers for the newly evidenced edit kinds (after 5H)

**Milestone 5I, added by the ADDENDUM of 2026-11-18 (Golden Boy evidence, docs/rea/STAGE-5-GOLDENBOY-DIFF.md).**
The Golden Boy 1.0.6 skin exercises four writers this project has never exercised: `m_location` + `m_maxSize`
resizes (4 changed), cell additions reusing an existing description and configuration (38 added), whole layout
tree rewrites (45 rewritten) and BindingRemapper changes (24 layouts). 5I builds THIS project's writers for
them, in this order, and each writer becomes buildable only after its OWN owner-run runtime test passes.

## The order

1. **ResizeNode by m_location and m_maxSize.** The candidate operation exists (step 5): the writer writes the
   cell's `m_location` and `m_maxSize` on the composition asset, reusing the Stage 3F/3G composition-bundle
   pipeline (patch_bundle on the tiles bundle). Gate: the D2 overlap check as the resize is made and at
   review/build; the dump's own limits become warnings because the writer edits the limits with the edit.
   Buildable after the step 8 resize runtime test (test C) passes.
2. **AddCell from an existing description and configuration.** The candidate operation exists (step 5): the
   writer adds a `m_gridComponents` entry to the composition asset that reuses an EXISTING tile description
   (its configuration list, read by the addendum's step 2 reader) and one of its configurations. Gate: the new
   element id is unique within the composition and the new rectangle overlaps nothing (both checked as the
   gesture is made and at review/build). Reusing an existing layout's GUID for the new content is an IDENTITY
   and REFERENCE change under D1' - see below. Buildable after the add-tile runtime test passes.
3. **AddConfig on a tile description.** A new configuration entry on an existing description (the addendum
   reader exposes each description's full configuration list). This touches the description asset, whose
   configuration list carries sizes and layout references (the addendum read 2); every layout a new
   configuration points at must exist, and the D1' identity/reference policy applies to any layout GUID reuse.
4. **Layout tree edits and BindingRemapper edits - after coordinating with `uxml.py`.** `uxml.apply_patches` /
   `check_patches` are the protected-file boundary (`rea.md`: "a future layout adapter that edits
   uxml.apply_patches/check_patches must still coordinate first"); the coordination happens BEFORE any writer
   is built, and the writer documents WHICH binding paths are known to work (the BindingRemapper attr keys the
   Golden Boy diff recorded, and nothing more). These stay preview-only until their own runtime test passes.

## The D1' rule for GUID reuse

Reusing an existing layout's GUID for new content counts as an **identity and reference change** under D1'
(`rea.md` Stage 4D decisions): it blocks until resolved. The block means: `graph.used_by` (the Stage 4C
dependency graph) is queried for the reused GUID, EVERY other user of it is listed in the build review, and any
override is recorded - never silent. The Golden Boy case is the standing test case:
**PlayerHierarchyTileDescription in PlayerReportPersonalTileSet still points at the repurposed layout** - the
diff's per-object records carry the exact description/layout pairs; the 5I writer's review must reproduce that
case: the reused layout, every other user found through used_by, and the recorded override.

## What 5I deliberately does NOT do

- It does not create new layout GUIDs (a new GUID is a new asset - not evidenced by the diff and out of scope).
- It does not touch `catalog.bin` (D5 stands).
- It does not lift any preview-only state except by the corresponding owner-run runtime test (one change per
  launch, the step 8 discipline).
- The Golden Boy files remain outside the repository and are never copied into FM Skin Studio output; they are
  evidence of existence, not a reference implementation to copy from.
