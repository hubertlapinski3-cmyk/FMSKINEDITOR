"""Regression tests for the Golden Boy diff tool's matchers (the ADDENDUM step 1 tool) and for the manifest's
CELL layer (the 5G prerequisite).

The tool's three bugs - caught by the owner's independent reading of the skin's files - lived in the DRIVER
script (`docs/rea/evidence/stage-5join/goldenboy-diff.py`), NOT in `skin_editor/bundlediff.py` (whose
byte/object/structure layers never match cells; see the file's `compare`/`structure` code). The fixed matchers
live in `skin_editor.celldiff` (the app module), and `celldiff.structure_extras` is what
`bundlediff.compare` folds into the manifest's structure section - the tests here exercise THAT seam on
synthetic data only (the skin's own files are never read here):
1. an inserted cell must make later cells register as MOVED, not as removed+added (cells matched by
   element id + occurrence, never by index);
2. a BindingRemapper's mapping comes from the non-scalar `Mappings` attribute, which the render's parse record
   drops - the capture must read the raw attributes;
3. a pair with one cell moved and one added reports EXACTLY that in the manifest's cell_changes, and a pair
   with no composition change adds NO cell-layer key (existing Stage 4 manifests keep their meaning)."""
import json
import unittest

from skin_editor import celldiff
from skin_editor import bundlediff
from skin_editor import manifest as manifest_mod


def cell(eid, x, y, w, h, maxx=100, maxy=100):
    return {"m_elementID": eid, "m_location": {"x": x, "y": y, "width": w, "height": h},
            "m_minSize": {"x": w, "y": h}, "m_maxSize": {"x": maxx, "maxy": maxy, "y": maxy}}


def comp(*cells):
    return {"m_gridComponents": list(cells), "m_Name": "Comp"}


def vta(name="Layout", remappers=()):
    """A minimal VisualTreeAsset-shaped parse: the root with optional BindingRemapper elements."""
    root = {"kind": "root", "type": "UXML", "name": "", "children": [], "attrs": {}}
    for name_, maps in remappers:
        root["children"].append({"kind": "element", "type": "BindingRemapper", "name": name_, "attrs": {"Mappings": maps}})
    return {"m_Name": name, "m_VisualTree": {"rid": 1}}


class FakeEnv:
    """The part of a UnityPy environment raw_remappers needs: objects by path id with typetrees."""

    def __init__(self, objects):
        self.objects = [self._Obj(pid, tree) for pid, tree in objects.items()]

    class _Obj:
        def __init__(self, pid, tree):
            self.path_id, self._tree = pid, tree

        def read_typetree(self):
            return self._tree



class InsertionSafeCellMatching(unittest.TestCase):
    """The owner's stated regression: insert a cell BEFORE others; the later cells must register as MOVED
    (changed location), never as removed+added pairs. The matchers are the APP's own
    (skin_editor.celldiff, the cell layer of the build manifest's diff)."""

    @classmethod
    def setUpClass(cls):
        cls.d = celldiff

    def test_an_inserted_cell_moves_the_later_cells_instead_of_removing_and_readding_them(self):
        stock = comp(cell("A", 0, 0, 4, 2), cell("B", 4, 0, 4, 2), cell("C", 8, 0, 4, 2))
        skin = comp(cell("A", 0, 0, 4, 2), cell("X", 12, 0, 2, 2), cell("B", 4, 0, 4, 2), cell("C", 8, 2, 4, 2))
        d = self.d.cells_diff(stock, skin)
        self.assertEqual([a["element_id"] for a in d["added_cells"]], ["X"])
        self.assertEqual(d["removed_cells"], [], "an insertion must not remove cells that still exist")
        self.assertEqual([m["element_id"] for m in d["changed_m_location"]], ["C"], "a real location change is a move")
        self.assertNotIn("B", [m["element_id"] for m in d["changed_m_location"]],
                         "an index shift alone is not a location change: B matches by element id, unchanged")

    def test_a_pure_position_change_is_a_move_and_a_max_change_is_a_resize(self):
        stock = comp(cell("A", 0, 0, 4, 2), cell("B", 4, 0, 4, 2, maxx=8, maxy=4))
        skin = comp(cell("A", 0, 2, 4, 2), cell("B", 4, 0, 4, 2, maxx=6, maxy=6))
        d = self.d.cells_diff(stock, skin)
        self.assertEqual(d["added_cells"], [])
        self.assertEqual(d["removed_cells"], [])
        self.assertEqual([m["element_id"] for m in d["changed_m_location"]], ["A"])
        self.assertEqual([m["element_id"] for m in d["changed_m_maxSize"]], ["B"])

    def test_duplicate_element_ids_stay_distinguishable_by_occurrence(self):
        stock = comp(cell("A", 0, 0, 2, 2), cell("A", 4, 0, 2, 2), cell("A", 8, 0, 2, 2))
        skin = comp(cell("A", 0, 0, 2, 2), cell("A", 4, 0, 2, 2), cell("A", 8, 0, 4, 2))
        d = self.d.cells_diff(stock, skin)
        self.assertEqual(d["added_cells"], [])
        self.assertEqual(d["removed_cells"], [])
        self.assertEqual([(m["occurrence"], m["to"]) for m in d["changed_m_location"]], [(2, (8, 0, 4, 2))])


