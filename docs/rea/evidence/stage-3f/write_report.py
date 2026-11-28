import json, os, shutil, hashlib, zlib, sys
sys.path.insert(0, r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor")
import UnityPy
FM = r"%USERPROFILE%\Documents\FMSKINSTUDIO"
D = FM + r"\skin-editor\docs\rea"
W = r"%USERPROFILE%\AppData\Local\Temp\claude\9519414f725d5b3e\69f75fef-1072-4053-9a8c-e436b8dd3d27\scratchpad\s3f"
dest = FM + r"\stage3f-test-bundles\composition-swap"
os.makedirs(dest, exist_ok=True)
name = "ui-tileslayouts_assets_all.bundle"
shutil.copyfile(W + r"\out\\" + name, dest + "\\" + name)
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
out = dest + "\\" + name
env = UnityPy.load(out); c = 0
for v in env.file.files.values():
    c = zlib.crc32(bytes(v.reader.bytes), c)
res = json.load(open(W + r"\results-raw.json"))
res["output_bundle"]["path"] = out
res["independent_recheck_of_durable_copy"] = {"sha256": sha(out), "uncompressed_crc32": "%08x" % c, "matches_run": sha(out) == res["output_bundle"]["sha256"] and "%08x" % c == res["output_bundle"]["uncompressed_crc32"]}
G = r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27\fm_Data\StreamingAssets\aa"
res["game_files_untouched"] = {"installed_target_sha256": sha(G + r"\StandaloneWindows64\\" + name), "equals_original": sha(G + r"\StandaloneWindows64\\" + name) == "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6",
                               "installed_catalog_sha256": sha(G + r"\catalog.bin"), "equals_set_c_catalog": sha(G + r"\catalog.bin") == "7e83abcb289a0401504faf6a6f7dbe092c6663670155962a4576bcc1101ab12d",
                               "archived_set_c_bundle_unchanged": sha(FM + r"\bundle-sets-20261117\set-C-ccf4d25f\StandaloneWindows64\\" + name) == "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6"}
res["stage"] = "3F"; res["runtime_test"] = "not run; not approved"
res["predicted_geometry_if_loaded_at_1440x900_windowed_large"] = {"basis": "Stage 3E baseline: grid top y=108.1, row pitch 82.0",
                                                                    "Atmosphere_y": round(108.1 + 4 * 82, 1), "Training_y": round(108.1 + 6 * 82, 1), "Tactics_y": 108.1,
                                                                    "note": "heights 148 each; Atmosphere would sit directly under Tactics, Training below it; prediction only"}
res["catalog_note"] = "catalog.bin not touched in this stage; output CRC %s differs from the set-C catalog CRC %s, so the same CRC-mismatch/retry situation as Stage 3E applies" % (res["output_bundle"]["uncompressed_crc32"], res["catalog_crc_set_c"])
json.dump(res, open(D + r"\stage-3f-offline-results.json", "w"), indent=2)
print(json.dumps(res["independent_recheck_of_durable_copy"]), json.dumps(res["game_files_untouched"]))

md = r'''# Stage 3F - Offline Non-Overlapping Edit (Training / Atmosphere swap)

**Result: PASS (offline only). No runtime test, no installation, no catalog change; installed game files untouched.**

## Edit
Copy of set-C `ui-tileslayouts_assets_all.bundle` (SHA-256 `569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6`, CAB-ee9fb57ee732c9abd565f5c4171f2bad, 933,527 B, uncompressed CRC `3949995c`). Object `SquadComposition-Standard`, PathID -8744014289983900540, using the existing `tiles.validate_ops`/`apply_ops`/`check_ops` unchanged (script `evidence/stage-3f/roundtrip_swap.py`, which reuses the Stage 3B comparison code):

| Cell | index | Before (x, y, w, h) | After |
|---|---|---|---|
| Training | 0 | 12, 4, 4, 2 | 12, **6**, 4, 2 |
| Atmosphere | 1 | 12, 6, 4, 2 | 12, **4**, 4, 2 |

Tactics (12,0,4,4), HumanActionsControlPanelBlock (0,0,12,1) and FirstTeamOverview (0,1,12,7) unchanged.

## Output
`Documents\FMSKINSTUDIO\stage3f-test-bundles\composition-swap\ui-tileslayouts_assets_all.bundle`: SHA-256 `9420942fee00dbf9852cc1def96933ed3787aadf41ad2af4623065fb10bcaa84`, 941,546 B, uncompressed CRC-32 **`bb1e5719`**. Reopened from the durable copy: same SHA-256 and CRC (independent recheck).

## Verification (all passed)
| Check | Result |
|---|---|
| Only the intended object differs (raw bytes) | yes: 1 object of 4,198 (all other objects incl. the other five compositions and `SquadTileCompositionSet` byte-identical) |
| Serialized leaves changed | exactly two: `m_gridComponents[0]/m_location/y` 4 -> 6 and `[1]/m_location/y` 6 -> 4; applying those two edits to the source tree reproduces the output tree exactly |
| x, width, height of every cell | unchanged |
| `AssetBundle` object, container (4,197 entries), dependencies, externals, CAB name | identical |
| PPtr count / mismatches | 41,079 = 41,079 / 0 |
| Deserialisation errors | 0 |
| `tiles.check_ops` | no failures |
| **Overlaps** | before: none; **after: none** (pairwise rectangle test on all five cells) |
| Byte-identical overall | no (941,546 vs 933,527 B; block layout), as in earlier stages |

## Game files
The installed `ui-tileslayouts_assets_all.bundle` still has the original SHA-256, the installed `catalog.bin` still `7e83abcb...a12d`, and the archived set-C bundle is unchanged. Nothing under the game folder was written.

## Notes for a possible later test (not approved)
- The catalog still holds CRC `3949995c`; this output's CRC is `bb1e5719`, so Stage 3E's CRC-mismatch/retry situation would recur.
- Prediction only, using the Stage 3E baseline at 1440x900 windowed, Large UI (grid top y=108.1, row pitch 82): if the modified composition loads, Atmosphere would appear at y about 436.1 directly below Tactics and Training at y about 600.1, both 148 high, with no tile missing. Disappearance of a tile would then argue against the overlap explanation.
- Evidence: `evidence/stage-3f/` (script, `results-raw.json`); data `stage-3f-offline-results.json`.

Stopped here; a further installation test needs separate approval.
'''
open(D + r"\STAGE-3F-OFFLINE-NONOVERLAP-EDIT.md", "w", encoding="utf-8").write(md)
