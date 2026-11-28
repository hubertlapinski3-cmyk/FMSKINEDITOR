"""Stage 4C manual check: build the dependency graph from a scratch inventory (read only) and print the Stage 2D / 3 relationships. Usage: python live_graph.py <workspace> [scope]"""
import sys, time, json
sys.path.insert(0, r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor")
from skin_editor import config, gameinstall, registry, depgraph
ws = config.Workspace(sys.argv[1]); scope = sys.argv[2] if len(sys.argv) > 2 else "ui"
p = gameinstall.get(ws); reg = registry.Registry.for_install(ws, p["install_id"])
t = time.time(); last = [0]
def prog(m, f):
    if time.time() - last[0] > 15: last[0] = time.time(); print("  %3.0f%% %s" % (f * 100, m), flush=True)
s = depgraph.build(reg, scope=scope, progress=prog)
print("build", json.dumps(s)); print("graph", json.dumps(reg.graph_summary())); print("seconds", round(time.time() - t, 1))
