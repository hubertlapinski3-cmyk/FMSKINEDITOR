"""Capture the quit-confirmation dialog: ForceQuitGame, then panels/screen/screenshot within ~1.2 s."""
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from skin_editor import inspector  # noqa: E402

OUT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\quit-dialog")
OUT.mkdir(parents=True, exist_ok=True)
stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


def call(t, p=None, to=20, tries=5):
    last = None
    for _ in range(tries):
        try:
            return inspector.call(t, p or {}, to)
        except inspector.Fault:
            raise
        except Exception as e:
            last = e
            time.sleep(0.5)
    raise last


out = {"stamp": stamp, "status_before": call("status", {}, 6), "panels_before": call("panels", {"texts": False}, 20)}
shot = call("screenshot", {"file": "quit-dialog-before-%s" % stamp}, 15)
out["screenshot_before"] = shot.get("file")
t0 = time.time()
out["quit"] = call("quit", {}, 15)
# within ~2 s: the dialog (if any) must be visible and still answerable
time.sleep(1.2)
for label, delay in (("at_1_2s", 0), ("at_2_4s", 1.2)):
    if delay:
        time.sleep(delay)
    try:
        pan = call("panels", {"texts": True, "maxTexts": 300}, 15, tries=3)
        out[label] = {"t": round(time.time() - t0, 2), "panels": [
            {"id": p.get("id"), "label": p.get("label"), "rect": p.get("rect"),
             "texts": [t.get("text") for t in (p.get("texts") or [])][:40]}
            for p in pan.get("panels", [])]}
    except Exception as e:
        out[label] = {"t": round(time.time() - t0, 2), "error": "%s: %s" % (type(e).__name__, str(e)[:300])}
try:
    scr = call("screen", {"visibleOnly": True, "maxNodes": 20000}, 20, tries=2)
    out["buttons_at_1_2s"] = [
        {"path": n["path"], "label": n["label"], "text": n.get("text"),
         "x": n.get("x"), "y": n.get("y"), "w": n.get("w"), "h": n.get("h")}
        for n in scr.get("nodes", [])
        if any(k in (n.get("label") or "") for k in ("SIButton", "NavigableLink", "SIDropdown")) or n.get("text")]
except Exception as e:
    out["buttons_at_1_2s"] = {"error": str(e)[:300]}
try:
    shot2 = call("screenshot", {"file": "quit-dialog-%s" % stamp}, 15, tries=2)
    out["screenshot"] = shot2.get("file")
except Exception as e:
    out["screenshot_error"] = str(e)[:200]

path = OUT / ("quit-dialog-%s.json" % stamp)
path.write_text(json.dumps(out, indent=1), encoding="utf-8")
print("written", path, hashlib.sha256(path.read_bytes()).hexdigest().upper())
for k in ("at_1_2s", "at_2_4s"):
    v = out.get(k) or {}
    print(k, v.get("t"), [p.get("id") for p in v.get("panels", [])] if "panels" in v else v.get("error"))
for b in (out.get("buttons_at_1_2s") or [])[:40]:
    if isinstance(b, dict):
        print("  ", b.get("text"), "|", (b.get("label") or "")[:130])
