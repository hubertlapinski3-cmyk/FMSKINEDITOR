"""SC2: build the M1 package (FItness on PlayerReportOverviewComposition-Large, m_maxSize 4x4 -> 6x4) from archived stock set C with the recorded
test-only override, twice; print the package path, sha256, the leaf diff and the determinism result. Offline: no game folder, no install.
    python tools/fm_m1_package.py <out dir outside the repo> <evidence json>
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from skin_editor import playops, tiles                                       # noqa: E402
from tests.test_build5g import Fixture, SETC, _build                          # noqa: E402

PROFILE, BUNDLE = "PlayerReportOverviewComposition-Large", "ui-tileslayouts_assets_all.bundle"
OVERRIDE = {"overrides": ["SetCellMaxSize"], "allow_candidates": ["SetCellMaxSize"]}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(out_dir, evidence):
    f = Fixture.get()
    out = Path(out_dir)
    builds = []
    for name in ("build-1", "build-2"):
        op = playops.cell_max_size_operation(f["dump"], PROFILE, "FItness", 6, 4)
        repo = _build(Fixture.session(op), test_only=OVERRIDE)
        dest = out / name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(repo["outputs"]["built_dir"], dest)
        builds.append((repo, dest))
    repo, dest = builds[0]
    import UnityPy
    pid = int(f["comps"][PROFILE]["path_id"])
    pick = lambda p: next(o for o in UnityPy.load(str(p)).objects if o.path_id == pid).read_typetree()   # noqa: E731
    vt, bt = pick(SETC / BUNDLE), pick(dest / BUNDLE)
    leaves = tiles._leaf_diffs(vt, bt)
    detail = []
    for p in leaves:
        parts = [x for x in p.split("/") if x]
        a, b = vt, bt
        for part in parts:
            if "[" in part:
                k, i = part[:-1].split("[")
                a, b = a[k][int(i)], b[k][int(i)]
            else:
                a, b = a[part], b[part]
        detail.append({"path": p, "stock": a, "built": b})
    same = (builds[0][1] / BUNDLE).read_bytes() == (builds[1][1] / BUNDLE).read_bytes()
    pkg = dest / "package.json" if (dest / "package.json").is_file() else None
    rec = {"change": "FItness m_maxSize 4x4 -> 6x4 on %s" % PROFILE, "override": OVERRIDE, "package": str(pkg) if pkg else None,
           "built_dir": str(dest), "bundle": str(dest / BUNDLE), "bundle_sha256": sha(dest / BUNDLE), "stock_sha256": sha(SETC / BUNDLE),
           "leaf_diff": detail, "cell_check_ok": repo["cell_check"]["ok"], "second_build_sha256": sha(builds[1][1] / BUNDLE),
           "byte_identical": same, "outputs": repo["outputs"]}
    Path(evidence).write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    print(json.dumps({k: rec[k] for k in ("package", "built_dir", "bundle_sha256", "stock_sha256", "leaf_diff", "cell_check_ok", "byte_identical")}, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
