"""Stage 5F state-cascade check: the sheets' own pseudo rules applied by the separate path, on set C.
Read only; writes state-check.json here."""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent / "state-check.json"


def main():
    from skin_editor import config as config_mod, detect
    from skin_editor.engine import Engine
    tmp = tempfile.TemporaryDirectory(prefix="fm27se-5fstate-", ignore_cleanup_errors=True)
    real_cfg = config_mod.load()
    os.environ["FM27SE_WORKSPACE"] = tmp.name
    try:
        eng = Engine()
    finally:
        os.environ.pop("FM27SE_WORKSPACE", None)
    real_ws = config_mod.workspace(real_cfg)
    eng.info = detect.describe(real_cfg["game_dir"])
    eng.ws.layout = real_ws.layout
    eng.ws.vanilla = real_ws.vanilla
    eng.ws.cache = Path(tmp.name) / "cache"
    out = eng.render_preview({}, {"screen": "SquadComposition-Standard", "width": 1440, "height": 900,
                                  "setting": "Large UI", "states": ["hover", "pressed"], "seed": "state"})

    def count_states(nodes):
        n, with_state, with_computed = 0, 0, 0
        rules = set()
        for host in nodes:
            stack = list(host.get("children", []))
            while stack:
                u = stack.pop()
                n += 1
                if u.get("states"):
                    with_state += 1
                for _p, d in (u.get("state_computed") or {}).items():
                    with_computed += 1
                    rules.add((d["source"]["sheet"], d["source"]["rule"], d["source"]["selector"]))
                stack.extend(u.get("children", []))
        return {"nodes": n, "with_states": with_state, "state_properties": with_computed, "rules": len(rules)}

    first_host = out["hosts"][1] if len(out["hosts"]) > 1 else out["hosts"][0]
    summary = {"state_options": out.get("state_options"),
               "states_requested": ["hover", "pressed"],
               "per_host": {"host0": count_states([out["hosts"][0]]), "host1": count_states([first_host])},
               "rules_total": count_states(out["hosts"])}
    OUT.write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1)[:1200])


if __name__ == "__main__":
    main()
