import struct, os, json
R=r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117"
res={}
for k,s in {"A":"set-A-b3067d45","B":"set-B-dfa1892e","C":"set-C-ccf4d25f"}.items():
    cp=os.path.join(R,s,"catalog.bin")
    if not os.path.exists(cp): continue
    b=open(cp,"rb").read(); d=os.path.join(R,s,"StandaloneWindows64")
    uniq=zero=nz=none=amb=0; ex=[]
    for n in os.listdir(d):
        sz=os.path.getsize(os.path.join(d,n)); pat=struct.pack("<I",sz)
        hits=[]; i=-1
        while True:
            i=b.find(pat,i+1)
            if i<0: break
            hits.append(i)
        if not hits: none+=1
        elif len(hits)>1: amb+=1
        else:
            v=struct.unpack("<I",b[hits[0]-4:hits[0]])[0]
            if v==0: zero+=1
            else: nz+=1
    res[k]=dict(catalog_sha=__import__("hashlib").sha256(b).hexdigest()[:16],catalog_size=len(b),header=b[:8].hex(),bundles=len(os.listdir(d)),unique_hit_zero=zero,unique_hit_nonzero=nz,no_hit=none,ambiguous=amb)
print(json.dumps(res,indent=1))
