"""Stage 4D manual check: the typed review, the adapters and the schema 2 manifest logic on the LIVE installation.
READ ONLY on the game (the game folder is only read; every write goes to the scratch workspace: profile, inventory,
graph, a vanilla snapshot COPY, an imported layout dump and one stored placement edit). The game is never launched,
nothing is installed, no catalog or manifest.dat is touched. Usage: python live_review.py <scratch workspace>"""
import json
import sys
import time
from pathlib import Path
from unittest import mock

sys.path.insert(0, r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor")
from skin_editor import adapters, buildplan, bundles, config, depgraph, gameinstall, index_styles, install, inventory, layout_dump, placement, project as project_mod, registry

GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27"
REAL_DUMP = Path.home() / "AppData" / "Local" / "FM27SkinEditor" / "layout" / "current.json"

out = {}
ws = config.Workspace(sys.argv[1])
prof = gameinstall.save(ws, gameinstall.describe_install(GAME, "installed", "27.1.0.2505117"))
reg = registry.Registry.for_install(ws, prof["install_id"])

# ---- the inventory and the graph (read only; a fresh scratch workspace pays the full 4B/4C cost once)
t = time.time()
last = [0]


def prog(m, f):
    if time.time() - last[0] > 20:
        last[0] = time.time()
        print("  %.0f%% %s" % (f * 100, m), flush=True)


scan = inventory.scan(reg, prof["aa_roots"], progress=prog)
graph = depgraph.build(reg, scope="all", progress=prog)
out["inventory_and_graph"] = {"scan": scan, "graph": {k: graph[k] for k in ("scope", "bundles", "built", "bundle_only", "failed", "edges", "seconds")},
                             "graph_summary": reg.graph_summary(), "seconds": round(time.time() - t, 1)}

# ---- a vanilla snapshot COPY (reads the two stock style bundles, writes only the scratch workspace)
install.snapshot_vanilla(ws, prof["aa_roots"][0], "27.1.0.2505117")
layout_dump.import_dump(ws, str(REAL_DUMP))
ix = index_styles.build(ws, lambda m, f: None)

# ---- one real placement edit: the Atmosphere move of the e2e/3E family (collides; confirmed at edit time)
with mock.patch("skin_editor.placement.can_edit", return_value={"ok": True, "why": ""}):
    d = layout_dump.load(ws)
    cell = next(c for c in d["cells"] if c["composition"] == "SquadComposition-Large" and c["element_id"] == "Atmosphere")
    placement.add(ws, "live-demo", {"composition": "SquadComposition-Large", "cell_index": cell["cell_index"],
                                    "geometry": {"x": 12, "y": 8, "w": cell["w"], "h": cell["h"]}}, confirm=True)

# ---- the typed review against the real inventory, graph and dump
p = project_mod.new("live-demo", "27.1.0.2505117")
t = time.time()
plan = buildplan.review(ws, p, ix, reg=reg)
out["review"] = {"seconds": round(time.time() - t, 1),
                 "bundles": {b: {"adapter": r["adapter"], "sections": r["sections"], "in_snapshot": r["in_snapshot"],
                                 "ops": [{"adapter": o["adapter"], "edit_kind": o["edit_kind"], "asset": o["asset"],
                                          "build_step": o["build_step"], "ops": o["ops"]} for o in r["ops"]]}
                              for b, r in plan["bundles"].items()},
                 "findings": plan["findings"],
                 "impact": {k: plan["impact"][k] for k in ("evaluated", "buildable", "installation_readiness", "per_asset", "notes")},
                 "overrides": plan["overrides"], "blocked": plan["blocked"]}

# ---- one real asset read through its adapter: the composition the edit targets (read only, from the game file)
comp_pid = str(next(c for c in d["compositions"] if c["name"] == "SquadComposition-Large")["path_id"])
src = Path(prof["aa_roots"][0]) / "ui-tileslayouts_assets_all.bundle"
env = bundles.open_readonly(src)
obj = next(o for o in env.objects if str(o.path_id) == comp_pid)
tree = obj.read_typetree()
a = adapters.find(obj.type.name, tree)
row = reg.search_assets(bundle="ui-tileslayouts_assets_all.bundle", path_id=comp_pid)["assets"][0]
out["edit_read"] = {"adapter": a.name, "identity": {"bundle": "ui-tileslayouts_assets_all.bundle", "cab": row["cab"],
                                                   "path_id": comp_pid, "name": row.get("name"), "role": row.get("role")},
                    "summary": {k: a.describe(obj.type.name, tree)[k] for k in ("name", "cells")},
                    "positions_head": a.describe(obj.type.name, tree)["positions"][:3],
                    "fingerprint": bundles._digest(tree)[:16] + "...",
                    "adapter_evidence": a.evidence["status"]}

# ---- the adapter table and the D1 policy states, for the record
out["adapters"] = [a2.info() for a2 in adapters.all_adapters()]

print(json.dumps(out, indent=1, default=str))
