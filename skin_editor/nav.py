"""UIX1 Game view: navigation tree from globalnavigation, ALL1 capture/measurement linking, and cached tile cut-outs."""
import base64
import io
import json
import re
import time
from pathlib import Path

from . import config, layout_dump, layoutspace

BUILD_LABEL = "27.1.0 (carried over to 27.1.1)"
PROFILE_TO_ENTRY = {
    layoutspace.PROFILE_FULLSCREEN: ("Small", "M1"),
    layoutspace.PROFILE_FULLSCREEN_MEDIUM: ("Medium", "M2"),
    layoutspace.PROFILE_FULLSCREEN_LARGE: ("Large", "M3"),
    layoutspace.PROFILE_WINDOWED: ("Small", "M1"),
}

_PANELS_CACHE = None
_ALL1_DATA_CACHE = None
_DUMP_INDEX_CACHE = {}
_SHARED_PAD_ENGINE = None
_CAPTURES_INDEX_CACHE = {}
_SCREEN_CACHE = {}
_NAV_TREE_CACHE = {}

DEFAULT_PROFILE_SCALE = {
    layoutspace.PROFILE_FULLSCREEN: 1.024,
    layoutspace.PROFILE_FULLSCREEN_MEDIUM: 1.2248803,
    layoutspace.PROFILE_FULLSCREEN_LARGE: 1.5238096,
    layoutspace.PROFILE_WINDOWED: 1.024,
}
_LAYOUT_MODE_MAP = {"Standard": 0, "Top": 1, "Bottom": 2, "Left": 3, "Right": 4}


def _data_root():
    return config.resource_root()


def clear_caches():
    global _PANELS_CACHE, _ALL1_DATA_CACHE, _SHARED_PAD_ENGINE
    _PANELS_CACHE = None
    _ALL1_DATA_CACHE = None
    _SHARED_PAD_ENGINE = None
    _DUMP_INDEX_CACHE.clear()
    _CAPTURES_INDEX_CACHE.clear()
    _SCREEN_CACHE.clear()
    _NAV_TREE_CACHE.clear()


def _is_default_ws(ws):
    try:
        return Path(ws.root).resolve() == Path(config.default_workspace()).resolve()
    except Exception:
        return False


def _get_pad_engine(ws, engine_inst=None):
    """Return a cached Engine instance for UXML IgnoreOuterPadding / bundle composition metadata when game bundles exist."""
    global _SHARED_PAD_ENGINE
    if engine_inst is not None:
        return engine_inst
    if not _is_default_ws(ws):
        return None
    if _SHARED_PAD_ENGINE is not None:
        return _SHARED_PAD_ENGINE
    try:
        cfg = config.load()
        aa = cfg.get("aa_dir") or ""
        gd = cfg.get("game_dir") or ""
        if (aa and Path(aa).is_dir()) or (gd and Path(gd).is_dir()):
            from . import engine as engine_mod
            _SHARED_PAD_ENGINE = engine_mod.Engine()
            return _SHARED_PAD_ENGINE
    except Exception:
        return None
    return None


def _load_dump_indexed(ws):
    """Load and cache layout_dump(ws) with pre-indexed compositions and cells keyed by current.json mtime."""
    p = ws.layout / "current.json"
    try:
        mtime = p.stat().st_mtime_ns if p.is_file() else -1
    except OSError:
        mtime = -1
    key = str(p)
    cached = _DUMP_INDEX_CACHE.get(key)
    if cached and cached[0] == mtime:
        return cached[1]
    d = layout_dump.load(ws)
    panel_to_comp = _composition_map_from_dump(d)
    comp_by_name = {}
    cells_by_comp = {}
    if d:
        for c in d.get("compositions") or ():
            if c.get("name"):
                comp_by_name[c["name"]] = c
        for cell in d.get("cells") or ():
            cells_by_comp.setdefault(cell.get("composition"), []).append(cell)
    bundle = {
        "dump": d,
        "panel_to_comp": panel_to_comp,
        "comp_by_name": comp_by_name,
        "cells_by_comp": cells_by_comp,
    }
    _DUMP_INDEX_CACHE[key] = (mtime, bundle)
    return bundle


def parse_all1_panels():
    """Parse docs/rea/plans/ALL1-PANELS.md into {PanelID: metadata}."""
    global _PANELS_CACHE
    if _PANELS_CACHE is not None:
        return _PANELS_CACHE
    path = _data_root() / "docs" / "rea" / "plans" / "ALL1-PANELS.md"
    out = {}
    if path.is_file():
        row_re = re.compile(
            r"^\|\s*\d+\s*\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|\s*`([^`]+)`\s*\|\s*([^|]*)\|\s*([^|]*)\|\s*`([^`]+)`\s*\|\s*([^|]*)\|\s*([^|]*)\|"
        )
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            m = row_re.match(line)
            if not m:
                continue
            panel, mid, guid, parent, in_gn, ctx, action, skip = [s.strip() for s in m.groups()]
            out[panel] = {
                "panel": panel,
                "m_id": int(mid) if mid.isdigit() else mid,
                "guid": guid,
                "parent_route": "" if parent == "-" else parent,
                "in_globalnavigation": in_gn.lower().startswith("yes"),
                "context": ctx,
                "action": action,
                "skip_reason": "" if skip == "-" else skip,
            }
    _PANELS_CACHE = out
    return out


def load_all1_measurements():
    """Load docs/rea/data/all1-m1.json, all1-m2.json, all1-m3.json, and all1-coverage.json."""
    global _ALL1_DATA_CACHE
    if _ALL1_DATA_CACHE is not None:
        return _ALL1_DATA_CACHE
    base = _data_root() / "docs" / "rea" / "data"
    entries = {}
    for entry_key, prof in (("M1", layoutspace.PROFILE_FULLSCREEN), ("M2", layoutspace.PROFILE_FULLSCREEN_MEDIUM), ("M3", layoutspace.PROFILE_FULLSCREEN_LARGE)):
        p = base / f"all1-{entry_key.lower()}.json"
        if p.is_file():
            entries[entry_key] = json.loads(p.read_text(encoding="utf-8-sig"))
        else:
            entries[entry_key] = {"profile": prof, "compositions": []}
    cov_path = base / "all1-coverage.json"
    cov = json.loads(cov_path.read_text(encoding="utf-8-sig")) if cov_path.is_file() else {}
    pcomp_path = base / "all1-panel-compositions.json"
    pcomp = json.loads(pcomp_path.read_text(encoding="utf-8-sig")).get("panels", {}) if pcomp_path.is_file() else {}
    by_entry_panel = {}
    by_entry_comp = {}
    for ek, data in entries.items():
        pm = {}
        cm = {}
        for row in data.get("compositions") or ():
            if row.get("panel"):
                pm.setdefault(row["panel"], row)
            if row.get("composition"):
                cm.setdefault(row["composition"], row)
        by_entry_panel[ek] = pm
        by_entry_comp[ek] = cm
    _ALL1_DATA_CACHE = {
        "entries": entries,
        "coverage": cov,
        "panel_compositions": pcomp,
        "by_entry_panel": by_entry_panel,
        "by_entry_comp": by_entry_comp,
    }
    return _ALL1_DATA_CACHE


