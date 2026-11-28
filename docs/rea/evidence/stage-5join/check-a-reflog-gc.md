# Check A: did the reflog expiry + gc destroy anything outside stage5-local? (2026-11-18)

## The exact commands (from the rewrite script, docs/rea/evidence/stage-5join/rewrite_history.py)

```
git reflog expire --expire=now --all
git gc --prune=now --quiet
```

Both act on the whole repository, as the reviewer notes.

## Was refs/stash present before the rewrite?

Checked after: **no refs/stash exists now** (`git for-each-ref refs/stash` empty, `git stash list` empty).
Whether one existed before cannot be proven from the repository anymore: `reflog expire --expire=now --all`
would have expired the stash reflog, and `gc --prune=now` would then have pruned those commits. What CAN be
said:

- Every command the agent ran in this session is in the recorded outputs above; none of them is a
  `git stash` command, and none of the session's operations (checkouts, commits, branch renames, resets)
  creates a stash. So the agent did not create or use one.
- Whether the OWNER had a stash in this checkout before the rewrite is **unknown and unknowable from git
  now**. If one existed, it was lost by the rewrite, and the only remaining source is a file-level copy of
  the repository made before the rewrite (a copy of `Downloads\fm27-skin-editor` or of `.git`). The agent
  will not attempt recovery by guessing; the owner should say whether a file-level copy exists.

## Every other branch and tag intact (before vs after)

The "before" evidence is the `git branch -vv` output recorded in this session before the rewrite:

```
main               8dc87bd [origin/main]
release/1.1.1      cf9cfcf [origin/release/1.1.1]
release/1.1.2-prep 0dd9930 Draft notes: ...
session-a-atlas    2f377fc Docs: owner checklist ...
```

The "after" output (`git for-each-ref`, above):

```
refs/heads/main                 8dc87bd  (= the recorded before-SHA)
refs/heads/release/1.1.1        cf9cfcf  (=)
refs/heads/release/1.1.2-prep   0dd9930  (=)
refs/heads/session-a-atlas      2f377fc  (=)
refs/heads/stage5-local         f0189b6  (the branch that owns the rewrite)
refs/remotes/origin/*                    (untouched: the rewrite never contacted the remote)
refs/tags/v0.1.1, v0.1.2, v1.0.0, v1.1.0, v1.1.1   (all five tags present; tags are refs and gc does not
                                                    delete refs)
```

`git branch -m` operations renamed only the two temporary stage5 rebuild branches; no other ref was touched.
`git fsck --unreachable` after gc: empty.

## Verdict

- Branches and tags: **nothing lost** (SHAs identical to the recorded before-state; remote refs untouched).
- Stash: **none exists now; if the owner had one before the rewrite, it is gone** — the only source would be
  a pre-rewrite file-level copy of the repository. Named plainly; no recovery attempted by guessing.
- Unreachable commits from other branches: they were reachable only through reflogs, which were expired; if
  any existed they are gone for the same reason. Every recorded branch tip survives, so the recorded work is
  intact.
