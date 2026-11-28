"""MATCH2 Step 3: 3-cycle reliability gate (launch, readiness, load Dortmund, career settled, quit, safety)."""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import fm_nav_run  # noqa: E402
import fm_safety  # noqa: E402
import all1_sweep  # noqa: E402
import upd1_u3_verify  # noqa: E402

OUT_ROOT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\match2-gate")
CLEAN_DORTMUND = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\scanner\saves-clean\Manager - Borussia Dortmund.fm")
TO_DELETE = all1_sweep.TO_DELETE
CGC_DIR = all1_sweep.CGC_DIR


def _save_stage_shot(out_dir: Path, stamp: str, label: str) -> str | None:
    try:
        res = fm_nav_run.call("screenshot", {"file": f"match2-{stamp}-{label}"[:120]}, 20.0, tries=1)
        if isinstance(res, dict) and res.get("file"):
            src = Path(res["file"])
            if src.is_file():
                dst = out_dir / f"{label}.png"
                shutil.move(str(src), str(dst))
                return str(dst)
    except Exception:
        pass
    return None


def run_one_cycle(cycle_num: int) -> tuple[bool, dict]:
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + f"-c{cycle_num}"
    out_dir = OUT_ROOT / stamp
    out_dir.mkdir(parents=True, exist_ok=True)

    if not CLEAN_DORTMUND.is_file():
        raise SystemExit(f"Clean Dortmund backup missing: {CLEAN_DORTMUND}")
    clean_sha = all1_sweep.sha256_file(CLEAN_DORTMUND)

    fm_safety.cfg_guard()
    inv_pre = all1_sweep.run_inventory(out_dir / "inventory-pre.json", "match2-gate-pre")
    prefs_dir_pre = out_dir / "prefs-v6-pre"
    prefs_pre_hashes = all1_sweep.snapshot_prefs_v6(prefs_dir_pre)
    reg_pre = out_dir / "reg-pre.reg"
    all1_sweep.reg_export(reg_pre)
    views_dir_pre = out_dir / "custom-views-pre"
    views_pre = upd1_u3_verify.snapshot_custom_views(views_dir_pre)
    fm_safety.pre(out_dir / "safety-pre.json")
    saves_pre = all1_sweep.dir_hashes(fm_nav_run.SAVES)
    cgc_pre = all1_sweep.dir_hashes(CGC_DIR)

    dort_live = fm_nav_run.SAVES / "Manager - Borussia Dortmund.fm"
    if not dort_live.is_file() or all1_sweep.sha256_file(dort_live) != clean_sha:
        shutil.copy2(CLEAN_DORTMUND, dort_live)
        saves_pre = all1_sweep.dir_hashes(fm_nav_run.SAVES)

    rec = {"cycle": cycle_num, "stamp": stamp, "shots": {}, "passed": False, "error": None, "boot_seconds": None}
    proc = None
    t_launch = time.monotonic()
    try:
        proc, status, _, save_restored, ready = fm_nav_run.launch()
        rec["boot_seconds"] = round(time.monotonic() - t_launch, 1)
        rec["launch_status"] = status
        rec["ready_panels"] = ready
        rec["shots"]["title_or_menu"] = _save_stage_shot(out_dir, stamp, "01-main-menu")

        load_res = fm_nav_run.load_career(
            target_text="SQUAD",
            save_name="Manager - Borussia Dortmund",
            stage_shot_fn=lambda lbl: rec["shots"].__setitem__(lbl, _save_stage_shot(out_dir, stamp, f"02-{lbl}")),
        )
        rec["load_res"] = load_res
        rec["shots"]["career_settled"] = _save_stage_shot(out_dir, stamp, "03-career-settled")
        rec["passed"] = True
    except BaseException as exc:
        rec["error"] = f"{type(exc).__name__}: {exc}"
        rec["passed"] = False
    finally:
        clean, secs, leftover, stage, _ = fm_nav_run.quit_cleanly()
        rec["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage,
                       "close_log": list(fm_nav_run.LAST_CLOSE_LOG)}

        if fm_nav_run.BEPLOG.is_file():
            shutil.copy2(fm_nav_run.BEPLOG, out_dir / "LogOutput.log")

        shutil.copy2(CLEAN_DORTMUND, dort_live)
        dort_ok = all1_sweep.sha256_file(dort_live) == clean_sha

        saves_after = all1_sweep.dir_hashes(fm_nav_run.SAVES)
        new_saves = sorted(set(saves_after) - set(saves_pre))
        moved = []
        if new_saves:
            TO_DELETE.mkdir(parents=True, exist_ok=True)
            for nm in new_saves:
                p = fm_nav_run.SAVES / nm
                if p.is_file():
                    shutil.move(str(p), str(TO_DELETE / f"{stamp}-{nm}"))
                    moved.append(nm)

        other_changed = [
            nm for nm in saves_pre
            if nm not in ("Manager - Borussia Dortmund.fm", "last save overwrite backup.fm")
            and saves_after.get(nm) != saves_pre.get(nm)
        ]

        all1_sweep.reg_import(reg_pre)
        prefs_restore = all1_sweep.restore_prefs_v6(prefs_dir_pre, prefs_pre_hashes)
        views_restore = upd1_u3_verify.restore_custom_views(views_dir_pre, views_pre)
        fm_safety.post(out_dir / "safety-pre.json", out_dir / "safety-after.json", restore=False)
        inv_post = all1_sweep.run_inventory(out_dir / "inventory-post.json", "match2-gate-post")
        inv_diffs = all1_sweep.inventory_diff(inv_pre, inv_post)
        cgc_after = all1_sweep.dir_hashes(CGC_DIR)
        cfg_ok = True
        try:
            fm_safety.cfg_guard()
        except SystemExit:
            cfg_ok = False

        safety_ok = (
            clean and dort_ok and not other_changed and cfg_ok
            and not inv_diffs and (cgc_after == cgc_pre)
            and inv_post.get("aa_files") == 590
        )
        rec["postflight"] = {
            "dort_ok": dort_ok,
            "other_changed": other_changed,
            "moved_autosaves": moved,
            "cfg_ok": cfg_ok,
            "inv_diffs": inv_diffs,
            "aa_files": inv_post.get("aa_files"),
            "cgc_ok": cgc_after == cgc_pre,
            "prefs_restore": prefs_restore,
            "views_restore": views_restore,
            "safety_ok": safety_ok,
        }
        rec["passed"] = bool(rec["passed"] and safety_ok)
        (out_dir / "gate-result.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        print(f"GATE CYCLE {cycle_num}: passed={rec['passed']} clean={clean} safety={safety_ok} err={rec['error']}")
    return rec["passed"], rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cycles", type=int, default=3)
    args = ap.parse_args()
    for i in range(1, args.cycles + 1):
        ok, _ = run_one_cycle(i)
        if not ok:
            print(f"GATE STOPPED AT CYCLE {i}")
            return 1
        if i < args.cycles:
            time.sleep(5.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
