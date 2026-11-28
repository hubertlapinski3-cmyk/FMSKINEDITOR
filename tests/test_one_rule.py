"""AA1: off-grid regression for place_expanding/place_growth, and the one-rule candidate on the measured screens."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from skin_editor.render import one_rule, screen

DUMP = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json")
SESSION = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\clicks\20261121-111659")
PROFILE = ["PlayerReportPersonal-Large", "PlayerReportFitnessCardGridComposition-Large", "PlayingTimeCardGridComposition-Large",
           "PlayerContractUserOwnedNoWorkPermitGridComposition-Large", "PersonBiographyCardGridComposition-Large"]


@unittest.skipUnless(DUMP.is_file(), "needs the archived set-C layout dump")
class OneRule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = screen.Assembler(json.loads(DUMP.read_text(encoding="utf-8-sig")))

    def test_expanding_and_growth_stay_on_the_grid(self):
        # AA1 bug: the right cell of a full-width band landed at col 30 of a 30 column grid and lower bands restarted at col 0.
        for comp in PROFILE:
            for f in (self.a.place_expanding, self.a.place_growth):
                for eid, g in f(comp, 30, 13).items():
                    self.assertGreaterEqual(g["col"], 0, (comp, eid))
                    self.assertLessEqual(g["col"] + g["w"], 30, (comp, eid, g))

    def test_expanding_keeps_the_design_column_of_the_right_hand_tiles(self):
        got = self.a.place_expanding("PlayerReportPersonal-Large", 30, 13)
        self.assertEqual(got["PlayerContractNegotiationTile"]["col"], got["PlayerTransferStatus"]["col"])
        self.assertEqual(got["PlayerTransferStatus"]["col"], 26)

    def test_waterfill_shares_equally(self):
        self.assertEqual(one_rule._waterfill(10, [100, 100]), [5, 5])
        self.assertEqual(one_rule._waterfill(10, [2, 100]), [2, 8])

    def test_squad_height_goes_to_the_overview_not_the_one_row_block(self):
        g = one_rule.place_rule(self.a, "SquadComposition-Large", (30, 16), "V5", 1, col_mode="equal")
        self.assertEqual((g["HumanActionsControlPanelBlock"]["h"], g["FirstTeamOverview"]["h"]), (1, 15))
        self.assertEqual((g["Tactics"]["col"], g["Tactics"]["h"]), (26, 4))

    def test_profile_overview_rows_are_shared(self):
        g = one_rule.place_rule(self.a, "PlayerReportOverviewComposition-Large", (30, 13), "V5", 0, col_mode="equal")
        self.assertEqual((g["PlayerAttributesBlock"]["h"], g["Happiness"]["h"], g["Happiness"]["row"]), (10, 3, 10))
        self.assertEqual([g[k]["col"] for k in ("Happiness", "FItness", "PlayerForm", "PlayerTrainingOverview", "PlayerSeasonStats", "CareerStats")],
                         [0, 4, 8, 12, 16, 24])

    @unittest.skipUnless((SESSION / "panel-compositions.json").is_file(), "needs the C3 session folder")
    def test_all_ten_measured_screens(self):
        import fm_one_rule
        self.assertEqual(fm_one_rule.main(["x", str(SESSION)]), 0)
        res = json.loads((SESSION / "one-rule.json").read_text(encoding="utf-8"))
        self.assertEqual(len(res), 10)
        self.assertTrue(all(r["variants"]["V5+C2"]["pass"] for r in res))
        self.assertTrue(all(not v["off_grid"] for r in res for v in r["variants"].values()))


if __name__ == "__main__":
    unittest.main()
