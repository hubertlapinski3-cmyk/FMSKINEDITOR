"""Q6: quit and sub-page test. One launch: open Waldemar Anton's profile, read the Personal list (profile-subpage, no text),
pick ONLY "Overview" or "Eligibility" if the list holds one (both were shown to be pages in C3), then quit (ForceQuitGame(0), the main quit).
    python tools/fm_q6.py <out-dir>"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import fm_main_screens as ms  # noqa: E402
import fm_nav_run as nr  # noqa: E402
import fm_quit_only as q  # noqa: E402
import fm_safety  # noqa: E402
from skin_editor import config  # noqa: E402

KNOWN_PAGES = ("Overview", "Eligibility")        # C3: both opened a page (Personal's Overview, HomegrownStatusTool)


def call_subpage(params):
    t0 = time.time()
    rec = {"params": params}
    try:
        rec["reply"] = nr.call("profile-subpage", params, 40.0, tries=1)
    except Exception as e:
        rec["error"] = "%s: %s" % (type(e).__name__, str(e)[:500])
    rec["seconds"] = round(time.time() - t0, 1)
    rec["steps"] = (rec.get("reply") or {}).get("steps") or []
    for _ in range(5):
        if rec["steps"]:
            break
        rec["steps"] = nr.read_steps("subpage")
        time.sleep(2.0)
    return rec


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
        rec["list_call"] = call_subpage({"id": "PlayerReport/Personal"})
        items = [i.get("text") for i in ((rec["list_call"].get("reply") or {}).get("items") or [])]
        rec["personal_list"] = items
        pick = next((t for t in items if t in KNOWN_PAGES), None)     # never any other entry
        rec["pick"] = pick
        if pick:
            time.sleep(2.0)
            rec["pick_call"] = call_subpage({"id": "PlayerReport/Personal", "text": pick})
            rec["panels_after_settle"] = ms.settle(nr.call)
            rec["capture"] = ms.capture(nr.call, out / "pick", "q6 pick " + pick)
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
