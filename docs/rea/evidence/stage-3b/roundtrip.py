"""Stage 3B part 4: two offline round-trips on COPIES of archived set-C bundles, using existing project tooling only
(skin_editor.tiles.apply_ops / check_ops for the composition, skin_editor.images.apply_swaps for the texture).
Usage: python roundtrip.py <workdir> <results.json>     (workdir holds src/ copies; outputs go to <workdir>/out)"""
import sys, os, json, hashlib, zlib, struct, shutil, io
sys.path.insert(0, r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor")
import UnityPy
from skin_editor import bundles, tiles, images

SET_C = r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-C-ccf4d25f\StandaloneWindows64"


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 22), b""):
            h.update(c)
    return h.hexdigest()


def header(p):
    b = open(p, "rb").read(4096)
    sig = b[:b.index(0)].decode(); i = len(sig) + 1
    fmt = struct.unpack(">I", b[i:i + 4])[0]; i += 4
    j = b.index(0, i); i = j + 1
    j = b.index(0, i); rev = b[i:j].decode(); i = j + 1
    size, comp, unc, flags = struct.unpack(">qIII", b[i:i + 20])
    return {"signature": sig, "format": fmt, "revision": rev, "size": size, "directory_comp": comp, "directory_uncomp": unc, "flags": flags}


def unc_crc(env):
    c = 0
    for v in env.file.files.values():
        c = zlib.crc32(bytes(v.reader.bytes) if hasattr(v, "reader") else bytes(v.bytes), c)
    return c


def pptrs(tree):
    out, st = [], [tree]
    while st:
        x = st.pop()
        if isinstance(x, dict):
            if "m_FileID" in x and "m_PathID" in x and len(x) == 2:
                out.append((x["m_FileID"], x["m_PathID"]))
            st.extend(x.values())
        elif isinstance(x, list):
            st.extend(x)
    return out


def compare(src, out, expect_changed):
    """Whole-bundle comparison. Returns a dict of checks."""
    eS, eO = UnityPy.load(src), UnityPy.load(out)
    mS, mO = {o.path_id: o for o in eS.objects}, {o.path_id: o for o in eO.objects}
    res = {"header_src": header(src), "header_out": header(out), "sizes": [os.path.getsize(src), os.path.getsize(out)],
           "sha256": [sha256(src), sha256(out)], "byte_identical_overall": sha256(src) == sha256(out),
           "object_count": [len(mS), len(mO)], "path_id_sets_equal": set(mS) == set(mO),
           "types_equal": all(mS[k].type.name == mO[k].type.name for k in mS if k in mO)}
    diff_raw = [k for k in mS if k in mO and bytes(mS[k].get_raw_data()) != bytes(mO[k].get_raw_data())]
    res["objects_with_differing_raw_bytes"] = [str(k) for k in diff_raw]
    res["differing_objects_exactly_the_expected"] = sorted(diff_raw) == sorted(expect_changed)
    fS, fO = next(iter(eS.assets)), next(iter(eO.assets))
    res["cab"] = [fS.name, fO.name]
    res["externals_equal"] = [e.path for e in fS.externals] == [e.path for e in fO.externals]
    abS = next(o for o in mS.values() if o.type.name == "AssetBundle").read_typetree()
    abO = next(o for o in mO.values() if o.type.name == "AssetBundle").read_typetree()
    res["assetbundle_object_equal"] = json.dumps(abS, sort_keys=True, default=str) == json.dumps(abO, sort_keys=True, default=str)
    res["container_entries"] = len(abS.get("m_Container") or [])
    res["dependencies_equal"] = abS.get("m_Dependencies") == abO.get("m_Dependencies")
    nS = nO = bad = 0
    for k in mS:
        if mS[k].type.name != "MonoBehaviour" or k not in mO:
            continue
        try:
            a, b = pptrs(mS[k].read_typetree()), pptrs(mO[k].read_typetree())
        except Exception:
            continue
        nS += len(a); nO += len(b); bad += a != b
    res["pptr_totals"] = [nS, nO]
    # PPtr differences are only allowed in the expected objects (none expected for these edits)
    res["objects_with_pptr_mismatch"] = bad
    errs = []
    for o in eO.objects:
        try:
            o.read_typetree() if o.type.name == "MonoBehaviour" else o.read()
        except Exception as e:
            errs.append("%s %s: %s" % (o.type.name, o.path_id, e))
    res["deserialisation_errors_out"] = errs
    res["uncompressed_crc32"] = ["%08x" % unc_crc(eS), "%08x" % unc_crc(eO)]
    return res, mS, mO


