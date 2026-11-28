"""Q10/Q11: Q8 with the pick restricted to "Eligibility" (it opens HomegrownStatusTool, so it shows whether the hitbox click selects).
    python tools/fm_q10.py <out-dir>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fm_q6  # noqa: E402

fm_q6.KNOWN_PAGES = ("Eligibility",)      # never Overview, Interaction or any other entry
if __name__ == "__main__":
    fm_q6.main(sys.argv[1])