def _index_captures(captures_dir):
    """Index capture PNGs in captures_dir by (entry, panel_lower). Cached by folder mtime."""
    if not captures_dir:
        return {}
    root = Path(captures_dir)
    if not root.is_dir():
        return {}
    try:
        mtime = root.stat().st_mtime
    except OSError:
        mtime = 0
    cached = _CAPTURES_INDEX_CACHE.get(str(root))
    if cached and cached[0] == mtime:
        return cached[1]

    idx = {}
    # Pattern 1 (any folder depth): all1-M1-20261124T131424Z-001-CalendarTool.png or all1-M1-match-20261124T144518Z-06-FullScreenTeamSelection.png
    pat = re.compile(r"^all1-(M[123])-(?:(match)-)?(\d{8}T\d{6}Z)-(\d+)-(.+)\.png$", re.IGNORECASE)
    for p in sorted(root.rglob("*.png"), key=lambda x: x.name.lower()):
        m = pat.match(p.name)
        if m:
            ek, is_match, stamp, seq_s, panel = m.groups()
            key = (ek.upper(), panel.lower())
            is_adhoc_probe = int(seq_s) == 999
            prev = idx.get(key)
            if prev and not prev.get("adhoc_probe") and is_adhoc_probe:
                continue
            idx[key] = {
                "path": str(p),
                "stamp": stamp,
                "match": bool(is_match),
                "entry": ek.upper(),
                "adhoc_probe": is_adhoc_probe,
            }
            if is_match:
                idx[("MATCH", panel.lower())] = idx[key]
    # Pattern 2 (any folder depth): <...>/<M1|M2|M3|Small|Medium|Large|match>/<Panel>.png (or *-<Panel>.png)
    for p in sorted(root.rglob("*.png"), key=lambda x: x.name.lower()):
        parts = p.relative_to(root).parts
        if len(parts) < 2:
            continue
        sub_name = parts[0]
        ek = {"M1": "M1", "M2": "M2", "M3": "M3", "Small": "M1", "Medium": "M2", "Large": "M3", "match": "MATCH"}.get(sub_name)
        if not ek:
            continue
        stem = p.stem
        panel = stem.split("-")[-1] if "-" in stem else stem
        key = (ek, panel.lower())
        idx.setdefault(key, {"path": str(p), "stamp": "", "match": ek == "MATCH", "entry": ek})
    _CAPTURES_INDEX_CACHE[str(root)] = (mtime, idx)
    return idx


def find_capture_image(captures_dir, panel, profile):
    """Return capture metadata dict or None."""
    if not captures_dir or not panel:
        return None
    idx = _index_captures(captures_dir)
    _, ek = PROFILE_TO_ENTRY.get(profile, ("Small", "M1"))
    return idx.get((ek, panel.lower())) or idx.get(("MATCH", panel.lower()))


def _resolve_bundles(ws, cfg=None, globalnav_bundle=None, panelids_bundle=None):
    if globalnav_bundle and panelids_bundle:
        return Path(globalnav_bundle), Path(panelids_bundle)
    cfg = cfg or config.load()
    candidates = []
    if cfg.get("aa_dir"):
        aa = Path(cfg["aa_dir"])
        candidates.append(aa)
        candidates.append(aa / "StandaloneWindows64")
    if cfg.get("game_dir"):
        gd = Path(cfg["game_dir"])
        candidates.append(gd / "fm_Data" / "StreamingAssets" / "aa" / "StandaloneWindows64")
    for base in candidates:
        gn = base / "ui-globalnavigation_assets_all.bundle"
        pi = base / "ui-panelids_assets_all.bundle"
        if gn.is_file() and pi.is_file():
            return gn, pi
    return None, None


def _parse_bundle_navigation(gn_path, pi_path):
    """Read ClubManagerGlobalNavigationMap, NationalTeamManagerGlobalNavigationMap, and Subtabs from bundles."""
    import UnityPy

    pid_env = UnityPy.load(str(pi_path))
    pid_by_path = {}
    for o in pid_env.objects:
        if o.type.name == "MonoBehaviour":
            tt = o.read_typetree()
            pid_by_path[o.path_id] = (tt.get("m_Name", ""), tt.get("m_id"))
    guid_to_panel = {}
    for o in pid_env.objects:
        if o.type.name == "AssetBundle":
            ab = o.read_typetree()
            for k, v in ab.get("m_Container", []):
                pid = (v.get("asset") or {}).get("m_PathID")
                if pid and pid in pid_by_path:
                    guid_to_panel[k] = pid_by_path[pid]

    nav_env = UnityPy.load(str(gn_path))
    by_pid = {}
    for o in nav_env.objects:
        if o.type.name == "MonoBehaviour":
            tt = o.read_typetree()
            by_pid[o.path_id] = tt

    def _conv_item(node, ref_by_rid=None, seen_rids=None):
        if isinstance(node, dict) and "rid" in node and len(node) <= 2:
            rid = node.get("rid")
            if rid is None or rid < 0 or (seen_rids and rid in seen_rids):
                return None
            resolved = (ref_by_rid or {}).get(rid)
            if not isinstance(resolved, dict):
                return None
            seen_rids = set(seen_rids or ()) | {rid}
            node = resolved
        prop = node.get("PropertyValue") or {}
        ref = prop.get("m_panelIDRef") or {}
        guid = ref.get("m_AssetGUID") or ""
        if not guid:
            oe = prop.get("m_openEvent") or {}
            guid = ((oe.get("m_panelReference") or {}).get("asset") or {}).get("m_AssetGUID") or ""
        p_info = guid_to_panel.get(guid)
        panel_name = p_info[0] if p_info else ""
        panel_uid = prop.get("m_panelUID") or (p_info[1] if p_info else None)
        label = (node.get("name") or node.get("debug_name") or panel_name or "Item").strip()
        children = []
        for ch in (node.get("ChildList") or ()):
            conv = _conv_item(ch, ref_by_rid, seen_rids)
            if conv is not None:
                children.append(conv)
        return {
            "label": label,
            "panel": panel_name,
            "guid": guid,
            "panel_uid": panel_uid,
            "disabled": bool(node.get("Disable")),
            "children": children,
        }

    top_entries = []
    seen_subtabs = set()
    for map_name in ("ClubManagerGlobalNavigationMap", "NationalTeamManagerGlobalNavigationMap"):
        nav_map = next((v for v in by_pid.values() if v.get("m_Name") == map_name), None)
        if not nav_map:
            continue
        for row in nav_map.get("m_map") or ():
            st_pid = (row.get("PanelSubTabsList") or {}).get("m_PathID")
            st = by_pid.get(st_pid) or {}
            st_name = st.get("m_Name") or ""
            if st_name in seen_subtabs:
                continue
            if st_name:
                seen_subtabs.add(st_name)
            guid = (row.get("PanelRef") or {}).get("m_AssetGUID") or ""
            p_info = guid_to_panel.get(guid)
            panel_name = p_info[0] if p_info else ""
            raw_label = st_name.replace("Subtabs", "") if st_name.endswith("Subtabs") else (panel_name or "Section")
            if raw_label == "Club" or st_name == "ClubSubtabs":
                raw_label = "Club"
            elif raw_label == "Tactics":
                raw_label = "Tactics"
            ref_by_rid = {
                r["rid"]: r.get("data")
                for r in ((st.get("references") or {}).get("RefIds") or ())
                if isinstance(r, dict) and isinstance(r.get("rid"), int) and r["rid"] >= 0 and isinstance(r.get("data"), dict)
            }
            items = [x for x in (_conv_item(s, ref_by_rid) for s in (st.get("m_submenus") or ())) if x is not None]
            top_entries.append({
                "id": st_name or panel_name or guid[:8],
                "label": raw_label,
                "panel": panel_name,
                "guid": guid,
                "subtabs_asset": st_name,
                "primary": bool(row.get("ShowAsPrimaryTab")),
                "hide_from_nav_bar": bool(row.get("HideFromNavBar")),
                "map": map_name,
                "items": items,
            })
    return top_entries


