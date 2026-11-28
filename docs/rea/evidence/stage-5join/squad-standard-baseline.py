"""Step-2 reconnaissance: build the UiDocument for SquadComposition-Standard from set C with the CURRENT code and
record what is TI-specific, which gaps fire, and whether the independent inventory agrees with the graph.

Read only (archived set C + the C dump); scratch caches in a temp dir. Writes squad-standard-baseline.json here.
"""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from skin_editor import layout_dump
from skin_editor.uidoc import Source, build_document
from skin_editor.uidoc.inventory import collect
from skin_editor.render.service import Renderer

C_AA = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-C-ccf4d25f\StandaloneWindows64")
C_DUMP = Path(r"%USERPROFILE%\Documents\FMSKINSTUDIO\layout-dumps\layout-dump-C-27.1.0.2505117.json")
OUT = Path(__file__).resolve().parent / "squad-standard-baseline.json"
LABEL = {"game_build": "27.1.0.2505117", "status": "provisional vanilla, verify pending", "label_source": "archived set C (read only)"}


def main():
    with tempfile.TemporaryDirectory(prefix="fm27se-squad-") as tmp:
        dc, _raw = layout_dump.read_file(C_DUMP)
        rd = Renderer(str(C_AA), str(Path(tmp) / "c"), None)
        src = Source(rd.layouts)
        doc = build_document(src, dc, "SquadComposition-Standard", (1600, 900), renderer=rd, label=LABEL)
        independent = collect(src, dc, "SquadComposition-Standard", rd)
        kinds = {"layouts": "layout", "tiles": "tile", "templates": "template", "stylesheets": ("stylesheet", "inline_sheet"),
                 "rules": "rule", "tokens": "token", "hard_coded_colours": "hard_coded_colour", "fonts": "font",
                 "images": "image", "compositions": "composition", "bundles": "bundle",
                 "ui_elements": "physical_ui_element", "placement_bindings": "placement_binding",
                 "serialized_references": "serialized_asset_reference"}
        agree = {}
        for category, kind in kinds.items():
            k = kind if isinstance(kind, tuple) else (kind,)
            actual = {nid for nid, info in doc.dependencies.nodes.items() if info.get("kind") in k}
            expected = set(independent.get(category, []))
            agree[category] = {"expected": len(expected), "actual": len(actual),
                               "missing": sorted(expected - actual)[:8], "extra": sorted(actual - expected)[:8]}
        nodes = list(doc.all_nodes())
        out = {
            "label": doc.identity_scheme,
            "nodes": len(nodes),
            "kind_counts": {k: sum(1 for n in nodes if n.kind == k) for k in sorted({n.kind for n in nodes})},
            "gaps": sorted({g.code for g in doc.diagnostics}),
            "gap_counts": {},
            "serialized": {k: (len(v) if isinstance(v, list) else "present") for k, v in (doc.composition.get("serialized") or {}).items()},
            "optional_slices_total": sum(len(v or []) for v in ((doc.composition.get("serialized") or {}).get("m_optionalSlices") or {}).values()),
            "placement_bindings": len((doc.composition.get("serialized") or {}).get("m_placementBindings") or []),
            "inventory_agreement": agree,
            "computed": {"with": sum(1 for n in nodes if n.computed_style is not None),
                         "without": sum(1 for n in nodes if n.computed_style is None and n.kind not in ("root", "host", "screen") and "non_visual" not in n.flags)},
        }
        from collections import Counter
        out["gap_counts"] = dict(Counter(g.code for g in doc.diagnostics))
        OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
        print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
