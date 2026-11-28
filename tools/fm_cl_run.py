"""CL parts B and C: the custom-layout JSON edit test and the undo test. The game stays STOCK (no bundle change). The only writes are in the CustomGridCompositions
folder, and the folder is backed up first and restored and verified (file list and every sha256) at the end or on any stop.
  B: change ONLY FItness's max size 4x4 -> 6x4 in the live PlayerReportOverviewComposition-Large file (one byte), one launch.
  C: move that file out of the folder into the backup area (never delete it), one launch, put it back.
Do not touch the mouse during a run.
    python tools/fm_cl_run.py B|C <run dir outside the repo> <evidence json>
"""
import datetime
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import fm_m1_run as m1  # noqa: E402  (sha, inventory, inv_diff, live_bundle, measure, compare, game_view)
import fm_main_screens as ms  # noqa: E402
import fm_nav_run as nr  # noqa: E402
import fm_quit_only as q  # noqa: E402
import fm_safety  # noqa: E402
from skin_editor import config  # noqa: E402
from skin_editor.render import preview  # noqa: E402

PLUGIN_SHA = "563fe9c793a3c71db68003df6f29e255caf051dd856aad188e6ad88428f0ffba"
PLUGIN_VERSION = "0.2.40-scan-nav"
FOLDER = Path.home() / "AppData" / "LocalLow" / "Sports Interactive" / "Football Manager 27" / "CustomGridCompositions"
BACKUPS = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\custom-layouts")
NAME = "PlayerReportOverviewComposition-Large"
PROFILE = NAME
DUMP = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json")


def snapshot(folder):
    return {p.name: m1.sha(p) for p in sorted(Path(folder).iterdir()) if p.is_file()} if Path(folder).is_dir() else {}


def backup():
    dest = BACKUPS / ("backup-" + datetime.datetime.now().strftime("%Y%m%dT%H%M%S"))
    shutil.copytree(FOLDER, dest)
    hashes = snapshot(FOLDER)
    if snapshot(dest) != hashes:
        raise SystemExit("the backup does not match the folder")
    return dest, hashes


def restore(dest, hashes):
    """Put the folder back exactly as backed up (extra files are moved aside into the backup area, never deleted) and verify every sha256."""
    extras = []
    for p in sorted(FOLDER.iterdir()):
        if p.is_file() and p.name not in hashes:
            aside = dest / "extra-after-run"
            aside.mkdir(exist_ok=True)
            shutil.move(str(p), str(aside / p.name))
            extras.append(p.name)
    for name in hashes:
        t = FOLDER / name
        if not t.is_file() or m1.sha(t) != hashes[name]:
            shutil.copy2(dest / name, t)
    now = snapshot(FOLDER)
    return {"restored_equals_backup": now == hashes, "files": now, "extra_files_moved_aside": extras}


def edit_bytes(path):
    """The one-byte edit: the FItness cell's m_maxSize x 4 -> 6. Returns the byte diff record. Formatting, key order and encoding are untouched."""
    raw = Path(path).read_bytes()
    i = raw.index(b'"m_elementID":"FItness"')
    key = b'"m_maxSize":{"x":4,"y":4}'
    j = raw.index(key, i)
    nxt = raw.find(b'"m_elementID"', i + 10)
    if nxt != -1 and j > nxt:
        raise SystemExit("the FItness cell holds no m_maxSize 4x4")
    pos = j + len(b'"m_maxSize":{"x":')
    new = raw[:pos] + b"6" + raw[pos + 1:]
    Path(path).write_bytes(new)
    diffs = [k for k in range(len(raw)) if raw[k] != new[k]]
    return {"offsets": diffs, "old": [raw[k:k + 1].decode() for k in diffs], "new": [new[k:k + 1].decode() for k in diffs], "size": (len(raw), len(new)),
            "context_old": raw[pos - 30:pos + 12].decode(), "context_new": new[pos - 30:pos + 12].decode(), "sha256_before": m1.sha(path) if False else None}


def predictions(part, dump):
    edit = [{"composition": PROFILE, "cell_element_id": "FItness", "max_size": {"x": 6, "y": 4}}]
    mk = lambda o: sorted(({"element_id": h["cell_element_id"], "rect": h["rect"], "col": h["col"], "row": h["row"]} for h in o["hosts"]), key=lambda h: (h["row"], h["col"]))  # noqa: E731
    if part == "B":
        return {"A": mk(preview.profile_hosts(dump, show_tactical_effectiveness=True, max_sizes=edit)), "B": mk(preview.profile_hosts(dump, show_tactical_effectiveness=True))}
    return {"C": mk(preview.profile_hosts(dump, show_tactical_effectiveness=False))}


