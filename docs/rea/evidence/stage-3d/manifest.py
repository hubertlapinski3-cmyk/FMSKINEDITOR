import hashlib, zlib, os, struct, json, math, collections
G=r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27"
m=open(G+r"\fm_Data\manifest.dat","rb").read()
ent=collections.Counter(m); H=-sum(c/len(m)*math.log2(c/len(m)) for c in ent.values()); print("manifest size",len(m),"entropy bits/byte",round(H,2))
def digests(data):
    out={}
    for a in ("md5","sha1","sha256"):
        d=hashlib.new(a,data).digest(); out[a+"[:16]"]=d[:16]; out[a+"[-16:]"]=d[-16:]
    c=zlib.crc32(data); out["crc32le"]=struct.pack("<I",c); out["crc32be"]=struct.pack(">I",c)
    return out
def search(path):
    data=open(path,"rb").read(); hits=[k for k,v in digests(data).items() if v in m]
    return hits
files=[G+r"\fm.exe",G+r"\GameAssembly.dll",G+r"\UnityPlayer.dll",G+r"\fm_Data\boot.config",G+r"\fm_Data\globalgamemanagers",G+r"\fm_Data\level0",G+r"\fm_Data\resources.assets",G+r"\fm_Data\ScriptingAssemblies.json",G+r"\fm_Data\app.info",G+r"\core.txt",G+r"\special folders.xml",G+r"\changelog.txt",G+r"\fm_Data\StreamingAssets\aa\catalog.bin",G+r"\fm_Data\StreamingAssets\aa\catalog.hash",G+r"\fm_Data\StreamingAssets\aa\settings.json"]
aa=G+r"\fm_Data\StreamingAssets\aa\StandaloneWindows64"
bl=sorted(os.listdir(aa)); import random; random.seed(1); files+= [aa+"\\"+n for n in ["ui-tileslayouts_assets_all.bundle","ui-styles_assets_default.bundle","ui-panelids_assets_all.bundle"]+random.sample(bl,12)]
res={}
for f in files:
    if os.path.isfile(f): res[os.path.relpath(f,G)]=search(f)
for k,v in res.items(): print(v or "-", k)
# chunked: also try 4096-byte block crc/md5 of GameAssembly first block
data=open(G+r"\GameAssembly.dll","rb").read(1<<20)
for bs in (4096,65536,1<<20):
    d=digests(data[:bs]); print("GameAssembly first",bs,[k for k,v in d.items() if v in m])
print("=== placement")
import random
def crcle(p): return struct.pack("<I",zlib.crc32(open(p,"rb").read()))
pos={}
for f in [G+r"\GameAssembly.dll",G+r"\fm_Data\StreamingAssets\aa\catalog.bin",G+r"\fm_Data\StreamingAssets\aa\catalog.hash",G+r"\fm_Data\StreamingAssets\aa\settings.json",aa+r"\ui-tileslayouts_assets_all.bundle",aa+r"\ui-styles_assets_default.bundle"]:
    c=crcle(f); pos[os.path.basename(f)]=(m.find(c),m.count(c))
print(pos)
# false-positive rate: random 4-byte values
random.seed(7); fp=sum(1 for _ in range(200000) if random.randbytes(4) in m); print("random 4-byte hits in manifest per 200000:",fp)
# how many of ALL aa bundles' whole-file crc are present
hit=0;tot=0;miss=[]
allf=[os.path.join(dp,f) for dp,_,fs in os.walk(os.path.join(G,"fm_Data","StreamingAssets","aa")) for f in fs]
for p in allf:
    tot+=1
    if crcle(p) in m: hit+=1
    else: miss.append(os.path.relpath(p,G))
print("files under aa (recursive):",tot,"whole-file crc32 present in manifest:",hit,"missing sample",miss[:6])
# test known-modified-state: the stage3b modified bundle crc
mod=r"%USERPROFILE%\Documents\FMSKINSTUDIO\stage3b-test-bundles\composition\ui-tileslayouts_assets_all.bundle"
print("modified composition whole-file crc present:", crcle(mod) in m)
