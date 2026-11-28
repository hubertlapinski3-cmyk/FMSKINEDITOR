"""Independent check of atlas/contract-elements.json: for each expected rule, print the sheet as USS text (skin_editor.ussprint) and read the recorded line.
It does not use the code that picked the elements: it asserts that the selector is literally one of the comma-separated selectors on that line and that the one property is literally declared
inside that rule's braces. Exit 0 when all pass.   python tools/check_contract_elements.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from skin_editor import atlas, config, ussprint  # noqa: E402


def main():
    ws = config.Workspace(config.default_workspace())
    dump = json.loads((ws.layout / "current.json").read_text(encoding="utf-8"))
    aa = json.loads((ws.root / "config.json").read_text(encoding="utf-8"))["aa_dir"]
    sheets, _ = atlas.collect_sheets(ws, aa, dump["meta"]["source"])
    sel = json.loads((ROOT / "atlas" / "contract-elements.json").read_text(encoding="utf-8"))
    ok = 0
    allel = [dict(e, role="scored") for e in sel["scored"]] + [dict(e, role="recorded") for e in sel["recorded"]]
    for e in allel:
        r = e["expected_rule"]
        sh = next(s for s in sheets if (s["bundle"], s["name"], s["ordinal"]) == (r["sheet_bundle"], r["sheet"], r["sheet_ordinal"]))
        lines = ussprint.print_sheet(sh).splitlines()
        head = lines[r["line"] - 1]
        body = []
        for ln in lines[r["line"]:]:
            if ln.strip() == "}":
                break
            body.append(ln.strip())
        good = r["selector"] in [x.strip() for x in head.rstrip(" {").split(", ")] and any(b.startswith(e["property"] + ":") for b in body)
        ok += good
        print("%-4s %-7s %-34s line %-6d %s" % ("OK" if good else "FAIL", e["role"], e["element"][:34], r["line"], head[:90]))
    print("%d of %d expected rules found literally at their recorded line" % (ok, len(allel)))
    return 0 if ok == len(allel) else 1


if __name__ == "__main__":
    sys.exit(main())
