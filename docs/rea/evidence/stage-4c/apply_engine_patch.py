"""Stage 4C: engine methods and method-table rows for the dependency graph (one-time source edit, kept as evidence)."""
R = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\skin_editor"
s = open(R + r"\engine.py", encoding="utf-8").read()
new = '''    # ---- Stage 4C: asset dependency graph (READ ONLY; built from the inventory, stored in the registry database)
    def graph_build(self, q, b):
        """Job: build or refresh the dependency graph from the inventory (read only, cancellable, incremental)."""
        from . import depgraph
        p, reg = self._registry(b.get("install_id"))
        scope, only, rebuild = b.get("scope") or "ui", set(b.get("bundles") or []) or None, bool(b.get("rebuild"))

        def fn(prog):
            from .api.jobs import cancel_with
            try:
                out = depgraph.build(reg, scope=scope, only=only, rebuild=rebuild, progress=prog, cancel=prog.cancelled)
            except depgraph.GraphCancelled as e:
                cancel_with(dict(e.summary, install_id=p["install_id"]))
            return dict(out, install_id=p["install_id"])
        return self.start_job("building the dependency graph", fn, cancellable=True)

    def graph_status(self, q, b):
        p, reg = self._registry(b.get("install_id"))
        return dict(reg.graph_summary(), install_id=p["install_id"])

    def graph_uses(self, q, b):
        from . import depgraph
        p, reg = self._registry(b.get("install_id"))
        r = depgraph.uses(reg, b["bundle"], b.get("cab"), b.get("path_id"), b.get("kinds"), int(b.get("limit", 500)), int(b.get("offset", 0)))
        return dict(r, install_id=p["install_id"])

    def graph_used_by(self, q, b):
        from . import depgraph
        p, reg = self._registry(b.get("install_id"))
        r = depgraph.used_by(reg, b["bundle"], b.get("cab"), b.get("path_id"), b.get("kinds"), int(b.get("limit", 500)), int(b.get("offset", 0)))
        return dict(r, install_id=p["install_id"])

    def graph_reachable(self, q, b):
        from . import depgraph
        p, reg = self._registry(b.get("install_id"))
        return depgraph.reachable(reg, b["bundle"], b["cab"], b["path_id"], b.get("direction") or "uses", int(b.get("max_depth", 6)), int(b.get("max_nodes", 2000)))

    def graph_affected(self, q, b):
        """Which bundles an edit of one asset affects (value / reference / identity), with what is unknown spelled out."""
        from . import depgraph
        p, reg = self._registry(b.get("install_id"))
        return depgraph.affected(reg, b["bundle"], b["cab"], b["path_id"], b["edit_kind"], b.get("new_targets"))

    def graph_screen(self, q, b):
        """The screen-level view (UiDocument-style graph) of a panel or an asset, projected from the registry graph."""
        from . import graphview
        p, reg = self._registry(b.get("install_id"))
        kw = {"max_depth": int(b.get("max_depth", 8)), "max_nodes": int(b.get("max_nodes", 500))}
        if b.get("panel_id"):
            r = graphview.project_panel(reg, b["panel_id"], **kw)
        else:
            r = graphview.project(reg, {"bundle": b["bundle"], "cab": b["cab"], "path_id": b["path_id"]}, **kw)
        return {"install_id": p["install_id"], "root": r["root"], "stats": r["stats"], "graph": r["graph"].to_dict()}

'''
marker = "    def backups(self, q, b):"
assert marker in s and "def graph_build" not in s
s = s.replace(marker, new + marker, 1)
open(R + r"\engine.py", "w", encoding="utf-8").write(s)

m = open(R + r"\api\methods.py", encoding="utf-8").read()
KEY = '"install_id": "str?", "bundle": "str", "cab": "str?", "path_id": "id?"'
rows = '''    ("graph.build", None, {"install_id": "str?", "scope": ("opt", ("enum", ["ui", "all"])), "bundles": ("opt", ("list", "str")), "rebuild": "bool?"}, "graph_build", "job", "Build or refresh the asset dependency graph from the inventory: bundle dependencies, PPtrs through externals, GUID references. Read only, cancellable, incremental."),
    ("graph.status", None, {"install_id": "str?"}, "graph_status", "call", "Graph size: bundles by build state, edges by kind and resolution."),
    ("graph.uses", None, {%s, "kinds": ("opt", ("list", "str")), "limit": "int?", "offset": "int?"}, "graph_uses", "call", "What an asset (or a bundle) uses: edges with provenance, resolution and direct/derived."),
    ("graph.used_by", None, {%s, "kinds": ("opt", ("list", "str")), "limit": "int?", "offset": "int?"}, "graph_used_by", "call", "What uses an asset (or a bundle), including ambiguous references that list it as a candidate."),
    ("graph.reachable", None, {"install_id": "str?", "bundle": "str", "cab": "str", "path_id": "id", "direction": ("opt", ("enum", ["uses", "used_by"])), "max_depth": "int?", "max_nodes": "int?"}, "graph_reachable", "call", "Closure over resolved edges from one asset, with cycles and unresolved references listed."),
    ("graph.affected", None, {"install_id": "str?", "bundle": "str", "cab": "str", "path_id": "id", "edit_kind": ("enum", ["value", "reference", "identity"]), "new_targets": ("opt", ("list", "obj"))}, "graph_affected", "call", "Bundles an edit of one asset requires rebuilding, referrers that are only possibly affected, and what is unknown."),
    ("graph.screen", None, {"install_id": "str?", "panel_id": "str?", "bundle": "str?", "cab": "str?", "path_id": "id?", "max_depth": "int?", "max_nodes": "int?"}, "graph_screen", "call", "Screen-level UiDocument-style graph of a panel or asset, projected from the registry graph."),
''' % (KEY, KEY)
anchor = '    ("install.bundles",'
assert anchor in m and "graph.build" not in m
m = m.replace(anchor, rows + anchor, 1)
open(R + r"\api\methods.py", "w", encoding="utf-8").write(m)
print("patched")
