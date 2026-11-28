"""MATCH2/MATCH4 Step 4 & 5: Capture match phases (Small/Medium/Large), 23 match screens, and recapture blank tiles."""
import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path

from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import fm_nav_run  # noqa: E402
import fm_safety  # noqa: E402
import all1_sweep  # noqa: E402
import upd1_u3_verify  # noqa: E402
from skin_editor import config as se_config, nav  # noqa: E402
from skin_editor.engine import Engine  # noqa: E402

OUT_ROOT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\match1-capture")
CLEAN_DORTMUND = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\scanner\saves-clean\Manager - Borussia Dortmund.fm")
PLAN_PATH = all1_sweep.PLAN_PATH
TO_DELETE = all1_sweep.TO_DELETE
CGC_DIR = all1_sweep.CGC_DIR
CAPTURES_DIR = Path(r"the Crimson workspace\workspace\notes\ui-dumps\screens")

MATCH_SCENE_PREFIX = "206aed28"
BLANK_STDDEV_FLOOR = 1.5
SAVE_KEYWORDS = ("save game", "overwrite", "do you want to save", "save changes", "confirm save")
ACTION_BLOCK_KEYWORDS = ("quit game", "exit game", "resign", "retire")


def _visible_texts(limit: int = 80) -> list[dict]:
    try:
        res = fm_nav_run.call("panels", {"texts": True, "maxTexts": 2000}, 15.0, tries=1)
        out = []
        for p in (res.get("panels") or []):
            pid = p.get("id")
            for t in (p.get("texts") or []):
                txt = (t.get("text") or "").strip()
                if txt:
                    out.append({"name": pid, "text": txt, "path": t.get("path")})
                    if len(out) >= limit:
                        return out
        return out
    except Exception:
        return []


def _check_blocking_dialog(texts: list[dict]) -> str | None:
    for t in texts:
        low = (t.get("text") or "").lower()
        for kw in SAVE_KEYWORDS:
            if kw in low:
                return f"save_prompt: {t.get('text')!r}"
        for kw in ACTION_BLOCK_KEYWORDS:
            if kw in low:
                return f"blocked_dialog: {t.get('text')!r}"
    return None


def _extract_date_and_fixture(texts: list[dict]) -> tuple[str | None, str | None]:
    date_pat = re.compile(r"\b(\d{1,2}(?:st|nd|rd|th)?\s+[A-Z][a-z]{2,8}(?:\s+202\d)?|[A-Z][a-z]{2,8}\s+\d{1,2},?\s+202\d)\b")
    found_date = None
    found_fixture = None
    for t in texts:
        txt = (t.get("text") or "").strip()
        if not found_date:
            m = date_pat.search(txt)
            if m:
                found_date = m.group(1)
        if not found_fixture and ("Dortmund" in txt or "Borussia" in txt) and (" v " in txt.lower() or " vs " in txt.lower() or "-" in txt):
            if "Manager" not in txt:
                found_fixture = txt[:120]
    return found_date, found_fixture


def _grid_rects_snapshot() -> tuple[list[dict], dict]:
    """Read list-open and grid-read for every open composition (including nested ones)."""
    lo = fm_nav_run.call("list-open", {}, 20.0, tries=1)
    comps = []
    panel_rects = {}
    for pinfo in (lo.get("panels") or []):
        pname = pinfo.get("panel")
        if pname and pinfo.get("rect"):
            panel_rects[pname] = pinfo["rect"]
        for g in (pinfo.get("grids") or []):
            cname = g.get("composition")
            if cname and cname not in comps:
                comps.append(cname)
    grids = []
    for cname in comps:
        gr = fm_nav_run.call("grid-read", {"composition": cname}, 20.0, tries=1)
        for gg in (gr.get("matches") or gr.get("grids") or []):
            grids.append(gg)
    sig = []
    for gg in grids:
        gn = ((gg.get("composition") or {}).get("name")) or gg.get("panel") or ""
        cells = tuple((c.get("element_id"), c.get("rect")) for c in (gg.get("cells") or []))
        sig.append((gn, gg.get("rect"), cells))
    return grids, {"list_open": lo, "panel_rects": panel_rects, "sig": repr(sorted(sig))}


