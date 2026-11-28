"""JX: the proven bundle edits re-proved through the game's custom-layout JSON, one launch each, game STOCK. Writes only in CustomGridCompositions (backed up first,
restored and verified after).
  predict X1|X2|X3 <out.txt>       the prediction (wired preview with the custom file applied) before a launch
  X1|X2|X3 <run dir> <evidence>    X1 a move (Atmosphere and Training swap places in the right column), X2 an added Happiness tile (test D), X3 a bottom-slot replace (test E variant B)
Do not touch the mouse (nothing is clicked).
"""
import copy
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import fm_cl3_run as c3  # noqa: E402  (squad_launch, compare_by_id, hosts_of, player_log_lines, constants)
import fm_cl_run as cr  # noqa: E402
import fm_m1_run as m1  # noqa: E402
import fm_nav_run as nr  # noqa: E402
import fm_safety  # noqa: E402
from skin_editor import config, custom_layouts as cl  # noqa: E402
from skin_editor.render import preview, screen  # noqa: E402

SQUAD, TILES, SETC, FOLDER, BACKUPS = c3.SQUAD, c3.TILES, c3.SETC, c3.FOLDER, c3.BACKUPS
RECT = [15.6, 85.9, 2468.8, 1319.3]                    # the SquadScreen grid content rect (C3, test C, test D, B1)
STOCK_TREE = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\cl\run-c\profile\tree-SquadScreen.json")


def squad_object():
    tt, objs = cl.load_composition(SETC / TILES, SQUAD)
    return cl.generate(tt, objs)


def happiness(size):
    return cl.description_cell([SETC / TILES], "SquadHappinessTileDescription", size, prefer=TILES)


def build(which):
    obj = squad_object()
    if which == "X1":                                # Training (4x4) and Atmosphere (4x2) differ in size, so they swap PLACES in the column: Atmosphere y4-5, Training y6-9
        cl.set_location(obj, "Atmosphere", 16, 4, 4, 2)
        cl.set_location(obj, "Training", 16, 6, 4, 4)
    elif which == "X2":                              # test D: Happiness (SquadHappinessTileDescription 4x4) at x=16, y=10 (the lowest-impact placement)
        cl.add_cell(obj, "Happiness", happiness((4, 4)), (16, 10, 4, 4))
    else:                                            # test E variant B: m_bottom = SquadHierachy, MedicalCentre, Happiness (offset y4, replacing Loans)
        cl.set_slots(obj, "m_bottom", [("SquadHierachy", None, (16, 0)), ("MedicalCentre", None, (16, 2)), ("Happiness", happiness((4, 2)), (16, 4))])
    return obj


def predicted_hosts(obj=None):
    """Every host the wired preview shows for the Squad screen at the measured content rect (preview.screen_hosts) with the custom file applied; bottom slots from the file, or the bundle's."""
    dump = json.loads(Path(cr.DUMP).read_text(encoding="utf-8-sig"))
    return preview.screen_hosts(dump, SQUAD, RECT, 1, custom=obj if obj is not None else squad_object())


TEST_D_TREE = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\stage-5i\test-d\tree-SquadScreen-test-d.json")


def graded_hosts(which):
    """The hosts the outcome is graded against. X1 and X3: the wired preview with the file applied. X2: test D's MEASURED hosts (the prompt's prediction) plus SquadHierachy at row 14
    from the slot rule, because the wired rule does not reproduce test D for an added cell (it keeps the right-hand cell at its design column and shrinks FirstTeamOverview)."""
    wired = predicted_hosts(build(which))
    if which != "X2":
        return wired
    measured = c3.hosts_of(json.loads(TEST_D_TREE.read_text(encoding="utf-8")))
    return measured + [h for h in wired if h["element_id"] == "SquadHierachy"]


def table(hosts):
    return "\n".join("%-30s col %5s row %6s  rect %s" % (h["element_id"], h["col"], h["row"], h["rect"]) for h in sorted(hosts, key=lambda h: (h["row"], h["col"], h["element_id"])))


EXPLAIN = {
    "X1": "X1 (move). SquadComposition-Large generated from the bundle; Training (4x4) and Atmosphere (4x2) differ in size, so they cannot trade positions: they trade PLACES in the right column "
          "(Atmosphere to y4, Training to y6, rows 4-5 and 6-9, no overlap, the design bottom stays 10). Expected: the column Tactics, Atmosphere, Training, then the bottom slots at rows 10, 12, 14.",
    "X2": "X2 (add a tile). Happiness (SquadHappinessTileDescription, configuration 4x4) added at x=16, y=10 (the test D lowest-impact placement). Test D measured Happiness at 2160.2, 918.0, "
          "311.5 x 311.5 with its text HAPPINESS (design y=12 packs under Atmosphere to row 10). Test D's own design bottom was 16 (no slot shown); at y=10 the design bottom is 14, so by the same "
          "slot rule SquadHierachy shows at row 14 and MedicalCentre and Loans start past the 16-row grid and are hidden.",
    "X3": "X3 (slot replace). m_bottom = SquadHierachy, MedicalCentre, Happiness (Happiness 4x2 at offset y4, replacing Loans), the test E variant B. Test E measured Happiness at 2160.2, 1246.1, "
          "311.5 x 147.5 showing HAPPINESS with Loans gone; SquadHierachy and MedicalCentre unchanged at rows 10 and 12.",
}


