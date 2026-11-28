"""Freeze the engine into a one-dir PyInstaller bundle: the sidecar the Studio shell starts, so the user needs no Python, venv or pip.

    python tools/freeze_engine.py [--out DIR] [--name NAME]

Output: <out>/<name>/<name>[.exe] plus its _internal folder. Data the engine reads at run time is bundled under the same relative names
`config.resource_root()` already expects (frontend/, data/, docs/INGAME-CHECKLIST.md). Build on the platform you ship for: PyInstaller does not cross-compile
(macOS and Linux builds run on macOS and Linux; see docs/PHASE8-PLAN.md)."""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def command(out, name):
    sep = os.pathsep
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--console", "--name", name,
           "--distpath", str(out), "--workpath", str(out / "_work"), "--specpath", str(out / "_work"),
           "--paths", str(ROOT),
           "--add-data", "%s%sfrontend" % (ROOT / "frontend", sep),
           "--add-data", "%s%sdata" % (ROOT / "data", sep),
           "--add-data", "%s%sdocs" % (ROOT / "docs" / "INGAME-CHECKLIST.md", sep),
           "--add-data", "%s%sdocs/rea/data" % (ROOT / "docs" / "rea" / "data", sep),
           "--add-data", "%s%s%s" % (ROOT / "docs" / "rea" / "plans" / "ALL1-PANELS.md", sep, "docs/rea/plans"),
           "--add-data", "%s%sskin_editor/render" % (ROOT / "skin_editor" / "render" / "pitch.json", sep),      # measured cell pitch (M3), read by render.pitch
           "--add-data", "%s%sskin_editor" % (ROOT / "skin_editor" / "build_stamp.json", sep),   # the commit + build time, read by buildinfo
           # UnityPy loads its typetree and resource files by path, and texture codecs are C extensions imported by name
           "--collect-all", "UnityPy", "--collect-all", "texture2ddecoder", "--collect-all", "etcpak",
           "--collect-all", "astc_encoder", "--collect-all", "archspec",            # the ASTC codec asks archspec for the CPU type, and archspec reads json data files: without them every ASTC picture (the icons) failed in the installed app
           "--exclude-module", "fmod_toolkit", "--exclude-module", "pyfmodex",       # no audio: skin_editor/frozen.py stands in for fmod_toolkit, and FMOD is not shipped
           "--hidden-import", "skin_editor.api.methods", "--hidden-import", "skin_editor.frozen", "--hidden-import", "skin_editor.table_usage", "--hidden-import", "skin_editor.userdirs",
           str(ROOT / "tools" / "engine_entry.py")]
    return cmd


def pinned_pyinstaller():
    """The PyInstaller version requirements-build.txt pins (the 1.2.0 gate item)."""
    import re
    for line in (ROOT / "requirements-build.txt").read_text(encoding="utf-8").splitlines():
        m = re.fullmatch(r"\s*pyinstaller==([\w.]+)\s*", line, re.I)
        if m:
            return m.group(1)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "build-sidecar"))
    ap.add_argument("--name", default="fm-skin-engine")
    ap.add_argument("--any-pyinstaller", action="store_true", help="build with whatever PyInstaller is installed (a local experiment; never for a release)")
    a = ap.parse_args()
    import PyInstaller
    resolved, pinned = PyInstaller.__version__, pinned_pyinstaller()
    print("PyInstaller resolved: %s (pinned: %s), Python %s" % (resolved, pinned, sys.version.split()[0]), flush=True)       # into the build log, every build
    if resolved != pinned and not a.any_pyinstaller:
        print("PyInstaller %s is not the pinned %s: install requirements-build.txt (or pass --any-pyinstaller for a local experiment)" % (resolved, pinned))
        return 2
    out = Path(a.out).resolve()
    if (out / a.name).exists():
        shutil.rmtree(out / a.name)
    sys.path.insert(0, str(ROOT))
    from skin_editor import buildinfo                                    # the freeze writes the stamp the app's About and app.state report
    stamp = buildinfo.write()
    print("build stamp: %s built %s" % (stamp["commit"] or "(no commit)", stamp["built"]), flush=True)
    try:
        r = subprocess.run(command(out, a.name), cwd=str(ROOT))
    finally:
        buildinfo.clear()
    if r.returncode:
        return r.returncode
    exe = out / a.name / (a.name + (".exe" if sys.platform == "win32" else ""))
    print("frozen engine:", exe, "(exists)" if exe.is_file() else "(MISSING)")
    if not exe.is_file():
        return 1
    st = subprocess.run([str(exe), "--selftest"], cwd=str(ROOT))      # every frozen build is self-tested, a local one included: the picture code must import and a failed call must leave its traceback
    if st.returncode:
        print("THE FROZEN ENGINE'S SELF-TEST FAILED: do not ship this build")
        return st.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
