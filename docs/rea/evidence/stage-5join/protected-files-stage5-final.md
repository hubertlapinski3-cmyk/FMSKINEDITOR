# Protected files after the Stage 5 work (2026-11-18)

Each file's current sha256, with every Stage 5 change recorded against it, so the original protected
work (Stage 4D-era uncommitted changes, recorded at 5B) stays separable from the Stage 5 edits.

## skin_editor\uidoc\build.py
- sha256 (current): 2a75132934e4b9927e29dc6117c49a4f5d1981d6ce7be7d678a8362d6788ea5a
- mtime: 2026-11-18 17:07:45.215784
- Stage 5 change: 5C2: the (bundle, path_id, m_Id) join (replacing by-position cascade pairing), panel nodes from the dump + the ui-panelids cross-check, MEASURED_BREAKPOINTS as data, identity-uniqueness counting, serialized cross-checks, tile_description nodes + references_layout edges (addendum read 2)
- Stage 5 change: review follow-up: the panel links read DIRECTLY from ui-panelids (layout_export.read_panels) with the dump's table demoted to a cross-check (PANELIDS_TABLE_MISMATCH / PANELIDS_UNREAD gaps)

## skin_editor\uidoc\inventory.py
- sha256 (current): 2e938f1ea3d759ed0f250724a560dd8d3a4a5b1f47d227b7cbd858f031e4a016
- mtime: 2026-11-18 17:39:09.279185
- Stage 5 change: 5C2: the panels category + the tile_descriptions category with the configuration layouts (addendum read 2)
- Stage 5 change: review follow-up: read_panels_own - the inventory's OWN ui-panelids decode, deliberately separate from layout_export.read_panels (the cross-check compares two readers)

## tests\test_uidoc.py
- sha256 (current): ee3197891501a9300fad25d8409e0f95ce96228d80eb64539e802375f3dfa611
- mtime: 2026-11-18 15:09:27.313037
- Stage 5 change: 5C2: the b_dump fixture repaired to read the archived B dump (the workspace's current.json now holds the C dump); no protected-content change

## skin_editor\uxml.py
- sha256 (current): b4a3efd423a6ae0bf2bf1bccf55a428175b6aba50db39c01fe2964e5089512c6
- mtime: 2026-11-17 22:58:23.829985
- unchanged from the Stage 5B record (docs/rea/evidence/stage-5b/protected-files-before.txt) and through 5C2/5D/5E

## skin_editor\asset_hash.py
- sha256 (current): 789aa024deb2c133867f1758632229e1259516d13b9d1bd0c073227cdd568e1d
- mtime: 2026-11-17 22:57:31.937746
- unchanged from the Stage 5B record (docs/rea/evidence/stage-5b/protected-files-before.txt) and through 5C2/5D/5E

## skin_editor\render\assets.py
- sha256 (current): dab2971044bb0bff97603a8399ec4eccf138944502e88469eb2b291d66b352ea
- mtime: 2026-11-17 22:58:17.683166
- unchanged from the Stage 5B record (docs/rea/evidence/stage-5b/protected-files-before.txt) and through 5C2/5D/5E

## skin_editor\render\guids.py
- sha256 (current): a39d1e30007d31ed095d601584d600f7890dcec641c09ee29363e99e8f25e11d
- mtime: 2026-11-17 22:58:01.884457
- unchanged from the Stage 5B record (docs/rea/evidence/stage-5b/protected-files-before.txt) and through 5C2/5D/5E

## skin_editor\render\layouts.py
- sha256 (current): 79301c856ec34196c9e5db44de0f56a0edbba90cdbc33e379a0ecc037dae870e
- mtime: 2026-11-17 22:57:56.133818
- unchanged from the Stage 5B record (docs/rea/evidence/stage-5b/protected-files-before.txt) and through 5C2/5D/5E

## skin_editor\render\sheets.py
- sha256 (current): e5595a0024c41dc05d61ce5655c5251cf4324be86327e07afb0d1fb90449a706
- mtime: 2026-11-17 23:05:17.338788
- unchanged from the Stage 5B record (docs/rea/evidence/stage-5b/protected-files-before.txt) and through 5C2/5D/5E

## skin_editor\uidoc\model.py
- sha256 (current): 51aa2604856ca68bc9dbb246e2e357e9f564f4b351f8b8ccd048331d4ab26cbe
- mtime: 2026-11-17 22:58:49.320001
- unchanged from the Stage 5B record (docs/rea/evidence/stage-5b/protected-files-before.txt) and through 5C2/5D/5E

## skin_editor\uidoc\composition.py
- sha256 (current): 7dccd8ddcd3145719116440f7dd882276cfde239e51d31633484eb9971026c24
- mtime: 2026-11-18 16:29:18.973818
- Stage 5 change: 5E addendum: read_descriptions - each cell's tile-configuration descriptions with sizes, min/max and the layout references (the addendum's step 2 reads); no other change
