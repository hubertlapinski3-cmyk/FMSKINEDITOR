"""Regenerate the method table of docs/API.md from the engine's own method list (python -m skin_editor methods --markdown).
Stage 4D copy of the stage-4c script."""
import subprocess, sys
R = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor"
out = subprocess.run([sys.executable, "-m", "skin_editor", "methods", "--markdown"], cwd=R, capture_output=True, text=True, encoding="utf-8").stdout
api = R + r"\docs\API.md"
lines = open(api, encoding="utf-8").read().split("\n")
start = next(i for i, l in enumerate(lines) if l.startswith("| Method | Kind |"))
end = start
while end < len(lines) and lines[end].startswith("|"):
    end += 1
new = [l for l in out.split("\n") if l.startswith("|")]
assert new and new[0].startswith("| Method | Kind |")
lines[start:end] = new
open(api, "w", encoding="utf-8").write("\n".join(lines))
print("rows", len(new))
