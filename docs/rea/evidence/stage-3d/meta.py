import json, collections
d=json.load(open(r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\docs\rea\evidence\fm27-set-c-il2cpp-20261117.json",encoding="utf-8"))
nr=d["records"][0]["normalized_result"]
T,M,F=nr["types"],nr["methods"],nr["fields"]
print(T[93]); print(T[83]); print(T[14865])
print(M[0])
bytype=collections.defaultdict(list)
for i,m in enumerate(M): bytype[m["declaring_type"]].append(m["name"])
ft=collections.defaultdict(list)
for f in F: ft[f["declaring_type"]].append(f["name"])
def name(i): t=T[i]; return (t.get("namespace") or "")+"."+t["name"]
out={}
for i in (83,93,14865):
    print("=====",i,name(i)); print("methods:",bytype[i][:80]); 
# types by name in addressables namespaces
ad=[(i,name(i)) for i,t in enumerate(T) if (t.get("namespace") or "").startswith("UnityEngine.AddressableAssets") or (t.get("namespace") or "").startswith("UnityEngine.ResourceManagement")]
print(len(ad),"types in Addressables/ResourceManagement namespaces")
for i,n in ad:
    if any(k in n for k in ("AssetBundleProvider","ContentCatalogProvider","AssetBundleRequestOptions","ContentCatalogData","BundledAssetProvider")) and "<" not in n:
        print(i,n,bytype[i][:60])
print("=======")
import re
pat=re.compile(r"checksum|integrity|tamper|filehash|crc32|verifyfile|cheat|AssetBundle.*(Crc|Hash)|VerifyContent",re.I)
def tn(i):
    t=T[i]; ns=t.get("namespace") or ""
    while t.get("declaring_type",-1)>=0 and False: pass
    return ns+"."+t["name"]
hits=collections.defaultdict(set)
for m in M:
    if pat.search(m["name"]): hits[m["declaring_type"]].add(m["name"])
for i,v in sorted(hits.items()):
    n=tn(i)
    if n.startswith(("System","Mono","Unity","Microsoft","Newtonsoft")) and not n.startswith("Unity.Addressables"): continue
    print(n,sorted(v)[:6])
print("#######")
for i,t in enumerate(T):
    if (t.get("namespace") or "").startswith("SI.UnityBuildVerification"):
        print(i,t["namespace"]+"."+t["name"],"methods",bytype[i][:15],"fields",ft[i][:15])
print("@@@@@@")
print(T[85]); 
for i in (85,84,83):
    print(i,T[i]["name"],ft[i][:12],bytype[i][:8])
# locate RemoteCatalogHandler nested types fields containing sizeMismatch
