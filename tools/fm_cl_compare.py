"""CL Part A (offline, read only): the custom-layout JSON files against the bundle composition of the same name in archived set C.
    python tools/fm_cl_compare.py <custom-layouts copy dir> <out json>
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

ARCHIVE = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117")
SETC = next(iter(sorted(ARCHIVE.glob("set-C-*")))) / "StandaloneWindows64"
DUMP = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json")
REF = {"m_FileID", "m_PathID"}


def is_ref(v):
    return isinstance(v, dict) and set(v) == REF


def diff(a, b, path, out):
    """a = JSON side, b = bundle side. References are compared only as 'both references' (instance ids and path ids are different numbering)."""
    if isinstance(a, dict) and set(a) == {"instanceID"} and is_ref(b):
        out["reference"].append(path)
        return
    if isinstance(a, dict) and isinstance(b, dict):
        for k in a:
            if k not in b:
                out["only_json"].append(path + "/" + k)
            else:
                diff(a[k], b[k], path + "/" + k, out)
        for k in b:
            if k not in a:
                out["only_bundle"].append(path + "/" + k)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out["differs"].append({"path": path + "[len]", "json": len(a), "bundle": len(b)})
        for i, (x, y) in enumerate(zip(a, b)):
            diff(x, y, "%s[%d]" % (path, i), out)
    elif a != b:
        out["differs"].append({"path": path, "json": a, "bundle": b})


def main(folder, out_path):
    import UnityPy
    dump = json.loads(DUMP.read_text(encoding="utf-8-sig"))
    res = {}
    for name in ("PlayerReportOverviewComposition-Large", "CompetitionStagesBottomTileComposition"):
        j = json.loads((Path(folder) / name).read_text(encoding="utf-8"))
        recs = [c for c in dump["compositions"] if c["name"] == name]
        entry = {"in_dump": len(recs)}
        if recs:
            rec = recs[0]
            env = UnityPy.load(str(SETC / rec["bundle"]))
            obj = next(o for o in env.objects if o.path_id == int(rec["path_id"]))
            t = obj.read_typetree()
            out = {"only_json": [], "only_bundle": [], "differs": [], "reference": []}
            diff(j, t, "", out)
            entry.update(bundle=rec["bundle"], path_id=str(rec["path_id"]), bundle_name=t.get("m_Name"), diff=out,
                         json_cells=[(c["m_elementID"], c["m_location"], c["m_minSize"], c["m_maxSize"]) for c in j["m_gridComponents"]],
                         bundle_cells=[(c["m_elementID"], c["m_location"], c["m_minSize"], c["m_maxSize"]) for c in t["m_gridComponents"]],
                         json_slices={k: len(v) if isinstance(v, list) else v for k, v in j["m_optionalSlices"].items()},
                         bundle_slices={k: len(v) if isinstance(v, list) else v for k, v in t["m_optionalSlices"].items()},
                         json_order=j["m_optionalSlices"]["m_instantiationOrder"], bundle_order=t["m_optionalSlices"]["m_instantiationOrder"],
                         json_bindings=[b["m_elementID"] for b in j["m_placementBindings"]], bundle_bindings=[b["m_elementID"] for b in t["m_placementBindings"]],
                         top={k: (j.get(k), t.get(k)) for k in ("m_gridBreakpoint", "m_reflowMode", "m_layoutMode", "m_isCustom", "m_compositionVersion")})
        else:
            # not in the dump: search the layout bundles for an object of that name
            hits = []
            for b in sorted(SETC.glob("ui-*layouts*.bundle")) + sorted(SETC.glob("ui-tactics*.bundle")) + sorted(SETC.glob("ui-competition*.bundle")):
                try:
                    env = UnityPy.load(str(b))
                except Exception:
                    continue
                for o in env.objects:
                    if o.type.name == "MonoBehaviour":
                        try:
                            tt = o.read_typetree()
                        except Exception:
                            continue
                        if isinstance(tt, dict) and tt.get("m_Name") == name:
                            hits.append({"bundle": b.name, "path_id": str(o.path_id)})
            entry["bundle_search"] = hits
            entry["json_cells"] = [(c["m_elementID"], c["m_location"], c["m_minSize"], c["m_maxSize"]) for c in j["m_gridComponents"]]
        res[name] = entry
    Path(out_path).write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    for name, e in res.items():
        print("==", name, "bundle", e.get("bundle"), e.get("bundle_search"))
        d = e.get("diff")
        if d:
            print(" only_json", d["only_json"]); print(" only_bundle", d["only_bundle"]); print(" references", len(d["reference"]))
            for x in d["differs"]:
                print(" differs", x)
            print(" top", e["top"]); print(" order", e["json_order"], e["bundle_order"]); print(" slices", e["json_slices"], e["bundle_slices"])
            print(" bindings", e["json_bindings"], e["bundle_bindings"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
