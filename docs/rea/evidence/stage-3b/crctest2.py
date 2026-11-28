import json, zlib, UnityPy, hashlib
d=json.load(open("records.json"))["C"]["records"]
B=r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-C-ccf4d25f\StandaloneWindows64\\"
rec={r["file"]:r for r in d}
out={}
def nodebytes(v):
    if hasattr(v,"reader"): return bytes(v.reader.bytes)
    return bytes(v.bytes)
for n in ["ui-panelids_assets_all.bundle","ui-styles_assets_default.bundle","ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle"]:
    r=rec[n]; env=UnityPy.load(B+n); f=env.file
    nodes=[(k,nodebytes(v)) for k,v in f.files.items()]
    cat=b"".join(v for _,v in nodes)
    c={"concat_nodes":cat}; c.update({"node:"+k[-10:]:v for k,v in nodes})
    t=hex(r["crc_field"]); res={}
    print(n,"catalog",t, "nodes", [(k[-8:],len(v)) for k,v in nodes])
    for k,v in c.items():
        cr=zlib.crc32(v); res[k]=hex(cr); print("   ",k,len(v),hex(cr),"md5",hashlib.md5(v).hexdigest(), "<== MATCH" if cr==r["crc_field"] else "")
    # hash string comparison
    print("   catalog hash",r["hash"],"md5(concat)",hashlib.md5(cat).hexdigest())
    out[n]={"catalog_crc_field":t,"candidates":res}
json.dump(out,open("crctest2.json","w"),indent=1)
