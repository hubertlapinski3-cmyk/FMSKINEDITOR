"""GV-FIX1: tile tokens (A1), failed-transaction recovery (A2), recursive captures (A3),
multi-file USS diagnostics (A6). Synthetic fixtures only; no game folder, no launch."""
import hashlib
import json
import shutil
import unittest
from pathlib import Path

from skin_editor import config, index_styles, layouttx, nav, ussdiag
from skin_editor.engine import Engine


class TablePlaceholder(unittest.TestCase):
    def test_table_view_tile_gets_a_placeholder_table_schematic(self):
        import tempfile
        from skin_editor import tables as tables_mod

        class FakeTables:
            def list(self, q=""):
                rows = [{"bundle": "ui-tableviews_assets_all.bundle", "name": "FirstTeamOverview", "path_id": "7"}]
                return [v for v in rows if q.lower() in v["name"].lower()]
            _views = {7: {"tree": {"m_tableView": {"m_tableConfig": [
                {"m_columnID": "name"}, {"m_columnID": "age"}]}}}}

        tree = nav.table_schematic_tree(FakeTables(), "FirstTeamOverview")
        self.assertIsNotNone(tree)
        headers = tree["children"][0]["children"]
        self.assertEqual([c["name"] for c in headers], ["name", "age"])
        # the renderer accepts the synthetic tree and produces a schematic
        res = nav.render_schematic_from_uxml(tree, {"element_id": "FirstTeamOverview", "grid": [0, 1, 16, 9]})
        self.assertTrue(res["uxml_resolved"])
        self.assertIsNotNone(res["schematic_data_url"])

    def test_no_matching_view_stays_name_and_size_only(self):
        import tempfile
        from skin_editor import tables as tables_mod

        class FakeTables:
            def list(self, q=""):
                return []
            _views = {}

        tree = nav.table_schematic_tree(FakeTables(), "NoSuchTile")
        self.assertIsNone(tree)


    def _engine(self, index, layouts=None):
        import tempfile
        e = Engine.__new__(Engine)
        e.index = index
        e.ws = config.Workspace(Path(tempfile.mkdtemp()) / "ws")
        if layouts is not None:
            # a minimal dump whose "tiles" carry the two tile names, so nav.screen's synthetic
            # trees (and therefore the token walk) resolve for them
            (e.ws.layout).mkdir(parents=True, exist_ok=True)
            (e.ws.layout / "current.json").write_text(json.dumps({
                "schema": "fmlayout-index/2", "game_build": "27.1.1.2511875",
                "composition_sets": [], "compositions": [],
                "tiles": [{"name": "FirstTeamOverview", "element_id": "FirstTeamOverview"},
                          {"name": "PortalMessagesTile", "element_id": "PortalMessagesTile"}],
                "layouts": [], "cells": []}), encoding="utf-8")
        if layouts is not None:
            e._layouts = lambda: layouts
        return e