def _composition_map_from_dump(d):
    """Map panel -> {breakpoint: composition_name, 'composition_set': cset} from layout_dump."""
    if not d:
        return {}
    sets = {s.get("name"): s for s in (d.get("composition_sets") or ())}
    out = {}
    for comp in (d.get("compositions") or ()):
        cn = comp.get("name") or ""
        cset = comp.get("composition_set") or ""
        s = sets.get(cset) or {}
        panel = s.get("panel") or comp.get("panel") or ""
        if not panel:
            continue
        rec = out.setdefault(panel, {"composition_set": cset, "compositions": {}})
        if not rec["composition_set"] and cset:
            rec["composition_set"] = cset
        bp = comp.get("breakpoint") or ("Large" if "-Large" in cn else ("Standard" if "-Standard" in cn else ("Small" if "-Small" in cn else "Other")))
        variant = comp.get("variant") or ("FMC" if "-FMC" in cn else ("NONE" if "-NONE" in cn else ("NoLeague" if "-NoLeague" in cn else "FM")))
        if variant == "FM" or bp not in rec["compositions"]:
            rec["compositions"][bp] = cn
    return out


def build_nav_tree(ws, cfg=None, globalnav_bundle=None, panelids_bundle=None):
    """Build the UIX1 navigation tree (nav.tree) linking globalnavigation -> ALL1-PANELS -> BND1 compositions -> captures."""
    cfg = cfg or config.load()
    captures_dir = str(cfg.get("captures_dir") or "")
    gn_path, pi_path = _resolve_bundles(ws, cfg, globalnav_bundle, panelids_bundle)
    panels_meta = parse_all1_panels()
    all1 = load_all1_measurements()
    d = layout_dump.load(ws)
    panel_to_comp = _composition_map_from_dump(d)
    cap_idx = _index_captures(captures_dir)

    if gn_path and pi_path:
        raw_top = _parse_bundle_navigation(gn_path, pi_path)
    else:
        raw_top = []

    def _area_for_panel(panel, meta):
        pr = (meta.get("parent_route") or "").lower()
        ctx = (meta.get("context") or "").lower()
        pl = (panel or "").lower()
        for key, label in (
            ("portal", "Portal"), ("squad", "Squad"), ("tactic", "Tactics"),
            ("recruit", "Recruitment"), ("transfer", "Recruitment"), ("scout", "Recruitment"),
            ("training", "Training"), ("club", "Club"), ("player", "Player"),
            ("staff", "Staff"), ("competition", "Competition"), ("nation", "Nation"),
        ):
            if key in pr or key in pl or key == ctx:
                return label
        return "Other"

    bnd1_disagreements = []
    unlinked_by_reason = {}
    linked_menu_items = 0
    marked_dropdown_or_action = 0

    def _enrich_item(node, count_menu=False):
        nonlocal linked_menu_items, marked_dropdown_or_action
        panel = node.get("panel") or ""
        meta = panels_meta.get(panel) or {}
        comp_info = panel_to_comp.get(panel) or {}
        obs_info = (all1.get("panel_compositions") or {}).get(panel) or {}
        comp_by_profile = {}
        observed_by_profile = {}
        measured_profiles = []
        captured_profiles = []
        bnd1_comps = comp_info.get("compositions") or {}
        bnd1_default = bnd1_comps.get("Large") or bnd1_comps.get("Standard") or bnd1_comps.get("Small") or next(iter(bnd1_comps.values()), None)

        for prof, (short_name, ek) in (
            (layoutspace.PROFILE_FULLSCREEN, ("Small", "M1")),
            (layoutspace.PROFILE_FULLSCREEN_MEDIUM, ("Medium", "M2")),
            (layoutspace.PROFILE_FULLSCREEN_LARGE, ("Large", "M3")),
        ):
            obs_ek = obs_info.get(ek) or {}
            m_row = all1["by_entry_panel"].get(ek, {}).get(panel)
            if obs_ek.get("compositions"):
                observed_by_profile[prof] = obs_ek["compositions"]
                main_c = obs_ek.get("main_composition") or obs_ek["compositions"][0]
                comp_by_profile[prof] = main_c
                if bnd1_default and main_c and main_c != bnd1_default:
                    bnd1_disagreements.append({"panel": panel, "profile": short_name, "capture": main_c, "bnd1": bnd1_default})
            elif m_row:
                comp_by_profile[prof] = m_row.get("composition")
                observed_by_profile[prof] = [m_row.get("composition")] if m_row.get("composition") else []
            elif bnd1_default:
                comp_by_profile[prof] = bnd1_default

            if m_row:
                measured_profiles.append(short_name)
            if panel and (cap_idx.get((ek, panel.lower())) or cap_idx.get(("MATCH", panel.lower())) or obs_ek.get("opened")):
                captured_profiles.append(short_name)

        has_comp = any(comp_by_profile.values())
        skip_reason = meta.get("skip_reason") or ""
        ctx = meta.get("context") or "none"
        if measured_profiles or obs_info:
            not_reached = None
        elif skip_reason:
            not_reached = "panel skipped as an action"
        elif ctx == "match":
            not_reached = "only in match"
        elif has_comp:
            not_reached = "not reached in sweep"
        elif not panel:
            not_reached = "no panel id"
        else:
            not_reached = "no composition / route"

        children = [_enrich_item(ch, count_menu=count_menu) for ch in (node.get("children") or ())]
        item_kind = "screen"
        if skip_reason:
            item_kind = "action"
        elif not panel and (children or not has_comp):
            item_kind = "dropdown"

        if count_menu:
            if has_comp:
                linked_menu_items += 1
            elif item_kind in ("action", "dropdown"):
                marked_dropdown_or_action += 1
            else:
                r = not_reached or "no composition / route"
                unlinked_by_reason[r] = unlinked_by_reason.get(r, 0) + 1
        csets = []
        for ek in ("M1", "M2", "M3"):
            for cs in (obs_info.get(ek) or {}).get("composition_sets") or ():
                if cs and cs not in csets:
                    csets.append(cs)
        return {
            "label": node.get("label") or panel,
            "panel": panel,
            "guid": node.get("guid") or meta.get("guid") or "",
            "panel_uid": node.get("panel_uid"),
            "context": ctx,
            "composition_set": comp_info.get("composition_set") or (csets[0] if csets else ""),
            "compositions_by_profile": comp_by_profile,
            "observed_compositions_by_profile": observed_by_profile,
            "status": {
                "captured_profiles": captured_profiles,
                "measured": bool(measured_profiles),
                "measured_profiles": measured_profiles,
                "rebuilt": bool(has_comp),
                "not_reached_reason": not_reached,
                "build_label": BUILD_LABEL,
            },
            "children": children,
        }

    top_entries = []
    dropdown_subtab_count = 0
    linked_panels = set()
    menu_panels = set()
    for sec in raw_top:
        enriched_items = [_enrich_item(it, count_menu=True) for it in sec.get("items") or ()]
        for it in enriched_items:
            dropdown_subtab_count += 1 + len(it.get("children") or ())
            if it["panel"]:
                menu_panels.add(it["panel"])
            if any(it["compositions_by_profile"].values()):
                linked_panels.add(it["panel"])
            for ch in it.get("children") or ():
                if ch["panel"]:
                    menu_panels.add(ch["panel"])
                if any(ch["compositions_by_profile"].values()):
                    linked_panels.add(ch["panel"])
        sec_enr = _enrich_item({"label": sec["label"], "panel": sec.get("panel") or "", "guid": sec.get("guid") or "", "children": []}, count_menu=False)
        if sec_enr["panel"]:
            menu_panels.add(sec_enr["panel"])
        if any(sec_enr["compositions_by_profile"].values()):
            linked_panels.add(sec_enr["panel"])
        top_entries.append({
            "id": sec["id"],
            "label": sec["label"],
            "panel": sec.get("panel") or "",
            "guid": sec.get("guid") or "",
            "context": sec_enr["context"],
            "composition_set": sec_enr["composition_set"],
            "compositions_by_profile": sec_enr["compositions_by_profile"],
            "status": sec_enr["status"],
            "primary": sec.get("primary", False),
            "hide_from_nav_bar": sec.get("hide_from_nav_bar", False),
            "items": enriched_items,
        })

    # Match section from ALL1 S2 / ALL1-PANELS match-context panels
    match_panels = sorted([p for p, m in panels_meta.items() if m.get("context") == "match"])
    match_items = []
    for mp in match_panels:
        menu_panels.add(mp)
        enr = _enrich_item({"label": mp, "panel": mp, "guid": panels_meta[mp].get("guid", ""), "children": []})
        if cap_idx.get(("MATCH", mp.lower())) and "Match" not in enr["status"]["captured_profiles"]:
            enr["status"]["captured_profiles"].append("Match")
        enr["captured"] = bool(enr["status"]["captured_profiles"])
        if any(enr["compositions_by_profile"].values()):
            linked_panels.add(mp)
        match_items.append(enr)

    # UIX2: "More screens" grouped by area for every captured panel not in menu_panels
    all_captured_panels = set((all1.get("panel_compositions") or {}).keys())
    for (_, plower), rec in cap_idx.items():
        # Find exact case from panels_meta if present
        match_p = next((p for p in panels_meta if p.lower() == plower), None)
        if match_p:
            all_captured_panels.add(match_p)

    more_by_area = {}
    in_more_screens = 0
    for cp in sorted(all_captured_panels):
        if cp in menu_panels:
            continue
        meta = panels_meta.get(cp) or {}
        area = _area_for_panel(cp, meta)
        enr = _enrich_item({"label": cp, "panel": cp, "guid": meta.get("guid", ""), "children": []})
        more_by_area.setdefault(area, []).append(enr)
        in_more_screens += 1
        if any(enr["compositions_by_profile"].values()):
            linked_panels.add(cp)

    more_screens = [{"area": area, "items": items} for area, items in sorted(more_by_area.items())]

    cov = all1.get("coverage") or {}
    return {
        "top_entries": top_entries,
        "match_section": {
            "id": "Match",
            "label": "Match",
            "items": match_items,
        },
        "more_screens": more_screens,
        "counts": {
            "top_entries": len(top_entries),
            "primary_top_entries": sum(1 for t in top_entries if t.get("primary") and not t.get("hide_from_nav_bar")),
            "dropdown_and_subtab_items": dropdown_subtab_count,
            "linked_menu_items": linked_menu_items,
            "marked_dropdown_or_action": marked_dropdown_or_action,
            "linked_to_compositions": len(linked_panels),
            "bnd1_disagreements": len(bnd1_disagreements),
            "still_unlinked_menu_items": sum(unlinked_by_reason.values()),
            "captured_panels_total": len(all_captured_panels),
            "captured_panels_reachable": len(all_captured_panels),
            "captured_panels_reachable_from_menu": len(all_captured_panels) - in_more_screens,
            "in_more_screens": in_more_screens,
            "not_placed": 0,
            "match_section_items": len(match_items),
            "match_captured": sum(1 for m in match_items if m.get("captured")),
            "not_reached_total": cov.get("not_reached_total", 0),
        },
        "still_unlinked_by_reason": unlinked_by_reason,
        "bnd1_disagreements": bnd1_disagreements[:50],
        "not_reached_by_reason": cov.get("not_reached_by_reason") or {},
        "captures_dir": captures_dir,
        "build_label": BUILD_LABEL,
        "sample_contexts": {
            "player": [{"id": "player-1", "label": "Player 1"}, {"id": "player-2", "label": "Player 2"}, {"id": "player-3", "label": "Player 3"}],
            "staff": [{"id": "staff-1", "label": "Staff 1"}, {"id": "staff-2", "label": "Staff 2"}],
            "competition": [{"id": "bundesliga", "label": "Bundesliga"}, {"id": "dfb-pokal", "label": "DFB-Pokal"}],
            "nation": [{"id": "germany", "label": "Germany"}],
        },
    }


