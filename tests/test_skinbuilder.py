"""SB1: FM Skin Builder skin folder import/export, the read-only UXML text export and the style usage CSV.
All fixtures are synthetic; nothing here reads or writes a game folder."""
import json

import pytest

from skin_editor import projfmt, project as project_mod, skinbuilder


# ---------------------------------------------------------------- synthetic FMSB folder
@pytest.fixture
def sb_folder(tmp_path):
    root = tmp_path / "crimson-clean"
    (root / "styles").mkdir(parents=True)
    (root / "assets" / "graphics").mkdir(parents=True)
    (root / "assets" / "fonts").mkdir(parents=True)
    (root / "table-views").mkdir()
    (root / "tile-layouts").mkdir()
    (root / "config.json").write_text(json.dumps({"schema_version": 1, "name": "Crimson Clean",
                                                  "includes": ["styles", "graphics", "fonts"]}))
    (root / "styles" / "main.uss").write_text(
        "/* a comment */\n.primary-button { --accent: #DC143C; background-color: var(--accent); padding: 12px; }\n"
        ".title { font-size: 18px; }\n")
    (root / "styles" / "mapping.json").write_text(json.dumps({"main.uss": ["AlwaysAppliedStyleSheet"]}))
    (root / "assets" / "graphics" / "banner.png").write_bytes(b"\x89PNG fake")
    (root / "assets" / "graphics" / "star.svg").write_text("<svg xmlns='x'></svg>")
    (root / "assets" / "graphics" / "mapping.json").write_text(json.dumps({
        "banner.png": ["Banner_*"],
        "star.svg": {"type": "vector", "targets": ["StarIcon"]}}))
    (root / "assets" / "fonts" / "GameFont.ttf").write_bytes(b"\x00\x01\x00\x00 fake ttf")
    (root / "table-views" / "squad.json").write_text(json.dumps({
        "schema_version": 1, "name": "SquadView",
        "columns": [{"columnID": "name", "widthOverride": 220},
                    {"columnID": "age", "minWidthOverride": 40}]}))
    (root / "tile-layouts" / "portal.json").write_text(json.dumps({
        "schema_version": 1, "composition": "Portal", "tiles": []}))
    return root


RESOLVER = {"images": {"Banner_A": [{"bundle": "ui-x_assets_all.bundle", "path_id": "101", "kind": "texture"}],
                       "Banner_B": [{"bundle": "ui-x_assets_all.bundle", "path_id": "102", "kind": "texture"}],
                       "StarIcon": [{"bundle": "ui-y_assets_all.bundle", "path_id": "201", "kind": "svg"}]},
            "font": {"GameFont": "--font-family-main"}}


def test_import_routes_every_category(tmp_path, sb_folder):
    ws = _workspace(tmp_path)
    r = skinbuilder.import_skin(ws, sb_folder, "crimson", resolver=RESOLVER)
    assert r["imported"] == {"sheets": 1, "images": 3, "fonts": 1, "tables": 1, "tile_layouts": 0}
    p = projfmt.read(ws, "crimson")
    # styles -> the styles editor (scoped rules onto the mapped game sheet); skin-local vars become token overrides
    assert [e["sheet"] for e in p["scoped_rules"]] == ["AlwaysAppliedStyleSheet", "AlwaysAppliedStyleSheet"]
    assert p["token_overrides"] == [{"token": "--accent", "value": {"rgb": "#DC143C", "a": 1.0}}]
    # images -> swaps with the catalog's bundle, path id and kind (vector svg stays svg)
    kinds = {(e["name"], e["kind"]) for e in p["image_swaps"]}
    assert ("Banner_A", "texture") in kinds and ("StarIcon", "svg") in kinds
    # fonts -> a font swap onto the matched token
    assert p["font_swaps"] == [{"token": "--font-family-main", "source": "GameFont.ttf"}]
    # table views -> a table patch with only the width op
    assert p["table_patches"][0]["ops"] == [{"op": "set-width", "column": "name", "width": 220}]
    # the font and image files were copied into the project
    d = projfmt.folder(ws, "crimson")
    assert (d / "fonts" / "GameFont.ttf").read_bytes().startswith(b"\x00\x01\x00\x00")
    assert (d / "images" / "banner.png").is_file()
    # what cannot be mapped is listed by file and line
    files = {u["file"] for u in r["unmapped"]}
    assert "table-views/squad.json" in files and "tile-layouts/portal.json" in files


def test_unresolved_names_are_listed_not_guessed(tmp_path, sb_folder):
    ws = _workspace(tmp_path)
    r = skinbuilder.import_skin(ws, sb_folder, "crimson", resolver={"images": {}, "font": {}})
    assert r["imported"]["images"] == 0 and r["imported"]["fonts"] == 0
    by_file = {u["file"] for u in r["unmapped"]}
    assert "assets/graphics/mapping.json" in by_file and "assets/fonts/GameFont.ttf" in by_file


