# Stage 3D - Read-Only Runtime Readiness and Cached Catalog Investigation

**No installation, runtime test or game launch occurred. No installed game file, cache file, archived bundle/catalog or `catalog.hash` was modified. FM Skin Studio code, tests and formats are unchanged.** Everything below was read-only inspection of local files and the already-downloaded Addressables 2.7.0 source. Scripts: `docs/rea/evidence/stage-3d/`. Data: `stage-3d-runtime-readiness.json`.

> **Update after the approved native inspection:** see `STAGE-3D-ADDENDUM-BUILDVERIFIER.md`. The `BuildVerifier` risk below is assessed there as low (verification only with `--verify_build`, result feeds only a crash-report attribute), and FM has a no-CRC retry path in its bundle provider that changes how test outcomes are read (section 7.8 updated). The blockers about `BuildVerifier` below are superseded by it, except the items it lists as unresolved.

## Executive conclusion: READY FOR OWNER DECISION (conditional)

A single-bundle, two-file, fully reversible test can be specified (section 7). It is **not** ready to run without the owner accepting a risk this stage found and could not resolve offline:

> **FM ships its own build-verification subsystem (`SI.UnityBuildVerification.BuildVerifier` / `BuildIntegrity`) and a manifest (`fm_Data\manifest.dat`) that holds a whole-file CRC-32 for 589 of the 590 files under `aa\`, including `catalog.bin`, `catalog.hash`, `settings.json` and every bundle.** Replacing the test bundle and the catalog will make those files disagree with the manifest. What the game does on a mismatch is unknown (names suggest an integrity state "modified"/"verified" reported as `build.integrity.state`; a `--verify_build` command-line switch exists). It may be harmless telemetry tagging or something stricter.

Other conclusions: the Addressables cache under `LocalLow` is **not** a cache of the local content catalog and cannot shadow the test record; stock behaviour says the size field is not used for local loads; FM's Addressables is **close to but not proven identical** to stock 2.7.0; native code was not inspected.

## 1. Cached catalog (Phase 1) - confirmed facts

Directory: `%USERPROFILE%\AppData\LocalLow\Sports Interactive\Football Manager 27\com.unity.addressables\` (2 files, 5.4 MB). Sibling `Caching\SILiveCatalogCache\` exists and is empty.

| File | Size | Modified | SHA-256 |
|---|---|---|---|
| `-1323679235.bin` | 5,630,722 | 2026-11-17 19:58 | `e2c32fc2bc6772d3cbffd0a0faa26bb205f924d6daf64ba3354aa27b9d8e83ed` |
| `-1323679235.hash` | 32 (`fdeba3c2d744e741c63ff5abe087d259`) | 2026-11-17 19:58 | `e94edee02d559fd1e385910109a9dab0f36ea97608a06bd7ec292d0f8634a026` |

- It is an Addressables binary catalog (magic `42 89 e3 0d`, version 2), but **not the set-C catalog**: 1.70x the size, 227 decoded bundle records, internal ids of the form `{E3C4B39D6D5013477C98CD58236FED45}\<name>.bundle` (226) and `{ResourcesSubsystem.CatalogURL}\catalog_info_assets_all.bundle` (1), all nonzero CRCs, names like `adboards`, `balls2d`, `club-*`, `portraits`, `flag-*`, `sleeves-3d`. **Zero** of its bundle files exist in the local catalog; no `ui-` or `tileslayouts` strings.
- Written 12 minutes after the Nov 17 19:46 update, i.e. it belongs to the current build's live-content catalog. File naming matches the stock pattern (`<string hash code>.hash` in the Addressables cache folder, `AddressablesImpl.cs` line 500), which is the cache of a catalog with hash dependencies.
- FM has its own code for this catalog: `SI.Live.RemoteCatalogHandler` (methods `CheckRemoteCatalog`, `OnRemoteCatalogHashDownloaded`, `DoesCurrentCatalogVersionExistAndMatch`, `TryGetCurrentCatalogHash`, `ProcessRemoteHash`, `PromoteStagedCatalog`, `ClearCatalogCache`, fields `CatalogCacheName`, `CatalogHashExt`, `SILiveCatalogEtagKey`) and `SI.Live.DownloadRequest` (the only place with a `sizeMismatch` local). So this cache serves FM's "SI Live" remote content, not `ui-tileslayouts`.

**Not established:** that the cache is *inactive* for the test record. Only file names were compared, not Addressables keys. Nothing in it names `ui-tileslayouts_assets_all`, so interference is not expected. Nothing in the cache was touched.

## 2. FM's embedded Addressables (Phase 2)

Static evidence only; **no native decompilation or symbol resolution was available** (no provider configured; decompiler policy requires asking first), so no machine-code path was read.

| Finding | Evidence | Status |
|---|---|---|
| Package embedded in the FM project, version recorded as 2.7.0 | Player.log frames `apps/game/FM Unity/Packages/com.unity.addressables/Runtime/...`; `settings.json` `m_AddressablesVersion` 2.7.0 | confirmed |
| Embedded source line numbers match stock 2.7.0 | 13 distinct Addressables frames from the current logs; 12 land on the exact stock call sites (`ResourceManager.cs` 361/410/430, `AsyncOperationBase.cs` 387/490/508/513, `ProviderOperation.cs` 189/242, `BundledAssetProvider.cs` 206/248, `Addressables.cs` 1110) | confirmed for those files |
| `AddressablesImpl.cs` differs from stock | frame `AddressablesImpl.LoadAssetAsync(IResourceLocation)` is reported at line 591; in stock that method is lines 561-566 and line 591 is inside another method | confirmed difference: FM's copy of that file is modified or from another revision |
| Type/member set | metadata: `AssetBundleProvider` (Init, Provide, Release, ShouldRetryDownloadError, CreateCacheKeyForLocation...), `AssetBundleRequestOptions` (Crc, BundleSize, UseCrcForCachedBundle, UseUnityWebRequestForLocalBundles, ComputeSize), `ContentCatalogProvider`, `ContentCatalogData` present | names only |
| Local loader passes CRC to Unity | stock only (`AssetBundleProvider.cs` 647/651). `AssetBundleProvider` is not in any logged frame, so FM's copy of that file was not line-compared. **Not confirmed for FM** | stock fact; FM inferred |
| Catalog loading reads `catalog.hash`, uses catalog-location dependencies | stock logic known (Stage 3C). FM adds its own catalog manager (`RemoteCatalogHandler`, `ResourcesSubsystem.AddCatalog`/`OnAddressableCatalogLoaded`/`IsExternalDataCatalog`). The live `settings.json` catalog location has empty dependencies, but this does **not** show FM never reads `catalog.hash` | unresolved |
| FM wraps Addressables | `SI.Core.ResourcesSubsystem` (LoadAssetAsync, RegisterAddressables, local path overrides), `SI.Core.LocalAssetProvider` | confirmed (names) |

## 3. CRC and bundle-size implications (Phase 3)

Test facts (re-verified): original bundle `56966660...792e6`, 933,527 B, CRC `3949995c`; modified `ec4876b2...78b31`, 941,549 B, CRC `71f3eb63`; patched catalog copy `5648d8f9...cd83` with only the CRC field changed.

- **Stock 2.7.0:** `BundleSize` is read only by `AssetBundleRequestOptions.ComputeSize`, which `GetDownloadSizeOperation` and the web-download path call; `ComputeSize` returns 0 for non-remote paths. The local load path (`LoadFromFile(Async)(path, m_Options.Crc)`) does not use it. It is not used for validation or caching of local bundles.
- **FM:** the same members exist (names). FM's only size comparison found is in `SI.Live.DownloadRequest.Download` (remote live content). Whether FM's loader or `BuildVerifier` uses the size of an `aa` bundle is not established. The patched catalog keeps the original size (933,527) while the file is 941,549; stock behaviour says this is harmless for loading. The test should therefore be read as: size mismatch not expected to matter, not proven.
- **CRC:** nonzero CRC for every bundle in set C is passed to Unity's loader if FM matches stock; the patched catalog supplies the modified CRC, so no mismatch is expected from the loader. A CRC mismatch message would indicate the patched catalog was not the one used.

## 4. Validation of catalog, `catalog.hash`, bundles (Phase 4)

| Possible validator | What is known |
|---|---|
| Unity loader CRC (per bundle) | stock: yes if nonzero; FM unverified |
| Addressables `catalog.hash` | stock: only with catalog hash dependencies. FM has custom catalog code; its use of the local `catalog.hash` is unknown. `catalog.hash` derivation still unknown. Not claimed unused |
| **FM `BuildVerifier`** | **new finding.** Types `BuildVerifier` (`BeginVerify`, `IndexFiles`, `ComputeCRCAsync`, `OnFailure`, `s_blockingPaths`, `s_priorityPaths`), `BuildVerifierPaths`, `BuildVerifierUtilities.ReadManifest`, `BuildIntegrity` (`get_Integrity`, `Describe`, `m_modifiedPaths`, `m_failedPaths`); string literals `manifest.dat`, `--verify_build`, `build.integrity.state`, `modified`, `verified`, `Modified:\n`, `https://clyde.sgaas.net/reverify`. `fm_Data\manifest.dat` (31,200 B, modified 2026-11-17 19:46, SHA-256 `bb4db720d237e81530fc424fe7c762b355227f9f59258c1682282f7dd474b3ab`) contains the zlib CRC-32 (little-endian, 25-byte entries) of the whole file for **589 of 590** files under `aa\` (the exception is `build-report.json`, a leftover of an earlier Studio build, not a game file) and for `GameAssembly.dll`. 0 of 200,000 random 4-byte values were found, so these matches are not chance. The modified composition bundle's CRC is, of course, absent. |
| Steam | file verification/updates restore stock files when the user or Steam runs them; not run |
| Catalog-wide checksum or signature | none identified; the `catalog.bin` header and tables are only partly decoded |

