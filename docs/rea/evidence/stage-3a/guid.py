import UnityPy
B=r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-C-ccf4d25f\StandaloneWindows64"
want={7877486713415733797,-327648902542519771,-2248279373110617210,3128036188561496966,4240343082569105837,-8846846942422787309,3611671695009618707}
for n in ["ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle","ui-visualtreeassets_assets_globalvisualtreeassetpreload.bundle"]:
    env=UnityPy.load(B+"\\"+n); f=next(iter(env.assets)); print(n,f.name)
    ab=[o for o in env.objects if o.type.name=="AssetBundle"][0].read_typetree()
    for k,v in ab["m_Container"]:
        if v["asset"]["m_PathID"] in want: print(" ",k,v["asset"]["m_PathID"])
