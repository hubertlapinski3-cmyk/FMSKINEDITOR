"""SC2: write the predictions for the first profile edit (FItness m_maxSize 4x4 -> 6x4 on PlayerReportOverviewComposition-Large) BEFORE the run.
    python tools/fm_profile_edit1_predictions.py <layout dump json> <out txt>
Every host's rect (UI units: x, y, w, h), column and row for (A) the J4 preview with the edit and (B) no effect (the stock layout, as measured in H2 and I2).
(C) any other layout is not predicted; it is recorded as measured.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from skin_editor.render import preview                                          # noqa: E402

PROFILE = "PlayerReportOverviewComposition-Large"
EDIT = [{"composition": PROFILE, "cell_element_id": "FItness", "max_size": {"x": 6, "y": 4}}]


def table(out):
    rows = ["%-26s col %2d row %2d  rect %s" % (h["cell_element_id"], h["col"], h["row"], [round(v, 1) for v in h["rect"]])
            for h in sorted(out["hosts"], key=lambda h: (h["row"], h["col"]))]
    return "grid %s cols x %s rows, content rect %s\n%s" % (out["cols"], out["rows"], out["content_rect"], "\n".join(rows))


def main(dump_path, out_path):
    dump = json.loads(Path(dump_path).read_text(encoding="utf-8-sig"))
    a = preview.profile_hosts(dump, max_sizes=EDIT)
    b = preview.profile_hosts(dump)
    text = ["Profile edit 1 predictions (written before the run). Edit: FItness m_maxSize 4x4 -> 6x4 on %s. Rects are UI units (x, y, w, h)." % PROFILE,
            "Source of the numbers: skin_editor.render.preview.profile_hosts (the J4 expanding layout, rule V5+C2), stock layout dump of set C.", "",
            "(A) the edit takes effect, as the J4 preview shows it; the bottom band is at columns 0, 4, 10, 14, 18, 26 with FItness 6 wide",
            table(a), "",
            "(B) the edit has no effect: the same as the measured stock layout (H2 and I2)", table(b), "",
            "(C) any other layout: no prediction. It is recorded as measured, with every host's rect, column and row, and compared with (A) and (B).", ""]
    Path(out_path).write_text("\n".join(text), encoding="utf-8")
    print("\n".join(text))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