def predict(which, out):
    text = ["JX %s prediction (written before the launch), taken from the wired preview with the custom file applied. Game stock. Rects in UI units (SquadScreen content rect %s)." % (which, RECT), "",
            EXPLAIN[which], "", "Every host (graded against):", table(graded_hosts(which)), "",
            ("PREVIEW GAP (recorded, not graded): the wired preview with this file gives Happiness at col 16 and FirstTeamOverview 886 high:\n" + table(predicted_hosts(build(which))) + "\n") if which == "X2" else "",
            "Outcomes: 'shows as predicted' (every host within 1.5 px%s); 'ignored' (the stock layout shows); 'other'." % ("; the tile text reads HAPPINESS" if which != "X1" else ""), ""]
    Path(out).write_text("\n".join(text), encoding="utf-8")
    print("\n".join(text))


def host_text(tree_path, rect):
    t = json.loads(Path(tree_path).read_text(encoding="utf-8"))
    out = []
    for n in t["nodes"]:
        r = n.get("rect") or [0, 0, 0, 0]
        if n.get("name") == "title-text" and n.get("text") and rect[0] - 2 <= r[0] <= rect[0] + rect[2] and rect[1] - 2 <= r[1] <= rect[1] + rect[3]:
            out.append(n["text"].strip())
    return out


def main(which, out_dir, evidence):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rec = {"part": which, "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    cfg = config.load()
    plugin = Path(cfg["game_dir"]) / "BepInEx" / "plugins" / "FM27Inspector" / "FM27Inspector.dll"
    rec["step1"] = {"plugin_dll_sha256": m1.sha(plugin), "cfg_guard": bool(fm_safety.cfg_guard()), "live_bundle_is_stock": m1.sha(m1.live_bundle()) == m1.STOCK_SHA, "game_running": nr.game_pids()}
    s1 = rec["step1"]
    if s1["plugin_dll_sha256"] != c3.PLUGIN_SHA or not s1["live_bundle_is_stock"] or s1["game_running"]:
        rec["stopped"] = "a Step 1 check failed"
        Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        raise SystemExit("Step 1 failed: %s" % json.dumps(s1))
    baseline = m1.inventory(out / "inventory-baseline.json", "jx %s baseline" % which)
    rec["baseline"] = {"aa_files": baseline["aa_files"], "controls": len(baseline["control"])}
    bk, hashes = cl.backup(FOLDER, BACKUPS)
    rec["backup"] = {"path": str(bk), "sha256": hashes}
    try:
        assert not (FOLDER / SQUAD).exists()
        cl.write(FOLDER / SQUAD, build(which))
        rec["file_written"] = {"name": SQUAD, "size": (FOLDER / SQUAD).stat().st_size, "sha256": cl.sha256(FOLDER / SQUAD)}
        c3.squad_launch(out, rec)
    finally:
        rec["folder_after_launch_before_restore"] = cl.snapshot(FOLDER)
        rec["player_log_lines"] = c3.player_log_lines()
        rec["restore"] = cl.restore(FOLDER, bk, hashes)
        post = m1.inventory(out / "inventory-post.json", "jx %s after" % which)
        rec["inventory_diff"] = m1.inv_diff(baseline, post)
        rec["inventory_after"] = {"aa_files": post["aa_files"]}
        try:
            r = fm_safety.post(out / "safety-pre.json", out / "safety-after.json")
            rec["safety"] = {"returncode": r.returncode, "stdout_tail": r.stdout[-1500:]}
        except Exception as e:
            rec["safety"] = {"error": "%s: %s" % (type(e).__name__, str(e)[:600])}
        Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    pred = graded_hosts(which)
    stock = c3.hosts_of(json.loads(STOCK_TREE.read_text(encoding="utf-8")))
    rec["compare"] = {"prediction": c3.compare_by_id(rec.get("hosts") or [], pred), "stock": c3.compare_by_id(rec.get("hosts") or [], stock)}
    texts = {}
    if which != "X1":
        for h in rec.get("hosts") or []:
            if h["element_id"] == "Happiness":
                texts["Happiness"] = host_text(out / "squad" / "tree-SquadScreen.json", h["rect"])
    rec["tile_text"] = texts
    ok = rec["compare"]["prediction"]["pass"] and (which == "X1" or "HAPPINESS" in (texts.get("Happiness") or []))
    rec["outcome"] = "shows as predicted" if ok else ("ignored" if rec["compare"]["stock"]["pass"] else "other")
    Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: rec.get(k) for k in ("step1", "backup", "file_written", "grid", "tile_text", "outcome", "restore", "inventory_diff", "safety")}, indent=1, default=str)[:5000])
    print(json.dumps(rec["compare"]["prediction"], default=str)[:1500])


if __name__ == "__main__":
    if sys.argv[1] == "predict":
        predict(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1], sys.argv[2], sys.argv[3])