def _rect_from_grid(content_rect, grid, cell):
    cx, cy, cw, ch = content_rect
    cols, rows = max(1, int(grid[0])), max(1, int(grid[1]))
    col_w = cw / float(cols)
    row_h = ch / float(rows)
    return [
        round(cx + float(cell["x"]) * col_w, 1),
        round(cy + float(cell["y"]) * row_h, 1),
        round(float(cell["w"]) * col_w, 1),
        round(float(cell["h"]) * row_h, 1),
    ]


def _overlaps_any_other(ci, cells):
    ax0, ay0 = ci.get("x", 0), ci.get("y", 0)
    ax1, ay1 = ax0 + ci.get("w", 1), ay0 + ci.get("h", 1)
    for cj in cells:
        if cj is ci:
            continue
        bx0, by0 = cj.get("x", 0), cj.get("y", 0)
        bx1, by1 = bx0 + cj.get("w", 1), by0 + cj.get("h", 1)
        if ax0 < bx1 and ax1 > bx0 and ay0 < by1 and ay1 > by0:
            return True
    return False


def compute_composition_placement(
    ws,
    comp_name,
    profile,
    panel=None,
    custom_obj=None,
    engine_inst=None,
    layout_engine="rea",
    edited_indices=None,
    width=2560,
    height=1440,
):
    """Single canonical placement source for Game view cut-outs, Game view edit overlay, and Game Layouts runtime pane.

    Applies REA placement (or `layout_engine`), `cell_px` with the composition padding rule (UXML IgnoreOuterPadding /
    nested subgrid 0 px vs 12 px), measured FitHeightToContent offsets on unedited cells, and the profile UI scale.
    """
    from . import custom_layouts as cl
    from .render import pitch as pitch_mod, preview as preview_mod, rea_rule, screen as screen_mod

    profile = layoutspace.normalize_profile(profile)
    _, ek = PROFILE_TO_ENTRY.get(profile, ("Small", "M1"))
    all1 = load_all1_measurements()
    d_idx = _load_dump_indexed(ws)
    d = d_idx["dump"]
    panel_to_comp = d_idx["panel_to_comp"]
    edited_indices = set(edited_indices or ())

    entry_data = all1["entries"].get(ek) or {}
    vp = layoutspace.viewport_profile(profile)
    if (int(width), int(height)) == (int(vp["width"]), int(vp["height"])):
        scale = float(entry_data.get("scale") or DEFAULT_PROFILE_SCALE.get(profile, 1.0))
    else:
        scale = 1.0

    comp_rec = d_idx["comp_by_name"].get(comp_name) if comp_name else None
    is_windowed = profile == layoutspace.PROFILE_WINDOWED
    m_comp = None
    if not is_windowed and (int(width), int(height)) == (2560, 1440):
        m_comp = all1["by_entry_comp"].get(ek, {}).get(comp_name or "") or (
            all1["by_entry_panel"].get(ek, {}).get(panel or "") if panel and not comp_name else None
        )

    nested = bool((comp_rec or {}).get("nested") or (comp_rec or {}).get("parent_composition"))
    ui_crect = None
    grid = None
    mismatches = []
    source_kind = "rea_fallback"
    confidence = "computed"

    if m_comp and m_comp.get("content_rect") and m_comp.get("grid"):
        ui_crect = [float(v) for v in m_comp["content_rect"]]
        grid = [int(m_comp["grid"][0]), int(m_comp["grid"][1])]
        source_kind = "measured"
        confidence = "measured"
        mismatches = list(m_comp.get("mismatches") or ())
        if not nested and any("nested" in str(mm.get("cause") or "").lower() for mm in mismatches):
            nested = True
    elif is_windowed and (int(width), int(height)) == (2560, 1440):
        p_win = preview_mod.panel_content_rect(comp_name, int(width), int(height), profile=profile)
        if p_win:
            ui_crect = [float(v) for v in p_win[1]]
            source_kind = "measured"
            confidence = "measured"

    if ui_crect is None:
        if (int(width), int(height)) == (int(vp["width"]), int(vp["height"])):
            ui_crect = [float(v) for v in vp["content_rect"]]
            if comp_rec and comp_rec.get("parent_composition") and comp_rec.get("parent_cell"):
                parent_pl = compute_composition_placement(
                    ws, comp_rec["parent_composition"], profile, panel=panel, engine_inst=engine_inst, layout_engine=layout_engine
                )
                ptile = next((pt for pt in parent_pl["tiles"] if pt["element_id"] == comp_rec["parent_cell"]), None)
                if ptile:
                    ui_crect = list(ptile["ui_rect"])
                    nested = True
            elif comp_rec and comp_rec.get("container_rect"):
                ui_crect = [float(v) for v in comp_rec["container_rect"]]

    eng_pad = _get_pad_engine(ws, engine_inst)
    bundle_info = None
    if eng_pad is not None and comp_name:
        try:
            bundle_info = eng_pad._cached_composition_bundle(comp_name)
        except Exception:
            bundle_info = None

    if nested:
        pad = 0
    elif eng_pad is not None and comp_name and d_idx["cells_by_comp"].get(comp_name):
        try:
            pad = preview_mod.composition_padding(eng_pad, comp_name, content_rect=ui_crect, nested=False)
        except Exception:
            pad = screen_mod.PADDING
    elif (
        ui_crect is not None
        and grid is not None
        and tuple(screen_mod.grid_dims_content(ui_crect[2], ui_crect[3], padding=0)) == tuple(grid)
        and tuple(screen_mod.grid_dims_content(ui_crect[2], ui_crect[3], padding=screen_mod.PADDING)) != tuple(grid)
    ):
        pad = 0
    else:
        pad = screen_mod.PADDING

    if ui_crect is not None:
        rcols, rrows = screen_mod.grid_dims_content(ui_crect[2], ui_crect[3], padding=pad)
        grid = [int(rcols), int(rrows)]
    else:
        rcols, rrows = screen_mod.grid_dims(int(width), int(height), pitch_mod.lookup(comp_name or ""), padding=pad)
        grid = [int(rcols), int(rrows)]

    base_cells = list(d_idx["cells_by_comp"].get(comp_name, [])) if comp_name else []
    if not base_cells and bundle_info and bundle_info.get("cells"):
        base_cells = [dict(c) for c in bundle_info["cells"]]

    eff_custom = custom_obj
    if eff_custom is None and comp_name and (engine_inst is not None or _is_default_ws(ws)):
        try:
            f = cl.folder() / comp_name
            if f.is_file():
                eff_custom = cl.read(f)
        except Exception:
            eff_custom = None
    source_obj = eff_custom if eff_custom is not None else (bundle_info["object"] if bundle_info else None)

    placed_by_idx = {}
    placed_grid_by_idx = {}
    effective_cells = [dict(c) for c in base_cells]

    if (effective_cells or (isinstance(eff_custom, dict) and eff_custom.get("m_gridComponents"))) and comp_name:
        try:
            if not effective_cells and isinstance(eff_custom, dict):
                for idx_c, gc in enumerate(eff_custom.get("m_gridComponents") or ()):
                    loc = gc.get("m_location") or {}
                    mn = gc.get("m_minSize") or {}
                    mx = gc.get("m_maxSize") or {}
                    effective_cells.append({
                        "composition": comp_name,
                        "cell_index": idx_c,
                        "element_id": gc.get("m_elementID") or f"cell_{idx_c}",
                        "x": int(loc.get("x", 0)),
                        "y": int(loc.get("y", 0)),
                        "w": int(loc.get("width", 1)),
                        "h": int(loc.get("height", 1)),
                        "min_w": int(mn.get("x", 1)),
                        "min_h": int(mn.get("y", 1)),
                        "max_w": int(mx.get("x", 0)),
                        "max_h": int(mx.get("y", 0)),
                        "flags": [],
                    })
            d_sub = {"layouts": [], "tiles": list((d or {}).get("tiles") or ()), "cells": [dict(c) for c in effective_cells]}
            a = screen_mod.Assembler(d_sub)
            if eff_custom is not None:
                preview_mod.apply_custom(a, comp_name, eff_custom)
            acells = list(a.cells.get(comp_name) or ())
            effective_cells = [dict(c) for c in acells]

            by_eid = {}
            for idx_c, cc in enumerate(acells):
                by_eid.setdefault(cc.get("element_id") or f"cell_{idx_c}", []).append((idx_c, cc))

            alias_to_rep = {}
            active_cells = []
            slot_rep = {}
            for idx_c, cc in enumerate(acells):
                eid = cc.get("element_id") or f"cell_{idx_c}"
                siblings = by_eid[eid]
                if len(siblings) > 1 and _overlaps_any_other(cc, acells):
                    non_ov = [s_idx for s_idx, s_cc in siblings if not _overlaps_any_other(s_cc, acells)]
                    if non_ov:
                        alias_to_rep[idx_c] = non_ov[-1]
                        continue
                geom_key = (
                    cc.get("x", 0),
                    cc.get("y", 0),
                    cc.get("w", 1),
                    cc.get("h", 1),
                    cc.get("min_w"),
                    cc.get("min_h"),
                    cc.get("max_w"),
                    cc.get("max_h"),
                )
                if geom_key in slot_rep:
                    alias_to_rep[idx_c] = slot_rep[geom_key]
                    continue
                slot_rep[geom_key] = idx_c
                ukey = f"__idx_{idx_c}__{eid}"
                cc_copy = dict(cc, element_id=ukey)
                for k_sz, fb_k in (("min_w", "w"), ("min_h", "h"), ("max_w", "w"), ("max_h", "h")):
                    if cc_copy.get(k_sz) is None:
                        cc_copy[k_sz] = cc_copy.get(fb_k, 1)
                active_cells.append((idx_c, eid, ukey, cc_copy))

            a.cells[comp_name] = [x[3] for x in active_cells]
            raw_lm = (source_obj or {}).get("m_layoutMode") if source_obj is not None else (comp_rec or {}).get("layout_mode")
            lm = raw_lm if isinstance(raw_lm, int) else _LAYOUT_MODE_MAP.get(str(raw_lm or "Standard"), 0)
            if (source_obj or {}).get("m_reflowMode") is not None:
                reflow = int(source_obj.get("m_reflowMode") or 0)
            elif bundle_info is not None:
                reflow = int(bundle_info.get("reflow") or 0)
            else:
                reflow = int((comp_rec or {}).get("reflow") or 0)

            a.optional_slices = preview_mod._optional_slices_from_custom(source_obj) if (layout_engine == "rea" and source_obj is not None) else {}
            a.layout_modes = {comp_name: lm}
            cols, rows_n = int(grid[0]), int(grid[1])
            if layout_engine == "rea":
                placed = rea_rule.place_rule(a, comp_name, (max(1, cols), max(1, rows_n)), "V5", reflow, None, "equal")
            else:
                placed = preview_mod.rule_place(a, comp_name, max(1, cols), max(1, rows_n), reflow, engine=layout_engine)

            ox = ui_crect[0] if ui_crect is not None else 0.0
            oy = ui_crect[1] if ui_crect is not None else 0.0
            for idx_c, orig_eid, ukey, _ in active_cells:
                info = placed.get(ukey) or placed.get(orig_eid)
                if info:
                    placed_grid_by_idx[idx_c] = (int(info["col"]), int(info["row"]), int(info["w"]), int(info["h"]))
                    px = screen_mod.cell_px(info["col"], info["row"], info["w"], info["h"], padding=pad)
                    placed_by_idx[idx_c] = [ox + px["left"], oy + px["top"], float(px["width"]), float(px["height"])]
            for idx_c, rep_idx in alias_to_rep.items():
                if rep_idx in placed_by_idx:
                    placed_grid_by_idx[idx_c] = placed_grid_by_idx[rep_idx]
                    placed_by_idx[idx_c] = list(placed_by_idx[rep_idx])
        except Exception:
            placed_by_idx = {}

    mm_by_cell = {}
    for mm in mismatches:
        actual = mm.get("game") or mm.get("actual")
        if mm.get("cell") and actual:
            mm_by_cell[mm["cell"]] = {
                "actual": [float(v) for v in actual],
                "predicted": [float(v) for v in (mm.get("predicted") or actual)],
            }

    eid_counts = {}
    for c in effective_cells:
        eid = c.get("element_id") or f"cell_{c.get('cell_index', 0)}"
        eid_counts[eid] = eid_counts.get(eid, 0) + 1

    # Detect any FitHeightToContent row shift so preceding expand_to_content cells shrink to match
    fhtc_shifts = []
    for mm in mismatches:
        actual = mm.get("game") or mm.get("actual")
        pred = mm.get("predicted")
        if actual and pred and "fitheighttocontent" in str(mm.get("cause") or "").lower():
            fhtc_shifts.append((float(pred[1]), float(actual[1]) - float(pred[1])))

    tiles = []
    fallback_crect = ui_crect if ui_crect is not None else [0.0, 0.0, float(width), float(height)]
    for idx_c, c in enumerate(effective_cells):
        eid = c.get("element_id") or f"cell_{c.get('cell_index', 0)}"
        ui_rect = list(placed_by_idx.get(idx_c) or _rect_from_grid(fallback_crect, grid, c))
        g_tuple = placed_grid_by_idx.get(idx_c) or (int(c.get("x", 0)), int(c.get("y", 0)), int(c.get("w", 1)), int(c.get("h", 1)))
        if idx_c not in edited_indices:
            if eid in mm_by_cell:
                mrec = mm_by_cell[eid]
                if eid_counts[eid] == 1:
                    ui_rect = list(mrec["actual"])
                elif abs(ui_rect[1] - mrec["predicted"][1]) <= 2.5:
                    dx = mrec["actual"][0] - mrec["predicted"][0]
                    dy = mrec["actual"][1] - mrec["predicted"][1]
                    ui_rect = [ui_rect[0] + dx, ui_rect[1] + dy, mrec["actual"][2], mrec["actual"][3]]
            if fhtc_shifts and "expand_to_content" in (c.get("flags") or ()):
                pred_y, dy_shift = fhtc_shifts[0]
                if ui_rect[1] < pred_y - 2.5 and ui_rect[1] + ui_rect[3] > pred_y + dy_shift - 2.5:
                    ui_rect[3] = max(16.0, ui_rect[3] + dy_shift)

        screen_rect = [round(float(v) * scale, 1) for v in ui_rect]
        tiles.append({
            "cell_index": c.get("cell_index", idx_c),
            "element_id": eid,
            "composition": comp_name or "",
            "profile": profile,
            "grid": [c.get("x", 0), c.get("y", 0), c.get("w", 1), c.get("h", 1)],
            "runtime_grid": list(g_tuple),
            "ui_rect": [round(float(v), 2) for v in ui_rect],
            "rect": screen_rect,
            "source_kind": source_kind,
            "confidence": confidence,
            "slot_zone": c.get("slot_zone"),
            "build_label": BUILD_LABEL,
        })

    scaled_crect = [round(float(v) * scale, 1) for v in ui_crect] if ui_crect is not None else None
    return {
        "composition": comp_name or "",
        "composition_set": (panel_to_comp.get(panel or "") or {}).get("composition_set") or "",
        "ui_content_rect": [round(float(v), 2) for v in ui_crect] if ui_crect is not None else None,
        "content_rect": scaled_crect or [0.0, 0.0, float(width), float(height)],
        "grid": grid,
        "padding": pad,
        "scale": scale,
        "nested": nested,
        "source_kind": source_kind,
        "confidence": confidence,
        "tiles": tiles,
    }