def composition(work):
    NAME = "ui-tileslayouts_assets_all.bundle"
    src, outd = os.path.join(work, "src", NAME), os.path.join(work, "out", "composition")
    os.makedirs(outd, exist_ok=True)
    assert sha256(src) == sha256(os.path.join(SET_C, NAME)), "working copy differs from archive"
    CAB_PID = -8744014289983900540          # SquadComposition-Standard
    op = {"op": "move-cell", "bundle": NAME, "path_id": str(CAB_PID), "composition": "SquadComposition-Standard", "cell_index": 0, "cell_id": "Training",
          "from": {"x": 12, "y": 4}, "to": {"x": 12, "y": 5}}
    ops = tiles.validate_ops([op])
    touched = set()
    changed, notes, done = tiles.apply_ops(src, outd, ops, touched)
    out = os.path.join(outd, NAME)
    res, mS, mO = compare(src, out, [CAB_PID])
    tS, tO = mS[CAB_PID].read_typetree(), mO[CAB_PID].read_typetree()
    cS, cO = tS["m_gridComponents"][0], tO["m_gridComponents"][0]
    res["changed"] = changed; res["notes"] = notes; res["touched_path_ids"] = [str(x) for x in touched]
    res["first_difference"] = bundles.first_difference(tS, tO)
    tS2 = json.loads(json.dumps(tS)); tS2["m_gridComponents"][0]["m_location"]["y"] = 5
    res["only_that_leaf_changed"] = bundles.first_difference(tS2, tO) is None
    res["original_value"] = cS["m_location"]; res["modified_value"] = cO["m_location"]
    try:
        res["tiles_check_ops"] = tiles.check_ops(src, out, ops)
    except Exception as e:
        res["tiles_check_ops"] = "raised: %r" % e
    # the set object and the other five compositions are untouched (raw equality already covers it; list for the record)
    res["composition_set_path_id"] = "2783768945364804139"
    res["composition_set_raw_equal"] = bytes(mS[2783768945364804139].get_raw_data()) == bytes(mO[2783768945364804139].get_raw_data())
    res["source_bundle"] = {"file": NAME, "cab": res["cab"][0], "sha256": res["sha256"][0]}
    res["output_bundle"] = {"path": out, "sha256": res["sha256"][1]}
    return res


def texture(work):
    NAME = "ui-prematch-backgrounds_assets_common.bundle"
    src, outd = os.path.join(work, "src", NAME), os.path.join(work, "out", "texture")
    os.makedirs(outd, exist_ok=True)
    assert sha256(src) == sha256(os.path.join(SET_C, NAME)), "working copy differs from archive"
    PID = 7406977133025223356               # Texture2D 'playerbadge' 40x52 RGBA32, 1 mip
    env = UnityPy.load(src)
    obj = next(o for o in env.objects if o.path_id == PID)
    d = obj.read()
    info = {"name": d.m_Name, "w": d.m_Width, "h": d.m_Height, "format": int(getattr(d.m_TextureFormat, "value", d.m_TextureFormat)),
            "mips": int(getattr(d, "m_MipCount", 1) or 1), "stream_path": getattr(getattr(d, "m_StreamData", None), "path", None),
            "stream_size": getattr(getattr(d, "m_StreamData", None), "size", None)}
    img = d.image.convert("RGBA")
    px = img.load()
    orig_pixel = px[0, 0]
    img2 = img.copy(); img2.putpixel((0, 0), (255, 0, 255, 255))     # the single controlled change
    imgdir = os.path.join(work, "images"); os.makedirs(imgdir, exist_ok=True)
    img2.save(os.path.join(imgdir, "playerbadge_edit.png"))
    swap = {"bundle": NAME, "path_id": str(PID), "name": d.m_Name, "kind": "texture", "source": "playerbadge_edit.png", "fit": "stretch"}
    images.check_swap(swap)
    touched = set()
    changed, notes, done = images.apply_swaps(src, outd, [swap], imgdir, touched)
    out = os.path.join(outd, NAME)
    res, mS, mO = compare(src, out, [PID])
    dO = mO[PID].read()
    imgO = dO.image.convert("RGBA")
    diffs = [(x, y) for y in range(img.height) for x in range(img.width) if img.getpixel((x, y)) != imgO.getpixel((x, y))]
    res.update({"changed": changed, "notes": notes, "touched_path_ids": [str(x) for x in touched], "texture_before": info,
                "texture_after": {"w": dO.m_Width, "h": dO.m_Height, "format": int(getattr(dO.m_TextureFormat, "value", dO.m_TextureFormat)),
                                  "mips": int(getattr(dO, "m_MipCount", 1) or 1), "stream_path": getattr(getattr(dO, "m_StreamData", None), "path", None),
                                  "stream_size": getattr(getattr(dO, "m_StreamData", None), "size", None)},
                "pixel_0_0_before": list(orig_pixel), "pixel_0_0_after": list(imgO.getpixel((0, 0))),
                "differing_pixels": diffs, "only_pixel_0_0_changed": diffs == [(0, 0)]})
    # other textures of the bundle must decode to the same pixels
    other = []
    for k in mS:
        if k != PID and mS[k].type.name == "Texture2D":
            a, b = mS[k].read().image, mO[k].read().image
            other.append(a.tobytes() == b.tobytes())
    res["other_textures_decoded_identical"] = [sum(other), len(other)]
    # referrers: any object (sprite, material, MonoBehaviour) whose serialized data holds a PPtr to the texture
    refs = []
    for o in mS.values():
        if o.path_id == PID:
            continue
        try:
            t = o.read_typetree() if o.type.name != "Texture2D" else None
        except Exception:
            t = None
        if t is not None and (0, PID) in [(a, b) for a, b in pptrs(t)]:
            refs.append({"path_id": str(o.path_id), "type": o.type.name})
    res["referrers_of_texture"] = refs
    res["source_bundle"] = {"file": NAME, "cab": res["cab"][0], "sha256": res["sha256"][0]}
    res["output_bundle"] = {"path": out, "sha256": res["sha256"][1]}
    return res


if __name__ == "__main__":
    work, outjson = sys.argv[1], sys.argv[2]
    which = sys.argv[3:] or ["composition", "texture"]
    out = {}
    for w in which:
        try:
            out[w] = {"composition": composition, "texture": texture}[w](work)
        except Exception as e:
            import traceback; out[w] = {"error": repr(e), "trace": traceback.format_exc()}
    json.dump(out, open(outjson, "w"), indent=1, default=str)
    for w, r in out.items():
        print(w, r.get("error") or {k: r[k] for k in ("changed", "differing_objects_exactly_the_expected", "objects_with_pptr_mismatch", "byte_identical_overall") if k in r})