**What `BuildVerifier` does on a mismatch is not known.** Evidence for a mild effect: a state string `build.integrity.state` that looks like a telemetry/crash attribute (alongside `UpdateCustomResourceCrashAttributes`), and Phase 6 / skin installs on the earlier build ran. Evidence it might be stricter: an `OnFailure` event, `s_blockingPaths`, and the `--verify_build` switch. Whether the Phase 6 bundles were in the earlier manifest is not known (no B-era `manifest.dat` was archived). Current `Player.log` has no verification line. Hypotheses, not findings.

## 5. Rollback-relevant facts

- Live files equal archived set C: `ui-tileslayouts_assets_all.bundle` `56966660...792e6` and `catalog.bin` `7e83abcb...a12d`.
- BepInEx and plugins (AutoDev, AutoDevProbe, FM27Atlas, FM27Inspector, Musterman) are installed and active in this game folder; they are a confounder for any log read and are not part of the verified set.
- `aa\StandaloneWindows64\build-report.json` (Nov 13) is a Studio artifact in the game folder; leave it.

## 6. Unresolved blockers

1. **BuildVerifier consequence for modified `aa` files** (could be reporting only, could block features or startup). Needs a decompiler look at the verifier (owner approval under the decompiler policy) or an accepted trial.
2. Whether FM's `AssetBundleProvider` and catalog loader match stock (native code not inspected; `AddressablesImpl.cs` is known to differ).
3. Whether FM reads the local `catalog.hash`.
4. Whether `Addressables` cache or `RemoteCatalogHandler` can register locations for the same key as the test record (key-level overlap not checked).
5. Which composition breakpoint is active on the owner's screen (see 7.7).

