# RELEASE-1.6-CHECKLIST.md

## Build
- [x] release/1.6 built from stage5-local product code, release/1.5.1 merged (its fixes, the 27-case fixture, version files, THIRD_PARTY_NOTICES, release workflows).
- [x] `.local-only` marker removed in the merge commit; the pre-push hook lives in `.git/hooks` only (untracked).
- [x] 1.5.1-deleted dev-local paths stay deleted (148): REA docs/evidence, inspector plugin sources, dev tools and their tests. Exceptions shipped: none (inspector.py / live.py stay out; their imports are optional).
- [x] Version `1.6.0-rc.1` in `skin_editor/__init__.py`, `studio/package.json`, `studio/src-tauri/tauri.conf.json`, `studio/src-tauri/Cargo.toml` + `Cargo.lock`.
- [x] Both suites green on release/1.6 (backend 0 failed; Studio 299/299).
- [ ] Installer built locally, sha256 recorded.
- [ ] Upgrade over 1.5.1 in a clean folder; app version + Game view without captures + update check verified.
- [ ] POST-151 (verify the published 1.5.1 installer + latest.json).

## Release-content rules (same exclusions as 1.5.1)
- No REA docs/evidence beyond what release/1.5.1 ships (`docs/rea/data/*.json`, `docs/ui-checks/*`, `docs/API.md`).
- No third-party content (CTRL27, FM Skin Builder), no screenshots, no captures.
- Experimental toggles off by default.
- No push of any branch; nothing published until the owner writes "publish".
