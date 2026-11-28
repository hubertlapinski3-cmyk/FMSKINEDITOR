"""Refresh the protected-files record after the Stage 5 work: each protected file's current sha256, plus the
Stage 5 changes recorded against it, so the original (Stage 4D-era) uncommitted work stays separable from the
Stage 5 edits. Also records the previous record's UNCHANGED files for continuity."""
import hashlib
import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "docs" / "rea" / "evidence" / "stage-5join" / "protected-files-stage5-final.md"
STAGE5_CHANGES = {
    "skin_editor\\uidoc\\build.py": [
        "5C2: the (bundle, path_id, m_Id) join (replacing by-position cascade pairing), panel nodes from the "
        "dump + the ui-panelids cross-check, MEASURED_BREAKPOINTS as data, identity-uniqueness counting, "
        "serialized cross-checks, tile_description nodes + references_layout edges (addendum read 2)",
        "review follow-up: the panel links read DIRECTLY from ui-panelids (layout_export.read_panels) with the "
        "dump's table demoted to a cross-check (PANELIDS_TABLE_MISMATCH / PANELIDS_UNREAD gaps)",
    ],
    "skin_editor\\uidoc\\inventory.py": [
        "5C2: the panels category + the tile_descriptions category with the configuration layouts (addendum read 2)",
        "review follow-up: read_panels_own - the inventory's OWN ui-panelids decode, deliberately separate from "
        "layout_export.read_panels (the cross-check compares two readers)",
    ],
    "tests\\test_uidoc.py": [
        "5C2: the b_dump fixture repaired to read the archived B dump (the workspace's current.json now holds "
        "the C dump); no protected-content change",
    ],
    "skin_editor\\uxml.py": [],
    "skin_editor\\asset_hash.py": [],
    "skin_editor\\render\\assets.py": [],
    "skin_editor\\render\\guids.py": [],
    "skin_editor\\render\\layouts.py": [],
    "skin_editor\\render\\sheets.py": [],
    "skin_editor\\uidoc\\model.py": [],
    "skin_editor\\uidoc\\composition.py": [
        "5E addendum: read_descriptions - each cell's tile-configuration descriptions with sizes, min/max and "
        "the layout references (the addendum's step 2 reads); no other change",
    ],
}
PREV_UNCHANGED_NOTE = "unchanged from the Stage 5B record (docs/rea/evidence/stage-5b/protected-files-before.txt) and through 5C2/5D/5E"

lines = ["# Protected files after the Stage 5 work (2026-11-18)", "",
         "Each file's current sha256, with every Stage 5 change recorded against it, so the original protected",
         "work (Stage 4D-era uncommitted changes, recorded at 5B) stays separable from the Stage 5 edits.", ""]
for rel, changes in STAGE5_CHANGES.items():
    f = ROOT / rel
    h = hashlib.sha256(f.read_bytes()).hexdigest()
    lines.append("## %s" % rel)
    lines.append("- sha256 (current): %s" % h)
    lines.append("- mtime: %s" % datetime.datetime.fromtimestamp(f.stat().st_mtime))
    if changes:
        for c in changes:
            lines.append("- Stage 5 change: %s" % c)
    else:
        lines.append("- %s" % PREV_UNCHANGED_NOTE)
    lines.append("")
OUT.write_text("\n".join(lines), encoding="utf-8")
print("written:", OUT)