class RemapperMappingCapture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = celldiff

    def test_the_mapping_comes_from_the_non_scalar_mappings_attribute(self):
        # the exact attribute shape the uxml decode produced for the skin's remappers
        attrs = {"name": "", "dataSourcePathString": "", "Mappings": [
            {"m_serialisedType": 0, "from": "team", "to": {"m_path": "player.team"}, "type": {"id": 1145176088}},
            {"m_serialisedType": 0, "from": "team", "to": {"m_path": "player.ReportTeam.Club"}, "type": {"id": 123}}]}
        maps = self.d.mappings_from_attrs(attrs)
        self.assertEqual(maps, [{"from": "team", "to": "player.team"}, {"from": "team", "to": "player.ReportTeam.Club"}])
        self.assertEqual(self.d.mappings_from_attrs({}), [])
        self.assertEqual(self.d.mappings_from_attrs(None), [])


class FakeEnv:
    """The part of a UnityPy environment raw_remappers needs: objects by path id with typetrees."""

    def __init__(self, objects):
        self.objects = [self._Obj(pid, tree) for pid, tree in objects.items()]

    class _Obj:
        def __init__(self, pid, tree):
            self.path_id, self._tree = pid, tree

        def read_typetree(self):
            return self._tree


def vta(name="Layout", remappers=()):
    """A minimal VISUAL TREE ASSET typetree in the shape the uxml decode reads (references.RefIds holding
    element records and their serialized-data records): a root plus one BindingRemapper element per
    remappers entry, each with a raw `Mappings` attribute."""
    refs = []

    def element_record(m_Name, maps):
        # appends AFTER the caller captured the ids, so no rid can collide
        elem_rid = 2 + 2 * len(refs) // 2
        data_rid = elem_rid + 1
        refs.append({"rid": elem_rid, "type": {"class": "Concrete"},
                     "data": {"m_Id": data_rid, "m_FullTypeName": "UnityEngine.UIElements.BindingRemapper",
                              "m_Children": [], "m_SerializedData": {"rid": data_rid}, "m_Classes": [],
                              "m_RuleIndex": -1, "m_Properties": []}})
        refs.append({"rid": data_rid, "data": {"name": m_Name,
                                               "Mappings": [{"from": m_["from"], "to": m_["to"]} for m_ in maps],
                                               "dataSourcePathString": ""}})
        return elem_rid

    children = [{"rid": element_record(n, m)} for n, m in remappers]
    root_rid = 1
    root_data_rid = 1000 + len(children) * 2 + 1
    refs.insert(0, {"rid": root_data_rid, "data": {"name": ""}})
    refs.insert(0, {"rid": root_rid, "type": {"class": "Concrete"},
                    "data": {"m_Id": 0, "m_FullTypeName": "UnityEngine.UIElements.VisualElement",
                             "m_Children": children, "m_SerializedData": {"rid": root_data_rid},
                             "m_Classes": [], "m_RuleIndex": -1, "m_Properties": []}})
    return {"m_Name": name, "m_VisualTree": {"rid": root_rid}, "references": {"RefIds": refs}}


