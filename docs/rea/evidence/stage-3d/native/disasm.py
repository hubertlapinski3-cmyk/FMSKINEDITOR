import pefile, struct, json, sys, bisect
from capstone import Cs, CS_ARCH_X86, CS_MODE_64
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_REG_RIP
exec(open("addr.py").read().split("arr=0x183239000")[0])
arr=0x183239000
d=json.load(open(r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\docs\rea\evidence\fm27-set-c-il2cpp-20261117.json",encoding="utf-8"))
nr=d["records"][0]["normalized_result"]; T=nr["types"]; M=nr["methods"]
def tname(i):
    t=T[i]; n=t["name"]
    while t["declaring_type"]>=0:
        t=T[t["declaring_type"]]; n=t["name"]+"+"+n
    return (T[i]["namespace"] if T[i]["declaring_type"]<0 else "")+"."+n
# module order -> global method index start (cumulative)
mods=[]
for i in range(143):
    p=u64(arr+8*i); mods.append((cstr(u64(p)),u32(p+8),u64(p+16)))
order=[l.strip() for l in open("images.txt")]
bymod={n:(c,mp) for n,c,mp in mods}
start=0; addr2name={}; modstart={}
for name in order:
    cnt,mp=bymod[name]
    modstart[name]=start
    for k in range(cnt):
        a=u64(mp+8*k)
        if a: addr2name.setdefault(a,[]).append(start+k)
    start+=cnt
print("SI.UnityBuildVerification start idx",modstart["SI.UnityBuildVerification.dll"],"(expected 142973)")
def mname(gi): m=M[gi]; return tname(m["declaring_type"])+"::"+m["name"]
def ptr(gi):
    for name in order:
        cnt,mp=bymod[name]; s=modstart[name]
        if s<=gi<s+cnt: return u64(mp+8*(gi-s))
sortedaddrs=sorted(addr2name)
def func_bounds(a):
    i=bisect.bisect_right(sortedaddrs,a)
    return sortedaddrs[i] if i<len(sortedaddrs) else a+0x4000
md=Cs(CS_ARCH_X86,CS_MODE_64); md.detail=True
def disasm(gi,maxbytes=0x6000):
    a=ptr(gi); end=min(func_bounds(a),a+maxbytes); code=data[off(a):off(a)+(end-a)]
    return a,end,list(md.disasm(code,a))
def summarize(gi,show=True):
    a,end,ins=disasm(gi)
    calls=[]; ripdata=[]; cond=0
    for i in ins:
        if i.mnemonic=="call" and i.operands and i.operands[0].type==X86_OP_IMM:
            t=i.operands[0].imm; nm=[mname(x) for x in addr2name.get(t,[])]
            calls.append((i.address,hex(t),nm[:2]))
        elif i.mnemonic=="call": calls.append((i.address,"indirect",i.op_str))
        elif i.mnemonic.startswith("j") and i.mnemonic!="jmp": cond+=1
    print("###",mname(gi),"idx",gi,"@",hex(a),"size",end-a,"insns",len(ins),"cond jumps",cond)
    if show:
        for c in calls: print("   call",hex(c[0]),c[1],c[2])
    return a,end,ins
if __name__=="__main__":
    for gi in map(int,sys.argv[1:]): summarize(gi)
