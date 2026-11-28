# FM Skin Studio upgrade roadmap

Updated 2026-11-17 from the current checkout and handoff documents. This roadmap prioritizes the active project commitments before speculative features.

## Current state

- The current branch is `session-a-atlas`; working tree was clean at inspection. Recent commits include Atlas measurement work and an install checklist for a local 1.1.2-prep installer.
- The current checkout is exposed at `%USERPROFILE%\Documents\FMSKINSTUDIO\skin-editor` and is a junction to `%USERPROFILE%\Downloads\fm27-skin-editor`.
- Existing architecture is Python engine, UnityPy bundle processing, React/TypeScript frontend, and Tauri desktop shell. The application is already feature-rich; do not rewrite it.
- The historical `HANDOFF-SIMPLE-MODE.md` and Phase 9 resume block are stale relative to newer commits. Consult current dated records such as `RC-INSTALL-TEST-CHECKLIST.md`, `OFFLINE-BATCH-20261117.md`, and `BUILD-C-WHAT-MOVED.md` before acting.
- REA 6.9.0 is configured for Codex and its skill is installed. Static IL2CPP metadata inspection of build C is recorded in `docs/rea/`; restart Codex to load the MCP tools. Build C remains provisional pending Steam verification.

## Priority order

### P0 — Close the current candidate handoff

Install and smoke-check the exact unsigned 1.1.2-prep installer over 1.1.1 using `docs/RC-INSTALL-TEST-CHECKLIST.md`. This is the immediate project gate. The test explicitly excludes game install/restore operations. Record its results, resolve any failures, then reassess the candidate; release identity changes, signing, publication and tagging remain separately gated.

### P1 — Reconcile game-update evidence safely

The 2026-11-17 notes describe bundle set C after a Steam update and mark it provisional pending Steam file verification. Keep it separate from the build-B evidence and clean vanilla snapshot. Once Steam verification is complete, hash-check the live set against the recorded set-C manifest; reopen conclusions on mismatch. Do not build from live or modified bundles.

### Dated set-C verification update (2026-11-17)

The owner confirmed Steam verification. Current `GameAssembly.dll`, `global-metadata.dat`, catalog hash, and 44 selected UI bundles match the recorded set-C identity. See [Stage 2A.1](rea/STAGE-2A1-BUILD-VERIFICATION.md). The check did not cover every game file or archived bundle; use the matched subset for the REA/UI baseline and retain the original B/C scope limits.

### P2 — Complete the current Atlas research gate

Follow `docs/ATLAS-SESSION-A-REPORT.md`, `docs/ATLAS-CONTRACT.md`, and `docs/ATLAS-BLIND-SPOTS-B.md`. Session B requires evidence that the selected save reaches each scored element; do not relax its denominator or treat provisional elements as confirmed. Preserve the offline-versus-runtime distinction.

### P3 — Continue REA analysis with bounded UI tracing

Restart Codex, validate the advertised MCP tool catalog, then trace selected UI creation and styling paths from the recorded metadata. Re-run against a Steam-verified vanilla snapshot if hashes change. Keep static facts and hypotheses distinct. Continue UnityPy for AssetBundles. See `docs/rea/`.

### P4 — Improve validated editor and renderer capabilities

Use actual user-facing gaps and regression evidence to select work: scoped USS edits, token dependency/reach explanations, nested template/layout inspection, inline style editing, image/font/gradient handling, and renderer fidelity. For each change, add schema validation and tests, distinguish approximation from in-game verification, and preserve existing project formats.

### P5 — Investigate code-driven UI and new customization routes

Classify each proposal as skin-supported, serialized-asset modification, runtime possibility, infeasible, or further research. Runtime/code-driven work needs a reversible proof of concept that passes the repository safety gates; do not promise features based only on names, decompilation, or third-party mods.

### P6 — Release and stability

Run the repository-prescribed suites, audit safety gates, update docs and release notes, and prepare a release candidate only when required gates and the release checklist are complete. Game launch, install, restore, executable modification, publication, and tagging remain explicit operations.

## Verification baseline (2026-11-17)

Backend: `python -m unittest discover -s tests` passed: **503 tests, 42 skipped**, 85.826 seconds. The suite printed the B→C cross-build comparison and reachability summaries; set C is still provisional pending Steam verification. Existing Python `ResourceWarning` and `DeprecationWarning` messages appeared, but no test failed.

Frontend: `npm test -- --run` passed (**166 Vitest tests**, with its TypeScript build check); `npm run typecheck` passed; `npm run build` passed; `npm run lint` completed with warnings and no reported failure.

## First implementation in this work session

Created the REA readiness and evidence documentation, performed a static IL2CPP metadata inspection, and recorded its limitations. No application source-code feature is started because the immediate RC gate is the installer checklist and build C still needs vanilla hash verification.

## Gate B implementation update (2026-11-17)

The existing UiDocument now carries content-hash-qualified physical locators, source-structured field provenance, a content-addressed participating-set inventory, and direct composition-bundle data for Team Instructions at Large. The inventory and graph are checked in both directions. See `docs/UIDOCUMENT-GATEB.md` for measurements, reference calibration, tests and open limits. No UI or renderer changes were made.