def wait_draw_complete_and_shoot(label: str, shots_dir: Path, stamp: str, max_wait: float = 8.0) -> dict:
    """Wait until two consecutive grid-reads give identical rects, then screenshot and verify pixel variance >= 1.5."""
    shots_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    prev_sig = None
    grids = []
    meta = {}
    while time.monotonic() - t0 < max_wait:
        grids, meta = _grid_rects_snapshot()
        if prev_sig is not None and meta["sig"] == prev_sig:
            break
        prev_sig = meta["sig"]
        time.sleep(0.4)

    shot_path = None
    stddev = 0.0
    for attempt in range(3):
        shot_name = f"{stamp}-{label}"[:115]
        sh = fm_nav_run.call("screenshot", {"file": shot_name}, 20.0, tries=1)
        if isinstance(sh, dict) and sh.get("file"):
            src = Path(sh["file"])
            # Wait briefly for end-of-frame write
            for _ in range(10):
                if src.is_file() and src.stat().st_size > 0:
                    break
                time.sleep(0.15)
            if src.is_file():
                dst = shots_dir / f"{label}.png"
                shutil.move(str(src), str(dst))
                shot_path = str(dst)
                with Image.open(dst) as im:
                    stddev = float(ImageStat.Stat(im.convert("L")).stddev[0])
                if stddev >= BLANK_STDDEV_FLOOR:
                    break
        time.sleep(0.6)

    return {
        "screenshot": shot_path,
        "stddev": round(stddev, 3),
        "blank": stddev < BLANK_STDDEV_FLOOR,
        "grids": grids,
        "panel_rects": meta.get("panel_rects") or {},
        "list_open": meta.get("list_open"),
    }


def wait_out_match_loading(call_fn=None, sleep_fn=time.sleep, clock_fn=time.monotonic, timeout=60.0, interval=5.0) -> bool:
    """On MatchLoadingScreen or empty panels, retry every 5s for up to 60s."""
    fn = call_fn or fm_nav_run.call
    t0 = clock_fn()
    while True:
        lo = fn("list-open", {}, 15.0, tries=1)
        open_panels = [p.get("panel") for p in (lo.get("panels") or []) if p.get("panel")]
        if open_panels and "MatchLoadingScreen" not in open_panels:
            return True
        if clock_fn() - t0 >= timeout:
            return False
        sleep_fn(interval)


def _extract_match_clock(panels_res: dict) -> str | None:
    clk_pat = re.compile(r"\b(\d{1,3}:\d{2}|\d{1,3}')\b")
    for p in (panels_res.get("panels") or []):
        for t in (p.get("texts") or []):
            m = clk_pat.search((t.get("text") or "").strip())
            if m:
                return m.group(1)
    return None


def wait_live_match_clock(call_fn=None, sleep_fn=time.sleep, clock_fn=time.monotonic, timeout=60.0, interval=2.0) -> tuple[bool, str | None, str | None]:
    """Wait for live match scene (206aed28) with the match clock advancing in two consecutive reads."""
    fn = call_fn or fm_nav_run.call
    t0 = clock_fn()
    first_clk = None
    while clock_fn() - t0 < timeout:
        try:
            st = fn("status", {}, 5.0, tries=1)
            scene = st.get("scene") or ""
            if scene.startswith(MATCH_SCENE_PREFIX):
                pr = fn("panels", {"texts": True, "maxTexts": 1000}, 10.0, tries=1)
                clk = _extract_match_clock(pr)
                if clk:
                    if first_clk is None:
                        first_clk = clk
                    elif clk != first_clk:
                        return True, first_clk, clk
        except Exception:
            pass
        sleep_fn(interval)
    return False, first_clk, None


