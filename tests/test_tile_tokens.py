"""RC-FIX6: nav.tile_tokens resolves the tile's GUID to its own VisualTreeAsset, filters to colour
properties, drops --none, and keeps the nodes each colour paints for the tint."""
import json
import os
import tempfile
import unittest
from pathlib import Path

from skin_editor import config
from skin_editor.engine import Engine


class GuidJoin(unittest.TestCase):
    def _engine(self, dump):
        e = Engine.__new__(Engine)
        e.index = None
        e.cfg = dict(config.DEFAULTS)
        e.ws = config.Workspace(Path(tempfile.mkdtemp()) / "ws")
        (e.ws.layout).mkdir(parents=True, exist_ok=True)
        (e.ws.layout / "current.json").write_text(json.dumps(dump), encoding="utf-8")
        return e

    def test_cell_guid_resolves_to_the_tiles_own_layout(self):
        dump = {
            "schema": "fmlayout-index/2",
            "cells": [{"composition": "Comp", "cell_index": 2, "element_id": "MyTile"}],
            "tiles": [{"composition": "Comp", "cell_index": 2, "tile_layout_id": 77}],
            "layouts": [{"id": 77, "name": "MyTileLayout", "guid": "abc123",
                         "bundle": "ui-visualtreeassets_assets_globalvisualtreeassetpreload.bundle"}],
        }
        e = self._engine(dump)
        vta = e._tile_vta("MyTile")
        self.assertEqual(vta["name"], "MyTileLayout")
        self.assertEqual(vta["guid"], "abc123")
        self.assertTrue(vta["bundle"].endswith("globalvisualtreeassetpreload.bundle"))
        called = {}

        def render(q, b):
            called.update(b)
            return {"bundle": vta["bundle"], "path_id": "9", "tree": [{
                "name": "root", "classes": ["c"],
                "computed": {
                    "color": {"value": "#112233", "tokens": ["--paint"],
                              "source": {"sheet": "S", "selector": ".c"}},
                    "background-color": {"value": "none", "tokens": ["--none"],
                                         "source": {"sheet": "S", "selector": ".c"}},
                }}]}

        e.render_layout = render
        r = e.nav_tile_tokens({}, {"element_id": "MyTile"})
        self.assertEqual(called["name"], "MyTileLayout")          # rendered by the joined layout, not a fixed bundle
        self.assertEqual([t["name"] for t in r["tokens"]], ["--paint"])
        self.assertEqual(r["tokens"][0]["source"], {"sheet": "S", "selector": ".c", "property": "color"})
        self.assertEqual(r["tokens"][0]["nodes"], [{"name": "root", "classes": ["c"]}])
        self.assertEqual(r["path_id"], "9")


REAL_WS = Path(os.environ.get("FM27SE_WORKSPACE") or (Path.home() / "AppData" / "Local" / "FM27SkinEditor"))


class RealSnapshot(unittest.TestCase):
    def test_messages_tile_has_many_colour_tokens(self):
        dump = REAL_WS / "layout" / "current.json"
        if not dump.is_file():
            self.skipTest("no imported layout dump")
        cfg = config.load()
        if not cfg.get("aa_dir") or not Path(cfg["aa_dir"]).is_dir():
            self.skipTest("no game install")
        e = Engine()
        r = e.nav_tile_tokens({}, {"element_id": "PortalMessagesTile"})
        self.assertGreaterEqual(len(r["tokens"]), 20)
        self.assertNotIn("--none", [t["name"] for t in r["tokens"]])
        self.assertTrue(all(t["source"] and t["source"].get("sheet") for t in r["tokens"]))
