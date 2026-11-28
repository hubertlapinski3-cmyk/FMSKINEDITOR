"""Regenerate the method table in docs/API.md from skin_editor.api.methods."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
API_MD = ROOT / "docs" / "API.md"


def render_table() -> list[str]:
    """Return the markdown table lines produced by `python -m skin_editor methods --markdown`."""
    res = subprocess.run(
        [sys.executable, "-m", "skin_editor", "methods", "--markdown"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    rows = [line for line in res.stdout.splitlines() if line.startswith("|")]
    if not rows or not rows[0].startswith("| Method | Kind |"):
        raise RuntimeError("Unexpected output from `python -m skin_editor methods --markdown`")
    return rows


def update_api_md() -> int:
    """Replace the method table in docs/API.md and return the row count."""
    lines = API_MD.read_text(encoding="utf-8").split("\n")
    start = next(i for i, line in enumerate(lines) if line.startswith("| Method | Kind |"))
    end = start
    while end < len(lines) and lines[end].startswith("|"):
        end += 1
    new_rows = render_table()
    lines[start:end] = new_rows
    API_MD.write_text("\n".join(lines), encoding="utf-8")
    return len(new_rows)


if __name__ == "__main__":
    count = update_api_md()
    print(f"Updated docs/API.md ({count} table lines)")