def _close_view_only(call_fn=None):
    """Close/return from a view-only screen via BackButton without changing any setting."""
    fn = call_fn or fm_nav_run.call
    for btn in ("BackButton", "BackButtonWidget", "Back"):
        try:
            fn("navigate", {"id": btn, "timeoutMs": 3000}, 6.0, tries=1)
            return
        except Exception:
            pass


def _try_open_match_screen(item: dict, call_fn=None) -> tuple[bool, str, str]:
    """Try UIX3 trigger (navigate by panel id) first, then open-subtab fallback. Stop on nav-policy refusal."""
    fn = call_fn or fm_nav_run.call
    panel = item["name"]
    mid = item["m_id"]
    guid = item.get("guid") or ""

    # 1. UIX3 trigger: navigate by panel id
    try:
        fn("navigate", {"id": panel, "timeoutMs": 6000}, 15.0, tries=1)
        time.sleep(0.4)
        lo = fn("list-open", {}, 15.0, tries=1)
        open_names = {p.get("panel") for p in (lo.get("panels") or []) if p.get("panel")}
        if panel in open_names:
            return True, f"uix3:navigate({panel})", ""
        uix3_err = "not_in_open_panels"
    except Exception as exc:
        msg = f"{type(exc).__name__}: {exc}"
        if "not_allowed" in msg.lower() and "is not an exact allow-listed element name" not in msg.lower():
            return False, "policy_blocked", msg[:160]
        uix3_err = msg[:120]

    # 2. PanelID route through open-subtab (only if not policy-blocked)
    try:
        wait_out_match_loading(call_fn=fn, timeout=15.0, interval=3.0)
        res = fn(
            "open-subtab",
            {"m_id": mid, "objectUniqueID": -1, "guid": guid, "allowNone": True},
            20.0,
            tries=1,
        )
        time.sleep(0.4)
        lo = fn("list-open", {}, 15.0, tries=1)
        open_names = {p.get("panel") for p in (lo.get("panels") or []) if p.get("panel")}
        ap = (res or {}).get("activePanel") or ""
        if panel in open_names or ap == panel:
            return True, f"open-subtab({mid})", ""
        return False, "not reached", f"uix3={uix3_err}; open-subtab={ap or 'no_effect'}"
    except Exception as exc:
        return False, "not reached", f"uix3={uix3_err}; open-subtab={type(exc).__name__}: {str(exc)[:120]}"


def _collect_blank_targets() -> list[tuple[str, str, str, list[dict]]]:
    """Return [(entry_key, profile, panel_name, blank_tiles_list)] for all blank cut-outs in capture index."""
    cfg = se_config.load()
    cdir = str(CAPTURES_DIR)
    cfg = dict(cfg, captures_dir=cdir)
    eng = Engine()
    ws = eng.ws
    idx = nav._index_captures(cdir)
    panels_meta = nav.parse_all1_panels()
    targets = []
    for (ek, plower), _rec in sorted(idx.items()):
        if ek not in ("M1", "M2", "M3"):
            continue
        prof = next(k for k, v in nav.PROFILE_TO_ENTRY.items() if v[1] == ek)
        pname = next((p for p in panels_meta if p.lower() == plower), None) or plower
        scr = nav.screen_content(ws, cfg, pname, prof)
        if not scr.get("capture_date"):
            continue
        blank_tiles = [t for t in scr.get("tiles", []) if not t.get("cutout_data_url")]
        if blank_tiles:
            targets.append((ek, prof, pname, blank_tiles))
    return targets


