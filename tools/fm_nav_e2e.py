"""One Phase-1 session on the running-game path: launch, load the Dortmund career, Phase 1, quit; then the proof.

No restore/kill logic of its own: fm_nav_run.launch restores the Dortmund save, refuses unless it is newest, and
hashes every save; prefs are hashed here too. The quit uses the plugin's ForceQuitGame path (0.2.11 guard).
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import fm_nav_run as run  # noqa: E402
import fm_safety  # noqa: E402
from fm_nav_session import cmd_phase1  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(run.DEFAULT_OUT))
    a = ap.parse_args()
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out = Path(a.out) / ("session-" + stamp)
    out.mkdir(parents=True, exist_ok=True)
    fm_safety.pre(out / "safety-pre.json")

    from fm_launch_watchdog import prefs_hashes
    prefs_before = prefs_hashes()
    saves_before = run.save_hashes()
    proc, status, before_saves, restored, ready = run.launch()
    print("ready", ready, "plugin", (status or {}).get("plugin"))
    ok = True
    try:
        print("resize", run.resize(2560, 1440))
        load = run.load_career()
        print("loaded:", load.get("loadConfirmed"), "seen contains Manager:",
              "Manager" in (load.get("seen") or ""))
        run.wait_career()
        ns = argparse.Namespace(out=str(out / "phase1"), policy=str(ROOT / "inspector" / "nav-policy.json"))
        cmd_phase1(ns)
    finally:
        clean, secs, leftover, stage, restored_after = run.quit_cleanly(wait=15.0)
        fm_safety.post(out / "safety-pre.json", out / "safety-after.json")
        prefs_after = prefs_hashes()
        saves_after = run.save_hashes()
        report = {
            "stamp": stamp, "plugin": (status or {}).get("plugin"), "ready_panels": ready,
            "load": load if 'load' in dir() else None,
            "quit": {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage,
                     "restored_after": restored_after, "dialogs": run.LAST_QUIT_DIALOGS, "steps": run.LAST_QUIT_STEPS},
            "saves_changed": sorted(n for n in set(saves_before) | set(saves_after)
                                    if saves_before.get(n) != saves_after.get(n)),
            "prefs_changed": sorted(n for n in set(prefs_before) | set(prefs_after)
                                    if prefs_before.get(n) != prefs_after.get(n)),
            "prefs_hashed": sorted(prefs_before),
        }
        (out / "session.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
        print(json.dumps(report, indent=1)[:3000])
        print("written", out / "session.json")
        ok = clean and not report["saves_changed"] and not report["prefs_changed"]
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