def launch_and_measure(out, rec):
    fm_safety.pre(out / "safety-pre.json")
    proc, status, before, restored, ready = nr.launch()
    rec["plugin"] = (status or {}).get("plugin")
    try:
        if rec["plugin"] != PLUGIN_VERSION:
            raise SystemExit("plugin %r, required %s" % (rec["plugin"], PLUGIN_VERSION))
        rec["client"] = nr.ensure_client(2560, 1440)
        load = nr.load_career("SQUAD")
        rec["jack_wicked"] = "Manager" in json.dumps(load, default=str)
        if not rec["jack_wicked"]:
            raise SystemExit("Manager not confirmed")
        nr.call("navigate", {"entry": "Squad", "timeoutMs": 12000}, 30.0)
        if not nr.wait_panel("SquadScreen", 15):
            raise SystemExit("SquadScreen did not open")
        time.sleep(2.0)
        nr.call("invoke-text-link", {"panel": "SquadScreen", "element": "primary-text", "text": "Waldemar Anton", "linkId": 0}, 20.0)
        if not nr.wait_panel("PlayerReport", 20):
            raise SystemExit("PlayerReport did not open")
        time.sleep(4.0)
        rec["panels_after_settle"] = ms.settle(nr.call)
        rec["grid_read_before"] = nr.call("grid-read", {"panel": "PlayerReport"}, 40.0)
        (out / "grid-read-before.json").write_text(json.dumps(rec["grid_read_before"], indent=1), encoding="utf-8")
        for attempt in range(3):                                           # the screen must have finished building
            cap = ms.capture(nr.call, out / "profile", "cl profile overview")
            tree, big = m1.measure(out / "profile")
            info = (cap.get("trees") or {}).get("PlayerReport") or {}
            if big and not info.get("partial") and len(big["hosts"]) >= 7:
                break
            time.sleep(3.0)
        rec["capture"] = cap
        rec["grid"] = {"content_rect": big["content_rect"], "grid": big["grid"], "inset": big["inset"]} if big else None
        rec["hosts"] = big["hosts"] if big else []
        rec["grid_read_after"] = nr.call("grid-read", {"panel": "PlayerReport"}, 40.0)
        (out / "grid-read-after.json").write_text(json.dumps(rec["grid_read_after"], indent=1), encoding="utf-8")
    finally:
        clean, secs, leftover, stage, restored_after = nr.quit_cleanly()
        rec["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage, "steps": nr.LAST_QUIT_STEPS}
        time.sleep(2.0)
        rec["bepinex_step_lines"] = q.bepinex_step_lines()


def main(part, out_dir, evidence):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rec = {"part": part, "started": time.strftime("%Y-%m-%d %H:%M:%S")}
    cfg = config.load()
    plugin = Path(cfg["game_dir"]) / "BepInEx" / "plugins" / "FM27Inspector" / "FM27Inspector.dll"
    rec["step1"] = {"plugin_dll_sha256": m1.sha(plugin), "cfg_guard": bool(fm_safety.cfg_guard()), "live_bundle_is_stock": m1.sha(m1.live_bundle()) == m1.STOCK_SHA,
                    "game_running": nr.game_pids()}
    s1 = rec["step1"]
    if s1["plugin_dll_sha256"] != PLUGIN_SHA or not s1["live_bundle_is_stock"] or s1["game_running"]:
        rec["stopped"] = "a Step 1 check failed"
        Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        raise SystemExit("Step 1 failed: %s" % json.dumps(s1))
    baseline = m1.inventory(out / "inventory-baseline.json", "cl %s baseline" % part)
    rec["baseline"] = {"aa_files": baseline["aa_files"], "controls": len(baseline["control"])}
    bk, hashes = backup()
    rec["backup"] = {"path": str(bk), "sha256": hashes}
    try:
        if part == "B":
            rec["byte_diff"] = edit_bytes(FOLDER / NAME)
            rec["byte_diff"]["sha256_backup"] = hashes[NAME]
            rec["byte_diff"]["sha256_edited"] = m1.sha(FOLDER / NAME)
        else:
            (bk / "moved-out").mkdir(exist_ok=True)
            shutil.move(str(FOLDER / NAME), str(bk / "moved-out" / NAME))
            rec["moved_out_to"] = str(bk / "moved-out" / NAME)
        launch_and_measure(out, rec)
    finally:
        rec["folder_after_launch_before_restore"] = snapshot(FOLDER)
        rec["file_recreated_by_game"] = (NAME in rec["folder_after_launch_before_restore"]) if part == "C" else None
        rec["restore"] = restore(bk, hashes)
        post = m1.inventory(out / "inventory-post.json", "cl %s after" % part)
        rec["inventory_diff"] = m1.inv_diff(baseline, post)
        rec["inventory_after"] = {"aa_files": post["aa_files"]}
        try:
            r = fm_safety.post(out / "safety-pre.json", out / "safety-after.json")
            rec["safety"] = {"returncode": r.returncode, "stdout_tail": r.stdout[-1500:]}
        except Exception as e:
            rec["safety"] = {"error": "%s: %s" % (type(e).__name__, str(e)[:600])}
        Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    grid = rec.get("grid") or {}
    rec["valid"] = bool(grid) and tuple((grid.get("grid") or {}).values()) == (30, 13)
    rec["game_view"] = {k: m1.game_view(rec.get("grid_read_" + k)) for k in ("before", "after")}
    if rec["valid"]:
        dump = json.loads(DUMP.read_text(encoding="utf-8-sig"))
        pred = predictions(part, dump)
        rec["compare"] = {k: m1.compare(rec["hosts"], v) for k, v in pred.items()}
        if part == "B":
            a, b = rec["compare"]["A"]["pass"], rec["compare"]["B"]["pass"]
            rec["outcome"] = "A" if a and not b else ("B" if b and not a else ("C" if not a and not b else "A and B (indistinguishable)"))
        else:
            rec["outcome"] = "prediction held" if rec["compare"]["C"]["pass"] else "prediction did not hold"
    else:
        rec["outcome"] = "discarded: the grid is not 30 x 13 or the screen did not finish building"
    Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: rec.get(k) for k in ("step1", "backup", "byte_diff", "grid", "outcome", "file_recreated_by_game", "restore", "inventory_diff", "safety")},
                     indent=1, default=str)[:5000])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
