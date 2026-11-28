"""Tests for UIX1 nav.tree, panel-to-composition linking, and tile cut-out geometry."""
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image

from skin_editor import config, layout_dump, layoutspace, nav


class NavTests(unittest.TestCase):
    def setUp(self):
        nav.clear_caches()

    def test_nav_tree_and_linking(self):
        ws = config.Workspace(config.default_workspace())
        tree = nav.build_nav_tree(ws, {"captures_dir": ""})
        self.assertIn("top_entries", tree)
        self.assertIn("match_section", tree)
        self.assertIn("not_reached_by_reason", tree)
        self.assertEqual(tree["build_label"], nav.BUILD_LABEL)
        self.assertGreaterEqual(tree["counts"]["match_section_items"], 1)
        self.assertEqual(tree["captures_dir"], "")

    def test_cutout_geometry_measured_and_rea_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = config.Workspace(Path(tmp))
            # Save minimal synthetic layout dump for SquadScreen and an unmeasured panel
            (ws.layout / "current.json").write_text(json.dumps({
                "schema": "fmlayout-index/2",
                "game_build": "27.1.1.2511875",
                "composition_sets": [
                    {"name": "SquadTileCompositionSet", "panel": "SquadScreen"},
                    {"name": "CustomUnmeasuredSet", "panel": "UnmeasuredPanel"},
                ],
                "compositions": [
                    {"name": "SquadComposition-Large", "composition_set": "SquadTileCompositionSet", "breakpoint": "Large", "variant": "FM"},
                    {"name": "UnmeasuredComp-Large", "composition_set": "CustomUnmeasuredSet", "breakpoint": "Large", "variant": "FM"},
                ],
                "cells": [
                    {"composition": "SquadComposition-Large", "cell_index": 0, "element_id": "FirstTeamOverview", "x": 0, "y": 1, "w": 16, "h": 9},
                    {"composition": "UnmeasuredComp-Large", "cell_index": 0, "element_id": "CustomTile", "x": 0, "y": 0, "w": 10, "h": 8},
                ],
            }), encoding="utf-8")

            measured = nav.compute_tile_cutouts(ws, "SquadScreen", layoutspace.PROFILE_FULLSCREEN)
            self.assertEqual(measured["source_kind"], "measured")
            self.assertEqual(measured["confidence"], "measured")
            self.assertEqual(len(measured["tiles"]), 1)
            self.assertEqual(measured["tiles"][0]["element_id"], "FirstTeamOverview")

            fallback = nav.compute_tile_cutouts(ws, "UnmeasuredPanel", layoutspace.PROFILE_FULLSCREEN)
            self.assertEqual(fallback["source_kind"], "rea_fallback")
            self.assertEqual(fallback["confidence"], "computed")
            self.assertEqual(len(fallback["tiles"]), 1)
            self.assertEqual(fallback["tiles"][0]["element_id"], "CustomTile")

    def test_synthetic_capture_crop_and_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = config.Workspace(root / "ws")
            caps = root / "captures"
            caps.mkdir()
            # Create synthetic 2560x1440 PNG capture with non-blank texture (stddev >= 1.5)
            img_path = caps / "all1-M1-20261124T131424Z-001-SquadScreen.png"
            from PIL import ImageDraw
            im = Image.new("RGB", (2560, 1440), (20, 40, 60))
            dr = ImageDraw.Draw(im)
            for rx in range(0, 2560, 40):
                dr.rectangle([rx, 0, rx + 20, 1440], fill=(70, 90, 120))
            im.save(img_path)
            (ws.layout / "current.json").write_text(json.dumps({
                "schema": "fmlayout-index/2",
                "game_build": "27.1.1.2511875",
                "composition_sets": [{"name": "SquadTileCompositionSet", "panel": "SquadScreen"}],
                "compositions": [{"name": "SquadComposition-Large", "composition_set": "SquadTileCompositionSet", "breakpoint": "Large", "variant": "FM"}],
                "cells": [{"composition": "SquadComposition-Large", "cell_index": 0, "element_id": "Tactics", "x": 16, "y": 0, "w": 4, "h": 4}],
            }), encoding="utf-8")
            cfg = {"captures_dir": str(caps)}
            first = nav.screen_content(ws, cfg, "SquadScreen", layoutspace.PROFILE_FULLSCREEN)
            self.assertEqual(first["level"], "captured")
            self.assertFalse(first["cached"])
            self.assertTrue(first["tiles"][0]["cutout_data_url"].startswith("data:image/png;base64,"))
            self.assertEqual(first["tiles"][0]["default_view"], "cutout")
            second = nav.screen_content(ws, cfg, "SquadScreen", layoutspace.PROFILE_FULLSCREEN)
            self.assertTrue(second["cached"])
            self.assertLess(second["elapsed_ms"], 300.0)

    def test_uxml_schematic_rendering_and_view_selection(self):
        ws = config.Workspace(config.default_workspace())
        cfg = {**config.load(), "captures_dir": ""}
        tree = nav.build_nav_tree(ws, cfg)
        if tree["top_entries"]:
            self.assertGreaterEqual(tree["counts"]["linked_menu_items"], 200)
            self.assertGreaterEqual(tree["counts"]["marked_dropdown_or_action"], 1)
            self.assertGreaterEqual(tree["counts"]["captured_panels_reachable_from_menu"], 100)
        self.assertEqual(tree["counts"]["not_placed"], 0)
        self.assertTrue(tree["more_screens"])

        # Synthetic UXML tree -> Schematic PNG
        uxml_tree = {
            "type": "VisualElement",
            "name": "Root",
            "children": [
                {"type": "VisualElement", "name": "header", "classes": ["header"]},
                {"type": "SIImage", "name": "badge", "classes": ["icon"]},
                {"type": "SIText", "name": "title", "classes": ["label"]},
                {"type": "VisualElement", "name": "footer", "classes": ["footer"]},
            ],
        }
        res = nav.render_schematic_from_uxml(uxml_tree, {"element_id": "SquadTile", "grid": [0, 0, 8, 6]})
        self.assertTrue(res["uxml_resolved"])
        self.assertTrue(res["schematic_data_url"].startswith("data:image/png;base64,"))
        self.assertEqual(res["caption"], "Schematic. The game fills in the content.")

        # Missing UXML -> name and size only fallback
        miss = nav.render_schematic_from_uxml(None, {"element_id": "MissingTile", "grid": [0, 0, 4, 4]})
        self.assertFalse(miss["uxml_resolved"])
        self.assertIsNone(miss["schematic_data_url"])

    def test_nested_grid_cutout_geometry_and_recrop(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = config.Workspace(root / "ws")
            caps = root / "captures"
            caps.mkdir()
            (ws.layout / "current.json").write_text(json.dumps({
                "schema": "fmlayout-index/2",
                "game_build": "27.1.1.2511875",
                "composition_sets": [{"name": "NestedHostSet", "panel": "SyntheticNestedPanel"}],
                "compositions": [
                    {"name": "OuterHostComp-Large", "composition_set": "OuterOnlySet", "breakpoint": "Large", "variant": "FM"},
                    {
                        "name": "InnerNestedComp-Large",
                        "composition_set": "NestedHostSet",
                        "breakpoint": "Large",
                        "variant": "FM",
                        "nested": True,
                        "parent_composition": "OuterHostComp-Large",
                        "parent_cell": "InnerGridContainer",
                    },
                ],
                "cells": [
                    {"composition": "OuterHostComp-Large", "cell_index": 0, "element_id": "LeftNav", "x": 0, "y": 0, "w": 6, "h": 16, "min_w": 6, "min_h": 16, "max_w": 6, "max_h": 16},
                    {"composition": "OuterHostComp-Large", "cell_index": 1, "element_id": "TopBanner", "x": 6, "y": 0, "w": 12, "h": 2, "min_w": 12, "min_h": 2, "max_w": 12, "max_h": 2},
                    {"composition": "OuterHostComp-Large", "cell_index": 2, "element_id": "InnerGridContainer", "x": 6, "y": 2, "w": 12, "h": 8, "min_w": 12, "min_h": 8, "max_w": 12, "max_h": 8},
                    {"composition": "InnerNestedComp-Large", "cell_index": 0, "element_id": "NestedCardTemplate", "x": 0, "y": 4, "w": 4, "h": 2, "min_w": 4, "min_h": 2, "max_w": 4, "max_h": 2},
                    {"composition": "InnerNestedComp-Large", "cell_index": 1, "element_id": "NestedCardTemplate", "x": 4, "y": 4, "w": 4, "h": 2, "min_w": 4, "min_h": 2, "max_w": 4, "max_h": 2},
                ],
            }), encoding="utf-8")

            cut = nav.compute_tile_cutouts(ws, "SyntheticNestedPanel", layoutspace.PROFILE_FULLSCREEN)
            self.assertEqual(len(cut["tiles"]), 2)
            r0, r1 = cut["tiles"][0]["rect"], cut["tiles"][1]["rect"]
            # Nested container origin: UI (15.6 + 12 + 6*82, 85.9 + 12 + 2*82) = (519.6, 261.9)
            # Nested padding = 0 px; compacted row = 0; scale = 1.024 -> x0=532.1, x1=868.0, y=268.2
            self.assertAlmostEqual(r0[0], 519.6 * 1.024, delta=0.2)
            self.assertAlmostEqual(r1[0], (519.6 + 4 * 82) * 1.024, delta=0.2)
            self.assertAlmostEqual(r0[1], 261.9 * 1.024, delta=0.2)
            self.assertGreater(r1[0], r0[0] + 300.0)

            # Paint non-blank stripes ONLY inside the true nested screen rects; rest of screenshot is flat blank
            from PIL import ImageDraw
            good_img = caps / "all1-M1-20261124T131424Z-012-SyntheticNestedPanel.png"
            im = Image.new("RGB", (2560, 1440), (24, 24, 28))
            dr = ImageDraw.Draw(im)
            for rx, ry, rw, rh in (r0, r1):
                for sx in range(int(rx), int(rx + rw), 16):
                    dr.rectangle([sx, int(ry), min(int(rx + rw), sx + 8), int(ry + rh)], fill=(210, 220, 235))
            im.save(good_img)

            # Also add a bogus -999- ad-hoc blank probe file; _index_captures must keep the real numbered sweep capture
            bad_probe = caps / "all1-M1-20261127T070331Z-999-SyntheticNestedPanel.png"
            Image.new("RGB", (2560, 1440), (24, 24, 28)).save(bad_probe)

            scr = nav.screen_content(ws, {"captures_dir": str(caps)}, "SyntheticNestedPanel", layoutspace.PROFILE_FULLSCREEN)
            self.assertEqual(scr["capture_date"], "20261124T131424Z")
            self.assertEqual(len(scr["tiles"]), 2)
            for t in scr["tiles"]:
                self.assertEqual(t["default_view"], "cutout")
                self.assertTrue(t.get("cutout_data_url", "").startswith("data:image/png;base64,"))

    def test_unified_placement_across_20_compositions_and_3_profiles(self):
        from skin_editor.engine import Engine

        eng = Engine()
        d = layout_dump.load(eng.ws)
        if not d or not (Path(eng.cfg.get("aa_dir") or "") / "ui-tileslayouts_assets_all.bundle").is_file() and not eng.cfg.get("game_dir"):
            self.skipTest("needs imported layout dump and game bundles")

        compositions_20 = [
            ("PortalScreen", "Portal-Large"),
            ("SquadScreen", "SquadComposition-Large"),
            ("TacticalPlannerTool", "TacticalPlannerCoreComposition-Large"),
            ("RecruitmentScreen", "RecruitmentComposition-Large"),
            ("TrainingScreen", "TrainingOverviewGridComposition-Large"),
            ("ClubScreen", "ClubComposition-Large"),
            ("ClubFinancesCard", "ClubFinancesCardGridComposition-Large"),
            ("ClubVisionCard", "ClubVisionCardGridComposition-Large"),
            ("ClubSupportersCard", "ClubSupportersCardGridComposition-Large"),
            ("ClubBoardCard", "ClubBoardCardGridComposition-Large"),
            ("ClubAllStaffTool", "OverviewTabGridComposition-Large"),
            ("PlayerReport", "PlayerReportOverviewComposition-Large"),
            ("PlayerContractCard", "PlayerContractUserOwnedNoWorkPermitGridComposition-Large"),
            ("NonPlayerReport", "NonPlayerReportOverviewGridComposition-Large"),
            ("NonPlayerReportOverviewHistoryCard", "NonPlayerReportOverviewHistoryCardGridComposition"),
            ("PortalMessagesTool", "3_Tiles_8x4-Expandable_2x4x2"),
            ("StaffSearchReport", "StaffSearchReportBottomBarGridComposition"),
            ("ScoutingRangeCard", "ScoutingRangeCardGridComposition"),
            ("SquadAtmosphereCard", "SquadAtmosphereCardComposition-Large"),
            ("SquadYouthSetupReport", "SquadYouthSetupReportOverviewGridComposition-Large"),
        ]
        profiles_3 = [
            layoutspace.PROFILE_FULLSCREEN,
            layoutspace.PROFILE_FULLSCREEN_MEDIUM,
            layoutspace.PROFILE_FULLSCREEN_LARGE,
        ]
        self.assertEqual(len(compositions_20), 20)

        for panel, comp in compositions_20:
            for prof in profiles_3:
                # 1. Game view cut-outs
                cut = nav.compute_tile_cutouts(eng.ws, panel, prof, comp_name=comp)
                cut_rects = [t["rect"] for t in cut["tiles"]]
                self.assertTrue(cut_rects, (comp, prof))

                # 2. Game Layouts runtime pane (bundle / game_folder base)
                rt_pane = eng.customlayout_runtime({}, {"composition": comp, "profile": prof})
                pane_rects = [c["rect"] for c in rt_pane["cells"]]

                # 3. Game view edit overlay (staged object round-tripped from customlayout.base)
                base = eng.customlayout_base({}, {"composition": comp, "profile": prof})
                rt_edit = eng.customlayout_runtime({}, {"composition": comp, "object": base["object"], "profile": prof})
                edit_rects = [c["rect"] for c in rt_edit["cells"]]

                self.assertEqual(cut_rects, pane_rects, f"cut-out vs Game Layouts runtime mismatch on {comp} @ {prof}")
                self.assertEqual(cut_rects, edit_rects, f"cut-out vs Game view edit mismatch on {comp} @ {prof}")


if __name__ == "__main__":
    unittest.main()
