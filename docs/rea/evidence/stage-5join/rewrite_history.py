"""Rebuild stage5-local's commits WITHOUT the game-derived files (Check B's sweep included).

Rebuilds from 2f377fc: commit 1 = the protected files at their FINAL versions (with the disclosure), commit 2
= everything else with the game-derived files excluded, commit 3 = rea.md. Then rename, expire, prune, verify."""
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent
GAME_DERIVED = (
    "docs/rea/evidence/fm27-set-c-il2cpp-20261117.json",
    "docs/rea/evidence/stage-5join/reach-full-index.json",
    "docs/rea/STAGE-2D-SQUADSCREEN-STYLING-MAP.md",
    "docs/rea/evidence/stage-3d/native/addresses.json",
    "docs/rea/evidence/stage-3d/native/callees.json",
    "docs/rea/evidence/stage-3d/native/images.txt",
    "docs/rea/evidence/stage-5join/goldenboy-diff.json",
    "docs/rea/stage-3b-catalog-records.json",
)
PROTECTED = ("skin_editor/render/assets.py", "skin_editor/render/guids.py", "skin_editor/render/layouts.py",
             "skin_editor/render/sheets.py", "skin_editor/uidoc/build.py", "skin_editor/uidoc/model.py",
             "skin_editor/uidoc/composition.py", "skin_editor/uidoc/inventory.py", "skin_editor/uxml.py",
             "skin_editor/asset_hash.py", "tests/test_uidoc.py")


def run(*args, cwd=None):
    r = subprocess.run(args, cwd=cwd or REPO, capture_output=True)
    out = (r.stdout + r.stderr).decode("utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError("git %s failed:\n%s" % (" ".join(args), out))
    return out


def main():
    branch = run("git", "branch", "--show-current").strip()
    assert branch == "stage5-local", "must start on stage5-local, on: %s" % branch
    run("git", "add", "-A")
    assert not run("git", "status", "--short").strip(), "tree must be clean"
    run("git", "checkout", "-q", "-b", "stage5-rebuild", "2f377fc")
    run("git", "status", "--short")                       # settle the index (the transient pathspec error)
    # commit 1: the protected files, in ONE checkout command
    run("git", "checkout", "stage5-local", "--", *PROTECTED)
    run("git", "add", *PROTECTED)
    run("git", "commit", "-q", "-F", "msg1.txt")
    prot = run("git", "rev-parse", "HEAD").strip()
    # commit 2: everything else
    run("git", "checkout", "stage5-local", "--", ".")
    removed = []
    for f in GAME_DERIVED:
        p = Path(REPO) / f
        if p.exists():
            p.unlink()
            removed.append(f)
    run("git", "add", "-A")
    run("git", "commit", "-q", "-F", "msg2.txt")
    mid = run("git", "rev-parse", "HEAD").strip()
    # commit 3: rea.md
    run("git", "checkout", "stage5-local", "--", "rea.md")
    run("git", "add", "rea.md")
    run("git", "commit", "-q", "-m", "rea.md: the consistency pass, the safety-net record, the game-derived correction and the Check B sweep")
    final = run("git", "rev-parse", "HEAD").strip()
    diff = run("git", "diff", "stage5-local", "HEAD", "--name-status")
    unexpected = [l for l in diff.splitlines()
                  if not any(g in l for g in GAME_DERIVED) and ".pointer.txt" not in l]
    assert not unexpected, "unexpected tree differences:\n%s" % "\n".join(unexpected[:10])
    for f in GAME_DERIVED:
        assert not run("git", "ls-tree", "-r", "HEAD", "--", f).strip(), "still in tree: %s" % f
    run("git", "branch", "-m", "stage5-rebuild", "stage5-new")
    run("git", "branch", "-D", "stage5-local")
    run("git", "branch", "-m", "stage5-new", "stage5-local")
    run("git", "reflog", "expire", "--expire=now", "--all")
    run("git", "gc", "--prune=now", "--quiet")
    for f in GAME_DERIVED:
        assert not run("git", "log", "--all", "--oneline", "--", f).strip(), "reachable: %s" % f
    print("rebuilt: protected %s, stage5 %s, rea %s" % (prot[:12], mid[:12], final[:12]))
    print("removed from history: %d files; branch stage5-local; gc done" % len(removed))


if __name__ == "__main__":
    main()
