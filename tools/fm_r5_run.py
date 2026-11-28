"""R5: find the custom-layout folder. One launch, NOTHING installed (the game stays stock). Load the Dortmund save, run `custom-layouts`, open Waldemar Anton's profile, run it again,
quit with ForceQuitGame(0). Afterwards list the folder named by GridLayoutManager.CustomCompositionDirectoryPath (READ ONLY: name, size, mtime, sha256), copy every file to
rea-game-derived\\custom-layouts\\<date>\\ and search names and contents for PlayerReportOverview. The originals are never written, renamed or deleted.
Do not touch the mouse during the run.     python tools/fm_r5_run.py <run dir outside the repo> <evidence json>
"""
import datetime
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import fm_m1_run as m1  # noqa: E402  (sha, inventory, inv_diff, live_bundle)
import fm_nav_run as nr  # noqa: E402
import fm_quit_only as q  # noqa: E402
import fm_safety  # noqa: E402
from skin_editor import config  # noqa: E402

PLUGIN_SHA = "563fe9c793a3c71db68003df6f29e255caf051dd856aad188e6ad88428f0ffba"
PLUGIN_VERSION = "0.2.40-scan-nav"
HOME = Path.home()
SI_LOCAL = HOME / "AppData" / "Local" / "Sports Interactive" / "Football Manager 27"
SI_DOCS = HOME / "Documents" / "Sports Interactive" / "Football Manager 27"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def listing(folder):
    """READ ONLY: every file under the folder with name, size, mtime, sha256."""
    folder = Path(folder)
    if not folder.is_dir():
        return {"folder": str(folder), "exists": False, "files": []}
    files = []
    for dp, _dn, fn in os.walk(folder):
        for f in sorted(fn):
            p = Path(dp) / f
            try:
                st = p.stat()
                files.append({"file": str(p.relative_to(folder)).replace("\\", "/"), "size": st.st_size,
                              "mtime": datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"), "sha256": sha(p)})
            except OSError as e:
                files.append({"file": str(p.relative_to(folder)), "error": "%s: %s" % (type(e).__name__, str(e)[:100])})
    return {"folder": str(folder), "exists": True, "files": sorted(files, key=lambda x: x["file"])}


def tree_snapshot(root):
    """A small tree (the AppData folder, a few MB): file -> (size, sha256)."""
    out = {}
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            p = Path(dp) / f
            try:
                out[str(p)] = (p.stat().st_size, sha(p))
            except OSError:
                out[str(p)] = None
    return out


def docs_dirs(root, depth=2):
    """Directory names (and file counts) of the Documents tree down to `depth`; no file is read."""
    out = {}
    root = Path(root)
    for dp, dn, fn in os.walk(root):
        rel = Path(dp).relative_to(root)
        if len(rel.parts) >= depth:
            dn[:] = []
        out[str(rel)] = len(fn)
    return out


def path_of(reply):
    v = (reply or {}).get("customCompositionDirectoryPath")
    return v if isinstance(v, str) and not v.startswith("unreachable") else None


def mentions(folder, files):
    """Which files mention PlayerReportOverview in their name or inside (ASCII and UTF-16)."""
    needle = b"PlayerReportOverview"
    hits = []
    for f in files:
        name = f["file"]
        data = (Path(folder) / name).read_bytes() if "error" not in f else b""
        where = [w for w, ok in (("name", "PlayerReportOverview" in name), ("content", needle in data or needle.decode().encode("utf-16-le") in data)) if ok]
        if where:
            hits.append({"file": name, "in": where})
    return hits


def main(out_dir, evidence):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rec = {"started": time.strftime("%Y-%m-%d %H:%M:%S")}
    cfg = config.load()
    plugin = Path(cfg["game_dir"]) / "BepInEx" / "plugins" / "FM27Inspector" / "FM27Inspector.dll"
    rec["step1"] = {"plugin_dll_sha256": m1.sha(plugin), "cfg_guard": bool(fm_safety.cfg_guard()), "live_bundle_is_stock": m1.sha(m1.live_bundle()) == m1.STOCK_SHA,
                    "game_running": nr.game_pids()}
    s1 = rec["step1"]
    if s1["plugin_dll_sha256"] != PLUGIN_SHA or not s1["live_bundle_is_stock"] or s1["game_running"]:
        rec["stopped"] = "a Step 1 check failed"
        Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        raise SystemExit("Step 1 failed: %s" % json.dumps(s1))
    baseline = m1.inventory(out / "inventory-baseline.json", "r5 baseline")
    rec["baseline"] = {"aa_files": baseline["aa_files"], "controls": len(baseline["control"])}
    # before the launch the folder is not yet known: snapshot the small AppData tree and the Documents directory names so a later comparison can show writes
    pre_local = tree_snapshot(SI_LOCAL)
    pre_docs = docs_dirs(SI_DOCS)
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
        rec["custom_layouts_before_profile"] = nr.call("custom-layouts", {}, 40.0)
        (out / "custom-layouts-before.json").write_text(json.dumps(rec["custom_layouts_before_profile"], indent=1), encoding="utf-8")
        folder = path_of(rec["custom_layouts_before_profile"])
        rec["folder_listing_in_run_before_profile"] = listing(folder) if folder else None        # still read only
        nr.call("navigate", {"entry": "Squad", "timeoutMs": 12000}, 30.0)
        if not nr.wait_panel("SquadScreen", 15):
            raise SystemExit("SquadScreen did not open")
        time.sleep(2.0)
        nr.call("invoke-text-link", {"panel": "SquadScreen", "element": "primary-text", "text": "Waldemar Anton", "linkId": 0}, 20.0)
        if not nr.wait_panel("PlayerReport", 20):
            raise SystemExit("PlayerReport did not open")
        time.sleep(4.0)
        rec["custom_layouts_after_profile"] = nr.call("custom-layouts", {}, 40.0)
        (out / "custom-layouts-after.json").write_text(json.dumps(rec["custom_layouts_after_profile"], indent=1), encoding="utf-8")
    finally:
        clean, secs, leftover, stage, restored_after = nr.quit_cleanly()
        rec["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage, "steps": nr.LAST_QUIT_STEPS}
        time.sleep(2.0)
        rec["bepinex_step_lines"] = q.bepinex_step_lines()
        # ---- Step 3: the folder after the game exited (read only), copies outside the repo
        folder = path_of(rec.get("custom_layouts_after_profile")) or path_of(rec.get("custom_layouts_before_profile"))
        rec["folder"] = folder
        if folder:
            after = listing(folder)
            rec["folder_listing_after_exit"] = after
            dest = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\custom-layouts") / datetime.date.today().isoformat()
            dest.mkdir(parents=True, exist_ok=True)
            for f in after["files"]:
                if "error" not in f:
                    t = dest / f["file"]
                    t.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(Path(folder) / f["file"], t)
            rec["copied_to"] = str(dest)
            rec["mentions_PlayerReportOverview"] = mentions(folder, after["files"])
            b = rec.get("folder_listing_in_run_before_profile") or {"files": []}
            key = lambda l: {f["file"]: (f.get("size"), f.get("sha256")) for f in l["files"]}      # noqa: E731
            rec["folder_changed_during_profile_open_and_quit"] = key(b) != key(after)
        post_local = tree_snapshot(SI_LOCAL)
        rec["appdata_tree_changes_vs_pre_launch"] = sorted(k for k in set(pre_local) | set(post_local) if pre_local.get(k) != post_local.get(k))[:60]
        post_docs = docs_dirs(SI_DOCS)
        rec["documents_dir_changes_vs_pre_launch"] = sorted(k for k in set(pre_docs) | set(post_docs) if pre_docs.get(k) != post_docs.get(k))
        post = m1.inventory(out / "inventory-post.json", "r5 after")
        rec["inventory_diff"] = m1.inv_diff(baseline, post)
        rec["inventory_after"] = {"aa_files": post["aa_files"]}
        try:
            r = fm_safety.post(out / "safety-pre.json", out / "safety-after.json")
            rec["safety"] = {"returncode": r.returncode, "stdout_tail": r.stdout[-1500:]}
        except Exception as e:
            rec["safety"] = {"error": "%s: %s" % (type(e).__name__, str(e)[:600])}
        Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: rec.get(k) for k in ("step1", "folder", "inventory_diff", "safety", "mentions_PlayerReportOverview",
                                              "folder_changed_during_profile_open_and_quit")}, indent=1, default=str)[:4000])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
