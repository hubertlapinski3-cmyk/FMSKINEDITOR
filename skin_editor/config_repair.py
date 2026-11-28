"""RC-FIX2: repair cells whose embedded tile configuration is missing, by copying the config entries
from the game's own stock composition (the same-name GridComposition in the aa bundle's
ui-tileslayouts bundle) cell by cell. The game's own data is the authoritative source the GetConfig
rule resolves from, so a repaired cell resolves exactly like the stock one.

The layout rule (layout_legality "config-for-size") is never loosened: after the repair every cell
carries the same configuration the stock composition has for that element id and size."""
import json
from pathlib import Path

import UnityPy


def _find_bundle(aa_dir):
    folder = Path(aa_dir)
    bundle = folder / "ui-tileslayouts_assets_all.bundle"
    if not bundle.is_file():
        sub = folder / "StandaloneWindows64"
        if (sub / "ui-tileslayouts_assets_all.bundle").is_file():
            folder = sub
            bundle = sub / "ui-tileslayouts_assets_all.bundle"
    return bundle if bundle.is_file() else None


def _stock_cells(bundle, composition):
    env = UnityPy.load(str(bundle))
    for o in env.objects:
        if o.type.name != "MonoBehaviour":
            continue
        try:
            t = o.read_typetree()
        except Exception:
            continue
        if t.get("m_Name") == composition and t.get("m_isCustom") is not True and (t.get("m_gridComponents") or []):
            return {c.get("m_elementID"): c for c in t["m_gridComponents"]}
    return {}


def repair_missing_configs(obj, aa_dir, composition):
    """Fill every main-grid cell whose m_gridElementConfigs is missing/empty from the game's own stock
    composition cell with the same element id. Returns (repaired, unfilled):
    repaired = [{element_id, size, configs}] ; unfilled = [{element_id, size, reason}]."""
    bundle = _find_bundle(aa_dir)
    if not bundle:
        return [], [{"element_id": c.get("m_elementID"), "size": None,
                     "reason": "the tile-layouts bundle was not found in the game's aa folder"} for c in obj.get("m_gridComponents") or []]
    stock_cells = _stock_cells(bundle, composition)
    repaired, unfilled = [], []
    for c in obj.get("m_gridComponents") or []:
        eid = c.get("m_elementID")
        if not eid:
            continue
        if c.get("m_gridElementConfigs") or []:
            continue
        sc = stock_cells.get(eid)
        if not sc or not (sc.get("m_gridElementConfigs") or []):
            loc = c.get("m_location") or {}
            unfilled.append({"element_id": eid, "size": [loc.get("width"), loc.get("height")],
                             "reason": "the stock composition %s has no cell %s with a usable configuration" % (composition, eid)})
            continue
        c["m_gridElementConfigs"] = json.loads(json.dumps(sc["m_gridElementConfigs"]))
        if sc.get("m_configDescriptionKeys"):
            c["m_configDescriptionKeys"] = json.loads(json.dumps(sc["m_configDescriptionKeys"]))
        elif not (c.get("m_configDescriptionKeys") or []):
            c["m_configDescriptionKeys"] = [eid]      # a repaired cell must name its config too
        repaired.append({"element_id": eid, "configs": len(sc["m_gridElementConfigs"])})
    return repaired, unfilled
