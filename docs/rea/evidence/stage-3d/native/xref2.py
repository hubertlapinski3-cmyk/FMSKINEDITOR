import sys, numpy as np
exec(open("disasm.py").read().split('if __name__=="__main__":')[0])
targets={}
names={"SIAssetBundleProvider.Retry":143129,"SIAssetBundleProvider.Provide":143128,"RetryingProviderOperation..ctor":125788,"NoCrcProviderOperation..ctor":125790}
for n,gi in names.items(): targets[ptr(gi)]=n
secs=[s for s in pe.sections if s.Name.startswith(b".text") or s.Name.startswith(b"il2cpp")]
allidx=[];alltgt=[]
for text in secs:
    base_va=0x180000000+text.VirtualAddress
    raw=np.frombuffer(data,dtype=np.uint8)[text.PointerToRawData:text.PointerToRawData+text.SizeOfRawData]
    idx=np.flatnonzero((raw[:-5]==0xE8)|(raw[:-5]==0xE9))
    b=raw.astype(np.int64)
    rel=(b[idx+1]|(b[idx+2]<<8)|(b[idx+3]<<16)|(b[idx+4]<<24)); rel=np.where(rel>=2**31,rel-2**32,rel)
    allidx.append(base_va+idx); alltgt.append(base_va+idx+5+rel)
idx=np.concatenate(allidx); tgt=np.concatenate(alltgt); base_va=0
res={}
for t,n in targets.items():
    hit=idx[tgt==t]
    res[n]=[hex(int(base_va+h)) for h in hit]
def contain(va):
    # nearest preceding method pointer
    i=bisect.bisect_right(sortedaddrs,va)-1
    if i<0: return None
    a=sortedaddrs[i]; return [mname(x) for x in addr2name[a]][:2], hex(a)
for n,v in res.items():
    print(n,hex(ptr(names[n])),"callers:",len(v))
    for va in v[:8]:
        print("    ",va,contain(int(va,16)))
