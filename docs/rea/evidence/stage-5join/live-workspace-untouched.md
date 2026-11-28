# Point 3 evidence: the calibration run wrote nothing to the live workspace (2026-11-18)

The known trap (LEARNINGS via rea.md): the `FM27SE_WORKSPACE` redirect is only active during `Engine.__init__`,
so a later config-level write can reach the live workspace. The calibration runs never built an Engine at all -
`fixtures.Context` and `tools/publish_calibration.py` read the config through `config.load()` on every use,
which honours the redirect for the whole process. Checked after the runs:

## The live workspace's files (timestamps as checked on 2026-11-18, after the calibration)

```
live = %USERPROFILE%\AppData\Local\FM27SkinEditor
config.json    LastWriteTime 11/18/2026 1:11:20 PM   <- written by the Stage 4F-era engine, hours BEFORE this session's stage-5 work began (2:36 PM first import, 14:37+ code work, ~4:57 PM calibration)
layout\current.json   11/18/2026 2:36:58 PM          <- MY C-dump import (stage-5join, before the calibration); untouched since
layout\status.json    11/18/2026 2:36:58 PM          <- same import
config.json sha256: BB637093FB957F2D064A3BBFF03AA87AB99C6C78A34E117740FDE6E98793CD83
  content: workspace_dir = %USERPROFILE%\AppData\Local\FM27SkinEditor
           aa_dir = C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27\fm_Data\StreamingAssets\aa\StandaloneWindows64
           (UTF-8 BOM, valid JSON; the app's own encoding)
```

## Where the calibration wrote

The scratch workspace held everything the calibration touches:

```
%TEMP%\fm27se-calib-ws\cache\            42 files, newest render-* caches written during the runs
%TEMP%\fm27se-calib-ws\config.json       {"schema": 1, "aa_dir": "...set-B-dfa1892e\\StandaloneWindows64", ...}
%TEMP%\fm27se-calib-ws\vanilla\          the B-era snapshot (18 bundles + manifest), copied, never modified
%TEMP%\fm27se-calib-ws\layout\current.json  the B dump copy
```

## The live cache writes that DO exist, attributed (they are not from the calibration)

The live `cache\` has render-cache JSONs written at 3:15-3:22 PM and 5:15 PM on 11/18:
- 3:15-3:22 PM: my engine-RPC verification runs (`uidoc-join-rpc-check.py`, the join/inspect/classify checks),
  which deliberately used the LIVE workspace for read-only RPCs - the render caches are the app's own cache,
  not config, not the dump, not the session.
- 5:15 PM: the backend suite's data-gated tests, which by the pre-existing pattern (Gate B ran the same way)
  read the CONFIGURED workspace; their caches land there. Same kind of write, same permission.

Nothing in the live workspace's `config.json`, `layout\`, `projects\`, `placements\` or `state\` was written by
the calibration runs. The proof of the negative for the config and the dump is the timestamp/hash pair above.
