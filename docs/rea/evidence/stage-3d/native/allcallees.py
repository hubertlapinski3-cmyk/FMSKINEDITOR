import collections, json
exec(open("disasm.py").read().split('if __name__=="__main__":')[0])
rows=collections.defaultdict(set); unres=collections.Counter(); indirect=collections.Counter(); jmps=collections.defaultdict(set)
for gi in range(142973,142973+77):
    a=ptr(gi)
    if not a: continue
    end=func_bounds(a); 
    ins=list(md.disasm(data[off(a):off(a)+(end-a)],a))
    for i in ins:
        if i.mnemonic in("call","jmp") and i.operands and i.operands[0].type==X86_OP_IMM:
            t=i.operands[0].imm
            if t>=a and t<end: continue
            nm=addr2name.get(t)
            if nm: rows[mname(gi)].add(mname(nm[0]))
            else: unres[(mname(gi).split("::")[0],hex(t))]+=1
        elif i.mnemonic=="call": indirect[mname(gi)]+=1
allnames=set()
for k,v in rows.items(): allnames|=v
print(len(allnames),"distinct named callees across the 77 methods")
for n in sorted(allnames): print("  ",n)
print("unresolved direct targets (runtime helpers / generic instantiations):",len(unres), "distinct")
print("methods with indirect calls (virtual/delegate/interface):",dict(indirect))
bad=[n for n in allnames if any(k in n for k in ("Quit","Exit","Kill","Shutdown","Process::","Abort","Application::"))]
print("QUIT-LIKE CALLEES:",bad)
json.dump({k:sorted(v) for k,v in rows.items()},open("callees.json","w"),indent=1)
