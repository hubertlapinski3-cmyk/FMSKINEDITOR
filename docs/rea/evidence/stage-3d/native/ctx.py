import sys
exec(open("disasm.py").read().split('if __name__=="__main__":')[0])
fa=int(sys.argv[1],16); center=int(sys.argv[2],16); before=int(sys.argv[3]); after=int(sys.argv[4])
end=func_bounds(fa); code=data[off(fa):off(fa)+(end-fa)]
ins=list(md.disasm(code,fa))
print("func",hex(fa),"size",end-fa,"name",[mname(x) for x in addr2name.get(fa,[])][:1])
ci=min(range(len(ins)),key=lambda i:abs(ins[i].address-center))
for i in ins[max(0,ci-before):ci+after]:
    extra=""
    if i.mnemonic=="call" and i.operands and i.operands[0].type==X86_OP_IMM:
        t=i.operands[0].imm; nm=[mname(x) for x in addr2name.get(t,[])]; extra="   ; "+(nm[0] if nm else "rt-helper")
    elif i.mnemonic.startswith("j") and i.operands and i.operands[0].type==X86_OP_IMM: extra="   ; -> %s"%hex(i.operands[0].imm)
    print("%x  %-6s %s%s"%(i.address,i.mnemonic,i.op_str,extra))
