import re, sys, hashlib, importlib.util, json
FM=r"%USERPROFILE%\Documents\FMSKINSTUDIO"
spec=importlib.util.spec_from_file_location("dc",FM+r"\skin-editor\docs\rea\evidence\stage-3b\decode_catalog.py"); dc=importlib.util.module_from_spec(spec); spec.loader.exec_module(dc)
P=r"%USERPROFILE%\AppData\LocalLow\Sports Interactive\Football Manager 27\com.unity.addressables\-1323679235.bin"
b=open(P,"rb").read()
print(len(b), b[:16].hex(" "))
recs=dc.decode(b); print("bundle records (decoder):",len(recs))
strs=re.findall(rb"[\x20-\x7e]{12,200}",b)
print("strings",len(strs))
import collections
kinds=collections.Counter()
for s in strs:
    if s.startswith(b"http"): kinds["http"]+=1
    elif b".bundle" in s: kinds["bundle"]+=1
    elif b"RuntimePath" in s: kinds["runtimepath"]+=1
print(kinds)
for pat in (b"http",b"catalog",b"SILive",b"RuntimePath",b".json",b".bin",b"LiveCatalog",b"Assets/"):
    m=[s for s in strs if pat in s][:3]; print(pat,len([s for s in strs if pat in s]),[x[:140] for x in m])
# compare to set-C local catalog
C=open(FM+r"\bundle-sets-20261117\set-C-ccf4d25f\catalog.bin","rb").read()
print("local catalog size",len(C),"cache/local",len(b)/len(C))
cs=set(re.findall(rb"[\x20-\x7e]{12,200}",C)); ss=set(strs)
print("strings only in cache",len(ss-cs),"only in local",len(cs-ss),"shared",len(ss&cs))
print([x[:120] for x in list(ss-cs)[:8]])
print("----")
import os
local={r["file"] for r in json.load(open(FM+r"\skin-editor\docs\rea\stage-3b-catalog-records.json"))["set_c_records"]}
ids=[r["internal_id"] for r in recs]
print("sample internal ids:",ids[:4], ids[-2:])
pref=collections.Counter(i.split("}")[0]+"}" if "}" in i else i[:20] for i in ids); print(pref)
files={r["file"] for r in recs}
print("cache record files also in local catalog:",len(files&local),"ui- named in cache:",sum(1 for s in strs if b"ui-" in s),"tileslayouts:",sum(1 for s in strs if b"tileslayouts" in s))
crcz=sum(1 for r in recs if r["crc_field"]==0); print("crc zero",crcz,"nonzero",len(recs)-crcz)
allb=[s for s in strs if s.endswith(b".bundle") or s.endswith(b".bundle>")]
print("bundle strings sample",[x[:100] for x in allb[:6]])
print("distinct bundle-name prefixes",collections.Counter(s.split(b"_")[0][:30] for s in allb).most_common(12))
