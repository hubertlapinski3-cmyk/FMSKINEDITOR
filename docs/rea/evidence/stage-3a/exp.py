import sys, json, hashlib, struct, time
sys.path.insert(0, r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor")
import UnityPy
from skin_editor import bundles
NAME = "ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle"
SRC, OUT = "src", "out"
TARGET = 7179116860271591937
touched, matches = set(), []
def fn(tree):
    # exact signature of the Stage-2D sheet TacticsPositionFilledMediumForTacticsTile (one dimension slot: 36px; only `width` of rule 0 uses it)
    if (tree.get("m_Name") == "inlineStyle" and tree["dimensions"] == [{"unit": 1, "value": 36.0}] and tree["floats"] == [0.0]
            and len(tree["m_Rules"]) == 3 and tree["m_Rules"][0]["m_Properties"][0]["m_Id"] == 131105
            and tree["m_Rules"][0]["m_Properties"][0]["m_Values"] == [{"m_ValueType": 3, "valueIndex": 0}]):
        matches.append(1)
        tree["dimensions"][0]["value"] = 48.0
        return True
    return False
changed = bundles.patch_bundle(f"{SRC}/{NAME}", OUT, fn, touched)
print("changed", changed, "touched", touched, "signature matches", len(matches))
assert touched == {TARGET}, touched
