import sys, numpy as np
exec(open("disasm.py").read().split('if __name__=="__main__":')[0])
slots={"slot_BuildVerifier_class(OnFailure inline add)":0x1819d4bc9+0x19bb48f}
# also the slot used in Initialize for other classes
secs=[s for s in pe.sections if s.Name.startswith(b".text") or s.Name.startswith(b"il2cpp")]
def contain(va):
    i=bisect.bisect_right(sortedaddrs,va)-1; a=sortedaddrs[i]; return [mname(x) for x in addr2name[a]][:1],hex(a)
for name,slot in slots.items():
    print(name,hex(slot))
    hits=[]
    for sec in secs:
        base=0x180000000+sec.VirtualAddress
        raw=np.frombuffer(data,dtype=np.uint8)[sec.PointerToRawData:sec.PointerToRawData+sec.SizeOfRawData].astype(np.int64)
        n=len(raw)-4
        disp=raw[:n]|(raw[1:n+1]<<8)|(raw[2:n+2]<<16)|(raw[3:n+3]<<24)
        disp=np.where(disp>=2**31,disp-2**32,disp)
        pos=np.arange(n)
        tgt=base+pos+4+disp
        for p in pos[tgt==slot]: hits.append(base+int(p))
    seen={}
    for h in hits: seen.setdefault(contain(h)[0][0],[]).append(hex(h))
    for k,v in seen.items(): print("   ",k,len(v),v[:3])
