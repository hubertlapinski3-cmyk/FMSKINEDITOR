"""K1: the safety tool's pre-run byte copies and post-run content diff."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "docs" / "rea" / "evidence" / "stage-5nav" / "test-c-safety.py"
spec = importlib.util.spec_from_file_location("test_c_safety", SCRIPT)
safety = importlib.util.module_from_spec(spec)
spec.loader.exec_module(safety)


class SafetySnapshot(unittest.TestCase):
    def test_snapshot_copies_small_files_and_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            a = d / "si_live_dbcs.xml"
            b = d / "config.xml"
            a.write_text("<record>old</record>\n", encoding="utf-8")
            b.write_text("<config/>\n", encoding="utf-8")
            out = d / "safety-pre.json"
            folder = safety.snapshot_files([a, b], out)
            self.assertTrue((folder / "manifest.json").is_file())
            manifest = __import__("json").loads((folder / "manifest.json").read_text(encoding="utf-8"))
            self.assertIn(str(a), manifest)
            self.assertTrue((folder / manifest[str(a)]).is_file())

    def test_content_diff_names_both_sides(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            old = d / "old.xml"
            new = d / "new.xml"
            old.write_text("<record><value>1</value></record>\n", encoding="utf-8")
            new.write_text("<record><value>2</value></record>\n", encoding="utf-8")
            diff = safety.content_diff(old, new)
            self.assertIn("-<record><value>1</value></record>", diff)
            self.assertIn("+<record><value>2</value></record>", diff)
            self.assertIn("--- " + str(old), diff)

    def test_identical_files_have_empty_diff(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            a = d / "same.xml"
            a.write_text("<record/>\n", encoding="utf-8")
            self.assertEqual(safety.content_diff(a, a), "")

    @staticmethod
    def _dbcs(lacl="63930800909804", ident="1986096245", etag="", extra=""):
        return ("<record>\n\t<record id=\"value\">\n"
                "\t\t<unsigned id=\"id\" value=\"%s\"/>\n"
                "\t\t<string id=\"etag\" value=\"%s\"/>\n"
                "\t\t<large id=\"lacl\" value=\"%s\"/>\n"
                "%s\t</record>\n</record>\n" % (ident, etag, lacl, extra))

    def test_dbcs_lacl_only_change_passes(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            old, new = d / "old.xml", d / "new.xml"
            old.write_text(self._dbcs(lacl="63930800909804"), encoding="utf-8")
            new.write_text(self._dbcs(lacl="63930800909805"), encoding="utf-8")
            ok, reason, diff = safety.compare_live_dbcs(old, new)
            self.assertTrue(ok)
            self.assertEqual(reason, "lacl changed")
            self.assertIn("lacl", diff)

    def test_dbcs_id_change_fails(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            old, new = d / "old.xml", d / "new.xml"
            old.write_text(self._dbcs(), encoding="utf-8")
            new.write_text(self._dbcs(ident="1986096246"), encoding="utf-8")
            ok, reason, _ = safety.compare_live_dbcs(old, new)
            self.assertFalse(ok)
            self.assertEqual(reason, "id changed")

    def test_dbcs_etag_change_fails(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            old, new = d / "old.xml", d / "new.xml"
            old.write_text(self._dbcs(), encoding="utf-8")
            new.write_text(self._dbcs(etag="x"), encoding="utf-8")
            ok, reason, _ = safety.compare_live_dbcs(old, new)
            self.assertFalse(ok)
            self.assertEqual(reason, "etag changed")

    def test_dbcs_structure_change_fails(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            old, new = d / "old.xml", d / "new.xml"
            old.write_text(self._dbcs(), encoding="utf-8")
            new.write_text(self._dbcs(extra="\t\t<large id=\"extra\" value=\"1\"/>\n"), encoding="utf-8")
            ok, reason, _ = safety.compare_live_dbcs(old, new)
            self.assertFalse(ok)
            self.assertEqual(reason, "structure changed")



if __name__ == "__main__":
    unittest.main()
