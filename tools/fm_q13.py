"""Q13: Eligibility by a real mouse click. One launch: load the Dortmund save, open Waldemar Anton's profile, run pick-subpage on
PlayerReport/Personal "Eligibility" (a checked real click, see fm_os_click.py), capture, quit with ForceQuitGame(0).
Do not touch the mouse during the run.   python tools/fm_q13.py <out-dir>"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import fm_main_screens as ms  # noqa: E402
import fm_nav_run as nr  # noqa: E402
import fm_os_click as oc  # noqa: E402
import fm_quit_only as q  # noqa: E402
import fm_safety  # noqa: E402
from skin_editor import config  # noqa: E402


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
        nr.call("navigate", {"entry": "Squad", "timeoutMs": 12000}, 30.0)
        if not nr.wait_panel("SquadScreen", 15):
            raise SystemExit("SquadScreen did not open")
        time.sleep(2.0)
        nr.call("invoke-text-link", {"panel": "SquadScreen", "element": "primary-text", "text": "Waldemar Anton", "linkId": 0}, 20.0)
        if not nr.wait_panel("PlayerReport", 20):
            raise SystemExit("PlayerReport did not open")
        time.sleep(4.0)
        rec["pick"] = oc.pick_subpage("PlayerReport/Personal", "Eligibility")
        rec["panels_after_settle"] = ms.settle(nr.call)
        rec["capture"] = ms.capture(nr.call, out / "pick", "q13 Eligibility real click")
        rec["subpage_steps"] = nr.read_steps("subpage")
    finally:
        clean, secs, leftover, stage, restored_after = nr.quit_cleanly()
        rec["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage, "restored_after": restored_after,
                       "dialogs": nr.LAST_QUIT_DIALOGS, "raw_reply": nr.LAST_QUIT_REPLY, "steps": nr.LAST_QUIT_STEPS}
        time.sleep(2.0)
        rec["bepinex_step_lines"] = q.bepinex_step_lines()
        act = Path(config.load()["game_dir"]) / "BepInEx" / "FM27Inspector-actions.log"
        try:
            rec["actions_log_tail_quit"] = [l.strip() for l in act.read_text(encoding="utf-8", errors="replace").splitlines()[-60:] if "| quit |" in l]
        except OSError:
            rec["actions_log_tail_quit"] = []
        fm_safety.post(out / "safety-pre.json", out / "safety-after.json")
        (out / "run.json").write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
        print("written:", out / "run.json")


if __name__ == "__main__":
    main(sys.argv[1])
