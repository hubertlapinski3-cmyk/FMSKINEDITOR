import re, json, collections
L=r"%USERPROFILE%\AppData\LocalLow\Sports Interactive\Football Manager 27\\"
PK=r"%USERPROFILE%\Documents\FMSKINSTUDIO\reference-tools\addressables-2.7.0-dl\x\package\\"
seen={}
for f in ("Player.log","Player-prev.log"):
    for line in open(L+f,encoding="utf-8",errors="replace"):
        m=re.match(r"(.+?) \(at .*?/com\.unity\.addressables/(.+?\.cs):(\d+)\)",line.strip())
        if m: seen[(m.group(2),int(m.group(3)))]=m.group(1)
print(len(seen),"distinct addressables frames")
ok=bad=0; rows=[]
for (path,ln),sig in sorted(seen.items()):
    try: src=open(PK+path.replace("/","\\"),encoding="utf-8-sig").read().splitlines()
    except Exception as e: rows.append((path,ln,sig,"NO FILE")); bad+=1; continue
    txt=src[ln-1].strip() if ln<=len(src) else "<past EOF>"
    rows.append((path,ln,sig,txt))
for r in rows: print(r[0].split("/")[-1],r[1],"|",r[2][-60:],"|",r[3][:90])
