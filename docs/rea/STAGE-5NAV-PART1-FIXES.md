# Part 1 fixes (2026-11-20): messages, row base, estimates, fallback test, suites

No launch. All changes are review/preview/test only.

## Messages

- A replace now names both halves in one sentence:
  **"replaces Loans with Happiness; Happiness appears at row 14 at 2560x1440 Small"**.
  The old "frees/appears" split message is gone (the remove half is not reported separately when it is paired
  with its add).
- **One row base everywhere**: the preview's 0-based design rows. An added slot that does not fit says its
  **start row** and the **grid's last row**, e.g.
  **"adding optional slot Happiness starts at row 16; the grid's last row is 15 (needs a taller grid) at
  2560x1440 Small"**.
- When the session's preview setting is not 2560x1440 Small, every slot and cell visibility message ends with
  **"(estimate)"**. The measured point is 2560x1440 Information Display Small (16 rows), defaulting to that when
  no preview setting is stored.

## AddCell default

The build review marks the **lowest-impact aligned placement as the default**; for Happiness that is **y=10**
(design bottom 14, keeps SquadHierachy). y=12 remains shown as the requested placement (hides all three). No new
AddCell package was built; Happiness via slot replacement (variant B) is the preferred route.

## Fallback test

`tests.test_build5g.OptionalSlotsPromotion` removes the add half of a replace and checks the remaining remove-only
edit. After Part 2 promoted remove-only for the measured `m_bottom` case, the test checks the fallback **outside**
that case: the same remove-only on `m_right` is a candidate and does not build without an explicit test override.

## Safety table corrected

The earlier "Documents config.xml / games config.xml" row showed one hash for two files. From
`safety-p2-order-pre.json` / `safety-p2-order-after.json`:

| file | before | after |
|---|---|---|
| `Documents\Sports Interactive\Football Manager 27\config.xml` | `354cc7f8909b49afdd7bb13816cc8c3e3fb5b035263ec031a4a9e3ac2854ab6e` | same |
| `Documents\Sports Interactive\Football Manager 27\games\config.xml` | `354cc7f8909b49afdd7bb13816cc8c3e3fb5b035263ec031a4a9e3ac2854ab6e` | same |

`safety-p2-order-after.json` reports **`differences {}`** — no save, preference or config file changed except the
expected session counter, which is on the expected-change list.

## Suites (exact command and tail)

Backend:

```
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
...
Ran 903 tests in 372.130s

OK (skipped=43)
```

Studio:

```
npm test
...
 Test Files  22 passed (22)
      Tests  244 passed (244)
```

Both green. The three pre-existing live-path literals in `tools/fm_launch_watchdog.py`, `fm_nav_run.py`,
`fm_nav_promote.py` and `fm_nav_promote_session.py` were changed to read `config.load()["game_dir"]` so the
guard test passes without an exemption; the Render locale assertions now accept either decimal separator.
