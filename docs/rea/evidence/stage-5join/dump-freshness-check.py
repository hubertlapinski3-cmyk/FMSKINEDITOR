"""Review-point check: is the stored B-era layout dump fresh against the re-read C snapshot?

Read only on the game. Prints the staleness verdict for the stored dump, cross-checks the two snapshot
bundles against the LIVE file hashes (not only the recorded reference), and validates the C dump.
Run with the app's own venv:  .\\.venv\\Scripts\\python.exe docs/rea/evidence/stage-5join/dump-freshness-check.py
"""
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))      # the repo root (skin-editor)

from skin_editor import config as config_mod, layout_dump as layout_dump

WORKSPACE_SNAPSHOT = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\studio-workspace-SNAPSHOT-20261117")
C_DUMP = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ws = config_mod.workspace(config_mod.load())
    ref = (ws.vanilla_manifest() or {}).get("reference") or {}
    print("snapshot reference: catalog %s, %d bundles" % (ref.get("catalog_hash", "")[:12], len(ref.get("bundles", {}))))

    stored = json.loads((ws.layout / "current.json").read_text(encoding="utf-8-sig"))
    print("stored dump: build %s, catalog %s" % (stored["meta"]["game_build"], stored["meta"]["source"]["catalog_hash"][:12]))
    print("stored dump staleness:", layout_dump.staleness(stored["meta"], ws)["status"])

    src = stored["meta"]["source"]
    for name, dump_hash in sorted(src["bundles"].items()):
        live = ws.vanilla / name
        if not live.is_file():
            continue
        h = sha(live)
        ref_hash = ref.get("bundles", {}).get(name)
        print("%s: dump %s | reference %s | live file %s" % (name, dump_hash[:12], (ref_hash or "MISSING")[:12], h[:12]))
        assert ref_hash == h, "snapshot file %s does not match the recorded reference" % name

    c_dump = json.loads(C_DUMP.read_text(encoding="utf-8-sig"))
    errs, total = layout_dump.validate(c_dump)
    print("C dump: build %s, catalog %s, validate errors %d" % (c_dump["meta"]["game_build"], c_dump["meta"]["source"]["catalog_hash"][:12], total))
    st = layout_dump.staleness(c_dump["meta"], ws)
    print("C dump staleness:", st["status"], st["message"][:160])
    missing = [n for n in c_dump["meta"]["source"]["bundles"] if n not in ref.get("bundles", {})]
    diff = [n for n, h in c_dump["meta"]["source"]["bundles"].items() if n in ref.get("bundles", {}) and ref["bundles"][n] != h]
    print("C dump bundles missing from reference: %s; differing: %s" % (missing, diff))
    assert not errs and st["status"] == "fresh" and not missing and not diff


if __name__ == "__main__":
    main()
