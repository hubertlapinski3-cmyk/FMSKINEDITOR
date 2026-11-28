"""R4 step 3 (offline): methods that handle a row being chosen, on SIDropdown, DropdownRow, StreamedDropdownList and their base types.
Names and existence come from the il2cpp metadata record in rea-game-derived (every listed method is cross-checked there);
full signatures come from the interop assembly generated from the same metadata (`tools/rowhandlers`), because the il2cpp record
stores parameter types as indices into a type table that has no names.
    python tools/fm_row_handlers.py <il2cpp.json> <out.md>"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from skin_editor import config  # noqa: E402


def main(src, out):
    n = json.load(open(src, encoding="utf-8"))["records"][0]["normalized_result"]
    idx = {(t["namespace"] + "." + t["name"]): i for i, t in enumerate(n["types"])}
    names = {}
    for m in n["methods"]:
        names.setdefault(m["declaring_type"], set()).add(m["name"])
    game = Path(config.load()["game_dir"]) / "BepInEx"
    r = subprocess.run(["dotnet", "run", "--project", str(ROOT / "tools" / "rowhandlers"), "--", str(game / "interop"), str(game / "core")],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    rows, missing = [], []
    for line in r.stdout.splitlines():
        t, sig = line.split("\t", 1)
        if sig.startswith("#"):
            rows.append((t, sig))
            continue
        name = sig.split("(")[0].split(" ")[-1]
        if name not in names.get(idx[t], ()):
            missing.append((t, name))
        rows.append((t, sig))
    with open(out, "w", encoding="utf-8") as f:
        f.write("| type | signature |\n|---|---|\n")
        for t, s in rows:
            f.write("| %s | %s |\n" % (t, ("`%s`" % s) if not s.startswith("#") else s[1:]))
        f.write("\nNot found in the il2cpp evidence: %s\n" % (missing or "none (every listed method is in the metadata record)"))
    print(len(rows), "rows;", len(missing), "missing from the evidence")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