def _resolve_recapture_contexts() -> dict:
    """Resolve real entity IDs (club=907, player, staff) via ALL1 routes before recapture."""
    ctx = {"club": 907, "player": -1, "staff": -1}
    try:
        fm_nav_run.call("navigate", {"entry": "Squad", "timeoutMs": 15000}, 20.0)
        fm_nav_run.wait_panel("SquadScreen", 8)
        time.sleep(0.4)
        fm_nav_run.call("invoke-text-link", {"panel": "SquadScreen", "element": "primary-text", "text": "Waldemar Anton", "linkId": 0}, 20.0)
        time.sleep(0.5)
        cid = fm_nav_run.call("current-ids", {}, 15.0)
        if cid.get("objectUniqueIDValid"):
            ctx["player"] = int(cid["m_currentSecondaryTabObjectUniqueID"])
    except Exception:
        pass
    try:
        fm_nav_run.call("open-subtab", {"m_id": 1204137728, "guid": "9ba550b513bf5144da547e7d87df80da", "objectUniqueID": 907, "allowNone": False}, 20.0)
        time.sleep(0.5)
        rids = fm_nav_run.call("read-ids", {"panel": "ClubAllStaffTool", "limit": 80}, 15.0, tries=1)
        for item in (rids.get("links") or []):
            ed = item.get("embeddedData") or {}
            if (ed.get("fields") or {}).get("825307424") == "FM.UI.PersonReference" and item.get("text"):
                res = fm_nav_run.call("invoke-entity-link", {"panel": "ClubAllStaffTool", "text": item["text"], "referenceType": "FM.UI.PersonReference"}, 20.0, tries=1)
                scid = res.get("currentIds") or {}
                if scid.get("objectUniqueIDValid"):
                    ctx["staff"] = int(scid["m_currentSecondaryTabObjectUniqueID"])
                    break
    except Exception:
        pass
    return ctx


