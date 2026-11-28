"""Test C safety baseline: save, game preference/config and target-file hashes.

Read-only apart from --restore, which copies the disposable Dortmund save back from
scanner\\saves-clean (the owner's rule). Writes one JSON outside the repo.

Usage:
  python docs/rea/evidence/stage-5nav/test-c-safety.py --out <json> [--restore]

Every other save is never written; any change in --compare is reported as a failure.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

HOME = Path.home()
SI_DOCS = HOME / "Documents" / "Sports Interactive" / "Football Manager 27"
SI_LOCAL = HOME / "AppData" / "Local" / "Sports Interactive" / "Football Manager 27"
SAVES = SI_DOCS / "games"
CLEAN = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\scanner\saves-clean\Manager - Borussia Dortmund.fm")
LIVE = SAVES / "Manager - Borussia Dortmund.fm"
GAME = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27")
AA = GAME / "fm_Data" / "StreamingAssets" / "aa"
PLUGIN = GAME / "BepInEx" / "plugins" / "FM27Inspector"
CONFIG = GAME / "BepInEx" / "config" / "app.hubert.fm27inspector.cfg"
TILES = AA / "StandaloneWindows64" / "ui-tileslayouts_assets_all.bundle"

PREFS_FILES = [SI_DOCS / "config.xml", SAVES / "config.xml",
               SI_LOCAL / "cloud" / "profiles" / "profiles.xml"]
PREFS_DIRS = [SI_LOCAL / "Preferences"]

# Expected launch changes (owner reclassification after Test C): the game increments its session counter on every
# launch, and BepInEx rewrites its cfg header to the loaded plugin version. These are named, never silent. The cfg
# is compared by SETTING VALUE below, so a changed setting still fails; the session counter is the only preference
# file on this list.
EXPECTED_PREFS = {str(SI_LOCAL / "Preferences" / "version 6" / "setting_user_session_count.xml"):
                  "the game's automatic session counter is incremented on every launch"}
BEP_CFG = GAME / "BepInEx" / "config" / "app.hubert.fm27inspector.cfg"
EXPECTED_CONFIG = {str(BEP_CFG):
                   "BepInEx rewrites the cfg header line to the loaded plugin version on start; settings are compared by value"}
SETTING_RE = re.compile(r"^\s*([A-Za-z][\w]*)\s*=\s*(.*?)\s*$")


def cfg_settings(path):
    """{key: value} of a BepInEx cfg: setting lines only (comments and the version header are ignored)."""
    if not path.is_file():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.lstrip().startswith("#") or "[" in line:
            continue
        m = SETTING_RE.match(line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


MAX_SNAPSHOT = 2 * 1024 * 1024
LIVE_DBCS = SI_LOCAL / "Preferences" / "version 6" / "si_live_dbcs.xml"
LIVE_DBCS_RULE = ("si_live_dbcs.xml: only lacl (the game's live-data check time, ms since 0001-01-01 UTC) may "
                  "change; id, etag and the XML structure must stay identical")


def dbcs_nodes(path):
    """[(tag, id, value)] in document order, for a value-level compare of si_live_dbcs.xml."""
    root = ET.parse(str(path)).getroot()
    out = []

    def walk(e):
        out.append((e.tag, e.get("id"), e.get("value")))
        for c in e:
            walk(c)

    walk(root)
    return out


def compare_live_dbcs(old, new):
    """(ok, reason, diff): only lacl may differ; id/etag/structure changes fail."""
    try:
        a, b = dbcs_nodes(old), dbcs_nodes(new)
    except Exception as e:
        return False, "unreadable: %s: %s" % (type(e).__name__, e), ""
    if [(t, i) for t, i, _ in a] != [(t, i) for t, i, _ in b]:
        return False, "structure changed", content_diff(old, new)
    va = {i: v for _, i, v in a}
    vb = {i: v for _, i, v in b}
    for key in ("id", "etag"):
        if va.get(key) != vb.get(key):
            return False, "%s changed" % key, content_diff(old, new)
    if va.get("lacl") != vb.get("lacl"):
        return True, "lacl changed", content_diff(old, new)
    return True, "unchanged", ""



def snapshot_files(paths, out):
    """K1: copy every small hashed preference/config file next to the run's safety JSON.

    The copy folder is `<out>.files` with a manifest mapping the original path to the stored name, so a later
    `--compare` can diff a changed file instead of only reporting two hashes.
    """
    folder = Path(str(out) + ".files")
    folder.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for i, raw in enumerate(sorted({str(p) for p in paths})):
        p = Path(raw)
        if not p.is_file() or p.stat().st_size > MAX_SNAPSHOT:
            continue
        name = "%03d-%s" % (i, p.name)
        shutil.copyfile(p, folder / name)
        manifest[str(p)] = name
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return folder


def content_diff(old, new):
    """Unified diff of two small text files; '' when unreadable or identical."""
    import difflib
    try:
        a = Path(old).read_text(encoding="utf-8", errors="replace").splitlines()
        b = Path(new).read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception as e:
        return "unreadable: %s: %s" % (type(e).__name__, e)
    return "\n".join(list(difflib.unified_diff(a, b, fromfile=str(old), tofile=str(new), lineterm=""))[:400])



def save_hashes():
    return {p.name: [p.stat().st_size, sha(p)] for p in sorted(SAVES.iterdir()) if p.is_file()}


def prefs_hashes():
    files = [p for p in PREFS_FILES if p.is_file()]
    for d in PREFS_DIRS:
        if d.is_dir():
            files.extend(p for p in d.rglob("*") if p.is_file())
    return {str(p): [p.stat().st_size, sha(p)] for p in sorted(set(files))}


def game_hashes():
    out = {}
    for p in (TILES, AA / "catalog.bin", AA / "catalog.hash", GAME / "fm_Data" / "manifest.dat",
              PLUGIN / "FM27Inspector.dll", PLUGIN / "nav-policy.json", CONFIG):
        if p.is_file():
            out[str(p)] = [p.stat().st_size, sha(p)]
    return out


def game_pids():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq fm.exe", "/FO", "CSV", "/NH"],
                       capture_output=True, text=True)
    return [int(x) for x in re.findall(r'"fm\.exe","(\d+)"', r.stdout, re.I)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--restore", action="store_true")
    ap.add_argument("--compare")
    a = ap.parse_args()
    restored = None
    if a.restore:
        if game_pids():
            raise SystemExit("refusing to restore while fm.exe is running")
        shutil.copyfile(CLEAN, LIVE)
        restored = sha(LIVE)
    now = {"utc": __import__("time").strftime("%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime()),
           "game_pids": game_pids(), "dortmund_restored_sha256": restored,
           "saves": save_hashes(), "prefs_config": prefs_hashes(), "game_files": game_hashes(),
           "cfg_settings": cfg_settings(BEP_CFG),
           "expected_changes": {**EXPECTED_PREFS, **EXPECTED_CONFIG}}
    snapshot_files([Path(k) for k in now["prefs_config"]] + [BEP_CFG], a.out)
    if a.compare:
        before = json.loads(Path(a.compare).read_text(encoding="utf-8"))
        expected = dict(before.get("expected_changes") or {})
        expected.update(now["expected_changes"])
        diffs, expected_seen = {}, {}
        for section in ("saves", "prefs_config", "game_files"):
            b, n = before.get(section) or {}, now.get(section) or {}
            for k in sorted(set(b) | set(n)):
                if b.get(k) == n.get(k):
                    continue
                if k in expected:
                    expected_seen[k] = expected[k]
                else:
                    diffs.setdefault(section, {})[k] = {"before": b.get(k), "after": n.get(k)}
        # settings are compared by VALUE; a changed value is a real failure even though the header line changed
        before_settings = before.get("cfg_settings") or {}
        if before_settings and before_settings != now["cfg_settings"]:
            changed_keys = sorted(k for k in set(before_settings) | set(now["cfg_settings"])
                                  if before_settings.get(k) != now["cfg_settings"].get(k))
            if changed_keys:
                diffs["cfg_settings"] = {k: {"before": before_settings.get(k),
                                             "after": now["cfg_settings"].get(k)} for k in changed_keys}
        now["compare_to"] = a.compare
        # K1: for a changed preference/config file, diff it against the pre-run byte copy.
        pre_folder = Path(str(a.compare) + ".files")
        try:
            manifest = json.loads((pre_folder / "manifest.json").read_text(encoding="utf-8"))
        except Exception:
            manifest = {}
        for k, rec in (diffs.get("prefs_config") or {}).items():
            name = manifest.get(k)
            rec["content_diff"] = (content_diff(pre_folder / name, k) if name
                                   else "no pre-run copy (snapshot absent)")
        # K3: si_live_dbcs.xml is a value-level expected change, not a whole-file one.
        for k in list((diffs.get("prefs_config") or {}).keys()):
            if k != str(LIVE_DBCS):
                continue
            rec = diffs["prefs_config"][k]
            name = manifest.get(k)
            if not name:
                rec["live_dbcs"] = "cannot verify id/etag: no pre-run copy"
                continue
            ok, reason, diff = compare_live_dbcs(pre_folder / name, k)
            rec["live_dbcs"] = reason
            rec["content_diff"] = diff
            if ok:
                expected_seen[k] = LIVE_DBCS_RULE
                del diffs["prefs_config"][k]
        if not diffs.get("prefs_config"):
            diffs.pop("prefs_config", None)
        now["differences"] = diffs
        now["expected_changes_seen"] = expected_seen
        now["clean"] = not diffs and not now["game_pids"]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(now, indent=1), encoding="utf-8")
    print(json.dumps({"out": a.out, "game_pids": now["game_pids"],
                      "dortmund": (now["saves"].get(LIVE.name) or [None, None])[1],
                      "clean": now.get("clean"), "differences": now.get("differences"),
                      "expected_changes_seen": now.get("expected_changes_seen")}, indent=1))


if __name__ == "__main__":
    main()
