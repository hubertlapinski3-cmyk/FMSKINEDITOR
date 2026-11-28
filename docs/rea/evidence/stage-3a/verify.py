import sys, json, hashlib, struct
sys.path.insert(0, r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor")
import UnityPy
from skin_editor import bundles
NAME = "ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle"
S, O = f"src/{NAME}", f"out/{NAME}"
TARGET = 7179116860271591937
res = {}
def hdr(p):
    b = open(p, "rb").read(4096)
    sig = b[:b.index(0)].decode()
    i = len(sig) + 1
    ver = struct.unpack(">I", b[i:i+4])[0]; i += 4
    j = b.index(0, i); unity_ver = b[i:j].decode(); i = j + 1
    j = b.index(0, i); rev = b[i:j].decode(); i = j + 1
    size, csize, usize, flags = struct.unpack(">qIII", b[i:i+20])
    return dict(sig=sig, fmt=ver, unity=unity_ver, rev=rev, size=size, comp=csize, uncomp=usize, flags=flags, compression=flags & 0x3)
res["header_src"], res["header_out"] = hdr(S), hdr(O)
envS, envO = UnityPy.load(S), UnityPy.load(O)
def objmap(env): return {o.path_id: o for o in env.objects}
mS, mO = objmap(envS), objmap(envO)
res["object_count"] = (len(mS), len(mO))
res["path_ids_equal"] = set(mS) == set(mO)
res["types_equal"] = all(mS[k].type.name == mO[k].type.name and mS[k].class_id == mO[k].class_id for k in mS)
raw_diff = [k for k in mS if bytes(mS[k].get_raw_data()) != bytes(mO[k].get_raw_data())]
res["raw_bytes_differing_objects"] = raw_diff
dS, _ = bundles.object_digests(S); dO, _ = bundles.object_digests(O)
res["typetree_digest_differing_objects"] = [k for k in dS if dS[k] != dO.get(k)]
# the edit
tS, tO = mS[TARGET].read_typetree(), mO[TARGET].read_typetree()
res["first_difference"] = bundles.first_difference(tS, tO)
res["target_value_src"] = tS["dimensions"][0]; res["target_value_out"] = tO["dimensions"][0]
tS2 = json.loads(json.dumps(tS)); tS2["dimensions"][0]["value"] = 48.0
res["only_that_leaf_changed"] = bundles.first_difference(tS2, tO) is None
# file/CAB identity, externals, PPtrs
def sf(env):
    f = next(iter(env.assets)) if hasattr(env, "assets") else None
    return f
fS, fO = sf(envS), sf(envO)
res["cab_names"] = (fS.name, fO.name)
res["externals"] = ([e.path for e in fS.externals], [e.path for e in fO.externals])
res["serialized_version"] = (getattr(fS, "version", None) and str(fS.version), getattr(fO, "version", None) and str(fO.version))
res["unity_version"] = (str(getattr(fS, "unity_version", "")), str(getattr(fO, "unity_version", "")))
def pptrs(tree):
    out, st = [], [tree]
    while st:
        x = st.pop()
        if isinstance(x, dict):
            if "m_FileID" in x and "m_PathID" in x and len(x) == 2: out.append((x["m_FileID"], x["m_PathID"]))
            st.extend(x.values())
        elif isinstance(x, list): st.extend(x)
    return out
ab = [k for k in mS if mS[k].type.name == "AssetBundle"][0]
aS, aO = mS[ab].read_typetree(), mO[ab].read_typetree()
res["assetbundle_object_equal"] = json.dumps(aS, sort_keys=True, default=str) == json.dumps(aO, sort_keys=True, default=str)
res["assetbundle_container_entries"] = len(aS.get("m_Container", [])) if isinstance(aS.get("m_Container"), list) else None
res["assetbundle_dependencies"] = aS.get("m_Dependencies")
allS = allO = 0; mismatch = 0
for k in mS:
    if mS[k].type.name != "MonoBehaviour": continue
    a, b = pptrs(mS[k].read_typetree()), pptrs(mO[k].read_typetree())
    allS += len(a); allO += len(b); mismatch += (a != b)
res["pptr_total"] = (allS, allO); res["objects_with_pptr_mismatch"] = mismatch
# deserialisation errors across all objects of the output
errs = []
for o in envO.objects:
    try:
        o.read_typetree() if o.type.name == "MonoBehaviour" else o.read()
    except Exception as e: errs.append(f"{o.type.name} {o.path_id}: {e}")
res["deserialisation_errors_out"] = errs
res["sha256"] = {"src": bundles.sha256(S), "out": bundles.sha256(O)}
res["sizes"] = {"src": len(open(S,'rb').read()), "out": len(open(O,'rb').read())}
json.dump(res, open("verify-result.json", "w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))
