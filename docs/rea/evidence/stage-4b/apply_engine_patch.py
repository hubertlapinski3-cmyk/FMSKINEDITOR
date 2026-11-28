"""Stage 4B: wire the new read-only services into the engine and the method table (one-time source edit, kept as evidence)."""
R = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\skin_editor"
s = open(R + r"\engine.py", encoding="utf-8").read()
old_start = '''    def start_job(self, label, fn):
        """Queue fn(progress) as a job; returns its legacy view ({running, label, progress, error, result, id}). Jobs run one at
        a time in submission order (they share the workspace and UnityPy is not re-entrant)."""
        return self.jobs.submit(label, fn).legacy()'''
new_start = '''    def start_job(self, label, fn, cancellable=False):
        """Queue fn(progress) as a job; returns its legacy view ({running, label, progress, error, result, id}). Jobs run one at
        a time in submission order (they share the workspace and UnityPy is not re-entrant). A cancellable job can be stopped while running (`progress.cancelled()`)."""
        return self.jobs.submit(label, fn, cancellable).legacy()'''
assert old_start in s
s = s.replace(old_start, new_start, 1)
new = '''    # ---- Stage 4B: installation profile, bundle inventory, asset registry (READ ONLY; nothing here writes a game folder)
    def _profile(self, install_id=None):
        from . import gameinstall
        try:
            return gameinstall.get(self.ws, install_id)
        except KeyError:
            if install_id or not self.info:
                raise
            return gameinstall.save(self.ws, gameinstall.describe_install(self.info["game_dir"], "installed", self._game_build()))

    def _registry(self, install_id=None):
        from . import registry
        p = self._profile(install_id)
        return p, registry.Registry.for_install(self.ws, p["install_id"])

    def install_profile_get(self, q, b):
        """The stored profile of the installation (the active one, or install_id), its problems and how the folder differs now from it."""
        from . import gameinstall
        d = gameinstall.load_all(self.ws)
        if not d["installs"] and not self.info:
            return {"active": None, "installs": [], "profile": None, "problems": [], "drift": []}
        p = self._profile(b.get("install_id"))
        d = gameinstall.load_all(self.ws)
        return {"active": d["active"], "installs": [{"install_id": k, "role": v.get("role"), "game_dir": v.get("game_dir")} for k, v in d["installs"].items()],
                "profile": p, "problems": gameinstall.validate(p), "drift": gameinstall.drift(p)}

    def install_profile_select(self, q, b):
        """Describe a game folder (default: the folder in use) and store the profile; nothing is written to the game folder."""
        from . import gameinstall
        folder = b.get("game_dir") or (self.info or {}).get("game_dir")
        if not folder:
            raise RuntimeError("no game folder selected")
        try:
            prof = gameinstall.describe_install(folder, b.get("role") or "installed", b.get("game_build") or self._game_build())
        except gameinstall.ProfileError as e:
            raise ValueError(str(e))
        gameinstall.save(self.ws, prof)
        return {"profile": prof, "problems": gameinstall.validate(prof)}

    def inventory_status(self, q, b):
        p, reg = self._registry(b.get("install_id"))
        return dict(reg.summary(), install_id=p["install_id"], last_inventory_utc=p.get("last_inventory_utc"))

    def inventory_scan(self, q, b):
        """Job: inventory every bundle of the installation into the registry (read only; cancellable). verify=true hashes every file again."""
        from . import gameinstall, inventory
        p, reg = self._registry(b.get("install_id"))
        verify, days = bool(b.get("verify")), int(b.get("max_unverified_days", 7))

        def fn(prog):
            from .api.jobs import Cancelled
            drift = gameinstall.drift(p)
            try:
                out = inventory.scan(reg, p["aa_roots"], verify=verify, max_unverified_days=days, progress=prog, cancel=prog.cancelled)
            except inventory.ScanCancelled as e:
                raise Cancelled(dict(e.summary, install_id=p["install_id"], drift=drift))
            gameinstall.touch_inventory(self.ws, p["install_id"])
            return dict(out, install_id=p["install_id"], drift=drift)
        return self.start_job("scanning bundles", fn, cancellable=True)

    def inventory_list(self, q, b):
        p, reg = self._registry(b.get("install_id"))
        r = reg.list_bundles(b.get("q"), b.get("state"), b.get("kind"), b.get("crc_status"), int(b.get("limit", 200)), int(b.get("offset", 0)))
        return dict(r, install_id=p["install_id"])

    def inventory_get(self, q, b):
        p, reg = self._registry(b.get("install_id"))
        rec = reg.get_bundle(b["path"])
        if rec is None:
            raise KeyError("no such bundle in the inventory: " + b["path"])
        rec["asset_types"] = reg.type_counts(b["path"])
        return rec

    def registry_search(self, q, b):
        p, reg = self._registry(b.get("install_id"))
        r = reg.search_assets(b.get("q"), b.get("type"), b.get("bundle"), b.get("guid"), b.get("path_id"), b.get("panel_id"), b.get("ref_guid"),
                              int(b.get("limit", 100)), int(b.get("offset", 0)))
        return dict(r, install_id=p["install_id"])

    def registry_get(self, q, b):
        p, reg = self._registry(b.get("install_id"))
        a = reg.get_asset(b["bundle"], b["cab"], b["path_id"])
        if a is None:
            raise KeyError("no such asset in the registry: %s / %s / %s" % (b["bundle"], b["cab"], b["path_id"]))
        return a

'''
marker = "    def backups(self, q, b):"
assert marker in s and "def inventory_scan" not in s
s = s.replace(marker, new + marker, 1)
open(R + r"\engine.py", "w", encoding="utf-8").write(s)

