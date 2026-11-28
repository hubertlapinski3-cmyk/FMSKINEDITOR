"""Stage 4C: extend the registry database with the dependency-graph tables (schema 2) and per-bundle graph storage. One-time source edit, kept as evidence."""
p = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\skin_editor\registry.py"
s = open(p, encoding="utf-8").read()

s = s.replace("SCHEMA_VERSION = 1", "SCHEMA_VERSION = 2          # 2: assets.role, edges, edge_candidates, graph_state (the dependency graph, Stage 4C); a version 1 database is upgraded in place")

# DDL
s = s.replace('''    bundle TEXT NOT NULL, cab TEXT NOT NULL, path_id TEXT NOT NULL, class_id INTEGER, type TEXT, name TEXT, guid TEXT, ref_guid TEXT, panel_id TEXT, container TEXT,
    PRIMARY KEY (bundle, cab, path_id));''', '''    bundle TEXT NOT NULL, cab TEXT NOT NULL, path_id TEXT NOT NULL, class_id INTEGER, type TEXT, name TEXT, guid TEXT, ref_guid TEXT, panel_id TEXT, container TEXT, role TEXT,
    PRIMARY KEY (bundle, cab, path_id));''')
s = s.replace('''CREATE TABLE IF NOT EXISTS scans (''', '''CREATE TABLE IF NOT EXISTS edges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    src_bundle TEXT NOT NULL, src_cab TEXT NOT NULL DEFAULT '', src_path_id TEXT NOT NULL DEFAULT '',          -- src_path_id '' = a bundle-level edge
    kind TEXT NOT NULL,                                                                                       -- pptr | guid_reference | bundle_dependency | external_file
    relation TEXT,                                                                                            -- a label derived from the roles of both ends once resolved
    t_file_id INTEGER NOT NULL DEFAULT -1, t_path_id TEXT NOT NULL DEFAULT '', t_guid TEXT NOT NULL DEFAULT '', t_cab TEXT NOT NULL DEFAULT '',   -- the raw target exactly as serialized
    direct INTEGER NOT NULL DEFAULT 1, count INTEGER NOT NULL DEFAULT 1, provenance TEXT, samples TEXT,
    dst_bundle TEXT, dst_cab TEXT, dst_path_id TEXT, resolution TEXT NOT NULL DEFAULT 'pending', reason TEXT, basis TEXT,
    UNIQUE (src_bundle, src_cab, src_path_id, kind, t_file_id, t_path_id, t_guid, t_cab));
CREATE INDEX IF NOT EXISTS edges_src ON edges (src_bundle, src_cab, src_path_id);
CREATE INDEX IF NOT EXISTS edges_dst ON edges (dst_bundle, dst_cab, dst_path_id);
CREATE INDEX IF NOT EXISTS edges_res ON edges (resolution);
CREATE TABLE IF NOT EXISTS edge_candidates (edge_id INTEGER NOT NULL, bundle TEXT, cab TEXT, path_id TEXT, role TEXT);
CREATE INDEX IF NOT EXISTS cand_edge ON edge_candidates (edge_id);
CREATE INDEX IF NOT EXISTS cand_target ON edge_candidates (bundle, cab, path_id);
CREATE TABLE IF NOT EXISTS graph_state (bundle TEXT PRIMARY KEY, sha256 TEXT, state TEXT, error TEXT, built_utc TEXT, edges INTEGER, note TEXT);
CREATE TABLE IF NOT EXISTS scans (''', 1)

# version check with in-place upgrade
old = '''            cur = db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()
            if cur is None:
                db.execute("INSERT INTO meta VALUES ('schema', ?)", (str(SCHEMA_VERSION),))
                db.execute("INSERT OR REPLACE INTO meta VALUES ('install_id', ?)", (install_id,))
            elif int(cur[0]) != SCHEMA_VERSION:'''
new = '''            cur = db.execute("SELECT value FROM meta WHERE key='schema'").fetchone()
            if cur is None:
                db.execute("INSERT INTO meta VALUES ('schema', ?)", (str(SCHEMA_VERSION),))
                db.execute("INSERT OR REPLACE INTO meta VALUES ('install_id', ?)", (install_id,))
            elif int(cur[0]) == 1:                               # upgrade a Stage 4B database: it is a cache, the new column and tables are additive
                if "role" not in [r[1] for r in db.execute("PRAGMA table_info(assets)")]:
                    db.execute("ALTER TABLE assets ADD COLUMN role TEXT")
                db.execute("UPDATE meta SET value=? WHERE key='schema'", (str(SCHEMA_VERSION),))
            elif int(cur[0]) != SCHEMA_VERSION:'''
