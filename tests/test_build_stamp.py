"""RC-FIX6: the build stamp is baked into the frozen sidecar and reported by app.state."""
import json
import tempfile
import unittest
from pathlib import Path

from skin_editor import buildinfo, config
from skin_editor.engine import Engine


class Stamp(unittest.TestCase):
    def test_read_has_both_fields(self):
        d = buildinfo.read()
        self.assertEqual(set(d), {"commit", "built"})

    def test_write_roundtrip_and_clear(self):
        old = buildinfo.STAMP.read_text(encoding="utf-8")
        try:
            buildinfo.write("a" * 40, "2026-01-01T00:00:00Z")
            self.assertEqual(buildinfo.read(), {"commit": "a" * 40, "built": "2026-01-01T00:00:00Z"})
        finally:
            buildinfo.STAMP.write_text(old, encoding="utf-8")

    def test_app_state_reports_the_stamp(self):
        e = Engine.__new__(Engine)
        e.info = None
        e.index = None
        e.cfg = dict(config.DEFAULTS)
        e.ws = config.Workspace(Path(tempfile.mkdtemp()) / "ws")
        e.candidates = None
        e.jobs = type("J", (), {"latest_legacy": lambda self: None})()
        st = e.state({}, {})
        self.assertIn("build", st)
        self.assertEqual(set(st["build"]), {"commit", "built"})
