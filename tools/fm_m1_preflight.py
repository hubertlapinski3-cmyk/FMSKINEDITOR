"""SC2: install.preflight of the M1 package against the live install profile. READ ONLY: nothing is applied or written to the game folder.
    python tools/fm_m1_preflight.py <build dir with package.json> <evidence json>
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from skin_editor import config, gameinstall, installtx                       # noqa: E402


def main(build_dir, evidence):
    ws = config.workspace(config.load())
    prof = gameinstall.get(ws, None)                                          # the active stored profile of the live install
    game_dir = Path(prof["aa_roots"][0])
    watched = sorted(game_dir.glob("ui-tileslayouts_assets_all.bundle"))
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in watched}
    pf = installtx.preflight(ws, prof, build_dir)
    after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in watched}
    pf["game_file_unchanged_by_preflight"] = before == after
    Path(evidence).write_text(json.dumps(pf, indent=1, default=str), encoding="utf-8")
    print(json.dumps({"ready": pf["ready"], "blocked": [(b["code"], b.get("message")) for b in pf["blocked"]],
                      "warnings": pf["warnings"], "required_confirmations": pf["required_confirmations"],
                      "file_operations": [{k: o.get(k) for k in ("rel_path", "op", "target_state", "original_sha256", "expected_sha256")}
                                          for o in pf["file_operations"]],
                      "target_profile": {k: pf["target_profile"].get(k) for k in ("install_id", "game_build", "steam_build_id")},
                      "game_file_unchanged_by_preflight": pf["game_file_unchanged_by_preflight"]}, indent=1, default=str))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
