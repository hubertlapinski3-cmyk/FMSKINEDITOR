import sys
from pathlib import Path

p = Path(sys.argv[0]).resolve().parents[4] / "docs" / "rea" / "evidence" / "stage-5join" / "rewrite_history.py"
t = p.read_text(encoding="utf-8")
Q = chr(34)
old = ("    run(" + Q + "git" + Q + ", " + Q + "read-tree" + Q + ", tip_tree, env=env2)\n"
       "    for path in GAME_DERIVED:\n"
       "        run(" + Q + "git" + Q + ", " + Q + "rm" + Q + ", " + Q + "--cached" + Q + ", path, env=env2)")
new = ("    run(" + Q + "git" + Q + ", " + Q + "read-tree" + Q + ", tip_tree, env=env2)\n"
       "    in_tip = set(l.split(chr(9), 1)[-1] for l in run(" + Q + "git" + Q + ", " + Q + "ls-tree" + Q +
       ", -r, tip_tree).splitlines())\n"
       "    for path in GAME_DERIVED:\n"
       "        if path in in_tip:                     # already absent from the tip tree (the sweep removed them)\n"
       "            run(" + Q + "git" + Q + ", " + Q + "rm" + Q + ", " + Q + "--cached" + Q + ", path, env=env2)")
assert old in t, "pattern not found"
p.write_text(t.replace(old, new, 1), encoding="utf-8")
print("fixed")
