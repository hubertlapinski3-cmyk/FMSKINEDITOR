"""Measure the in-app layout builder's cancel latency on archived set C (read only).

Starts a build with a progress callable, asks for cancel at 30% progress, and records the time from the cancel
request to `ScanCancelled` (i.e. how long the UI would keep showing 'cancelling'). Nothing is imported.

Run: .\\.venv\\Scripts\\python.exe docs/rea/evidence/stage-5layout/layout-scan-cancel-timing.py
"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from skin_editor import layout_scan      # noqa: E402

SETC = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-C-ccf4d25f\StandaloneWindows64")


class Progress:
    def __init__(self, cancel_at=0.30):
        self.cancel_at = cancel_at
        self.cancel_requested = None
        self.last = (None, 0.0)

    def __call__(self, message, fraction):
        self.last = (message, fraction)
        if self.cancel_requested is None and fraction >= self.cancel_at:
            self.cancel_requested = time.time()

    def cancelled(self):
        return self.cancel_requested is not None


p = Progress()
t0 = time.time()
try:
    layout_scan.build_dump(SETC, "27.1.0.2505117", progress=p)
    print("NOT CANCELLED (the build finished first)")
except layout_scan.ScanCancelled:
    stopped = time.time()
    print("cancel requested at %.2fs (progress %.0f%%, %s)"
          % (p.cancel_requested - t0, p.last[1] * 100, p.last[0]))
    print("stopped %.3fs after the request; nothing imported" % (stopped - p.cancel_requested))