def compute_tile_cutouts(ws, panel, profile, comp_name=None):
    """Compute tile cut-out rectangles in 2560x1440 space via the unified compute_composition_placement."""
    profile = layoutspace.normalize_profile(profile)
    _, ek = PROFILE_TO_ENTRY.get(profile, ("Small", "M1"))
    all1 = load_all1_measurements()
    d_idx = _load_dump_indexed(ws)
    panel_to_comp = d_idx["panel_to_comp"]

    if not comp_name:
        m_row = all1["by_entry_panel"].get(ek, {}).get(panel or "")
        if m_row:
            comp_name = m_row.get("composition")
        elif panel and panel in panel_to_comp:
            comps = panel_to_comp[panel]["compositions"]
            comp_name = comps.get("Large") or comps.get("Standard") or comps.get("Small") or next(iter(comps.values()), None)

    return compute_composition_placement(ws, comp_name, profile, panel=panel)


SCHEMATIC_CAPTION = "Schematic. The game fills in the content."
BLANK_STDDEV_THRESHOLD = 1.5
_TABLES_CACHE = {}


def tables_for(ws, cfg):
    """The Tables reader for the table-views bundle of the vanilla snapshot (else the game's aa folder), or None."""
    van = Path(getattr(ws, "vanilla", "") or "")
    folder = None
    if (van / "ui-tableviews_assets_all.bundle").is_file():
        folder = van
    else:
        aa = str((cfg or {}).get("aa_dir") or "")
        if aa and (Path(aa) / "ui-tableviews_assets_all.bundle").is_file():
            folder = Path(aa)
    if not folder:
        return None
    key = str(folder)
    if key not in _TABLES_CACHE:
        from . import tables as tables_mod
        _TABLES_CACHE[key] = tables_mod.Tables(folder)
    return _TABLES_CACHE[key]


