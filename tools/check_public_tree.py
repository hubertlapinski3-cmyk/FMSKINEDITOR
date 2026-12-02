"""CLEAN1: fail when an internal note, game-derived capture or personal path is tracked."""
import re
import subprocess
import sys
from pathlib import Path

FORBIDDEN_PATHS = (
    "LEARNINGS.md",
    "docs/evidence/",
    "docs/image-map.json",
    "docs/PHASE",
    "docs/HANDOFF-",
    "docs/SESSIONS-",
    "docs/WALKTHROUGH-",
    "docs/MILESTONE-",
    "docs/RELEASE-1.1.1-DOSSIER",
    "docs/SIMPLE-MODE-PLAN",
    "docs/SKIN-BUILDER-SPEC",
    "docs/analysis-",
    "docs/fmlayout-index-",
    "docs/RENDER-FIDELITY-BRIEFING",
    "docs/S1-EYEBALL-CHECKLIST",
    "inspector/README.md",
    "tests/test_evidence_manifest.py",
)
SENSITIVE = (
    re.compile(r"C:\\\\Users\\\\", re.I),
    re.compile(r"D:\\\\drive\\\\", re.I),
    re.compile(r"FMSKINNING", re.I),
    re.compile(r"Jack Wicked", re.I),
    re.compile(r"SelectedSkin_h", re.I),
    re.compile(r"BEGIN [A-Z ]*PRIVATE KEY", re.I),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
)
TEXT_SUFFIXES = {".md", ".py", ".ts", ".tsx", ".js", ".mjs", ".json", ".yml", ".yaml",
                 ".txt", ".cs", ".csproj", ".toml", ".html", ".css", ".bat", ".ps1", ".rs"}


def findings(root=None):
    root = Path(root or ".")
    names = subprocess.check_output(["git", "-C", str(root), "ls-files"], text=True).splitlines()
    out = []
    for name in names:
        if name.replace("\\", "/") == "tools/check_public_tree.py":
            continue
        clean = name.replace("\\", "/")
        if any(clean == p or clean.startswith(p) for p in FORBIDDEN_PATHS):
            out.append((name, "forbidden path"))
            continue
        path = root / name
        if path.suffix.lower() not in TEXT_SUFFIXES or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for rx in SENSITIVE:
            if rx.search(text):
                out.append((name, "sensitive %s" % rx.pattern))
                break
    return out


def main():
    bad = findings()
    for name, why in bad:
        print("%s: %s" % (name, why))
    print("public tree: %d finding(s)" % len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
