"""Stage 3E: back up and install the ONE authorised bundle. Aborts and restores on any mismatch. Usage: python install_one_bundle.py install|restore"""
import os, sys, json, shutil, hashlib, time, subprocess
G = r"C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27"
TARGET = os.path.join(G, "fm_Data", "StreamingAssets", "aa", "StandaloneWindows64", "ui-tileslayouts_assets_all.bundle")
REPL = r"%USERPROFILE%\Documents\FMSKINSTUDIO\stage3b-test-bundles\composition\ui-tileslayouts_assets_all.bundle"
ORIG_SHA = "569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6"
REPL_SHA = "ec4876b29de9f1a6b33ef19f5901c3d07a6552687233e557c286b80559478b31"
STATE = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor\docs\rea\evidence\stage-3e\install-state.json"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 22), b""):
            h.update(c)
    return h.hexdigest()


def running():
    out = subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower()
    return "fm.exe" in out


def install():
    if running():
        sys.exit("ABORT: fm.exe is running")
    if sha(TARGET) != ORIG_SHA:
        sys.exit("ABORT: installed bundle is not the original")
    if sha(REPL) != REPL_SHA:
        sys.exit("ABORT: replacement hash differs")
    bdir = r"%USERPROFILE%\Documents\FMSKINSTUDIO\stage3e-backup-" + time.strftime("%Y%m%dT%H%M%S")
    os.makedirs(bdir)
    bpath = os.path.join(bdir, "ui-tileslayouts_assets_all.bundle")
    shutil.copy2(TARGET, bpath)
    if sha(bpath) != ORIG_SHA:
        sys.exit("ABORT: backup hash wrong; nothing was changed")
    json.dump({"backup": bpath, "backup_sha256": ORIG_SHA, "installed_at": time.strftime("%Y-%m-%d %H:%M:%S")}, open(STATE, "w"), indent=1)
    shutil.copyfile(REPL, TARGET)
    got = sha(TARGET)
    if got != REPL_SHA:
        shutil.copyfile(bpath, TARGET)
        sys.exit("ABORT: installed hash %s wrong; original restored (%s)" % (got, sha(TARGET) == ORIG_SHA))
    print("installed", got, "backup", bpath)


def restore():
    if running():
        sys.exit("ABORT: fm.exe is running; close the game first")
    st = json.load(open(STATE))
    if sha(st["backup"]) != ORIG_SHA:
        sys.exit("ABORT: backup no longer verifies")
    shutil.copyfile(st["backup"], TARGET)
    got = sha(TARGET)
    print("restored", got, "ok" if got == ORIG_SHA else "MISMATCH")
    if got != ORIG_SHA:
        sys.exit(1)


{"install": install, "restore": restore}[sys.argv[1]]()