def _run_recapture(out_dir: Path, stamp: str, catalog_by_name: dict, targets: list) -> dict:
    shots_dir = out_dir / "recapture"
    shots_dir.mkdir(parents=True, exist_ok=True)
    entry_to_level = {"M1": "Small", "M2": "Medium", "M3": "Large"}
    ctx_ids = _resolve_recapture_contexts()

    total_blank = sum(len(t[3]) for t in targets)
    recaptured = 0
    still_blank = 0
    details = []

    for ek in ("M1", "M2", "M3"):
        ek_targets = [t for t in targets if t[0] == ek]
        if not ek_targets:
            continue
        fm_nav_run.call("set-info-display", {"level": entry_to_level[ek]}, 20.0)
        time.sleep(0.5)
        for _ek, prof, pname, blank_tiles in ek_targets:
            meta = catalog_by_name.get(pname) or {}
            pctx = meta.get("context") or "none"
            if pname == "NonPlayerReport":
                oid = ctx_ids["staff"]
            elif pctx == "player":
                oid = ctx_ids["player"]
            elif pctx == "club":
                oid = ctx_ids["club"]
            else:
                oid = -1
            if pname in ("PortalMessagesTool", "MyCareerMyProfileCard", "MyCareerMyContractCard"):
                try:
                    fm_nav_run.call("navigate", {"entry": "Portal", "timeoutMs": 10000}, 15.0, tries=1)
                    time.sleep(0.3)
                except Exception:
                    pass

            opened = False
            err = None
            try:
                if meta.get("m_id"):
                    fm_nav_run.call(
                        "open-subtab",
                        {"m_id": meta["m_id"], "objectUniqueID": oid, "guid": meta.get("guid") or "", "allowNone": oid == -1},
                        20.0,
                        tries=1,
                    )
                else:
                    fm_nav_run.call("navigate", {"id": pname, "timeoutMs": 8000}, 15.0, tries=1)
                time.sleep(0.5)
                opened = True
            except Exception as exc:
                err = f"{type(exc).__name__}: {str(exc)[:150]}"

            cap = wait_draw_complete_and_shoot(f"recap-{ek}-{pname}", shots_dir, stamp) if opened else None
            if cap and cap["screenshot"] and not cap["blank"]:
                with Image.open(cap["screenshot"]) as im:
                    if im.size != (2560, 1440):
                        im = im.resize((2560, 1440))
                    for bt in blank_tiles:
                        x, y, w, h = bt["rect"]
                        x0, y0 = max(0, min(2559, int(round(x)))), max(0, min(1439, int(round(y))))
                        x1, y1 = max(x0 + 1, min(2560, int(round(x + w)))), max(y0 + 1, min(1440, int(round(y + h))))
                        crop = im.crop((x0, y0, x1, y1))
                        st = float(ImageStat.Stat(crop.convert("L")).stddev[0])
                        if st >= BLANK_STDDEV_FLOOR:
                            recaptured += 1
                            details.append({"entry": ek, "panel": pname, "tile": bt.get("element_id"), "status": "recaptured", "stddev": round(st, 3)})
                        else:
                            still_blank += 1
                            details.append({"entry": ek, "panel": pname, "tile": bt.get("element_id"), "status": "still_blank", "stddev": round(st, 3), "reason": "crop stddev < 1.5 after draw-complete wait"})
            else:
                reason = err or (f"capture blank (stddev={cap['stddev']})" if cap else "not opened")
                for bt in blank_tiles:
                    still_blank += 1
                    details.append({"entry": ek, "panel": pname, "tile": bt.get("element_id"), "status": "still_blank", "reason": reason})

    return {"blank_tiles": total_blank, "recaptured": recaptured, "still_blank": still_blank, "details": details}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--recapture-only", action="store_true", help="Skip match and run blank-tile recapture only.")
    ap.add_argument("--match-only", action="store_true", help="Skip blank-tile recapture and run match capture only.")
    args = ap.parse_args()

    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    out_dir = OUT_ROOT / stamp
    shots_dir = out_dir / "screenshots"
    shots_dir.mkdir(parents=True, exist_ok=True)

    catalog = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    catalog_by_name = {x["name"]: x for x in catalog if x.get("name")}
    match_catalog = sorted([x for x in catalog if not x.get("skip") and x.get("context") == "match"], key=lambda r: r["name"])
    blank_targets = [] if args.match_only else _collect_blank_targets()

    clean_sha = all1_sweep.sha256_file(CLEAN_DORTMUND)
    fm_safety.cfg_guard()
    inv_pre = all1_sweep.run_inventory(out_dir / "inventory-pre.json", "match1-capture-pre")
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

    result = {
        "stamp": stamp,
        "match_reached": False,
        "in_game_date": None,
        "fixture": None,
        "days_advanced": 0,
        "stopped_reason": None,
        "steps": [],
        "prompts": [],
        "phases": {},
        "screens": {},
        "profiles": {"Small": 0, "Medium": 0, "Large": 0, "set_info_display_in_match": None},
        "recapture": None,
        "stage_shots": {},
        "postflight": {},
    }

    try:
        proc, status, _, _, ready = fm_nav_run.launch()
        result["launch_status"] = status
        sh_menu = wait_draw_complete_and_shoot("01-main-menu", shots_dir, stamp)
        result["stage_shots"]["main_menu"] = sh_menu["screenshot"]

        fm_nav_run.load_career(
            target_text="SQUAD",
            save_name="Manager - Borussia Dortmund",
            stage_shot_fn=lambda lbl: result["stage_shots"].__setitem__(lbl, wait_draw_complete_and_shoot(f"02-{lbl}", shots_dir, stamp)["screenshot"]),
        )
        sh_career = wait_draw_complete_and_shoot("03-career-settled", shots_dir, stamp)
        result["stage_shots"]["career_settled"] = sh_career["screenshot"]

        if not args.recapture_only:
            fm_nav_run.call("set-info-display", {"level": "Small"}, 20.0)
            time.sleep(0.5)
            init_texts = _visible_texts(50)
            init_date, _ = _extract_date_and_fixture(init_texts)
            result["in_game_date"] = init_date

            # Advance with in-game Continue to the match (stop if > 14 days or blocker)
            seen_dates = set()
            if init_date:
                seen_dates.add(init_date)
            for step_idx in range(1, 45):
                disp = fm_nav_run.call("get-display", {}, 15.0)
                scene = disp.get("scene") or ""
                lo = fm_nav_run.call("list-open", {}, 15.0)
                open_panels = [p.get("panel") for p in (lo.get("panels") or []) if p.get("panel")]
                vis = _visible_texts(40)
                cur_d, cur_fix = _extract_date_and_fixture(vis)
                if cur_d:
                    seen_dates.add(cur_d)
                if cur_fix and not result["fixture"]:
                    result["fixture"] = cur_fix
                if len(seen_dates) > 15:
                    result["stopped_reason"] = "next_match_over_14_days_away"
                    break

                if scene.startswith(MATCH_SCENE_PREFIX):
                    result["match_reached"] = True
                    result["in_game_date"] = cur_d or result["in_game_date"]
                    break
                if "FullScreenTeamSelection" in open_panels and "pre_match" not in result["phases"]:
                    result["phases"]["pre_match"] = wait_draw_complete_and_shoot("phase-pre-match", shots_dir, stamp)

                if "MatchLoadingScreen" in open_panels or not open_panels:
                    time.sleep(3.0)
                    continue
                blocker = _check_blocking_dialog(vis)
                if blocker:
                    result["stopped_reason"] = blocker
                    break
                nav_res = fm_nav_run.call("match-continue", {}, 15.0, tries=1)
                result["steps"].append({
                    "step": step_idx,
                    "scene": scene,
                    "open_panels": open_panels,
                    "clicked": nav_res.get("clicked"),
                    "panel": nav_res.get("panel"),
                    "label": nav_res.get("label"),
                })
                if "SquadNumbersTool" in open_panels and not any(p.get("prompt") == "SquadNumbersTool" for p in result["prompts"]):
                    sh_p = wait_draw_complete_and_shoot("prompt-SquadNumbersTool", shots_dir, stamp)
                    result["prompts"].append({
                        "prompt": "SquadNumbersTool",
                        "button": nav_res.get("label"),
                        "screenshot": sh_p["screenshot"],
                    })
                if not nav_res.get("clicked"):
                    result["stopped_reason"] = f"step {step_idx} no_safe_advance_button"
                    break
                time.sleep(2.5)

            result["days_advanced"] = max(0, len(seen_dates) - 1)

            if result["match_reached"]:
                # Wait out MatchLoadingScreen (every 5s up to 60s), then wait for live match clock
                wait_out_match_loading(timeout=60.0, interval=5.0)
                clk_ok, c1, c2 = wait_live_match_clock(timeout=20.0, interval=2.0)
                if not clk_ok:
                    # Kick off from pre-kickoff (e.g. 15:30) into live play
                    try:
                        fm_nav_run.call("match-continue", {}, 15.0, tries=1)
                    except Exception:
                        pass
                    clk_ok, c1, c2 = wait_live_match_clock(timeout=60.0, interval=2.0)
                result["live_clock"] = {"ok": clk_ok, "c1": c1, "c2": c2}
                for _p_try in range(3):
                    try:
                        pr = fm_nav_run.call("match-pause", {}, 15.0, tries=1)
                        if pr.get("found"):
                            break
                    except Exception:
                        time.sleep(2.0)
                if "pre_match" not in result["phases"]:
                    result["phases"]["pre_match"] = wait_draw_complete_and_shoot("phase-pre-match", shots_dir, stamp)
                result["phases"]["live_play"] = wait_draw_complete_and_shoot("phase-live-play", shots_dir, stamp)

                # Sweep all 23 screens at Small during live_play (view-only: open, capture, close with Back)
                for item in match_catalog:
                    pname = item["name"]
                    opened, trig, reason = _try_open_match_screen(item)
                    if opened:
                        cap = wait_draw_complete_and_shoot(f"match-Small-{pname}", shots_dir, stamp)
                        result["screens"][pname] = {
                            "reached": True,
                            "trigger": trig,
                            "phase": "live_play",
                            "panel_rect": cap["panel_rects"].get(pname),
                            "grids": cap["grids"],
                            "screenshot": cap["screenshot"],
                        }
                        result["profiles"]["Small"] += 1
                        if trig.startswith("uix3:"):
                            _close_view_only()
                    else:
                        result["screens"][pname] = {"reached": False, "trigger": trig, "reason": reason}

                # Advance through half_time, second_half, full_time, post_match and retry unreached screens
                for ph in ("half_time", "second_half", "full_time", "post_match"):
                    try:
                        fm_nav_run.call("match-continue", {}, 15.0, tries=1)
                        time.sleep(3.0)
                        result["phases"][ph] = wait_draw_complete_and_shoot(f"phase-{ph}", shots_dir, stamp)
                        if ph in ("half_time", "post_match"):
                            for item in match_catalog:
                                pname = item["name"]
                                if result["screens"][pname]["reached"]:
                                    continue
                                opened, trig, reason = _try_open_match_screen(item)
                                if opened:
                                    cap = wait_draw_complete_and_shoot(f"match-Small-{pname}", shots_dir, stamp)
                                    result["screens"][pname] = {
                                        "reached": True,
                                        "trigger": trig,
                                        "phase": ph,
                                        "panel_rect": cap["panel_rects"].get(pname),
                                        "grids": cap["grids"],
                                        "screenshot": cap["screenshot"],
                                    }
                                    result["profiles"]["Small"] += 1
                    except Exception as exc:
                        result["phases"][ph] = {"error": str(exc)[:150]}

                # Test set-info-display Medium & Large during match
                works_in_match = True
                for prof_name in ("Medium", "Large"):
                    try:
                        fm_nav_run.call("set-info-display", {"level": prof_name}, 20.0)
                        time.sleep(0.5)
                        disp = fm_nav_run.call("get-display", {}, 15.0)
                        sel = (disp.get("adaptiveLayouts") or {}).get("selectedScalingLevelMatch")
                        if sel is None:
                            works_in_match = False
                            break
                        for pname, srec in list(result["screens"].items()):
                            if srec.get("reached"):
                                opened, _tr, _rs = _try_open_match_screen(catalog_by_name[pname])
                                if opened:
                                    wait_draw_complete_and_shoot(f"match-{prof_name}-{pname}", shots_dir, stamp)
                                    result["profiles"][prof_name] += 1
                    except Exception:
                        works_in_match = False
                        break
                result["profiles"]["set_info_display_in_match"] = works_in_match

        # Step 5: blank-tile recapture (skipped when --match-only)
        if not args.match_only:
            try:
                result["recapture"] = _run_recapture(out_dir, stamp, catalog_by_name, blank_targets)
            except Exception as exc:
                result["recapture"] = {"error": f"{type(exc).__name__}: {exc}"}
        fm_nav_run.call("set-info-display", {"level": "Small"}, 15.0)
    finally:
        clean, secs, leftover, stage, _ = fm_nav_run.quit_cleanly()
        result["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage,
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
        inv_post = all1_sweep.run_inventory(out_dir / "inventory-post.json", "match1-capture-post")
        inv_diffs = all1_sweep.inventory_diff(inv_pre, inv_post)
        cgc_after = all1_sweep.dir_hashes(CGC_DIR)
        cfg_ok = True
        try:
            fm_safety.cfg_guard()
        except SystemExit:
            cfg_ok = False

        result["postflight"] = {
            "dort_ok": dort_ok,
            "other_changed": other_changed,
            "moved_autosaves": moved,
            "cfg_ok": cfg_ok,
            "inv_diffs": inv_diffs,
            "aa_files": inv_post.get("aa_files"),
            "cgc_ok": cgc_after == cgc_pre,
            "prefs_restore": prefs_restore,
            "views_restore": views_restore,
        }
        (out_dir / "match1-results.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
        print(f"MATCH1 CAPTURE DONE: reached={result['match_reached']} screens={result['profiles']['Small']}/23 recapture={result['recapture']} cfg={cfg_ok} cgc={cgc_after == cgc_pre}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
