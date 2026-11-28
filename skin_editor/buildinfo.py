"""The build stamp: the commit and UTC build time baked into the frozen engine sidecar.

`tools/freeze_engine.py` writes build_stamp.json next to this file before PyInstaller runs; the
committed file is `{}` so a source checkout reports an empty stamp instead of a stale one."""
import datetime
import json
import subprocess
from pathlib import Path

STAMP = Path(__file__).with_name("build_stamp.json")


def read():
    try:
        d = json.loads(STAMP.read_text(encoding="utf-8"))
    except Exception:
        d = {}
    return {"commit": str(d.get("commit") or ""), "built": str(d.get("built") or "")}


def write(commit=None, built=None):
    """Write the stamp (called by the freeze script). Without arguments: the repo's HEAD and now."""
    if commit is None:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(STAMP.parent.parent),
                                capture_output=True, text=True).stdout.strip()
    if built is None:
        built = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    STAMP.write_text(json.dumps({"commit": commit, "built": built}), encoding="utf-8")
    return {"commit": commit, "built": built}


def clear():
    STAMP.write_text("{}", encoding="utf-8")
