"""CL: write the predictions BEFORE a launch.   python tools/fm_cl_predictions.py B|C <layout dump json> <out txt>
B: the edit test (the live profile JSON, FItness max 4x4 -> 6x4): (A) FItness 6 wide, bottom band at columns 0, 4, 10, 14, 18, 26 with TacticalEffectiveness first;
   (B) no change from H2 (stock columns 0, 4, 8, 12, 16, 24, TacticalEffectiveness first); (C) any other layout, recorded as measured.
C: the undo test (the profile file absent): the bundle's layout, Happiness first, columns 0, 4, 8, 12, 16, 24.
Every host: rect (UI units), column, row."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from skin_editor.render import preview  # noqa: E402

PROFILE = "PlayerReportOverviewComposition-Large"
SWAP = {"Happiness": "TacticalEffectiveness"}      # the custom file puts TacticalEffectiveness in the slot the bundle gives Happiness
EDIT = [{"composition": PROFILE, "cell_element_id": "FItness", "max_size": {"x": 6, "y": 4}}]


def table(out, relabel=None):
    rows = ["%-26s col %2d row %2d  rect %s" % ((relabel or {}).get(h["cell_element_id"], h["cell_element_id"]), h["col"], h["row"], [round(v, 1) for v in h["rect"]])
            for h in sorted(out["hosts"], key=lambda h: (h["row"], h["col"]))]
    return "grid %s cols x %s rows, content rect %s\n%s" % (out["cols"], out["rows"], out["content_rect"], "\n".join(rows))


def main(which, dump_path, out_path):
    dump = json.loads(Path(dump_path).read_text(encoding="utf-8-sig"))
    if which == "B":
        a = preview.profile_hosts(dump, show_tactical_effectiveness=True, max_sizes=EDIT)
        b = preview.profile_hosts(dump, show_tactical_effectiveness=True)
        text = ["CL part B predictions (written before the launch). Edit: in the live custom-layout file PlayerReportOverviewComposition-Large, FItness m_maxSize 4x4 -> 6x4 (one byte). "
                "Game stock. Rects in UI units.", "Numbers: skin_editor.render.preview.profile_hosts (rule V5+C2, J4), TacticalEffectiveness shown in the first slot as the custom file has it.", "",
                "(A) the game applies the file: FItness 6 wide, bottom band at columns 0, 4, 10, 14, 18, 26, TacticalEffectiveness first", table(a, SWAP), "",
                "(B) no change from H2 (the measured stock layout)", table(b, SWAP), "",
                "(C) any other layout: no prediction; recorded as measured with every host's rect, column and row.", ""]
    else:
        c = preview.profile_hosts(dump, show_tactical_effectiveness=False)
        text = ["CL part C prediction (written before the launch). The custom-layout file PlayerReportOverviewComposition-Large is absent (moved to the backup area, restored afterwards), game stock. "
                "The game uses the bundle's layout: Happiness is in the first slot, columns 0, 4, 8, 12, 16, 24. Rects in UI units.", "", table(c), ""]
    Path(out_path).write_text("\n".join(text), encoding="utf-8")
    print("\n".join(text))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