class CellLayerInTheManifest(unittest.TestCase):
    """The 5G prerequisite: bundlediff.compare folds celldiff.structure_extras into the manifest's structure
    section. Synthetic typetrees only - no bundle file is read here."""

    def test_one_cell_moved_and_one_added_reports_exactly_that(self):
        vanilla = comp(cell("A", 0, 0, 4, 2), cell("B", 4, 0, 4, 2))
        built = comp(cell("A", 0, 2, 4, 2), cell("B", 4, 0, 4, 2), cell("C", 8, 0, 2, 2))
        extras = celldiff.structure_extras({7: vanilla}, {7: built}, [7], None, None)
        self.assertEqual(list(extras["cell_changes"].keys()), ["7"])
        c = extras["cell_changes"]["7"]
        self.assertEqual(c["composition"], "Comp")
        self.assertEqual([m["element_id"] for m in c["changed_m_location"]], ["A"])
        self.assertEqual([a["element_id"] for a in c["added_cells"]], ["C"])
        self.assertEqual(c["removed_cells"], [])
        self.assertNotIn("binding_mappings_changed", extras)

    def test_no_composition_or_layout_change_means_no_cell_layer_key(self):
        """A real diff lists only CHANGED objects among `changed`; with none of them a composition or a
        layout, the cell layer adds no key - existing Stage 4 manifests keep their meaning. (A composition
        that changed in a NON-cell field still gets an entry, with empty lists: the object changed, no cell
        did - documented by the next test.)"""
        same = comp(cell("A", 0, 0, 4, 2), cell("B", 4, 0, 4, 2))
        layout = vta("SomeLayout")
        extras = celldiff.structure_extras({7: same, 8: layout}, {7: same, 8: layout}, [8], None, None)
        self.assertEqual(extras, {})
        self.assertNotIn("cell_changes", extras)
        self.assertNotIn("binding_mappings_changed", extras)

    def test_a_composition_changed_outside_the_cells_lists_empty_cell_changes(self):
        """The composition object changed (e.g. a non-cell field), no cell did: the entry is present with
        empty lists - exactly what the 5G check compares the session's operations against."""
        vanilla = comp(cell("A", 0, 0, 4, 2))
        built = {"m_Name": "Comp", "m_gridComponents": [cell("A", 0, 0, 4, 2)], "m_somethingElse": 1}
        extras = celldiff.structure_extras({7: vanilla}, {7: built}, [7], None, None)
        c = extras["cell_changes"]["7"]
        self.assertEqual(c["added_cells"], [])
        self.assertEqual(c["removed_cells"], [])
        self.assertEqual(c["changed_m_location"], [])

    def test_changed_remapper_mappings_are_reported_per_layout(self):
        layout = vta("SomeLayout")
        changed = vta("SomeLayout", remappers=[("Bezug", [{"from": "team", "to": {"m_path": "player.team"}}])])
        vanilla_env, built_env = FakeEnv({8: layout}), FakeEnv({8: changed})
        extras = celldiff.structure_extras({8: layout}, {8: changed}, [8], vanilla_env, built_env)
        self.assertIn("binding_mappings_changed", extras)
        row = extras["binding_mappings_changed"]["8"]
        self.assertEqual(row["layout"], "SomeLayout")
        self.assertEqual([m["to"] for r in row["output"] for m in r["maps"]], ["player.team"])
        self.assertNotIn("cell_changes", extras)

    def test_the_manifest_schema_keeps_the_cell_layer_through_read_package(self):
        """read_package accepts a schema 2 package whose diff/structure carries the new keys (data inside the
        diff record, no schema key added) and round-trips them; the 5G check can read them back."""
        import tempfile
        from pathlib import Path as P
        vanilla, built = comp(cell("A", 0, 0, 4, 2)), comp(cell("A", 0, 0, 4, 2), cell("B", 4, 0, 4, 2))
        extras = celldiff.structure_extras({7: vanilla}, {7: built}, [7], None, None)
        package = {"schema": 2, "name": "p", "game_build": "27.1", "built_utc": "t", "outputs": [],
                   "build": {"manifest": {"bundles": [{"bundle": "b.bundle", "diff": {"structure": dict(extras)}}]}},
                   "integrity": {}, "placements": [], "overrides": [], "unknown_extra": {"keep": True}}
        with tempfile.TemporaryDirectory() as tmp:
            f = P(tmp) / "package.json"
            f.write_text(json.dumps(package), encoding="utf-8")
            try:
                read = manifest_mod.read_package(f)
            except Exception as e:
                self.fail("read_package refused a package carrying cell_changes: %s" % e)
        text = json.dumps(read)
        self.assertIn("cell_changes", text, "the cell layer survives read_package")
        self.assertIn("unknown_extra", text, "unknown keys are preserved")


if __name__ == "__main__":
    unittest.main()
