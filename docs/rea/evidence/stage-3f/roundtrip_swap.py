"""Stage 3F: offline round-trip of a NON-overlapping edit: swap the y of Training (4->6) and Atmosphere (6->4) in SquadComposition-Standard.
Reuses skin_editor.tiles (apply_ops/check_ops) and the Stage 3B compare(). Copies only; nothing under the game folder is read or written.
Usage: python roundtrip_swap.py <workdir> <results.json>"""
import sys, os, json, shutil, importlib.util
FM = r"%USERPROFILE%\Documents\FMSKINSTUDIO"
spec = importlib.util.spec_from_file_location("rt3b", FM + r"\skin-editor\docs\rea\evidence\stage-3b\roundtrip.py")
rt = importlib.util.module_from_spec(spec); spec.loader.exec_module(rt)
from skin_editor import tiles, bundles
NAME = "ui-tileslayouts_assets_all.bundle"
SRC_SHA = "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6"
PID = -8744014289983900540          # SquadComposition-Standard


def overlaps(cells):
    out = []
    for i in range(len(cells)):
        for j in range(i + 1, len(cells)):
            a, b = cells[i]["m_location"], cells[j]["m_location"]
            if a["x"] < b["x"] + b["width"] and b["x"] < a["x"] + a["width"] and a["y"] < b["y"] + b["height"] and b["y"] < a["y"] + a["height"]:
                out.append((cells[i]["m_elementID"], cells[j]["m_elementID"]))
    return out


def main(work, outjson):
    src = os.path.join(work, "src", NAME)
    outd = os.path.join(work, "out"); os.makedirs(outd, exist_ok=True)
    assert rt.sha256(src) == SRC_SHA == rt.sha256(os.path.join(rt.SET_C, NAME)), "working copy differs from archive"
    ops = tiles.validate_ops([
        {"op": "move-cell", "bundle": NAME, "path_id": str(PID), "composition": "SquadComposition-Standard", "cell_index": 0, "cell_id": "Training", "from": {"x": 12, "y": 4}, "to": {"x": 12, "y": 6}},
        {"op": "move-cell", "bundle": NAME, "path_id": str(PID), "composition": "SquadComposition-Standard", "cell_index": 1, "cell_id": "Atmosphere", "from": {"x": 12, "y": 6}, "to": {"x": 12, "y": 4}}])
    touched = set()
    changed, notes, done = tiles.apply_ops(src, outd, ops, touched)
    out = os.path.join(outd, NAME)
    res, mS, mO = rt.compare(src, out, [PID])
    tS, tO = mS[PID].read_typetree(), mO[PID].read_typetree()
    exp = json.loads(json.dumps(tS)); exp["m_gridComponents"][0]["m_location"]["y"] = 6; exp["m_gridComponents"][1]["m_location"]["y"] = 4
    res["changed"] = changed; res["notes"] = notes; res["touched_path_ids"] = [str(x) for x in touched]
    res["only_the_two_y_leaves_changed"] = bundles.first_difference(exp, tO) is None
    res["leaf_differences_src_vs_out"] = [p for p in ["/m_gridComponents[%d]/m_location/%s" % (i, k) for i in range(len(tS["m_gridComponents"])) for k in ("x", "y", "width", "height")]
                                           if (tS["m_gridComponents"][int(p.split("[")[1].split("]")[0])]["m_location"][p.split("/")[-1]] != tO["m_gridComponents"][int(p.split("[")[1].split("]")[0])]["m_location"][p.split("/")[-1]])]
    res["cells_before"] = {c["m_elementID"]: dict(c["m_location"]) for c in tS["m_gridComponents"]}
    res["cells_after"] = {c["m_elementID"]: dict(c["m_location"]) for c in tO["m_gridComponents"]}
    res["overlaps_before"] = overlaps(tS["m_gridComponents"]); res["overlaps_after"] = overlaps(tO["m_gridComponents"])
    res["dimensions_unchanged"] = all(res["cells_before"][k][d] == res["cells_after"][k][d] for k in res["cells_before"] for d in ("x", "width", "height"))
    try:
        res["tiles_check_ops"] = tiles.check_ops(src, out, ops)
    except Exception as e:
        res["tiles_check_ops"] = "raised: %r" % e
    res["composition_set_raw_equal"] = bytes(mS[2783768945364804139].get_raw_data()) == bytes(mO[2783768945364804139].get_raw_data())
    other = [k for k in mS if k != PID and bytes(mS[k].get_raw_data()) != bytes(mO[k].get_raw_data())]
    res["other_compositions_and_all_other_objects_raw_equal"] = not other
    # catalog context (no catalog is touched in this stage)
    rec = {r["file"]: r for r in json.load(open(FM + r"\skin-editor\docs\rea\stage-3b-catalog-records.json"))["set_c_records"]}[NAME]
    res["catalog_crc_set_c"] = rec["catalog_crc_C"]; res["output_crc_equals_catalog_crc"] = rec["catalog_crc_C"] == res["uncompressed_crc32"][1]
    res["source_bundle"] = {"file": NAME, "cab": res["cab"][0], "sha256": res["sha256"][0], "size": res["sizes"][0], "uncompressed_crc32": res["uncompressed_crc32"][0]}
    res["output_bundle"] = {"path": out, "sha256": res["sha256"][1], "size": res["sizes"][1], "uncompressed_crc32": res["uncompressed_crc32"][1]}
    json.dump(res, open(outjson, "w"), indent=1, default=str)
    keys = ["changed", "differing_objects_exactly_the_expected", "only_the_two_y_leaves_changed", "objects_with_pptr_mismatch", "overlaps_before", "overlaps_after", "dimensions_unchanged", "tiles_check_ops",
            "assetbundle_object_equal", "dependencies_equal", "externals_equal", "other_compositions_and_all_other_objects_raw_equal", "byte_identical_overall", "deserialisation_errors_out"]
    for k in keys: print(k, "=", res[k])
    print("crc", res["uncompressed_crc32"], "sha", res["sha256"], "sizes", res["sizes"]); print("cells_after", res["cells_after"])


if __name__ == "__main__":
    sys.path.insert(0, FM + r"\skin-editor")
    main(sys.argv[1], sys.argv[2])
