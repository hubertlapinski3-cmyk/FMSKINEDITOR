import struct, os, hashlib, json
R=r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117"
def load(s): return open(f"{R}\{s}\catalog.bin","rb").read()
def sha(p):
    h=hashlib.sha256(); h.update(open(p,'rb').read()); return h.hexdigest()
sets={"B":"set-B-dfa1892e","C":"set-C-ccf4d25f"}
cat={k:load(v) for k,v in sets.items()}
def field(b,size):
    pat=struct.pack("<I",size); hits=[i for i in range(len(b)) if b.startswith(pat,i)] if False else []
    i=-1
    while True:
        i=b.find(pat,i+1)
        if i<0: break
        hits.append(i)
    return hits
def val(b,size):
    h=field(b,size)
    # accept only hits preceded by a 32-hex ascii hash within 40 bytes (bundle options record), report v at i-4
    good=[i for i in h if all(c in b"0123456789abcdef" for c in b[i-24-4:i-4-0][:20])] 
    return [(i,struct.unpack("<I",b[i-4:i])[0]) for i in h], len(h)
dirs={k:os.path.join(R,v,"StandaloneWindows64") for k,v in sets.items()}
names={k:set(os.listdir(d)) for k,d in dirs.items()}
common=sorted(names["B"]&names["C"])
rows={"same":[], "changed":[]}
out={"identical_files":[], "changed_files":[]}
nz=0
for n in common:
    szB,szC=os.path.getsize(os.path.join(dirs["B"],n)),os.path.getsize(os.path.join(dirs["C"],n))
    vb=val(cat["B"],szB); vc=val(cat["C"],szC)
    same = szB==szC and sha(os.path.join(dirs["B"],n))==sha(os.path.join(dirs["C"],n))
    rec=(n,same,vb[1],vc[1],[v for _,v in vb[0]][:2],[v for _,v in vc[0]][:2])
    (out["identical_files"] if same else out["changed_files"]).append(rec)
print("common",len(common),"identical",len(out["identical_files"]),"changed",len(out["changed_files"]))
# unique-hit only
def uniq(r): return r[2]==1 and r[3]==1
ident=[r for r in out["identical_files"] if uniq(r)]
chg=[r for r in out["changed_files"] if uniq(r)]
print("identical w/ unique hits",len(ident),"; value equal across catalogs:",sum(1 for r in ident if r[4]==r[5]))
print("changed w/ unique hits",len(chg),"; value equal:",sum(1 for r in chg if r[4]==r[5]))
print("zero values in B among identical:",sum(1 for r in ident if r[4][0]==0))
for n in ["ui-visualtreeassets_assets_globalvisualtreeassetpreload.bundle","ui-styles_assets_default.bundle","ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle"]:
    for k in "BC":
        if n in names[k]:
            sz=os.path.getsize(os.path.join(dirs[k],n)); v=val(cat[k],sz)
            print(n,k,sz,v[1],[hex(x) for _,x in v[0]])
