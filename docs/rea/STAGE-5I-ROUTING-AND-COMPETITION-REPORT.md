# Stage 5I routing, competition warnings and the bundle default (2026-11-19)

Base: `6ce75cd` on `stage5-local` (local only; both push protections stay). This report covers the three 5I
commits: `abf1dac` (part 1), `414990c` (part 2) and the part-3 commit on top of `6ce75cd`.

## 1. Route preference (part 1, `abf1dac`)

`options.route_preference` is `skin_folder` or `bundle`. Part 1 kept the old default (`skin_folder`); part 3
switches the default to `bundle`.

- **Bundle mode:** `ReplaceToken` rewrites every definition of the token in `ui-styles_assets_default.bundle` and
  `ui-styles_assets_common.bundle`; the common bundle's replacement is labelled **UNVERIFIED by this project**
  (third-party Golden Boy/Kuuvaia evidence only). `SetColor`/`SetSpacing` on a joined node become a per-declaration
  edit of the winning declaration, keyed by (bundle, sheet, normalised selector, occurrence, property), carrying
  its expanded-tree element reach. Appended scoped rules (`SetStyle`, `SetVisibility`, and colour/spacing without a
  winning declaration) stay skin-folder-only.
- **Skin-folder mode:** unchanged (native skin, changes no game file).
- `skin_editor/playops.py` (`route_of`, projection), `skin_editor/project.py` (`to_spec`, option validation) and
  `skin_editor/build5g.py` (routing table, package) agree per kind; tests prove the table, projection and package.

## 2. Bundesliga reach warnings and preview context (part 2, `414990c`)

`skin_editor/competition.py` warns only where a Bundesliga rule that sets colour/font/size touches an element the
edit addresses (the operation's selector, its class/name guard and its winning-declaration selector), and lists
competition sheets that redefine an edited token in that token's reach. The Bundesliga sheet is in
`ui-styles_assets_default.bundle` with **22 rules** (measured on archived set C, evidence pointer in
`docs/rea/evidence/stage-5i/`). Changing a competition sheet's own definitions is a separate per-project choice,
off by default. The 5F preview has a Bundesliga competition-context switch, off by default and labelled preview
data, in the backend result and the Studio control.

## 3. Bundle is the default; explicit choice only (part 3, this commit)

- `project.new()` no longer writes a routing value. `route_preference()` returns the project's choice only when
  `options.route_preference_explicit` is true; otherwise the default is **bundle**.
- **Migration:** values that `project.new()` wrote automatically in `abf1dac`..`414990c`
  (`route_preference: skin_folder`, and later the automatic `edit_competition_sheets: false`) are treated as
  **unset** by `project.migrate`, so they take the bundle default. The user's file is not rewritten on load; a
  normal save writes the migrated options. An explicit choice keeps its marker and value.
- **Migrated projects on this machine: none.** The live workspace's projects were scanned read-only
  (`%USERPROFILE%\AppData\Local\FM27SkinEditor\projects`): `Full`, `gallery-forest`, `gallery-ocean`,
  `gallery-slate-and-amber`, `gallery-slate-flat`, `Test`, `True` - none carried `route_preference`, so nothing
  changed. A project carrying the automatic value migrates **skin_folder (automatic, unset) -> bundle (default)**;
  the migration is pinned by `tests/test_route_preference.py`.
- **Scope:** the setting affects only the Playground's `build.session`. Simple mode always writes the skin folder
  through the native exporter and changes no game file, whatever the setting says (tested).
- **RPC and control:** `project.routing` reads the effective route and the plain-words trade-off;
  `project.set_routing` records an explicit route and/or the competition-sheet choice through the normal project
  save path. The Playground's build panel shows the two routes with the trade-off and the competition-sheet
  checkbox. `build5g.plan()` now takes the project model and resolves the route itself; tests prove `plan()` and
  `build()` report the same route for a `skin_folder` project and a `bundle` project.
- The remove-in-bundle guard and the engine projection fix stay.

## 4. Edge fixture race

`skin_editor/render/measure.py` now asks the OS for a free port, launches Edge with a unique profile, waits for its
DevTools endpoint with a bounded timeout (naming Edge or the port when it does not come up), and passes the page
readiness to `tools/cdp_measure.mjs`, which retries with clear messages ("no page for fixture.html", "loaded but
did not write body[data-rects]"). The calibration gate ran **five times back to back, OK each time** (tail below).

## 5. ResourceWarning

- `layout_export.build_dump` now closes its sqlite connection; the engine's layout cross-check and table-usage
  jobs close theirs in `finally`; the tests that opened their own connections (`test_phase7`, `test_table_usage`)
  close them; `test_skins` closes the image it opened. The `unclosed database` warning is gone from the suite
  tail.
- The calibration tests and the shared fixture now clean their `TemporaryDirectory`s (`addCleanup` / `atexit`), so
  the "Implicitly cleaning up <TemporaryDirectory ...>" warning is gone.

## 6. Tests (command tails)

`tests/test_build5g.py::Preflight::test_the_calibration_c_baseline_is_byte_identical`, five consecutive runs:

```
run 1 : Ran 1 test in 27.433s
run 1 : OK
run 2 : Ran 1 test in 27.807s
run 2 : OK
run 3 : Ran 1 test in 27.713s
run 3 : OK
run 4 : Ran 1 test in 28.198s
run 4 : OK
run 5 : Ran 1 test in 28.662s
run 5 : OK
```

Backend full suite (`cd tests; $env:PYTHONPATH='..'; python -m unittest discover`):

```
Ran 828 tests in 359.301s
OK (skipped=42)
```

Studio (`cd studio; npm test -- --run`; the script runs `tsc -b` first):

```
Test Files  22 passed (22)
     Tests  240 passed (240)
```

## 7. Files changed in part 3

`skin_editor/project.py` (explicit-choice migration and helpers), `skin_editor/playops.py` (effective route),
`skin_editor/build5g.py` (project passed into `plan`, effective route), `skin_editor/engine.py` (project routing
RPCs, projection uses the project, sqlite closes), `skin_editor/api/methods.py`, `docs/API.md`,
`skin_editor/layout_export.py`, `skin_editor/render/measure.py`, `tools/cdp_measure.mjs`,
`studio/src/Playground.tsx`, `studio/src/Playground.test.tsx`, `tests/test_api.py`,
`tests/test_route_preference.py`, `tests/test_table_usage.py`, `tests/test_phase7.py`, `tests/test_skins.py`,
`tests/test_frozen.py`, `docs/PLAYGROUND.md`, `rea.md`.

## 8. Safety

No game file was written and the game was not launched. Builds and tests read archived set C (537 bundles verified
against `MANIFEST.json` before the runs, 0 mismatches) or scratch copies, and copy files rather than hardlink them.
The live workspace was read only for the migration scan. Both push protections stay; nothing was pushed.
