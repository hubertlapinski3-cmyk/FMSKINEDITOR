"""Q4: quit-only test. One launch: load the Dortmund save, open Waldemar Anton's profile, call profile-subpage for Personal
once (no text), then quit (ForceQuitGame(0), the main quit), recording the plugin's step logs.   python tools/fm_quit_only.py <out-dir>"""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import fm_nav_run as nr  # noqa: E402
import fm_safety  # noqa: E402
from skin_editor import config  # noqa: E402


def bepinex_step_lines():
    log = Path(config.load()["game_dir"]) / "BepInEx" / "LogOutput.log"
    try:
        return [l.strip() for l in log.read_text(encoding="utf-8", errors="replace").splitlines() if "[Inspector] step" in l]
    except OSError as e:
        return ["log not readable: %s" % e]


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rec = {}
    fm_safety.pre(out / "safety-pre.json")
    proc, status, before, restored, ready = nr.launch()
    rec["plugin"] = (status or {}).get("plugin")
    try:
        rec["client"] = nr.ensure_client(2560, 1440)
        load = nr.load_career("SQUAD")
        rec["jack_wicked"] = "Manager" in json.dumps(load, default=str)
        if not rec["jack_wicked"]:
            raise SystemExit("Manager not confirmed")
        rec["squad"] = nr.call("navigate", {"entry": "Squad", "timeoutMs": 12000}, 30.0)
        if not nr.wait_panel("SquadScreen", 15):
            raise SystemExit("SquadScreen did not open")
        time.sleep(2.0)
        nr.call("invoke-text-link", {"panel": "SquadScreen", "element": "primary-text", "text": "Waldemar Anton", "linkId": 0}, 20.0)
        if not nr.wait_panel("PlayerReport", 20):
            raise SystemExit("PlayerReport did not open")
        time.sleep(4.0)
        t0 = time.time()
        try:
            rec["subpage_reply"] = nr.call("profile-subpage", {"id": "Personal"}, 40.0, tries=1)
        except Exception as e:
            rec["subpage_error"] = "%s: %s" % (type(e).__name__, str(e)[:500])
        rec["subpage_seconds"] = round(time.time() - t0, 1)
        for _ in range(5):                       # the call may still be in flight; the steps tool queues behind it
            rec["subpage_steps"] = nr.read_steps("subpage")
            if rec["subpage_steps"]:
                break
            time.sleep(2.0)
        rec["panels_before_quit"] = nr.open_panels()
    finally:
        clean, secs, leftover, stage, restored_after = nr.quit_cleanly()
        rec["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage, "restored_after": restored_after,
                       "dialogs": nr.LAST_QUIT_DIALOGS, "raw_reply": nr.LAST_QUIT_REPLY, "steps": nr.LAST_QUIT_STEPS}
        time.sleep(2.0)
        rec["bepinex_step_lines"] = bepinex_step_lines()
        act = Path(config.load()["game_dir"]) / "BepInEx" / "FM27Inspector-actions.log"
        try:
            rec["actions_log_quit_lines"] = [l.strip() for l in act.read_text(encoding="utf-8", errors="replace").splitlines()[-40:] if "| quit |" in l]
        except OSError:
            rec["actions_log_quit_lines"] = []
        fm_safety.post(out / "safety-pre.json", out / "safety-after.json")
        (out / "run.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        print("written:", out / "run.json")


if __name__ == "__main__":
    main(sys.argv[1])