class Recovery(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(__import__("tempfile").mkdtemp())
        self.folder = self.tmp / "CGC"
        self.folder.mkdir()
        (self.folder / "SquadComposition-Large").write_text("vanilla", encoding="utf-8")
        pkg = self.tmp / "pkg"
        (pkg / "custom-layouts").mkdir(parents=True)
        (pkg / "custom-layouts" / "SquadComposition-Large").write_text("edited", encoding="utf-8")
        f = pkg / "custom-layouts" / "SquadComposition-Large"
        (pkg / "custom-layouts.json").write_text(json.dumps(
            {"schema": "fm-customlayouts/1", "files": [{"name": "SquadComposition-Large",
                                                        "size": f.stat().st_size,
                                                        "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}]}), encoding="utf-8")
        self.tx = layouttx.apply(self.tmp / "journal", pkg, folder=self.folder,
                                 confirmations=["replace:SquadComposition-Large"])

    def test_failed_rollback_then_mark_resolved_and_restore_before(self):
        # the file changes since (not ours, not the original): a rollback attempt refuses -> rollback_failed, scan says 'none'
        (self.folder / "SquadComposition-Large").write_text("the game re-saved this", encoding="utf-8")
        layouttx.rollback(self.tmp / "journal", self.tx["tx_id"], self.folder)   # refuses quietly: state -> rollback_failed
        scan = layouttx.recovery_scan(self.tmp / "journal", self.folder)
        self.assertEqual(scan[0]["safe_action"], "none: a file changed since; resolve it by hand")
        # mark resolved: the journal stops blocking Apply
        r = layouttx.recover(self.tmp / "journal", self.tx["tx_id"], "mark_resolved", self.folder)
        self.assertEqual(r["state"], "resolved_manual")
        self.assertEqual(layouttx.recovery_scan(self.tmp / "journal", self.folder), [])
        # restore_before is the other route: the owner's bytes come back even after a change
        pkg = self.tmp / "pkg"
        tx2 = layouttx.apply(self.tmp / "journal", pkg, folder=self.folder,
                             confirmations=["replace:SquadComposition-Large"])
        (self.folder / "SquadComposition-Large").write_text("changed again", encoding="utf-8")
        layouttx.recover(self.tmp / "journal", tx2["tx_id"], "restore_before", self.folder, confirm=True)
        self.assertEqual((self.folder / "SquadComposition-Large").read_text(encoding="utf-8"),
                         "the game re-saved this")   # tx2's own backup, byte for byte

    def test_busy_refusal_carries_the_recovery_rows(self):
        (self.folder / "SquadComposition-Large").write_text("changed again", encoding="utf-8")
        layouttx.rollback(self.tmp / "journal", self.tx["tx_id"], self.folder)   # state -> rollback_failed
        pkg = self.tmp / "pkg"
        with self.assertRaises(layouttx.LayoutTxRefused) as ctx:
            layouttx.apply(self.tmp / "journal", pkg, folder=self.folder,
                           confirmations=["replace:SquadComposition-Large"])
        self.assertTrue(ctx.exception.recovery)
        self.assertIn("unfinished", str(ctx.exception))


class RecursiveCaptures(unittest.TestCase):
    def test_flat_and_nested_layouts_both_index(self):
        import tempfile
        tmp = Path(tempfile.mkdtemp())
        (tmp / "all1-M1-20261124T131424Z-001-CalendarTool.png").write_bytes(b"x")   # flat, pattern 1
        (tmp / "M2").mkdir()
        (tmp / "M2" / "Nested.png").write_bytes(b"x")                               # nested, pattern 2
        (tmp / "M1").mkdir()
        (tmp / "M1" / "Plain.png").write_bytes(b"x")                                # nested, pattern 2
        (tmp / "M1" / "Plain.png").write_bytes(b"x")                                # nested, pattern 2
        idx = nav._index_captures(str(tmp))
        self.assertIn(("M1", "calendartool"), idx)
        self.assertIn(("M2", "nested"), idx)
        self.assertIn(("M1", "plain"), idx)

    def test_captures_set_reports_the_count(self):
        import os
        import tempfile
        tmp = Path(tempfile.mkdtemp())
        (tmp / "all1-M1-20261124T131424Z-001-CalendarTool.png").write_bytes(b"x")
        e = Engine.__new__(Engine)
        from skin_editor import config as config_mod
        e.cfg = dict(config_mod.DEFAULTS)
        ws = Path(tempfile.mkdtemp())
        e.cfg["workspace_dir"] = str(ws)
        old = os.environ.get("FM27SE_WORKSPACE")           # keep config.save away from the real workspace config
        os.environ["FM27SE_WORKSPACE"] = str(ws)
        try:
            r = e.nav_captures_set({}, {"captures_dir": str(tmp)})
        finally:
            if old is None:
                os.environ.pop("FM27SE_WORKSPACE", None)
            else:
                os.environ["FM27SE_WORKSPACE"] = old
        self.assertEqual(r["captures"], 1)


class MultiFileDiagnostics(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "styles").mkdir()
        (self.tmp / "skin.json").write_text(json.dumps({"Name": "T", "Sheets": ["main.uss"]}), encoding="utf-8")
        (self.tmp / "main.uss").write_text(
            '/* main */\n@import url("styles/theme.uss");\n@import url("styles/TESTING.uss");\n', encoding="utf-8")
        (self.tmp / "styles" / "theme.uss").write_text(
            ":root { --ctrl-primary: #DC143C; --border-width-1: 0px; }\n"
            ".used-everywhere { background-color: var(--ctrl-primary); }\n", encoding="utf-8")
        (self.tmp / "styles" / "TESTING.uss").write_text(".t { border-width: 0px; }\n", encoding="utf-8")

    def test_imports_resolved_and_skin_tokens_seen(self):
        r = ussdiag.check_skin_folder(self.tmp)
        files = [d for d in r["diagnostics"] if d.get("severity") == "error"]
        self.assertEqual(files, [])                        # no @import syntax errors, no missing imports
        undefined = [d for d in r["diagnostics"] if d["code"] == "unknown-token"]
        self.assertEqual(undefined, [])                    # skin-wide tokens are treated as defined
        self.assertEqual(r["missing_imports"], [])
        self.assertIn("styles/theme.uss", r["sheets"])

    def test_missing_import_is_an_error_with_file_and_line(self):
        (self.tmp / "styles" / "TESTING.uss").write_text('@import url("styles/nope.uss");\n', encoding="utf-8")
        r = ussdiag.check_skin_folder(self.tmp)
        self.assertEqual(len(r["missing_imports"]), 1)
        self.assertEqual(r["missing_imports"][0]["path"], "styles/nope.uss")

    def test_packaging_warnings(self):
        r = ussdiag.check_skin_folder(self.tmp)
        codes = [p["code"] for p in r["packaging"]]
        self.assertIn("test-sheet", codes)                 # TESTING.uss loaded in a release skin
        self.assertIn("border-width-zero", codes)          # --border-width-1: 0px / border-width: 0px

    def test_hue_family_reported_not_blocked(self):
        (self.tmp / "styles" / "theme.uss").write_text(
            ":root { --ctrl-primary: #DC143C; --ctrl-a: #DC143C; --ctrl-b: #DC143C; --ctrl-c: #DC143C;"
            " --ctrl-off: #1465F0; }\n", encoding="utf-8")
        r = ussdiag.check_skin_folder(self.tmp)
        self.assertTrue(any(p["code"] == "hue-family" for p in r["packaging"]))