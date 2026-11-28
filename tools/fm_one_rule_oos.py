"""C4 step 4b (offline): the frozen one-rule candidate (V5 rows + C2 columns, commit cdd1764) on compositions that were
not among AA1's 10. The rule is NOT changed here.   python tools/fm_one_rule_oos.py <session-folder>"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from skin_editor.render import screen  # noqa: E402
import fm_one_rule as one  # noqa: E402
import fm_rules_on_profile as z  # noqa: E402

AA1_TEN = {"PlayerReportPersonal-Large", "PlayerContractUserOwnedNoWorkPermitGridComposition-Large",
           "ContractNegotiationPromisesGridComposition_Large", "InjuryHistoryCardGridComposition",
           "PlayerReportFitnessCardGridComposition-Large", "PlayingTimeCardGridComposition-Large",
           "CoachReportCardGridComposition-Large", "PersonBiographyCardGridComposition-Large",
           "SquadComposition-Large", "PlayerReportOverviewComposition-Large"}


def main(argv):
    folder = Path(argv[1])
    a = screen.Assembler(json.loads(z.DUMP.read_text(encoding="utf-8-sig")))
    con = sqlite3.connect("file:%s?mode=ro" % z.SQLITE, uri=True)
    out = []
    for pc in json.loads((folder / "panel-compositions.json").read_text(encoding="utf-8")):
        comp = pc.get("composition")
        if not comp or comp in AA1_TEN:
            continue
        rect, hosts = z.measured_for(folder, pc["panel"])
        if not hosts:
            continue
        reflow = con.execute("select reflow_mode from compositions where name=?", (comp,)).fetchone()[0]
        grid, placed, pred = one.predict(a, comp, "V5", rect, reflow, one.tall_configs(con, comp), "equal")
        rows, ok = z.compare(hosts, pred)
        out.append({"panel": pc["panel"], "composition": comp, "status": pc["status"], "hosts": len(hosts), "pass": ok,
                    "worst": max((r.get("max") or 0) for r in rows), "rows": rows})
    (folder / "one-rule-oos.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("written:", folder / "one-rule-oos.json", len(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