def _workspace(tmp_path):
    class WS:
        root = tmp_path / "ws"
        projects = tmp_path / "ws" / "projects"
        cache = tmp_path / "ws" / "cache"
        build = tmp_path / "ws" / "build"

    ws = WS()
    ws.projects.mkdir(parents=True)
    return ws


# ---------------------------------------------------------------- round trip
def test_round_trip(tmp_path, sb_folder):
    """import -> export -> read the FMSB folder again: every category comes back (structure, not bytes)."""
    ws = _workspace(tmp_path)
    skinbuilder.import_skin(ws, sb_folder, "crimson", resolver=RESOLVER)
    out = tmp_path / "exported"
    r = skinbuilder.export_skin(ws, "crimson", out)
    back = skinbuilder.read_folder(out)
    assert back["config"]["schema_version"] == 1
    sheets = {s["sheets"][0]: s["file"] for s in back["sheets"] if s["sheets"]}
    assert "AlwaysAppliedStyleSheet" in sheets
    names = {t["file"].split("/")[-1] for t in back["assets"]}
    assert {"banner.png", "star.svg"} <= names
    assert back["fonts"][0]["name"] == "--font-family-main"          # the export names the font for its token
    tv = {t["name"]: t["columns"] for t in back["tables"]}
    assert tv["SquadView"] == [{"columnID": "name", "widthOverride": 220}]


def test_export_lists_the_unexpressible(tmp_path, sb_folder):
    ws = _workspace(tmp_path)
    skinbuilder.import_skin(ws, sb_folder, "crimson", resolver=RESOLVER)
    p = projfmt.read(ws, "crimson")
    p["scoped_rules"].append({"sheet": "AlwaysAppliedStyleSheet", "selector": ".x", "props": {}, "op": "remove", "remove": ["color"]})
    p["layout_patches"].append({"schema": 1, "layout": {"bundle": "ui-visualtreeassets0.bundle", "name": "L"},
                                "ops": [{"op": "set-classes", "id": 4, "guard": {"type": "VisualElement"}, "add": ["c"]}]})
    project_mod.save(ws, project_mod.validate(project_mod.migrate(p)))
    r = skinbuilder.export_skin(ws, "crimson", tmp_path / "out2")
    joined = " ".join(u["message"] for u in r["unmapped"])
    assert "remove:" in joined and "per-element UXML edits" in joined


# ---------------------------------------------------------------- UXML text (read-only)
TREE = {"bundle": "ui-visualtreeassets0.bundle", "path_id": "9", "name": "Portal", "usings": {"t": {"path_id": "2", "path": "a.uxml", "file_id": 0}},
        "root": {"kind": "element", "type": "VisualElement", "id": 1, "name": "root", "classes": ["page"], "rule_index": -1,
                 "attrs": {}, "inline": None, "children": [
                     {"kind": "element", "type": "Label", "id": 2, "name": "", "classes": [], "rule_index": -1,
                      "attrs": {}, "inline": [("color", "#FF0000")], "children": []},
                     {"kind": "template", "type": "Template:tile", "id": 3, "name": "t1", "classes": [], "rule_index": -1,
                      "attrs": {}, "inline": None, "template": "tile", "children": []}]}}


def test_uxml_text_annotates_anchors_readonly():
    text = skinbuilder.uxml_text(TREE)
    assert "<!-- anchor: VisualElement@root -->" in text
    assert "<!-- anchor: Label@#2:1 -->" in text                       # a nameless element: id and position
    assert "<!-- anchor: Template:tile@t1 -->" in text
    assert 'style="color: #FF0000"' in text and 'class="page"' in text
    assert "Read-only" in text and "data-fmsb-anchor" not in text      # anchors are comments, never attributes


# ---------------------------------------------------------------- style usage CSV
class FakeIndex:
    sheets = [{"name": "AlwaysAppliedStyleSheet",
               "rules": [{"s": [".primary-button:hover"], "p": [("color", "#fff", None)]},
                         {"s": [".title"], "p": [("font-size", "18px", None)]}]}]


def test_style_usage_csv():
    rows = [{"name": "Portal", "bundle": "ui-visualtreeassets0.bundle", "path_id": "9",
             "classes": {"primary-button": 3, "ghost": 1}}]
    csv = skinbuilder.style_usage_csv(FakeIndex(), rows)
    lines = csv.strip().split("\r\n")
    assert lines[0] == "class,defined_in_sheets,selectors,layouts_using,elements_using,used"
    body = {l.split(",")[0]: l for l in lines[1:]}
    assert body["primary-button"] == "primary-button,AlwaysAppliedStyleSheet,1,1,3,yes"
    assert body["title"].endswith(",0,no")                             # defined but not used
    assert body["ghost"].startswith("ghost,,0,1,1,yes")                # used but not defined by the game's rules
