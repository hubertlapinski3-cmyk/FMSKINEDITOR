import sys, json, re
sys.path.insert(0, r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor")
import UnityPy
from skin_editor import uss
doc = open(r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\docs\rea\STAGE-2D-SQUADSCREEN-STYLING-MAP.md", encoding="utf-8").read().split("## 5. Stylesheet dependency map")[1].split("## 6.")[0]
rows = [r.split("|")[1:-1] for r in doc.splitlines() if r.startswith("| ") and "gameworld" in r]
env = UnityPy.load("src/ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle")
objs = {o.path_id: o for o in env.objects}
for r in rows:
    name, vta, sheet = r[0].strip(), int(r[2]), int(r[4])
    t = objs[sheet].read_typetree()
    for ri, rule in enumerate(t["m_Rules"]):
        for p in rule["m_Properties"]:
            vt = [(v["m_ValueType"], v["valueIndex"]) for v in p["m_Values"]]
            print(name, sheet, "rule", ri, uss.prop_name(p), p["m_Id"], vt, "colors", t["colors"][:3], "dims", t["dimensions"][:3], "floats", t["floats"][:3])