m = open(R + r"\api\methods.py", encoding="utf-8").read()
rows = '''    ("install.profile.get", None, {"install_id": "str?"}, "install_profile_get", "call", "The stored installation profile (build, catalog, integrity files), its problems and how the folder differs now. Read only."),
    ("install.profile.select", None, {"game_dir": "str?", "role": ("opt", ("enum", ["installed", "copy", "test", "production"])), "game_build": "str?"}, "install_profile_select", "call", "Describe a game folder and store its profile (nothing is written to the game folder)."),
    ("inventory.scan", None, {"install_id": "str?", "verify": "bool?", "max_unverified_days": "int?"}, "inventory_scan", "job", "Inventory every bundle of the installation into the registry: size, hashes, uncompressed CRC-32, CAB, objects, dependencies, asset index. Read only, cancellable, incremental."),
    ("inventory.status", None, {"install_id": "str?"}, "inventory_status", "call", "Bundle counts by state, asset count and the last scan."),
    ("inventory.list", None, {"install_id": "str?", "q": "str?", "state": "str?", "kind": "str?", "crc_status": "str?", "limit": "int?", "offset": "int?"}, "inventory_list", "call", "The inventoried bundles, filtered, paged."),
    ("inventory.get", None, {"install_id": "str?", "path": "str"}, "inventory_get", "call", "One bundle record with its asset type counts."),
    ("registry.search", None, {"install_id": "str?", "q": "str?", "type": "str?", "bundle": "str?", "guid": "str?", "path_id": "id?", "panel_id": "str?", "ref_guid": "str?", "limit": "int?", "offset": "int?"}, "registry_search", "call", "Search the asset index by name, type, bundle, GUID, path id, panel id or referenced GUID."),
    ("registry.get", None, {"install_id": "str?", "bundle": "str", "cab": "str", "path_id": "id"}, "registry_get", "call", "One asset row by its key (bundle, CAB, path id)."),
'''
anchor = '    ("install.bundles",'
assert anchor in m and "inventory.scan" not in m
m = m.replace(anchor, rows + anchor, 1)
m = m.replace('("jobs.cancel", None, {"id": "str"}, None, "call", "Cancel a job that has not started."),', '("jobs.cancel", None, {"id": "str"}, None, "call", "Cancel a job that has not started, or ask a running cancellable job (an inventory scan) to stop."),')
open(R + r"\api\methods.py", "w", encoding="utf-8").write(m)
print("patched")
