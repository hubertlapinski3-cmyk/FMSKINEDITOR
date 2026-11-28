"""Build atlas/index.json (docs/ATLAS-CONTRACT.md). Pointers only.

Reads: the layout dump (<workspace>/layout/current.json), the style index (cached, plus the ui-styles_* bundles it does not cover, hash-checked against the dump),
docs/image-map.json (the image survey), and the font names of the ui-fonts_* bundles. It calls skin_editor.bundles.read_visual_trees only for an element the contract
names that neither the dump nor the index covers. None is needed: every contract element comes from the dump, so this script never calls it.

  python tools/build_atlas.py [--workspace DIR] [--aa-dir DIR] [--out atlas/index.json] [--generated-at ISO]
Run from a folder of your own or from the repo root; paths are absolute or repo-relative."""
import argparse
import datetime
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from skin_editor import atlas, config  # noqa: E402


def font_names(aa_dir, hashes):
    """Font object names in the ui-fonts_* bundles. The dump does not list font bundles, so the hash check uses the snapshot manifest's reference hashes."""
    out = []
    for b in sorted(x for x in hashes if x.startswith(atlas.FONT_PREFIX)):
        f = Path(aa_dir) / b
        if not f.is_file():
            continue
        if atlas.sha256_file(f) != hashes[b]:
            raise RuntimeError("%s differs from the snapshot reference hash: refusing to read it" % b)
        import UnityPy
        for o in UnityPy.load(str(f)).objects:
            if o.type.name == "Font":
                try:
                    out.append((b, o.peek_name() if hasattr(o, "peek_name") else o.read().m_Name))
                except Exception:
                    pass
    return sorted(set(out))


def build(workspace, aa_dir, image_map, generated_at):
    ws = config.Workspace(workspace)
    dump_path = ws.layout / "current.json"
    dump = json.loads(dump_path.read_text(encoding="utf-8"))
    sheets, prov = atlas.collect_sheets(ws, aa_dir, dump["meta"]["source"])
    images = json.loads(Path(image_map).read_text(encoding="utf-8"))["images"]
    fonts = font_names(aa_dir, (ws.vanilla_manifest() or {}).get("reference", {}).get("bundles", {}))
    inputs = {"layout_dump_sha256": atlas.sha256_file(dump_path), "image_map_sha256": atlas.sha256_file(image_map),
              "style_sheets_decoded": len(sheets)}
    idx = atlas.build_index(dump, sheets, prov, images, fonts, generated_at, inputs)
    idx["meta"]["inline_sheet_count"] = len(atlas.inline_sheets(aa_dir, dump["meta"]["source"]))
    return idx


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace", default=str(config.default_workspace()))
    ap.add_argument("--aa-dir", default=None, help="default: aa_dir of <workspace>/config.json")
    ap.add_argument("--image-map", default=str(ROOT / "docs" / "image-map.json"))
    ap.add_argument("--out", default=str(ROOT / "atlas" / "index.json"))
    ap.add_argument("--generated-at", default=None)
    a = ap.parse_args()
    aa = a.aa_dir or json.loads((Path(a.workspace) / "config.json").read_text(encoding="utf-8"))["aa_dir"]
    when = a.generated_at or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    idx = build(a.workspace, aa, a.image_map, when)
    bad = atlas.validate_index(idx)
    if bad:
        print("INVALID:", *bad, sep="\n  ")
        return 1
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(atlas.dumps(idx).encode("utf-8"))        # bytes, so LF stays LF on Windows
    print("wrote %s  sha256 %s  sheets %d  counts %s" % (out, atlas.sha256_file(out), idx["meta"]["sheet_count"], json.dumps(idx["meta"]["counts"], sort_keys=True)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
