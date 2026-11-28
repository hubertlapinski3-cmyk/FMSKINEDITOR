"""Sweep the panels the game has open, at a given window size.

Read-only: `panels`, `screen`, `get_styles`, `screenshot`. Never clicks, never navigates. The window is resized with
the Win32 API (the game is windowed), which does not touch game state.

Usage:
  .\\.venv\\Scripts\\python.exe tools/fm_sweep.py --label 2560x1440 --width 2560 --height 1440
Output goes outside the repo: <out>/<stamp>/panels-<label>.json (+ screenshots from the plugin).
"""
import argparse
import ctypes
import json
import sys
import time
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skin_editor import inspector      # noqa: E402

VISIBLE_STYLE_CAP = None      # None = record every visible element (no silent truncation)


def call(tool, params=None, timeout=30.0, tries=3):
    last = None
    for _ in range(tries):
        try:
            return inspector.call(tool, params or {}, timeout)
        except Exception as e:
            last = e
            time.sleep(1.0)
    raise last


def resize(width, height):
    u = ctypes.windll.user32
    hwnd = u.FindWindowW(None, "Football Manager 27")
    if not hwnd:
        raise SystemExit("no game window titled 'Football Manager 27'")
    SWP_NOMOVE, SWP_NOZORDER, SWP_SHOWWINDOW = 0x0002, 0x0004, 0x0040
    # outer size: add the frame so the client area is close to width x height
    rect = wintypes.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(rect))
    dw = (rect.right - rect.left) - u.GetClientRect(hwnd, ctypes.byref(rect)) and 0 or 16
    dh = 39
    u.SetWindowPos(hwnd, 0, rect.left, rect.top, width + dw, height + dh, SWP_NOMOVE | SWP_NOZORDER | SWP_SHOWWINDOW)
    time.sleep(2.5)
    u.GetClientRect(hwnd, ctypes.byref(rect))
    return {"client_w": rect.right, "client_h": rect.bottom}


def capture(label):
    status = call("status", {}, 10.0)
    pan = call("panels", {}, 25.0)
    tree = call("screen", {}, 30.0)
    nodes = tree["nodes"]
    out = {"taken_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "label": label,
           "status": status, "panels_via": pan.get("via"), "panels": []}
    for p in pan.get("panels") or []:
        if not p.get("visible"):
            continue
        rec = {"panel_id": p.get("id"), "label": p.get("label"), "rect": p.get("rect"),
               "panel_asset": p.get("panelAsset"), "root": p.get("root"), "grids": [], "styles": None,
               "visible_styles": []}
        try:
            st = call("get_styles", {"path": p.get("path")}, 15.0)
            rec["styles"] = {"sheets": st.get("sheets"), "resolved": st.get("resolved")}
        except Exception as e:
            rec["styles_error"] = str(e)[:160]
        pref = (p.get("path") or "") + "/"
        for g in [n for n in nodes if n["path"].startswith(pref) and "GridLayoutElementContent" in (n.get("label") or "")]:
            gp = g["path"] + "/"
            kids = [n for n in nodes if n["path"].startswith(gp) and n["path"].count("/") == gp.count("/")]
            cells = []
            for k in kids:
                c = {"path": k["path"], "label": k.get("label"), "x": k.get("x"), "y": k.get("y"),
                     "w": k.get("w"), "h": k.get("h"), "visible": k.get("visible")}
                try:
                    ks = call("get_styles", {"path": k["path"]}, 10.0)
                    c["classes"] = ks.get("classes"); c["resolved"] = ks.get("resolved"); c["sheets"] = ks.get("sheets")
                except Exception as e:
                    c["styles_error"] = str(e)[:120]
                cells.append(c)
            rec["grids"].append({"path": g["path"], "rect": {k: g.get(k) for k in ("x", "y", "w", "h")}, "cells": cells})
        vis = [n for n in nodes if n["path"].startswith(pref) and n.get("visible")
               and isinstance(n.get("w"), (int, float)) and n["w"] > 0 and "#" in (n.get("label") or "")]
        rec["visible_count"] = len(vis)
        chosen = vis if VISIBLE_STYLE_CAP is None else vis[:VISIBLE_STYLE_CAP]
        rec["recorded_count"] = len(chosen)
        for n in chosen:
            try:
                st = call("get_styles", {"path": n["path"]}, 8.0)
                rec["visible_styles"].append({"path": n["path"], "label": n.get("label"),
                                              "resolved": st.get("resolved"), "sheets": st.get("sheets")})
            except Exception:
                break
        try:
            rec["screenshot"] = call("screenshot", {"file": "sweep-%s-%s" % (label, p.get("id"))}, 20.0).get("file")
        except Exception as e:
            rec["screenshot_error"] = str(e)[:160]
        out["panels"].append(rec)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--width", type=int, default=0)
    ap.add_argument("--height", type=int, default=0)
    ap.add_argument("--out", default=r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\sweep")
    a = ap.parse_args()
    client = resize(a.width, a.height) if a.width and a.height else None
    data = capture(a.label)
    data["client"] = client
    d = Path(a.out) / time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    d.mkdir(parents=True, exist_ok=True)
    f = d / ("panels-%s.json" % a.label)
    f.write_text(json.dumps(data, indent=1), encoding="utf-8")
    print("client:", client)
    for p in data["panels"]:
        print(" ", p["panel_id"], "grids", len(p["grids"]),
              "cells", sum(len(g["cells"]) for g in p["grids"]),
              "visible", p.get("visible_count"), "recorded", p.get("recorded_count"),
              "shot", bool(p.get("screenshot")))
    print("written:", f)


if __name__ == "__main__":
    main()
