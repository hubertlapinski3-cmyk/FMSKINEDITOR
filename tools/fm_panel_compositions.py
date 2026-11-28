"""Y1 (offline): composition + region for every measured panel of a click session, from the layout map.

    python tools/fm_panel_compositions.py <session-folder> [layout.sqlite]

Join: panel VisualTreeAsset -> screen_grids -> comp_sets -> comp_set_variants (breakpoint 3) -> compositions ->
composition_cells + optional_slices_json (m_bottom / m_right / ...). Writes panel-compositions.json in the folder.
A panel with no screen_grids row is "not in the dump"; name-matched candidate sets are listed separately and are
NOT counted as found.
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

DB = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-C-27.1.0.2505117.sqlite")
BREAKPOINT = 3
SLICES = ["m_topLeft", "m_top", "m_topRight", "m_left", "m_right", "m_bottomLeft", "m_bottom", "m_bottomRight"]


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def composition_cells(con, comp_id):
    """{element id: region} for one composition: 'grid' for design cells, the slice name for optional slices."""
    cells = {r[0]: "grid" for r in con.execute("select element_id from composition_cells where composition_path_id=?", (comp_id,))}
    raw = con.execute("select optional_slices_json from compositions where path_id=?", (comp_id,)).fetchone()[0]
    for k, v in (json.loads(raw) if raw else {}).items():
        if k in SLICES:
            for e in v or []:
                cells[e.get("m_elementID")] = k
    return cells


def variants(con, set_id):
    """Breakpoint-3 variants; a set with only a breakpoint-0 composition applies at every breakpoint."""
    q = ("select p.path_id, p.name from comp_set_variants v join compositions p on p.path_id=v.composition_path_id "
         "where v.set_path_id=? and p.breakpoint=?")
    return con.execute(q, (set_id, BREAKPOINT)).fetchall() or con.execute(q, (set_id, 0)).fetchall()


def score(cells, host_ids):
    """(hosts matched, minus cells left without a host): a tie goes to the composition with no spare cell."""
    keys = {norm(k) for k in cells}
    matched = sum(1 for h in host_ids if norm(h) in keys)
    return matched, -(len(keys) - matched)


def best(con, sets, host_ids):
    """Highest host coverage over every (set, bp-3 variant); ties keep the first (non-FMC listed first by name)."""
    pick = None
    for sid, sname in sets:
        for cid, cname in sorted(variants(con, sid), key=lambda x: ("FMC" in x[1], x[1])):
            cells = composition_cells(con, cid)
            s = score(cells, host_ids)
            if pick is None or s > pick[0]:
                pick = (s, sname, cid, cname, cells)
    return pick


def match(host_ids, cells):
    by = {norm(k): (k, r) for k, r in cells.items()}
    rows, unmatched = [], []
    for h in host_ids:
        hit = by.get(norm(h))
        (rows if hit else unmatched).append({"host": h, "element_id": hit[0], "region": hit[1]} if hit else h)
    used = {norm(r["element_id"]) for r in rows}
    return rows, unmatched, sorted(k for k in cells if norm(k) not in used)


def resolve(con, panel, host_ids):
    out = {"panel": panel, "hosts": len(host_ids)}
    aid = con.execute("select id from assets where name=? and class='VisualTreeAsset'", (panel,)).fetchone()
    sets = []
    if aid:
        sets = con.execute("select distinct s.path_id, s.name from screen_grids g join comp_sets s on s.path_id=g.set_path_id "
                           "where g.asset_id=?", (aid[0],)).fetchall()
    status = "found"
    if not sets:
        status = "not in the dump"
        out["reason"] = ("no VisualTreeAsset named %s" % panel) if not aid else \
            "the panel's tree has no screen_grids row (its grid is supplied by a shared multi-grid template)"
        cand = con.execute("select path_id, name from comp_sets where name like ?", ("%" + panel.replace("Card", "") + "%",)).fetchall()
        sets = cand
        out["candidates_by_name"] = [n for _, n in cand]
    pick = best(con, sets, host_ids) if sets else None
    out["status"] = status
    if pick:
        s, sname, cid, cname, cells = pick
        rows, unmatched, free = match(host_ids, cells)
        out.update(set=sname, composition=cname, breakpoint=BREAKPOINT, matched_hosts=s[0], hosts_match=rows,
                   unmatched_hosts=unmatched, cells_without_host=free)
        if status != "found":
            out["composition_candidate_only"] = True   # chosen by name + host ids, not by the dump's own join
    return out


def main(argv):
    folder = Path(argv[1])
    con = sqlite3.connect("file:%s?mode=ro" % (argv[2] if len(argv) > 2 else DB), uri=True)
    m = json.loads((folder / "session-measure.json").read_text(encoding="utf-8"))
    seen = {}
    for c in m["captures"]:
        for p, meas in c["compositions"].items():
            if p != "SquadScreen":
                seen.setdefault(p, {"grid": meas["grid"], "hosts": [h["element_id"] for h in meas["hosts"]]})
    res = []
    for p, d in sorted(seen.items()):
        r = resolve(con, p, d["hosts"])
        r["grid"] = d["grid"]
        res.append(r)
    (folder / "panel-compositions.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("written:", folder / "panel-compositions.json", len(res), "panels")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
