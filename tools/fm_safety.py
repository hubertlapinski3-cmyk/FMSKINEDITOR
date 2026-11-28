"""Run the K1/K3 safety tool: snapshot hashed pref/config files, then diff them after the run."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from skin_editor import config as se_config  # noqa: E402

SCRIPT = ROOT / "docs" / "rea" / "evidence" / "stage-5nav" / "test-c-safety.py"
CFG = Path(se_config.load()["game_dir"]) / "BepInEx" / "config" / "app.hubert.fm27inspector.cfg"
BASELINE_WINDOWED = ROOT / "tools" / "cfg_baseline.json"
BASELINE = ROOT / "tools" / "cfg_baseline_fullscreen.json"
REG_PATH = r"Software\Sports Interactive\Football Manager 27"


def cfg_settings(path=CFG):
    import re
    out = {}
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("["):
            continue
        m = re.match(r"^([A-Za-z]\w*)\s*=\s*(.*)$", s)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def registry_display_settings(keys):
    """Read-only lookup of FM27 display/scaling keys in HKCU; never writes to the Registry."""
    import winreg
    out = {}
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG_PATH, 0, winreg.KEY_READ) as reg:
        for k in keys:
            try:
                val, _ = winreg.QueryValueEx(reg, k)
            except FileNotFoundError:
                out[k] = None
                continue
            if isinstance(val, (bytes, bytearray)):
                val = val.rstrip(b"\x00").decode("utf-8", errors="replace")
            out[k] = val
    return out


def cfg_guard(baseline_path=BASELINE):
    """V1b/FS1: refuse a launch when any BepInEx cfg or Registry display setting differs from baseline."""
    import json
    base = json.loads(Path(baseline_path).read_text(encoding="utf-8"))
    reg_expected = base.get("registry") if isinstance(base.get("registry"), dict) else None
    cfg_expected = {k: v for k, v in base.items() if k != "registry"}
    now = cfg_settings()
    changed = sorted(k for k in set(cfg_expected) | set(now) if cfg_expected.get(k) != now.get(k))
    if changed:
        raise SystemExit("cfg_guard: settings differ from the baseline: " + ", ".join(
            "%s (%r != %r)" % (k, cfg_expected.get(k), now.get(k)) for k in changed))
    if reg_expected:
        reg_now = registry_display_settings(sorted(reg_expected))
        reg_changed = sorted(k for k in reg_expected if reg_expected.get(k) != reg_now.get(k))
        if reg_changed:
            raise SystemExit("cfg_guard: registry display settings differ from baseline: " + ", ".join(
                "%s (%r != %r)" % (k, reg_expected.get(k), reg_now.get(k)) for k in reg_changed))
    return True


def pre(out):
    """Snapshot saves/prefs/config before a launch; raises on a non-zero exit."""
    subprocess.run([sys.executable, str(SCRIPT), "--out", str(out)], check=True, capture_output=True, text=True)


def post(pre_path, out, restore=True):
    """Hash after the launch, compare to `pre_path`, diff changed files, optionally restore the save."""
    cmd = [sys.executable, str(SCRIPT), "--out", str(out), "--compare", str(pre_path)]
    if restore:
        cmd.append("--restore")
    return subprocess.run(cmd, check=True, capture_output=True, text=True)
