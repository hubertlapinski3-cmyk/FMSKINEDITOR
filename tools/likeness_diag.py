"""Developer-only diagnostic likeness scorer (moved out of shipped skin_editor/nav.py in UIX4).

UIX3 calibration showed that the 64x36 blurred ZNCC + RGB L1 + edge-cosine metric failed:
negative pairs (different tiles) reached 1.000 (p90 0.592) while positive cross-profile pairs
had a median of 0.549. Kept here solely for offline developer diagnostics, never shipped in UI.
"""
import math
from PIL import Image, ImageFilter

DIAG_THRESHOLDS = {"close": 0.70, "rough": 0.45}


def score_images(cutout_img, rebuilt_img):
    """Return raw diagnostic similarity metrics between two PIL images."""
    w, h = 64, 36
    cap_rgb = cutout_img.convert("RGB").resize((w, h), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(0.8))
    reb_rgb = rebuilt_img.convert("RGB").resize((w, h), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(0.8))

    ap = list(cap_rgb.get_flattened_data()) if hasattr(cap_rgb, "get_flattened_data") else list(cap_rgb.getdata())
    bp = list(reb_rgb.get_flattened_data()) if hasattr(reb_rgb, "get_flattened_data") else list(reb_rgb.getdata())

    cdiff = sum(abs(p[0] - q[0]) + abs(p[1] - q[1]) + abs(p[2] - q[2]) for p, q in zip(ap, bp)) / (len(ap) * 3.0 * 255.0)
    col_sim = max(0.0, 1.0 - cdiff * 3.0)

    ag = [0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2] for p in ap]
    bg = [0.299 * q[0] + 0.587 * q[1] + 0.114 * q[2] for q in bp]
    n = float(len(ag))
    ma, mb = sum(ag) / n, sum(bg) / n
    da = [x - ma for x in ag]
    db = [y - mb for y in bg]
    sa = math.sqrt(sum(x * x for x in da))
    sb = math.sqrt(sum(y * y for y in db))
    if sa < 1e-6 and sb < 1e-6:
        zncc = 1.0
    elif sa < 1e-6 or sb < 1e-6:
        zncc = 0.0
    else:
        zncc = max(0.0, sum(x * y for x, y in zip(da, db)) / (sa * sb))

    ea = [abs(ag[i] - ag[i - 1]) + (abs(ag[i] - ag[i - w]) if i >= w else 0.0) for i in range(len(ag))]
    eb = [abs(bg[i] - bg[i - 1]) + (abs(bg[i] - bg[i - w]) if i >= w else 0.0) for i in range(len(bg))]
    na = math.sqrt(sum(x * x for x in ea))
    nb = math.sqrt(sum(y * y for y in eb))
    if na < 1e-6 and nb < 1e-6:
        edge_sim = 1.0
    elif na < 1e-6 or nb < 1e-6:
        edge_sim = 0.0
    else:
        edge_sim = sum(x * y for x, y in zip(ea, eb)) / (na * nb)

    score = round(0.50 * zncc + 0.25 * col_sim + 0.25 * edge_sim, 3)
    return {
        "score": score,
        "zncc": round(zncc, 3),
        "colour_sim": round(col_sim, 3),
        "edge_sim": round(edge_sim, 3),
    }
