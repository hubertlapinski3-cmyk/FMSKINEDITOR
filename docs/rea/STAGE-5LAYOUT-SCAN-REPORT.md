# The in-app layout dump builder, accepted on set C (2026-11-20)

`skin_editor/layout_scan.py` builds an `fmlayout-index/2` dump from the user's own game bundles. The
FM27_LayoutMCP sqlite exporter (`skin_editor/layout_export.py`, `layout.export_index`) stays as a developer
cross-check only.

This is the acceptance evidence: the archived set C was verified against its `MANIFEST.json` first, then the
new builder's dump was compared, section by section, with the C dump the old sqlite exporter made. Every
comparison is by stable identity (GUID, local id, name, occurrence), never by array index. The full JSON report
is game-derived and lives outside the repo; the committed pointer is
`layout-scan-acceptance.json.pointer.txt` (sha256 `e2370a8e…32ee0`).

## Manifest first

`docs/rea/evidence/stage-5layout/layout-scan-acceptance.py` verifies every archived file before it builds
anything:

```
manifest: 537/537 files match, 0 mismatched, 4.8s
```

## Builder counts on set C

```
{'layouts': 7487, 'elements': 134674, 'includes': 14648, 'panels': 624, 'tiles': 5050,
 'compositions': 1834, 'cells': 5439, 'cell_configs': 5275, 'areas.map': 0, 'areas.anchors': 0,
 'elements_with_runtime_classes': 0}
fingerprint 2bfdadd4cc6f
validate: 0 violations
```

## The acceptance diff, every section

```
layouts       new   7487 | old   7487 | identical   7487 | only-new 0 | only-old 0 | changed 0
elements      new 134674 | old 134674 | identical 134674 | only-new 0 | only-old 0 | changed 0
includes      new  14648 | old  14648 | identical  14648 | only-new 0 | only-old 0 | changed 0
panels        new    624 | old    624 | identical    624 | only-new 0 | only-old 0 | changed 0
compositions  new   1834 | old   1834 | identical   1834 | only-new 0 | only-old 0 | changed 0
cells         new   5439 | old   5439 | identical   5439 | only-new 0 | only-old 0 | changed 0
cell_configs  new   5275 | old   5275 | identical   5275 | only-new 0 | only-old 0 | changed 0
tiles         new   5050 | old   5050 | identical   5050 | only-new 0 | only-old 0 | changed 0
STATUS: PASS
```

Identity keys used: layouts GUID; elements (layout GUID, local id); includes (from layout GUID, element local
id, alias, to layout GUID); panels panel id; compositions name; cells (composition, cell index); cell_configs
(composition, cell index, cfg index); tiles the multiset of (panel layout GUID, set, breakpoint, variant,
composition, cell, element id, cfg, size, tile GUID). There is no only-new record to verify against the
bundles and no only-old record to explain: the new producer reproduces every record.

Only `meta` differs, and that difference is deliberate: the old exporter recorded the 18 bundles its sqlite
index read; the new one records **every one of the 67 `ui-*.bundle` files it read** (the old 18 are all
included, 49 additional coverage entries). All 67 hashes equal both the archived `MANIFEST.json` and the
files on disk.

## The two unknowns: GUID and ord

- **GUID** is the Addressables asset GUID UnityPy exposes as `obj.container` on the VisualTreeAsset object.
  7487 layouts: 7487 unique 32-hex GUIDs, 0 duplicates, 0 empty; every GUID equals the one the old index
  published. No value is derived from a name, a path or a counter.
- **ord** is the pre-order position in a walk of `m_Children` (the serialized sibling order), starting at 0
  for the root. Every layout's elements have `ord == range(n)`; the full element section matches the old
  dump with 0 differences.

## The screen -> composition set join the old index precomputed

For every VisualTreeAsset the builder walks that layout's own serialized tree (template includes are not
expanded, matching the index) and collects composition set pointers from:

- `Bindings.m_gridCompositionSet` on an element;
- `GridCompositionSets[*].m_gridCompositionSetBindings.m_gridCompositionSet` on a multi-grid element;
- `Bindings.m_gridCompositionSet` from a template instance's `m_SerializedDataOverride` entries.

Cross-checked against the archived index's `screen_grids` table: **628 rows, multiset equal, 0 differences**.
Each nonzero set contributes its breakpoints' variants, and every variant contributes every cell config. This
is why the tiles section matches 5050/5050 as a multiset, including the rows that repeat because the same
grid is instantiated more than once.

## Tests

`tests/test_layout_scan.py` (8 tests, archived set C, no live game):

```
Ran 8 tests in 17.606s
OK
```

It pins section counts, GUID/ord resolution, the required joins (including SquadComposition-Standard's five
named tiles), that the source hashes cover every `ui-*.bundle` and match `MANIFEST.json`, fingerprint
stability across two runs, cancellation before and part-way through the build leaving `layout/current.json`
absent, and a changed bundle hash marking the dump `contaminated` (a changed catalog hash `stale`).

## The new dump in place of the old one

The new dump was written to
`%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117-from-bundles.json`
(fingerprint `2bfdadd4cc6fd07ee7a736c663df856be647b64e44e73f95ee803447029cf054`) and used through
`UIDOC_C_DUMP` for the C-side acceptance.

**Gate B** (`python -m unittest tests.test_uidoc`):

```
Ran 21 tests in 50.719s
OK
CROSS-BUILD B->C (provisional vanilla, verify pending): {'a_nodes': 91, 'b_nodes': 91, 'matched': 87,
 'ambiguous_nodes_a': 4, 'ambiguous_nodes_b': 4, 'unmatched_a': 0, 'unmatched_b': 0,
 'matched_share_of_a': 0.956, 'matched_share_of_b': 0.956, 'unmatched_a_by_top_layout_guid': {},
 'unmatched_b_by_top_layout_guid': {}}
```

**Squad acceptance** (`python -m unittest tests.test_uidoc_squad`):

```
Ran 8 tests in 18.145s
OK
```

**Both calibration gates** (`tests.test_build5g.Preflight`):

```
test_the_calibration_c_baseline_is_byte_identical ... ok
test_the_calibration_no_change_gate_is_byte_identical ... ok
Ran 2 tests in 52.231s
OK
```

## Full suites

Backend (`python -m unittest discover -s tests`):

```
Ran 843 tests in 336.525s
OK (skipped=42)
```

Studio (`npm test`):

```
Test Files  22 passed (22)
     Tests  241 passed (241)
```

## UI

The Playground's screen list, its 5F preview panel and the Tiles view now show a plain message and a
**Read the game** button (`studio/src/ReadLayoutDump.tsx`) instead of a dead end when no dump is imported.
The button starts `layout.scan` as a job and offers Cancel; the job imports only a finished, validated dump.
The Tiles view keeps the developer-only FM27_LayoutMCP loader, still hidden when no index is configured.

## Not built (by instruction)

- The Squad Large join at the owner's 2560x1440 / Information Display Small / Text Scaling Larger setting.
- The 5I resize writer.

Those are the next steps, not this commit. The game was not launched, installed into or modified.
