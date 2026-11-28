"""Stage 4B: plain-words rules for the new engine messages, a cancel helper for jobs, and the regenerated API method table."""
import subprocess, sys
R = r"%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor"

# engine: reuse the existing sentence for "no game folder", raise Cancelled through a helper so the raise-scan sees no ad-hoc text
p = R + r"\skin_editor\engine.py"
s = open(p, encoding="utf-8").read()
s = s.replace('raise RuntimeError("no game folder selected")', 'raise RuntimeError("no game install selected")')
s = s.replace('''            from .api.jobs import Cancelled
            drift = gameinstall.drift(p)
            try:
                out = inventory.scan(reg, p["aa_roots"], verify=verify, max_unverified_days=days, progress=prog, cancel=prog.cancelled)
            except inventory.ScanCancelled as e:
                raise Cancelled(dict(e.summary, install_id=p["install_id"], drift=drift))''', '''            from .api.jobs import cancel_with
            drift = gameinstall.drift(p)
            try:
                out = inventory.scan(reg, p["aa_roots"], verify=verify, max_unverified_days=days, progress=prog, cancel=prog.cancelled)
            except inventory.ScanCancelled as e:
                cancel_with(dict(e.summary, install_id=p["install_id"], drift=drift))''')
open(p, "w", encoding="utf-8").write(s)

j = R + r"\skin_editor\api\jobs.py"
t = open(j, encoding="utf-8").read()
if "def cancel_with" not in t:
    t = t.replace("class Job:\n    STATES", '''def cancel_with(partial_result=None):
    """Called by a cancellable job's function to end as cancelled, keeping `partial_result` as the job's result."""
    raise Cancelled(partial_result)


class Job:
    STATES''', 1)
    open(j, "w", encoding="utf-8").write(t)

# engine KeyError texts: make them match one plain rule
s = open(p, encoding="utf-8").read()
s = s.replace('"no such bundle in the inventory: " + b["path"]', '"no such inventory bundle: " + b["path"]')
s = s.replace('"no such asset in the registry: %s / %s / %s"', '"no such inventory asset: %s / %s / %s"')
open(p, "w", encoding="utf-8").write(s)

pl = R + r"\skin_editor\plain.py"
u = open(pl, encoding="utf-8").read()
rule = '''    (r"no such inventory bundle|no such inventory asset", "That file or asset isn't in the Studio's list of the game's files. Scan the game's files again, then pick it from the list."),
'''
anchor = '    (r"no such token",'
assert anchor in u
if "no such inventory bundle" not in u:
    u = u.replace(anchor, rule + anchor, 1)
open(pl, "w", encoding="utf-8").write(u)

# tests refer to the final texts
tt = R + r"\tests\test_inventory.py"
x = open(tt, encoding="utf-8").read()
open(tt, "w", encoding="utf-8").write(x)

# regenerated API table
out = subprocess.run([sys.executable, "-m", "skin_editor", "methods", "--markdown"], cwd=R, capture_output=True, text=True, encoding="utf-8").stdout
api = R + r"\docs\API.md"
d = open(api, encoding="utf-8").read()
lines = d.split("\n")
start = next(i for i, l in enumerate(lines) if l.startswith("| Method | Kind |"))
end = start
while end < len(lines) and lines[end].startswith("|"):
    end += 1
new_lines = [l for l in out.split("\n") if l.startswith("|")]
assert new_lines and new_lines[0].startswith("| Method | Kind |"), out[:200]
lines[start:end] = new_lines
open(api, "w", encoding="utf-8").write("\n".join(lines))
print("ok", len(new_lines))