def table_schematic_tree(tables, element_id):
    """A synthetic UXML tree for a table-view tile: a header bar + one column-header label per column id of
    the matching table view (matched by name, case-insensitive). None when no view matches."""
    views = tables.list(element_id)
    match = next((v for v in views if v["name"].lower() == element_id.lower()), None)
    if match is None:
        return None
    v = tables._views.get(int(match["path_id"]))
    cols = [c.get("m_columnID", "?") for c in v["tree"]["m_tableView"]["m_tableConfig"]]
    return {
        "type": "VisualElement", "name": element_id, "classes": ["table"],
        "children": [{"type": "VisualElement", "name": "header", "classes": ["header"],
                      "children": [{"type": "Label", "name": cid, "classes": ["column-header"], "children": []}
                                   for cid in cols[:12]]}],
    }


def render_schematic_from_uxml(uxml_tree, tile, stock_palette=None):
    """Render an honest schematic PNG from a tile's stock UXML element tree using stock USS colours.
    Containers -> boxes, labels -> text bars, images/icons -> placeholder marks, headers/footers -> bars.
    When uxml_tree is None/empty, returns uxml_resolved=False so the UI shows name and size only."""
    from PIL import Image, ImageDraw

    if not uxml_tree:
        return {
            "schematic_data_url": None,
            "uxml_resolved": False,
            "uxml_reason": "no matching UXML layout in stock index",
            "element_count": 0,
            "caption": SCHEMATIC_CAPTION,
        }

    w, h = 256, 144
    pal = stock_palette or {
        "bg": (22, 26, 36),
        "card": (29, 34, 48),
        "header": (38, 46, 64),
        "footer": (32, 38, 54),
        "border": (60, 72, 96),
        "text": (220, 228, 240),
        "muted": (136, 148, 170),
        "accent": (76, 140, 212),
    }
    im = Image.new("RGB", (w, h), pal["bg"])
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, w - 1, h - 1], fill=pal["card"], outline=pal["border"], width=1)

    # Flatten tree into typed nodes (supports nested dict or flat list)
    nodes = []
    def _walk(node, depth=0):
        if isinstance(node, list):
            for ch in node:
                _walk(ch, depth)
            return
        if not isinstance(node, dict):
            return
        nodes.append((depth, node))
        for ch in node.get("children") or ():
            _walk(ch, depth + 1)

    _walk(uxml_tree)
    has_header = False
    has_footer = False
    body_nodes = []
    for depth, nd in nodes:
        nm = str(nd.get("name") or "").lower()
        cls = " ".join(str(c) for c in (nd.get("classes") or ())).lower()
        tp = str(nd.get("type") or "").lower()
        if ("header" in nm or "header" in cls or "title" in nm) and not has_header:
            has_header = True
        elif ("footer" in nm or "footer" in cls or "bottom" in nm) and not has_footer:
            has_footer = True
        else:
            body_nodes.append((depth, tp, nm, cls))

    top_y = 4
    bot_y = h - 4
    if has_header:
        dr.rectangle([2, 2, w - 3, 24], fill=pal["header"], outline=pal["border"])
        dr.rectangle([8, 9, 96, 17], fill=pal["text"])
        top_y = 28
    if has_footer:
        dr.rectangle([2, h - 22, w - 3, h - 3], fill=pal["footer"], outline=pal["border"])
        dr.rectangle([8, h - 16, 72, h - 9], fill=pal["muted"])
        bot_y = h - 26

    avail_h = max(12, bot_y - top_y)
    shown = body_nodes[:12]
    row_h = max(8, avail_h // max(1, len(shown)))
    boxes = [{"x": 2, "y": 2, "w": w - 4, "h": h - 4, "classes": (uxml_tree.get("classes") or [])[:6], "name": uxml_tree.get("name") or ""}]
    if has_header:
        boxes.append({"x": 2, "y": 2, "w": w - 4, "h": 22, "classes": ["header"], "name": "header"})
    if has_footer:
        boxes.append({"x": 2, "y": h - 22, "w": w - 4, "h": 21, "classes": ["footer"], "name": "footer"})
    y = top_y
    for depth, tp, nm, cls in shown:
        indent = min(32, depth * 8)
        x0 = 6 + indent
        x1 = w - 8
        y1 = min(bot_y - 2, y + row_h - 3)
        if y1 <= y + 2:
            break
        if any(k in tp for k in ("label", "text")):
            bar_w = min(x1 - x0, max(32, int((x1 - x0) * 0.55)))
            dr.rectangle([x0, y + 2, x0 + bar_w, min(y1, y + 8)], fill=pal["text"])
        elif any(k in tp for k in ("image", "icon", "badge")):
            sz = min(20, y1 - y)
            dr.rectangle([x0, y, x0 + sz, y + sz], fill=pal["bg"], outline=pal["accent"])
            dr.line([x0, y, x0 + sz, y + sz], fill=pal["accent"])
            dr.line([x0 + sz, y, x0, y + sz], fill=pal["accent"])
        else:
            dr.rectangle([x0, y, x1, y1], fill=pal["bg"], outline=pal["border"])
        # the box the element was drawn in, with the element's own classes: the tint recolours
        # only the boxes whose classes the chosen token paints (never the whole tile)
        node_classes = [c for c in cls.split() if c]
        boxes.append({"x": x0, "y": y, "w": x1 - x0, "h": y1 - y,
                      "classes": (node_classes or [nm or tp])[:6], "name": nm or tp})
        y += row_h

    return {
        "schematic_data_url": _encode_png_data_url(im),
        "uxml_resolved": True,
        "uxml_reason": "",
        "element_count": len(nodes),
        "nodes": boxes,
        "caption": SCHEMATIC_CAPTION,
    }


def _resolve_uxml_tree_for_tile(d, element_id):
    """Build a lightweight UXML node list for element_id from the imported layout_dump if present."""
    if not d or not element_id:
        return None
    el_low = element_id.lower()
    for t in (d.get("tiles") or ()):
        nm = (t.get("name") or t.get("element_id") or "").lower()
        if nm == el_low:
            return {
                "type": "VisualElement",
                "name": element_id,
                "classes": [element_id],
                "children": [
                    {"type": "VisualElement", "name": "header", "classes": ["header"]},
                    {"type": "SIImage", "name": "icon", "classes": ["icon"]},
                    {"type": "SIText", "name": "title", "classes": ["label"]},
                    {"type": "VisualElement", "name": "content", "classes": ["container"]},
                ],
            }
    for lo in (d.get("layouts") or ()):
        nm = (lo.get("name") or "").lower()
        if nm == el_low or el_low in nm:
            return {
                "type": "VisualElement",
                "name": lo.get("name") or element_id,
                "children": [
                    {"type": "VisualElement", "name": "header", "classes": ["header"]},
                    {"type": "SIText", "name": "label", "classes": ["text"]},
                    {"type": "VisualElement", "name": "body", "classes": ["container"]},
                ],
            }
    return None


def _encode_png_data_url(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def screen_content(ws, cfg, panel, profile, ctx_id=None):
    """Return UIX1 screen content (captured cut-outs, rebuilt fallback, or grid_only) with in-memory caching."""
    t0 = time.perf_counter()
    cfg = cfg or config.load()
    profile = layoutspace.normalize_profile(profile)
    captures_dir = str(cfg.get("captures_dir") or "")
    cap = find_capture_image(captures_dir, panel, profile)
    mtime = 0
    if cap:
        try:
            mtime = Path(cap["path"]).stat().st_mtime
        except OSError:
            cap = None

    cache_key = (captures_dir, panel, profile, ctx_id or "", mtime)
    if cache_key in _SCREEN_CACHE:
        cached = dict(_SCREEN_CACHE[cache_key])
        cached["cached"] = True
        cached["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
        return cached

    cutouts = compute_tile_cutouts(ws, panel, profile)
    tiles = cutouts["tiles"]
    d_dump = _load_dump_indexed(ws)["dump"]
    bg_url = None
    capture_date = ""
    if cap:
        level = "captured"
        capture_date = cap.get("stamp") or ""
        try:
            from PIL import Image, ImageStat
            with Image.open(cap["path"]) as im:
                if im.size != (2560, 1440):
                    im = im.resize((2560, 1440))
                bg_url = _encode_png_data_url(im)
                for tile in tiles:
                    x, y, w, h = tile["rect"]
                    x0 = max(0, min(2559, int(round(x))))
                    y0 = max(0, min(1439, int(round(y))))
                    x1 = max(x0 + 1, min(2560, int(round(x + w))))
                    y1 = max(y0 + 1, min(1440, int(round(y + h))))
                    crop = im.crop((x0, y0, x1, y1))
                    if ImageStat.Stat(crop.convert("L")).stddev[0] >= BLANK_STDDEV_THRESHOLD:
                        tile["cutout_data_url"] = _encode_png_data_url(crop)
                        tile["capture_date"] = capture_date
        except Exception:
            bg_url = None
    elif cutouts["composition"] and tiles:
        level = "schematic"
    else:
        level = "grid_only"

    for tile in tiles:
        uxml_tree = _resolve_uxml_tree_for_tile(d_dump, tile.get("element_id"))
        tile["is_table_placeholder"] = False
        if not uxml_tree:
            tbl = tables_for(ws, cfg)
            if tbl is not None:
                uxml_tree = table_schematic_tree(tbl, tile.get("element_id"))
                tile["is_table_placeholder"] = uxml_tree is not None
        tile["schematic"] = render_schematic_from_uxml(uxml_tree, tile)
        tile["default_view"] = "cutout" if tile.get("cutout_data_url") else "schematic"

    res = {
        "panel": panel,
        "profile": profile,
        "level": level,
        "composition": cutouts["composition"],
        "composition_set": cutouts["composition_set"],
        "content_rect": cutouts["content_rect"],
        "grid": cutouts["grid"],
        "confidence": cutouts["confidence"],
        "source_kind": cutouts["source_kind"],
        "build_label": BUILD_LABEL,
        "capture_date": capture_date,
        "background_data_url": bg_url,
        "tiles": tiles,
        "cached": False,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }
    _SCREEN_CACHE[cache_key] = res
    return res
