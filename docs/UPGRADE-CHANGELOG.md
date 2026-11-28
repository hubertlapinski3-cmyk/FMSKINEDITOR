# Upgrade changelog

## 2026-11-17 — initial evidence-based roadmap

- Added an upgrade roadmap ordered around the candidate check, game-update validation, Atlas research gates, REA setup, validated editor/renderer work, code-driven UI research, and release stability.
- Added `docs/rea/` architecture, investigation log, capability matrix, and evidence register.
- Installed REA 6.9.0 for Codex, installed its skill, and recorded the restart requirement.
- Inspected a copied FM27 IL2CPP metadata/native-binary pair with REA; recorded metadata version 39, type/method counts, UIElements API evidence, source hashes, and limitations.
- Recorded backend verification (503 passed, 42 skipped) and frontend verification (166 Vitest tests, typecheck and production build passed; lint warnings).
- No application source code changed. The next gate is the installer check in `docs/RC-INSTALL-TEST-CHECKLIST.md`.

## 2026-11-17 — Gate B UiDocument identity and dependency layer

- Extended the existing UiDocument adapter and dependency graph; did not introduce a parallel model or alter rendering/API/project behavior.
- Added build/catalog and bundle SHA256 qualification to physical locators; changed layout, GUID, stylesheet and UI asset cache identities to use content hashes.
- Read Team Instructions Large composition fields and references directly from the original Unity bundle, and replaced the inline stylesheet container-order assumption with its serialized PathID.
- Added structured provenance, deterministic gap nodes, reverse dependency query coverage, and an independent participating-set inventory with two-way assertions.
- Added regression coverage for same-size/same-mtime cache replacement, deep template expansion, and graph determinism.
- Recorded the guide’s v1.1.0 calibration artifact separately from the later Phase 9 draft.
