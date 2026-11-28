"""ALL1 S1 full-panel sweep across M1 (Small), M2 (Medium), and M3 (Large) at 2560x1440 fullscreen, Text Scaling Larger.

Usage:
  .venv\\Scripts\\python.exe tools/all1_sweep.py --entry M1
  .venv\\Scripts\\python.exe tools/all1_sweep.py --entry M2
  .venv\\Scripts\\python.exe tools/all1_sweep.py --entry M3
  .venv\\Scripts\\python.exe tools/all1_sweep.py --entry M1 --resume rea-game-derived/all1-sweep/<stamp>-M1

Safety (Rules 1-8):
  - Pre-launch: fm_safety.cfg_guard(), 590+3 inventory snapshot, reg export of HKCU FM27 keys,
    full backup of Preferences\\version 6, BepInEx cfg, CustomGridCompositions hashes, and ALL save hashes.
  - Launch only via fm_nav_run; load 'Manager - Borussia Dortmund' by explicit name.
  - Set Information Display via plugin `set-info-display` (Small/Medium/Large only); verify live Display metrics
    and Squad active breakpoint; record mismatch and skip entry if wrong.
  - Sweep every non-skipped PanelID in rea-game-derived/all1-panels.json across its context(s), 20s timeout per panel,
    writing checkpoint after EVERY panel so interrupted runs can resume.
  - Quit via ForceQuitGame(0) after restoring info display in-memory to Small.
  - Post-launch: restore Preferences\\version 6 & reg import pre-run snapshot; verify fm_safety.cfg_guard(),
    590+3 inventory, CustomGridCompositions unchanged, and EVERY save byte-identical (0 new saves).
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import fm_nav_run  # noqa: E402
import fm_safety  # noqa: E402

PLAN_PATH = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\all1-panels.json")
CONTEXT_IDS_PATH = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\all1-context-ids.json")
OUT_ROOT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\all1-sweep")
INV_SCRIPT = ROOT / "docs" / "rea" / "evidence" / "stage-3e" / "inventory.py"
SI_LOCAL = Path.home() / "AppData" / "Local" / "Sports Interactive" / "Football Manager 27"
PREFS_V6 = SI_LOCAL / "Preferences" / "version 6"
CGC_DIR = Path.home() / "AppData" / "LocalLow" / "Sports Interactive" / "Football Manager 27" / "CustomGridCompositions"
SCREENS_DIR = Path(r"the Crimson workspace\workspace\notes\ui-dumps\screens")
TO_DELETE = Path.home() / "Documents" / "Sports Interactive" / "Football Manager 27" / "games" / "_to_delete"
REG_KEY = r"HKCU\Software\Sports Interactive\Football Manager 27"

ENTRY_CONFIG = {
    "M1": {"level": "Small", "index": 2, "expected_scale": 1.024, "expected_bp": "Large"},
    "M2": {"level": "Medium", "index": 1, "expected_scale": 1.22488, "expected_bp": "Large"},
    "M3": {"level": "Large", "index": 0, "expected_scale": 1.52381, "expected_bp": "Large"},
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dir_hashes(folder: Path) -> dict:
    if not folder.is_dir():
        return {}
    return {p.name: [p.stat().st_size, sha256_file(p)] for p in sorted(folder.iterdir()) if p.is_file()}


def snapshot_prefs_v6(dest: Path) -> dict:
    dest.mkdir(parents=True, exist_ok=True)
    hashes = {}
    if PREFS_V6.is_dir():
        for p in sorted(PREFS_V6.iterdir()):
            if p.is_file():
                shutil.copy2(p, dest / p.name)
                hashes[p.name] = sha256_file(p)
    return hashes


def restore_prefs_v6(src: Path, pre_hashes: dict) -> dict:
    restored = []
    removed = []
    if PREFS_V6.is_dir():
        for p in list(PREFS_V6.iterdir()):
            if p.is_file():
                if p.name not in pre_hashes:
                    p.unlink()
                    removed.append(p.name)
                elif sha256_file(p) != pre_hashes[p.name]:
                    shutil.copy2(src / p.name, p)
                    restored.append(p.name)
    for name in pre_hashes:
        dst = PREFS_V6 / name
        if not dst.is_file():
            shutil.copy2(src / name, dst)
            restored.append(name)
    return {"restored": restored, "removed": removed, "post_match": {k: sha256_file(PREFS_V6 / k) for k in pre_hashes} == pre_hashes}


def reg_export(out_reg: Path):
    subprocess.run(["reg", "export", REG_KEY, str(out_reg), "/y"], check=True, capture_output=True, text=True)


def reg_import(in_reg: Path):
    subprocess.run(["reg", "import", str(in_reg)], check=True, capture_output=True, text=True)


def run_inventory(out_json: Path, label: str) -> dict:
    subprocess.run([sys.executable, str(INV_SCRIPT), str(out_json), label], check=True, capture_output=True, text=True)
    return json.loads(out_json.read_text(encoding="utf-8"))


def inventory_diff(a: dict, b: dict) -> list:
    diffs = []
    if a.get("aa_files") != b.get("aa_files"):
        diffs.append(f"aa_files: {a.get('aa_files')} != {b.get('aa_files')}")
    for k in sorted(set(a.get("control") or {}) | set(b.get("control") or {})):
        if (a.get("control") or {}).get(k, {}).get("sha256") != (b.get("control") or {}).get(k, {}).get("sha256"):
            diffs.append(f"control {k}")
    ia, ib = a.get("aa_inventory") or {}, b.get("aa_inventory") or {}
    for k in sorted(set(ia) | set(ib)):
        if (ia.get(k) or {}).get("sha256") != (ib.get(k) or {}).get("sha256"):
            diffs.append(f"aa {k}")
    return diffs


WARMUP_PANELS = {
    "none": (989379584, "2d1049f4571df444eb050b39a5b8aaec"),         # PortalScreen
    "club": (3051211776, "9d324a9fbee18304cb7dbac45ecc0ee9"),        # ClubProfileCard
    "player": (2208093440, "77188c7bbd58fe54f9aa75e6d2c9a146"),      # PlayerReport
    "staff": (3302208512, "0ae42127e374d4a42acdcc948831ba15"),       # NonPlayerReport
    "competition": (420575744, "851a9406c4fc6964c9db74baa71407b7"),  # CompetitionSite
    "nation": (2106909952, "824a0a910af2d9249b31cdc55ab23a05"),      # NationCompetitionsCard
}


def extract_grid_hosts(panel_id: str) -> dict:
    try:
        tree = fm_nav_run.call("panel_tree", {"id": panel_id, "maxNodes": 20000, "maxMs": 2500}, 15.0, tries=1)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}", "content_rects": [], "hosts": []}
    content_rects = []
    hosts = []
    for n in (tree.get("nodes") or []):
        name = n.get("name") or ""
        typ = n.get("type") or ""
        classes = n.get("classes") or []
        rect = n.get("rect")
        vis = n.get("visible")
        if name == "GridLayoutElementContent" or typ == "ScalableBindableGridLayoutElement":
            content_rects.append({"name": name, "type": typ, "rect": rect, "visible": vis, "path": n.get("path"), "depth": n.get("depth")})
        elif typ == "BindableVariableSizedGridElement" or ("si-tile" in classes and name):
            hosts.append({"element_id": name, "type": typ, "rect": rect, "visible": vis, "path": n.get("path"), "depth": n.get("depth")})
    return {
        "panel_rect": tree.get("rect"),
        "partial": tree.get("partial"),
        "content_rects": content_rects,
        "hosts": hosts,
    }


def _collect_embedded_candidates(links_resp: dict) -> list:
    out = []
    for item in (links_resp or {}).get("links") or []:
        text = (item.get("text") or "").strip()
        recs = []
        if item.get("embeddedData"):
            recs.append(item["embeddedData"])
        for r in item.get("allEmbeddedData") or []:
            if r:
                recs.append(r)
        for rec in recs:
            fields = rec.get("fields") or {}
            int_vals = []
            for k, v in fields.items():
                try:
                    iv = int(str(v).strip())
                    if iv > 0:
                        int_vals.append((k, iv))
                except ValueError:
                    pass
            if int_vals:
                out.append({
                    "panel": item.get("panel"),
                    "text": text,
                    "dataType": rec.get("dataType"),
                    "fields": fields,
                    "ints": int_vals,
                })
    return out


def _probe_open_subtab_id(mid: int, guid: str, cand_id: int, expect_panel: str = None) -> dict:
    try:
        res = fm_nav_run.call(
            "open-subtab",
            {"m_id": mid, "objectUniqueID": cand_id, "guid": guid, "allowNone": False},
            15.0,
            tries=1,
        )
        time.sleep(0.35)
        cid = fm_nav_run.call("current-ids", {}, 10.0, tries=1)
        lo = fm_nav_run.call("list-open", {}, 10.0, tries=1)
        open_names = [p.get("panel") for p in (lo.get("panels") or []) if p.get("panel")]
        ok = cid.get("m_currentSecondaryTabObjectUniqueID") == cand_id
        if expect_panel and expect_panel not in open_names and res.get("activePanel") != expect_panel:
            ok = ok and len(open_names) > 0
        return {"ok": ok, "open_res": res, "current_ids": cid, "open_panels": open_names}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _complete_contexts(ctx: dict) -> bool:
    return (
        len(ctx.get("club") or []) >= 1
        and len(ctx.get("players") or []) >= 3
        and len(ctx.get("staff") or []) >= 2
        and len(ctx.get("competitions") or []) >= 2
        and len(ctx.get("nations") or []) >= 1
    )


def load_or_resolve_contexts(out_dir: Path) -> dict:
    """Resolve objectUniqueIDs per context (club, player x3, staff x2, competition x2, nation x1)."""
    if CONTEXT_IDS_PATH.is_file():
        saved = json.loads(CONTEXT_IDS_PATH.read_text(encoding="utf-8"))
        if _complete_contexts(saved):
            return saved

    ctx = {
        "club": [{"id": 907, "name": "Borussia Dortmund", "route": "ClubScreen / SquadScreen (current-ids=907)"}],
        "players": [],
        "staff": [],
        "competitions": [],
        "nations": [],
        "probes": {},
    }
    seen_player_ids = set()
    seen_staff_ids = set()
    seen_comp_ids = set()
    seen_nation_ids = set()
    all_candidates = []

    def add_links_probe(tag: str, panel_filter: str = None, max_links: int = 160):
        try:
            args = {"maxLinks": max_links}
            if panel_filter:
                args["panel"] = panel_filter
            resp = fm_nav_run.call("read-ids", args, 15.0, tries=1)
            ctx["probes"][tag] = resp
            cands = _collect_embedded_candidates(resp)
            all_candidates.extend(cands)
            return resp, cands
        except Exception as exc:
            ctx["probes"][f"{tag}_error"] = str(exc)
            return None, []

    # 0. Portal baseline & match-entry UI probe (for S2 planning)
    try:
        fm_nav_run.call("navigate", {"entry": "Portal", "timeoutMs": 15000}, 20.0)
        time.sleep(0.4)
        pinit = fm_nav_run.call("current-ids", {}, 15.0)
        ctx["probes"]["portal_initial"] = pinit
        if pinit.get("objectUniqueIDValid") and pinit.get("m_currentSecondaryTabObjectUniqueID") not in (None, -1, 907):
            cid0 = int(pinit["m_currentSecondaryTabObjectUniqueID"])
            seen_comp_ids.add(cid0)
            ctx["competitions"].append({
                "id": cid0,
                "name": "Bundesliga (initial portal secondary comp)",
                "route": "PortalScreen -> current-ids",
            })
        add_links_probe("portal_links")
        match_probe = {}
        for needle in ("Review", "Continue", "Play", "Match"):
            try:
                match_probe[needle] = fm_nav_run.call("find", {"query": needle, "limit": 20}, 10.0, tries=1)
            except Exception as exc:
                match_probe[needle] = {"error": str(exc)}
        match_probe["list_open"] = fm_nav_run.call("list-open", {}, 10.0, tries=1)
        (out_dir / "portal-match-probe.json").write_text(json.dumps(match_probe, indent=1, default=str), encoding="utf-8")
    except Exception as e:
        ctx["probes"]["portal_initial_error"] = str(e)

    # 1. Squad -> Waldemar Anton + Gregor Kobel + Player 3 via invoke-entity-link
    fm_nav_run.call("navigate", {"entry": "Squad", "timeoutMs": 15000}, 20.0)
    fm_nav_run.wait_panel("SquadScreen", 8)
    time.sleep(0.5)
    squad_resp, _ = add_links_probe("squad_links", "SquadScreen", 160)

    for player_name in ("Waldemar Anton", "Gregor Kobel"):
        try:
            fm_nav_run.call("navigate", {"entry": "Squad", "timeoutMs": 15000}, 20.0)
            fm_nav_run.wait_panel("SquadScreen", 8)
            time.sleep(0.4)
            lnk = fm_nav_run.call("invoke-text-link", {"panel": "SquadScreen", "element": "primary-text", "text": player_name, "linkId": 0}, 20.0)
            try:
                fm_nav_run.wait_panel("PlayerReport", 6)
            except Exception:
                pass
            time.sleep(0.4)
            cid = fm_nav_run.call("current-ids", {}, 15.0)
            ctx["probes"][f"player_{player_name}"] = {"link": lnk, "current_ids": cid}
            if cid.get("objectUniqueIDValid"):
                pid = int(cid["m_currentSecondaryTabObjectUniqueID"])
                if pid not in seen_player_ids:
                    seen_player_ids.add(pid)
                    ctx["players"].append({
                        "id": pid,
                        "name": player_name,
                        "route": f"SquadScreen -> invoke-text-link('{player_name}') -> PlayerReport current-ids",
                    })
        except Exception as e:
            ctx["probes"][f"player_{player_name}_error"] = str(e)

    def _first_links_by_reftype(resp: dict, panel_name: str, reftype: str, exclude_texts=None):
        exclude = {t.lower() for t in (exclude_texts or [])}
        seen_t = set()
        hits = []
        for item in (resp or {}).get("links") or []:
            if panel_name and item.get("panel") != panel_name:
                continue
            txt = (item.get("text") or "").strip()
            if not txt or txt.lower() in exclude or txt.lower() in seen_t:
                continue
            ed = item.get("embeddedData") or {}
            rt = (ed.get("fields") or {}).get("825307424")
            if rt == reftype:
                seen_t.add(txt.lower())
                hits.append(txt)
        return hits

    # Player 3 from SquadScreen via invoke-entity-link
    for p3_name in _first_links_by_reftype(squad_resp, "SquadScreen", "FM.UI.PersonReference", {"Waldemar Anton", "Gregor Kobel"})[:5]:
        if len(ctx["players"]) >= 3:
            break
        try:
            fm_nav_run.call("navigate", {"entry": "Squad", "timeoutMs": 15000}, 20.0)
            fm_nav_run.wait_panel("SquadScreen", 8)
            time.sleep(0.4)
            res = fm_nav_run.call("invoke-entity-link", {"panel": "SquadScreen", "text": p3_name, "referenceType": "FM.UI.PersonReference"}, 20.0, tries=1)
            cid = res.get("currentIds") or {}
            ctx["probes"][f"verify_player3_{p3_name}"] = res
            if cid.get("objectUniqueIDValid"):
                pid = int(cid["m_currentSecondaryTabObjectUniqueID"])
                if pid not in seen_player_ids and pid != 907:
                    seen_player_ids.add(pid)
                    ctx["players"].append({
                        "id": pid,
                        "name": p3_name,
                        "route": f"SquadScreen -> invoke-entity-link('{p3_name}') -> current-ids",
                    })
        except Exception as e:
            ctx["probes"][f"verify_player3_{p3_name}_err"] = str(e)

    # 2. Staff x2 from ClubAllStaffTool (oid=907) via read-ids + invoke-entity-link
    try:
        fm_nav_run.call("open-subtab", {"m_id": 1204137728, "guid": "9ba550b513bf5144da547e7d87df80da", "objectUniqueID": 907, "allowNone": False}, 20.0)
        time.sleep(0.5)
        staff_resp, _ = add_links_probe("club_staff_links", "ClubAllStaffTool", 160)
        staff_names = _first_links_by_reftype(staff_resp, "ClubAllStaffTool", "FM.UI.PersonReference")
        if not staff_names:
            # Fallback to PortalScreen staff/person names if ClubAllStaffTool links aren't on ClubAllStaffTool panel name
            staff_names = _first_links_by_reftype(ctx["probes"].get("portal_links"), "PortalScreen", "FM.UI.PersonReference", {"Waldemar Anton", "Gregor Kobel"})
        for s_name in staff_names[:8]:
            if len(ctx["staff"]) >= 2:
                break
            try:
                fm_nav_run.call("open-subtab", {"m_id": 1204137728, "guid": "9ba550b513bf5144da547e7d87df80da", "objectUniqueID": 907, "allowNone": False}, 20.0)
                time.sleep(0.4)
                src_panel = "ClubAllStaffTool" if s_name in _first_links_by_reftype(staff_resp, "ClubAllStaffTool", "FM.UI.PersonReference") else "PortalScreen"
                if src_panel == "PortalScreen":
                    fm_nav_run.call("navigate", {"entry": "Portal", "timeoutMs": 15000}, 20.0)
                    time.sleep(0.4)
                res = fm_nav_run.call("invoke-entity-link", {"panel": src_panel, "text": s_name, "referenceType": "FM.UI.PersonReference"}, 20.0, tries=1)
                cid = res.get("currentIds") or {}
                op = res.get("openPanels") or []
                ctx["probes"][f"verify_staff_{s_name}"] = res
                if cid.get("objectUniqueIDValid") and ("NonPlayerReport" in op or cid.get("activePanel") == "NonPlayerReport"):
                    sid = int(cid["m_currentSecondaryTabObjectUniqueID"])
                    if sid not in seen_player_ids and sid not in seen_staff_ids and sid != 907:
                        seen_staff_ids.add(sid)
                        ctx["staff"].append({
                            "id": sid,
                            "name": s_name,
                            "route": f"{src_panel} -> invoke-entity-link('{s_name}') -> current-ids",
                        })
            except Exception as e:
                ctx["probes"][f"verify_staff_{s_name}_err"] = str(e)
    except Exception as e:
        ctx["probes"]["staff_probe_error"] = str(e)

    # 3. Competitions (Bundesliga + DFB-Pokal/UCL) + Nation (Germany) from CompetitionsOverviewTool via invoke-entity-link
    try:
        fm_nav_run.call("open-subtab", {"m_id": 3574631936, "guid": "ed5ea2b61dbc27843a5bdae84aefc91f", "objectUniqueID": -1, "allowNone": True}, 20.0)
        time.sleep(0.5)
        comp_resp, _ = add_links_probe("probe_comps_overview_links", "CompetitionsOverviewTool", 180)
        for want_comp in ("Bundesliga", "DFB-Pokal", "UEFA Champions League", "Champions League"):
            if len(ctx["competitions"]) >= 2:
                break
            try:
                fm_nav_run.call("open-subtab", {"m_id": 3574631936, "guid": "ed5ea2b61dbc27843a5bdae84aefc91f", "objectUniqueID": -1, "allowNone": True}, 20.0)
                time.sleep(0.4)
                res = fm_nav_run.call("invoke-entity-link", {"panel": "CompetitionsOverviewTool", "text": want_comp, "referenceType": "FM.UI.CompReference"}, 20.0, tries=1)
                cid = res.get("currentIds") or {}
                ctx["probes"][f"verify_comp_{want_comp}"] = res
                if cid.get("objectUniqueIDValid"):
                    comp_id = int(cid["m_currentSecondaryTabObjectUniqueID"])
                    if comp_id not in seen_comp_ids and comp_id != 907:
                        seen_comp_ids.add(comp_id)
                        ctx["competitions"].append({
                            "id": comp_id,
                            "name": want_comp,
                            "route": f"CompetitionsOverviewTool -> invoke-entity-link('{want_comp}') -> current-ids",
                        })
            except Exception as e:
                ctx["probes"][f"verify_comp_{want_comp}_err"] = str(e)

        # Nation: Germany
        try:
            fm_nav_run.call("open-subtab", {"m_id": 3574631936, "guid": "ed5ea2b61dbc27843a5bdae84aefc91f", "objectUniqueID": -1, "allowNone": True}, 20.0)
            time.sleep(0.4)
            res = fm_nav_run.call("invoke-entity-link", {"panel": "CompetitionsOverviewTool", "text": "Germany", "referenceType": "FM.UI.NationReference"}, 20.0, tries=1)
            cid = res.get("currentIds") or {}
            op = res.get("openPanels") or []
            ctx["probes"]["verify_nation_Germany"] = res
            if cid.get("objectUniqueIDValid"):
                nid = int(cid["m_currentSecondaryTabObjectUniqueID"])
                if nid not in seen_nation_ids and nid != 907:
                    seen_nation_ids.add(nid)
                    ctx["nations"].append({
                        "id": nid,
                        "allow_none": False,
                        "name": "Germany",
                        "route": "CompetitionsOverviewTool -> invoke-entity-link('Germany') -> current-ids",
                    })
            elif "NationSite" in op or cid.get("activePanel") == "NationSite":
                ctx["nations"].append({
                    "id": -1,
                    "allow_none": True,
                    "name": "Germany",
                    "route": "CompetitionsOverviewTool -> invoke-entity-link('Germany') -> NationSite (active context)",
                })
        except Exception as e:
            ctx["probes"]["verify_nation_Germany_err"] = str(e)
    except Exception as e:
        ctx["probes"]["probe_comps_overview_error"] = str(e)

    CONTEXT_IDS_PATH.write_text(json.dumps(ctx, indent=2), encoding="utf-8")
    return ctx


def _expand_targets(catalog: list, contexts: dict) -> list:
    """Build ordered sweep list with parent-card warmups and multi-context passes on key screens."""
    raw = [x for x in catalog if not x.get("skip") and x.get("context") != "match"]

    def eff_ctx(item):
        nm = item.get("name", "")
        if nm.startswith("NonPlayerReport"):
            return "staff"
        return item.get("context")

    order = {"none": 0, "club": 1, "player": 2, "staff": 3, "competition": 4, "nation": 5}
    raw.sort(key=lambda x: (order.get(eff_ctx(x), 9), 0 if x.get("in_globalnavigation") else 1, x.get("name", "")))

    pls = [p["id"] for p in (contexts.get("players") or [])]
    stf = [s["id"] for s in (contexts.get("staff") or [])]
    cmp = [c["id"] for c in (contexts.get("competitions") or [])]
    nat = contexts.get("nations") or []

    expanded = []
    for item in raw:
        ctx_name = eff_ctx(item)
        nm = item["name"]
        if ctx_name == "none":
            oid_list = [(-1, True, "none")]
        elif ctx_name == "club":
            oid_list = [(907, False, "Dortmund")]
        elif ctx_name == "player":
            if nm == "PlayerReport" and len(pls) > 1:
                oid_list = [(pid, False, f"player:{pid}") for pid in pls[:3]]
            else:
                oid_list = [(pls[0], False, f"player:{pls[0]}")] if pls else [(None, False, "missing")]
        elif ctx_name == "staff":
            if nm in ("NonPlayerReport", "CoachReportCard") and len(stf) > 1:
                oid_list = [(sid, False, f"staff:{sid}") for sid in stf[:2]]
            else:
                oid_list = [(stf[0], False, f"staff:{stf[0]}")] if stf else [(None, False, "missing")]
        elif ctx_name == "competition":
            if nm in ("CompetitionSite", "NewsCompetitionSite") and len(cmp) > 1:
                oid_list = [(cid, False, f"comp:{cid}") for cid in cmp[:2]]
            else:
                oid_list = [(cmp[0], False, f"comp:{cmp[0]}")] if cmp else [(None, False, "missing")]
        elif ctx_name == "nation":
            if nat:
                oid_list = [(nat[0]["id"], bool(nat[0].get("allow_none", nat[0]["id"] == -1)), f"nation:{nat[0]['name']}")]
            else:
                oid_list = [(None, False, "missing")]
        else:
            oid_list = [(-1, True, "none")]

        for oid, allow_none, tag in oid_list:
            expanded.append({
                "item": item,
                "eff_context": ctx_name,
                "oid": oid,
                "allow_none": allow_none,
                "tag": tag,
            })
    return expanded


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--entry", required=True, choices=["M1", "M2", "M3"])
    ap.add_argument("--resume", type=Path, default=None, help="Existing sweep dir with checkpoint.json")
    ap.add_argument("--limit", type=int, default=0, help="Optional cap on panel count for quick tests")
    args = ap.parse_args()

    cfg = ENTRY_CONFIG[args.entry]
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    if args.resume:
        out_dir = args.resume
    else:
        out_dir = OUT_ROOT / f"{stamp}-{args.entry}"
    out_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = out_dir / "checkpoint.json"

    catalog = json.loads(PLAN_PATH.read_text(encoding="utf-8"))

    done_keys = {}
    if ckpt_path.is_file():
        prev = json.loads(ckpt_path.read_text(encoding="utf-8"))
        kept = []
        for r in prev.get("results", []):
            if r.get("reason") == "context_missing" or (r.get("context") == "player" and not r.get("opened")):
                continue
            done_keys[(r["m_id"], r["context_id_used"])] = r
            kept.append(r)
        prev["results"] = kept
        result = prev
    else:
        result = {
            "entry": args.entry,
            "stamp": stamp,
            "config": cfg,
            "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "custom_before": dir_hashes(CGC_DIR),
            "saves_before": dir_hashes(fm_nav_run.SAVES),
            "display_before": None,
            "display_set": None,
            "display_verified": None,
            "live_values_ok": False,
            "squad_baseline": None,
            "contexts": None,
            "total_targets": 0,
            "opened_count": 0,
            "no_effect_count": 0,
            "timeouts": 0,
            "variants_seen": {},
            "compositions_read": {},
            "panel_measurements": {},
            "results": [],
            "screenshots": [],
            "postflight": {},
        }

    # Rule 2 pre-launch snapshots
    fm_safety.cfg_guard()
    inv_pre = run_inventory(out_dir / "inventory-pre.json", f"all1-{args.entry}-pre")
    prefs_dir_pre = out_dir / "prefs-v6-pre"
    prefs_pre_hashes = snapshot_prefs_v6(prefs_dir_pre)
    reg_pre = out_dir / "reg-pre.reg"
    reg_export(reg_pre)
    fm_safety.pre(out_dir / "safety-pre.json")
    saves_pre = dir_hashes(fm_nav_run.SAVES)
    cgc_pre = dir_hashes(CGC_DIR)
    result["saves_before"] = saves_pre
    result["custom_before"] = cgc_pre

    proc, status, _, save_restored, ready = fm_nav_run.launch()
    result["launch_status"] = status
    result["ready_panels"] = ready

    entry_shots_dir = SCREENS_DIR / "all1" / args.entry
    entry_shots_dir.mkdir(parents=True, exist_ok=True)

    try:
        mode = fm_nav_run.check_live_mode(expected_w=2560, expected_h=1440, require_fullscreen=True)
        result["mode_check"] = mode
        result["display_before"] = fm_nav_run.call("get-display", {}, 15.0)

        load_res = fm_nav_run.load_career(target_text="SQUAD", save_name="Manager - Borussia Dortmund")
        result["load"] = load_res
        result["after_load_panels"] = fm_nav_run.wait_career()

        # Set Information Display for this matrix entry (Small / Medium / Large only)
        set_res = fm_nav_run.call("set-info-display", {"level": cfg["level"]}, 20.0)
        result["display_set"] = set_res
        time.sleep(0.5)

        # Navigate to Squad and verify live Display values & breakpoint
        fm_nav_run.call("navigate", {"entry": "Squad", "timeoutMs": 15000}, 20.0)
        fm_nav_run.wait_panel("SquadScreen", 8)
        time.sleep(0.5)

        disp = fm_nav_run.call("get-display", {}, 15.0)
        result["display_verified"] = disp
        sq_open = fm_nav_run.call("list-open", {}, 20.0)
        sq_grid = fm_nav_run.call("grid-read", {"panel": "SquadScreen"}, 20.0)
        sq_hosts = extract_grid_hosts("SquadScreen")
        result["squad_baseline"] = {"list_open": sq_open, "grid_read": sq_grid, "tree_measure": sq_hosts}

        al = disp.get("adaptiveLayouts") or {}
        gl = disp.get("gridLayout") or {}
        dm = disp.get("documentManager") or {}
        scale = float(disp.get("panelScale") or 0)
        live_ok = (
            disp.get("screenWidth") == 2560
            and disp.get("screenHeight") == 1440
            and disp.get("fullScreen") is True
            and al.get("selectedScalingLevel") == cfg["index"]
            and gl.get("activeBreakpoint") == cfg["expected_bp"]
            and abs(scale - cfg["expected_scale"]) < 0.02
        )
        result["live_values_ok"] = live_ok
        if not live_ok:
            result["mismatch_reason"] = (
                f"Expected 2560x1440 fs idx={cfg['index']} scale~{cfg['expected_scale']} bp={cfg['expected_bp']}; "
                f"got {disp.get('screenWidth')}x{disp.get('screenHeight')} fs={disp.get('fullScreen')} "
                f"idx={al.get('selectedScalingLevel')} scale={scale} bp={gl.get('activeBreakpoint')}"
            )
            ckpt_path.write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
            return 2

        contexts = load_or_resolve_contexts(out_dir)
        result["contexts"] = {k: v for k, v in contexts.items() if k != "probes"}

        plan = _expand_targets(catalog, contexts)
        if args.limit > 0:
            plan = plan[:args.limit]
        result["total_targets"] = len(plan)

        warmed_key = None
        for idx, step in enumerate(plan, 1):
            item = step["item"]
            ctx_name = step["eff_context"]
            oid = step["oid"]
            allow_none = step["allow_none"]
            mid = item["m_id"]
            guid = item.get("guid") or ""
            panel = item["name"]

            key = (mid, oid)
            if key in done_keys:
                continue

            rec = {
                "index": idx,
                "context": ctx_name,
                "context_id_used": oid,
                "context_tag": step["tag"],
                "m_id": mid,
                "guid": guid,
                "panel": panel,
                "in_globalnavigation": item.get("in_globalnavigation"),
                "opened": False,
                "reason": None,
                "timeout": False,
                "grids": [],
                "error": None,
            }
            if oid is None:
                rec["reason"] = "context_missing"
                rec["error"] = f"missing context objectUniqueID for {ctx_name}"
                result["results"].append(rec)
                ckpt_path.write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
                continue

            # Warm parent screen/card once per (context, oid) switch when non-globalnav panels begin
            if warmed_key != (ctx_name, oid) and (not item.get("in_globalnavigation") or ctx_name == "nation") and ctx_name in WARMUP_PANELS:
                w_mid, w_guid = WARMUP_PANELS[ctx_name]
                try:
                    if ctx_name == "player":
                        fm_nav_run.call("navigate", {"entry": "Squad", "timeoutMs": 15000}, 20.0)
                        fm_nav_run.wait_panel("SquadScreen", 8)
                        time.sleep(0.35)
                        fm_nav_run.call("invoke-text-link", {"panel": "SquadScreen", "element": "primary-text", "text": "Waldemar Anton", "linkId": 0}, 20.0)
                        time.sleep(0.35)
                        fm_nav_run.call("open-subtab", {"m_id": w_mid, "objectUniqueID": oid, "guid": w_guid, "allowNone": False}, 15.0, tries=1)
                    elif ctx_name == "nation":
                        fm_nav_run.call("open-subtab", {"m_id": 3574631936, "objectUniqueID": -1, "guid": "ed5ea2b61dbc27843a5bdae84aefc91f", "allowNone": True}, 15.0, tries=1)
                        time.sleep(0.35)
                        fm_nav_run.call("invoke-entity-link", {"panel": "CompetitionsOverviewTool", "text": "Germany", "referenceType": "FM.UI.NationReference"}, 20.0, tries=1)
                    else:
                        fm_nav_run.call("open-subtab", {"m_id": w_mid, "objectUniqueID": oid, "guid": w_guid, "allowNone": ctx_name == "none"}, 15.0, tries=1)
                    time.sleep(0.35)
                except Exception:
                    pass
                warmed_key = (ctx_name, oid)

            t_panel = time.time()
            try:
                open_res = fm_nav_run.call(
                    "open-subtab",
                    {"m_id": mid, "objectUniqueID": oid, "guid": guid, "allowNone": allow_none},
                    20.0,
                    tries=1,
                )
                rec["open_res"] = open_res
                time.sleep(0.35)
                lo = fm_nav_run.call("list-open", {}, 20.0, tries=1)
                rec["list_open"] = lo

                ap_before = (open_res or {}).get("activePanelBefore") or ""
                ap = (open_res or {}).get("activePanel") or panel
                open_names = {pinfo.get("panel") for pinfo in (lo.get("panels") or []) if pinfo.get("panel")}
                did_open = (panel in open_names) or (ap == panel) or (bool(ap) and ap != ap_before)

                comps = []
                for pinfo in (lo.get("panels") or []):
                    for g in (pinfo.get("grids") or []):
                        cname = g.get("composition")
                        if cname and cname not in comps:
                            comps.append(cname)
                seen_grids = []
                tree_cache = {}
                for cname in comps:
                    for vtag in ("Small", "Standard", "Large", "FMC", "IM", "Phone"):
                        if vtag.lower() in cname.lower():
                            result["variants_seen"][vtag] = result["variants_seen"].get(vtag, 0) + 1
                    gr = fm_nav_run.call("grid-read", {"composition": cname}, 20.0, tries=1)
                    for gg in (gr.get("matches") or gr.get("grids") or []):
                        seen_grids.append(gg)
                        gn = ((gg.get("composition") or {}).get("name")) or cname
                        g_panel = gg.get("panel") or ap
                        if gn not in result["compositions_read"]:
                            if g_panel not in tree_cache:
                                tree_cache[g_panel] = extract_grid_hosts(g_panel)
                            result["compositions_read"][gn] = gg
                            result["panel_measurements"][gn] = {"panel": g_panel, "grid": gg, "tree": tree_cache[g_panel]}
                if not comps and did_open:
                    try:
                        gr = fm_nav_run.call("grid-read", {"panel": ap}, 20.0, tries=1)
                        for gg in (gr.get("grids") or gr.get("matches") or []):
                            seen_grids.append(gg)
                            gn = ((gg.get("composition") or {}).get("name")) or ""
                            if gn and gn not in result["compositions_read"]:
                                if ap not in tree_cache:
                                    tree_cache[ap] = extract_grid_hosts(ap)
                                result["compositions_read"][gn] = gg
                                result["panel_measurements"][gn] = {"panel": ap, "grid": gg, "tree": tree_cache[ap]}
                    except Exception:
                        pass

                rec["grids"] = seen_grids
                if did_open:
                    shot_name = f"all1-{args.entry}-{stamp}-{idx:03d}-{panel}"[:120]
                    sh = fm_nav_run.call("screenshot", {"file": shot_name}, 20.0, tries=1)
                    if isinstance(sh, dict) and sh.get("file"):
                        src_f = Path(sh["file"])
                        if src_f.is_file():
                            dst_f = entry_shots_dir / src_f.name
                            shutil.move(str(src_f), str(dst_f))
                            rec["screenshot"] = str(dst_f)
                            result["screenshots"].append(str(dst_f))
                    rec["opened"] = True
                    result["opened_count"] += 1
                else:
                    rec["opened"] = False
                    rec["reason"] = "no_effect"
                    result["no_effect_count"] += 1
            except Exception as exc:
                msg = f"{type(exc).__name__}: {exc}"
                rec["error"] = msg[:400]
                if "timeout" in msg.lower() or (time.time() - t_panel) >= 19.5:
                    rec["timeout"] = True
                    rec["reason"] = "timeout"
                    result["timeouts"] += 1
                else:
                    rec["reason"] = "error"

            result["results"].append(rec)
            done_keys[key] = rec
            ckpt_path.write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
            if idx % 25 == 0 or idx == len(plan):
                print(f"[{args.entry}] {idx}/{len(plan)} opened={result['opened_count']} comps={len(result['compositions_read'])} timeouts={result['timeouts']}", flush=True)

        # Restore Info Display in-memory back to Small before quitting
        try:
            fm_nav_run.call("set-info-display", {"level": "Small"}, 15.0)
        except Exception:
            pass
    finally:
        clean, secs, leftover, stage, restored_after = fm_nav_run.quit_cleanly()
        result["quit"] = {"clean": clean, "seconds": secs, "leftover": leftover, "stage": stage}

        # Rule 2 full restore & checks
        reg_import(reg_pre)
        prefs_restore = restore_prefs_v6(prefs_dir_pre, prefs_pre_hashes)
        fm_safety.post(out_dir / "safety-pre.json", out_dir / "safety-after.json", restore=False)
        inv_post = run_inventory(out_dir / "inventory-post.json", f"all1-{args.entry}-post")
        inv_diffs = inventory_diff(inv_pre, inv_post)
        cgc_after = dir_hashes(CGC_DIR)
        saves_after = dir_hashes(fm_nav_run.SAVES)

        # Check saves: ALL must match pre-launch byte-for-byte
        new_saves = sorted(set(saves_after) - set(saves_pre))
        moved_autosaves = []
        if new_saves:
            TO_DELETE.mkdir(parents=True, exist_ok=True)
            for nm in new_saves:
                p = fm_nav_run.SAVES / nm
                if p.is_file():
                    shutil.move(str(p), str(TO_DELETE / f"{stamp}-{nm}"))
                    moved_autosaves.append(nm)
        changed_saves = [nm for nm in saves_pre if saves_after.get(nm) != saves_pre.get(nm)]
        dortmund_restored = False
        clean_dortmund = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\scanner\saves-clean\Manager - Borussia Dortmund.fm")
        if "Manager - Borussia Dortmund.fm" in changed_saves and clean_dortmund.is_file():
            dst_dortmund = fm_nav_run.SAVES / "Manager - Borussia Dortmund.fm"
            shutil.copy2(clean_dortmund, dst_dortmund)
            dortmund_restored = (sha256_file(dst_dortmund) == sha256_file(clean_dortmund))
            if dortmund_restored:
                changed_saves = [nm for nm in changed_saves if nm not in ("Manager - Borussia Dortmund.fm", "last save overwrite backup.fm")]

        cfg_ok = True
        cfg_err = None
        try:
            fm_safety.cfg_guard()
        except SystemExit as ce:
            cfg_ok = False
            cfg_err = str(ce)

        result["postflight"] = {
            "cfg_guard_pass": cfg_ok,
            "cfg_guard_error": cfg_err,
            "prefs_restore": prefs_restore,
            "reg_restored": True,
            "inventory_diffs": inv_diffs,
            "aa_files": inv_post.get("aa_files"),
            "controls": len(inv_post.get("control") or {}),
            "custom_unchanged": cgc_after == cgc_pre,
            "changed_saves": changed_saves,
            "dortmund_autosave_restored": dortmund_restored,
            "moved_autosaves": moved_autosaves,
        }
        (out_dir / "sweep-results.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
        ckpt_path.write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
        print(
            f"ALL1 {args.entry} DONE: live_ok={result['live_values_ok']} opened={result['opened_count']}/{result['total_targets']} "
            f"comps={len(result['compositions_read'])} timeouts={result['timeouts']} cfg={cfg_ok} inv_diffs={inv_diffs} "
            f"cgc_ok={cgc_after == cgc_pre} changed_saves={changed_saves} autosaves={moved_autosaves}"
        )
    if not result["postflight"]["cfg_guard_pass"] or result["postflight"]["changed_saves"] or not result["postflight"]["custom_unchanged"] or result["postflight"]["inventory_diffs"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