assert old in s
s = s.replace(old, new, 1)

# graph storage methods (before the closing_commit class)
methods = '''
    # ---- dependency graph storage (Stage 4C; algorithms live in depgraph.py)
    def graph_states(self):
        with self._db() as db:
            return {r["bundle"]: {k: r[k] for k in r.keys()} for r in db.execute("SELECT * FROM graph_state")}

    def replace_bundle_graph(self, bundle, sha256, edges, roles, state, error=None, note=None):
        """ONE transaction: the bundle's edges and asset roles are replaced together, so a failure leaves the previous graph of the bundle, never a partial one.
        `edges` are raw-reference dicts (see depgraph.Edge); `roles` {(cab, path_id): role}."""
        cols = ("src_bundle src_cab src_path_id kind relation t_file_id t_path_id t_guid t_cab direct count provenance samples").split()
        with self._db() as db:
            db.execute("DELETE FROM edge_candidates WHERE edge_id IN (SELECT id FROM edges WHERE src_bundle=?)", (bundle,))
            db.execute("DELETE FROM edges WHERE src_bundle=?", (bundle,))
            db.executemany("INSERT INTO edges (%s) VALUES (%s)" % (",".join(cols), ",".join("?" * len(cols))), [tuple(e.get(c) for c in cols) for e in edges])
            if roles is not None:
                db.execute("UPDATE assets SET role=NULL WHERE bundle=?", (bundle,))
                db.executemany("UPDATE assets SET role=? WHERE bundle=? AND cab=? AND path_id=?", [(r, bundle, c, str(pid)) for (c, pid), r in roles.items()])
            db.execute("INSERT OR REPLACE INTO graph_state (bundle, sha256, state, error, built_utc, edges, note) VALUES (?,?,?,?,?,?,?)",
                       (bundle, sha256, state, error, _now(), len(edges), note))

    def fail_bundle_graph(self, bundle, sha256, error):
        """A bundle whose graph could not be built: its edges are removed (no partial edges), the failure is recorded."""
        with self._db() as db:
            db.execute("DELETE FROM edge_candidates WHERE edge_id IN (SELECT id FROM edges WHERE src_bundle=?)", (bundle,))
            db.execute("DELETE FROM edges WHERE src_bundle=?", (bundle,))
            db.execute("INSERT OR REPLACE INTO graph_state (bundle, sha256, state, error, built_utc, edges, note) VALUES (?,?,'failed',?,?,0,NULL)", (bundle, sha256, error, _now()))

    def drop_missing_graph(self, present):
        """Graph rows of bundles that are no longer inventoried as present: removed with their edges."""
        with self._db() as db:
            gone = [r[0] for r in db.execute("SELECT bundle FROM graph_state") if r[0] not in present]
            for b in gone:
                db.execute("DELETE FROM edge_candidates WHERE edge_id IN (SELECT id FROM edges WHERE src_bundle=?)", (b,))
                db.execute("DELETE FROM edges WHERE src_bundle=?", (b,))
                db.execute("DELETE FROM graph_state WHERE bundle=?", (b,))
        return gone

    def graph_summary(self):
        with self._db() as db:
            states = {r[0]: r[1] for r in db.execute("SELECT state, COUNT(*) FROM graph_state GROUP BY state")}
            res = {r[0]: r[1] for r in db.execute("SELECT resolution, COUNT(*) FROM edges GROUP BY resolution")}
            kinds = {r[0]: r[1] for r in db.execute("SELECT kind, COUNT(*) FROM edges GROUP BY kind")}
            n = db.execute("SELECT COUNT(*) FROM edges").fetchone()[0]
        return {"bundles_by_state": states, "edges": n, "by_resolution": res, "by_kind": kinds}

'''
anchor = "\n\nclass closing_commit:"
assert anchor in s
s = s.replace(anchor, "\n" + methods.rstrip("\n") + "\n" + anchor, 1)
open(p, "w", encoding="utf-8").write(s)
print("registry patched")
