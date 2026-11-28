import pefile, struct, json, sys
G=r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27\GameAssembly.dll"
pe=pefile.PE(G,fast_load=True); base=pe.OPTIONAL_HEADER.ImageBase
data=open(G,"rb").read()
def off(va):
    rva=va-base
    for s in pe.sections:
        if s.VirtualAddress<=rva<s.VirtualAddress+max(s.Misc_VirtualSize,s.SizeOfRawData): return rva-s.VirtualAddress+s.PointerToRawData
    raise ValueError(hex(va))
u64=lambda va: struct.unpack_from("<Q",data,off(va))[0]
u32=lambda va: struct.unpack_from("<I",data,off(va))[0]
def cstr(va):
    o=off(va); e=data.index(b"\0",o); return data[o:e].decode()
arr=0x183239000
mods={}
for i in range(143):
    p=u64(arr+8*i)   # Il2CppCodeGenModule*
    name=cstr(u64(p)); cnt=u32(p+8); mp=u64(p+16)
    mods[name]=(p,cnt,mp)
for n,(p,c,mp) in mods.items():
    if "Verif" in n or "SI.Core" in n[:12]: print(n,hex(p),c,hex(mp))
json.dump({k:[hex(v[0]),v[1],hex(v[2])] for k,v in mods.items()},open("modules.json","w"))
