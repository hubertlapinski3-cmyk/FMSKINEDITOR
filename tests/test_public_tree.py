"""CLEAN1: the tracked public tree holds no internal notes or personal/game-derived paths."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import check_public_tree as guard  # noqa: E402


class PublicTree(unittest.TestCase):
    def test_no_forbidden_paths_or_sensitive_strings(self):
        self.assertEqual(guard.findings(ROOT), [])


if __name__ == "__main__":
    unittest.main()
