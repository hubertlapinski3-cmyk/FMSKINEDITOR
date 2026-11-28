"""S1: pure helpers for the profile-tab runner (measure what opened, reopen when the strip is gone)."""


def panels_to_measure(action_result):
    """The panels a tab opened (the action's panel difference), never an assumed PlayerReport."""
    return list((action_result or {}).get("panelsOpened") or [])


def needs_reopen(resolve_result):
    """True when the next tab's resolve did not find exactly one candidate (the strip is gone/changed)."""
    return (resolve_result or {}).get("matchCount") != 1


def reopen_plan(next_resolve):
    """('continue', None) or ('reopen', reason)."""
    if needs_reopen(next_resolve):
        return "reopen", "matchCount=%s" % (next_resolve or {}).get("matchCount")
    return "continue", None


def grid_content_rect(tree):
    """The panel's own GridLayoutElementContent rect [left, top, width, height], or None."""
    for n in (tree or {}).get("nodes") or []:
        if "GridLayoutElementContent" in (n.get("label") or ""):
            return list(n.get("rect") or []) or None
    return None


def measure_panel(tree, composition=None, breakpoint=None):
    """T1: grid and host columns/rows from THIS panel's own content rect and composition."""
    from skin_editor.render.screen import grid_dims_content
    rect = grid_content_rect(tree)
    if rect is None:
        return {"grid": None, "composition": "not read", "reason": "no GridLayoutElementContent in this panel"}
    cols, rows = grid_dims_content(rect[2], rect[3])
    hosts = []
    for n in (tree or {}).get("nodes") or []:
        if n.get("type") == "BindableVariableSizedGridElement" and n.get("visible"):
            bx = n.get("rect") or [0, 0, 0, 0]
            hosts.append({"element_id": n.get("name"), "rect": bx,
                          "col": round((bx[0] - rect[0]) / 82, 2),
                          "row": round((bx[1] - rect[1]) / 82, 2)})
    comp = ({"set": composition, "composition": composition, "breakpoint": breakpoint}
            if composition else "not read")
    return {"grid": {"columns": cols, "rows": rows}, "content_rect": rect,
            "composition": comp, "hosts": hosts}



def col_row(x, y, content_x, content_y, inset=12.7):
    return round((x - content_x - inset) / 82, 2), round((y - content_y - inset) / 82, 2)


def measure_all_hosts(tree, composition=None, breakpoint=None):
    rect = grid_content_rect(tree)
    if rect is None:
        return {'grid': None, 'composition': 'not read', 'reason': 'no GridLayoutElementContent'}
    from skin_editor.render.screen import grid_dims_content
    cols, rows = grid_dims_content(rect[2], rect[3])
    hosts = []
    for n in (tree or {}).get('nodes') or []:
        if n.get('type') == 'BindableVariableSizedGridElement' and n.get('visible'):
            b = n.get('rect') or [0,0,0,0]
            c, r = col_row(b[0], b[1], rect[0], rect[1])
            hosts.append({'element_id': n.get('name'), 'rect': b, 'col': c, 'row': r})
    return {'grid': {'columns': cols, 'rows': rows}, 'content_rect': rect, 'hosts': hosts,
            'composition': ({'composition': composition, 'breakpoint': breakpoint} if composition else 'not read')}


def measure_grids(tree, compositions=None):
    """G1: a panel can hold several grids (e.g. PlayerSearchReport: a main grid and a bottom bar). Every
    GridLayoutElementContent is a grid; each visible host belongs to the SMALLEST content rect that contains it. Each grid is
    measured from its own rect; its inset (content edge to first host: 12.7 or 0) is read from its first host.
    Returns [{content_rect, inset, grid{columns,rows}, hosts[{element_id, rect, col, row}]}] in tree order."""
    nodes = (tree or {}).get("nodes") or []
    grids = [{"content_rect": list(n["rect"]), "hosts": []} for n in nodes
             if "GridLayoutElementContent" in (n.get("label") or "") and n.get("rect")]
    for n in nodes:
        if n.get("type") != "BindableVariableSizedGridElement" or not n.get("visible"):
            continue
        b = n.get("rect") or [0, 0, 0, 0]
        inside = [g for g in grids if _contains(g["content_rect"], b)]
        if inside:
            min(inside, key=lambda g: g["content_rect"][2] * g["content_rect"][3])["hosts"].append(n)
    out = []
    for g in grids:
        r = g["content_rect"]
        if not g["hosts"]:
            continue                      # an empty grid carries no measurement
        first = min(g["hosts"], key=lambda n: (n["rect"][1], n["rect"][0]))
        inset = round(first["rect"][0] - r[0], 1)
        inset = 0.0 if abs(inset) < 6 else 12.7
        # a host is 82n - 16 px wide and the content adds the inset on both sides: n = (extent + 16 - 2 * inset) / 82
        cols, rows = (max(1, round((r[2] + 16 - 2 * inset) / 82)), max(1, round((r[3] + 16 - 2 * inset) / 82)))
        out.append({"content_rect": r, "inset": inset, "grid": {"columns": cols, "rows": rows},
                    "hosts": [dict(zip(("element_id", "rect"), (h.get("name"), h["rect"])),
                                   col=col_row(h["rect"][0], h["rect"][1], r[0], r[1], inset)[0],
                                   row=col_row(h["rect"][0], h["rect"][1], r[0], r[1], inset)[1]) for h in g["hosts"]]})
    return out


def _contains(outer, inner, tol=1.0):
    return (inner[0] >= outer[0] - tol and inner[1] >= outer[1] - tol and
            inner[0] + inner[2] <= outer[0] + outer[2] + tol and inner[1] + inner[3] <= outer[1] + outer[3] + tol)


def no_change(before, after):
    return (before or {}).get('panels') == (after or {}).get('panels') and (before or {}).get('hosts') == (after or {}).get('hosts') and (before or {}).get('texts') == (after or {}).get('texts')