## 7. Proposed test and rollback (not executed)

Scope: one bundle and the catalog. No texture, stylesheet or other bundle. No change to `catalog.hash`, `settings.json`, `manifest.dat` or the cache.

**7.1 Files replaced** (under `...\Football Manager 27\fm_Data\StreamingAssets\aa\`):

| File | Original SHA-256 | Replacement SHA-256 |
|---|---|---|
| `StandaloneWindows64\ui-tileslayouts_assets_all.bundle` | `569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6` | `ec4876b29de9f1a6b33ef19f5901c3d07a6552687233e557c286b80559478b31` (from `stage3b-test-bundles\composition`) |
| `catalog.bin` | `7e83abcb289a0401504faf6a6f7dbe092c6663670155962a4576bcc1101ab12d` | `5648d8f965c2501ac9c90e5924bd794abc237cc9f597b9525644ba0e51adcd83` (from `stage3c-scratch`) |

**7.2 Is the catalog copy sufficient?** For the loader's CRC check, yes in theory (only CRC differs). It does not address BuildVerifier's manifest, the unchanged size field, or `catalog.hash`. No further catalog change is proposed; if the test shows a catalog-level rejection, stop rather than widen the patch.

**7.3 Cache:** do not touch `LocalLow\...\com.unity.addressables` or `Caching`. Record their hashes before and after the test (section 1 values) to show they were not changed by the run (the game itself may rewrite them; any change is evidence to record, not to undo).

**7.4 Backup (game closed, Steam not updating):** create a backup folder outside the game folder; copy the two originals; verify each backup's SHA-256 equals the table; also record `manifest.dat`, `catalog.hash`, `settings.json` hashes (unchanged controls). Abort if any hash differs from set C.

**7.5 Install:** copy the two replacements; verify SHA-256 of each installed file equals the replacement table; verify nothing else changed (hash `aa\` file list size/time vs before, or at least the controls).

**7.6 Restore:** game closed; copy the backups over the two files; verify SHA-256 equals the originals; re-verify controls; fallback: Steam "Verify integrity of game files" (owner-run).

**7.7 Baseline before install (stock files):** save the current `Player.log`; open the Squad screen and record, at a fixed window size and UI scale, a screenshot plus the inspector's element rectangles (`fm_dump_tree`/`fm_get_screen`) for the Training, Atmosphere and Tactics tiles. Note the active breakpoint indirectly by which tile geometry is shown (Standard 12+4 columns: Training x 12, y 4).

**7.8 Observations and how to read them:**

| Outcome | Evidence |
|---|---|
| CRC rejection | Unity/Addressables error naming `ui-tileslayouts_assets_all` and a CRC mismatch (expected text, from memory and unverified, "CRC Mismatch. Provided ..., calculated ... from data. Will not load AssetBundle"). **With FM's retry-without-CRC path the bundle may still load afterwards** (success row); the layout fails only if the retry also fails (then `OnLoadFailed`). A mismatch means the loader did not use the patched catalog CRC `71f3eb63` |
| Catalog rejection | game fails Addressables initialisation (no UI, "Unable to find any catalog locations", invalid key errors everywhere) |
| Other bundle-loading failure | exception for this bundle that is not a CRC message (archive open, dependency, `RemoteProviderException`), or Squad screen missing/blank |
| Integrity effect | any BuildVerifier/"modified"/integrity message, dialog, disabled feature, or new `build.integrity.state` value in `Player.log`/BepInEx logs |
| **Success (changed composition used)** | at the Standard breakpoint the Training tile's top moves from y 4 to y 5 (one grid row) and now overlaps the Atmosphere tile (y 6), measured against the 7.7 baseline in both screenshot and inspector rectangles; no new load errors. **Which load path ran** (addendum): moved tile **and no CRC error in `Player.log`** = the patched-catalog CRC matched; moved tile **and a native CRC-mismatch error for `ui-tileslayouts_assets_all`** = CRC mismatch followed by FM's no-CRC retry (message text for Unity 6000.3.18f1 unverified) |
| Inconclusive | no geometry change and no errors: the active composition may not be Standard (Large/Small/FMC variants were not edited) or the screen may not use the changed set; repeat at another window size only if the owner agrees; do not call it success or failure |

A running game, an unchanged log, or a normally drawn Squad screen is **not** evidence that the modified asset loaded.

**7.9 Evidence to capture:** hashes from 7.4/7.5/7.6, `Player.log` and BepInEx `LogOutput.log` before and after, the screenshots and inspector dumps, timestamps, the build number (27.1.0.2505117).

**7.10 Abort conditions (restore immediately, game closed):** any hash mismatch at any step; game fails to start or hangs at loading; catalog rejection; CRC or load errors for any bundle; any integrity/"modified" dialog or disabled feature; any change to the cache files or `manifest.dat`; any behaviour not in the table; the owner's wish to stop.

**Suggested precondition (owner decision):** either accept that `BuildVerifier` may flag the install as modified for the duration of the test, or authorise a targeted decompiler look at `BuildVerifier.ProcessVerify`/`OnFailure` first (policy: ask before using it).

## 8. Limits of this investigation

Read-only; names, string literals, logs, files and stock source only. No native code, no debugger, no game launch, no live behaviour. The metadata export covers names and constants of build 27.1 set C, not method bodies. `manifest.dat` was matched against file CRCs but its full record layout (25-byte entries, ordering, what the other 21 bytes hold) was not decoded.
