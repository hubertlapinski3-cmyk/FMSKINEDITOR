# Stage 3C - Offline Addressables Catalog Patching Feasibility

**Result:** a scratch copy of the set-C `catalog.bin` was patched so that one record's CRC field matches the Stage 3B modified composition bundle. Exactly four bytes changed, all 534 records still decode, and nothing else differs. This is a serialization experiment only.

**No game files were modified, no game was launched, nothing was installed or loaded, the original archived set-C files and `catalog.hash` were not touched, and no Studio code, tests or formats changed.** The live install was only read (`settings.json`).

Script: `docs/rea/evidence/stage-3c/patch_catalog.py` (reuses `decode_catalog.decode` from Stage 3B). Data: `stage-3c-catalog-patch-results.json`.

## 1. Inputs verified (Phase 1-2)

| Item | Path / identity | SHA-256 | Matches Stage 3B record |
|---|---|---|---|
| Original catalog | `bundle-sets-20261117\set-C-ccf4d25f\catalog.bin`, 3,315,302 bytes | `7e83abcb289a0401504faf6a6f7dbe092c6663670155962a4576bcc1101ab12d` | yes |
| Original bundle | set-C `StandaloneWindows64\ui-tileslayouts_assets_all.bundle`, 933,527 bytes | `569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6` | yes |
| Modified bundle | `stage3b-test-bundles\composition\ui-tileslayouts_assets_all.bundle`, 941,549 bytes | `ec4876b29de9f1a6b33ef19f5901c3d07a6552687233e557c286b80559478b31` | yes |

CRCs were recomputed from the actual files (`zlib.crc32` over the concatenated uncompressed nodes, same method as Stage 3B): original `3949995c`, modified `71f3eb63`. Both equal the recorded values.

## 2. Patch (Phase 3)

- Record: `ui-tileslayouts_assets_all_00348c98b609bb2a79d9a971e529bc40.bundle` (file `ui-tileslayouts_assets_all.bundle`), record offset 411,888 (`0x648f0`); the record was found by the Stage 3B structural decoder, unique match.
- Before: CRC `3949995c` (bytes `5c 99 49 39`), bundle size 933,527.
- After: CRC `71f3eb63` (bytes `63 eb f3 71`, little-endian), bundle size 933,527 **unchanged** (the modified bundle is 941,549 bytes; the catalog's size field was deliberately left alone, as instructed).
- Changed byte offsets: 411,896-411,899 (record +0x08..+0x0b), nothing else.
- Patched copy: `Documents\FMSKINSTUDIO\stage3c-scratch\catalog.bin`, 3,315,302 bytes, SHA-256 `5648d8f965c2501ac9c90e5924bd794abc237cc9f597b9525644ba0e51adcd83`.

## 3. Validation (Phase 4) - all passed

| Check | Result |
|---|---|
| File size equal | yes |
| Header (`42 89 e3 0d 02 00 00 00`) unchanged | yes |
| Records decoded: original / patched | 534 / 534, identical offsets |
| Records with any differing decoded field | 1: the target, field `crc_field` only (names, pointers, sizes, common ids, locations, tails identical for all 534) |
| Target CRC after | `71f3eb63` |
| Target size field | unchanged |
| Other 533 CRC values | unchanged (533/533) |
| Byte-level diff | exactly 4 bytes at 411,896-411,899; every other byte identical |
| Decode errors | none |
| Original catalog after the run | SHA-256 unchanged |

## 4. `catalog.hash` (Phase 5, read-only)

**Confirmed facts**
- Set C `catalog.hash`: 32 ASCII bytes `ccf4d25f06156f55e54a3548a6a2bb2d` (SHA-256 `da9456cc...5aa092`). Sets A and B have 32-character files of the same form (`b3067d45...`, `dfa1892e...`).
- It is not MD5, SHA-1 or SHA-256 (first or last 32 hex characters) of `catalog.bin`, of `catalog.bin` without its 8-byte header, or of the patched catalog; checked for all three sets (MD5 of set-C catalog is `da7c958c...`). Its derivation remains unknown. The 32-hex form is consistent with a `Hash128` string, as the stock code parses it (`Hash128.Parse`), which is a naming consistency, not a derivation.
- Live `aa\settings.json`: the only catalog location (`catalog.bin`) has **empty `m_Dependencies`**, and `m_DisableCatalogUpdateOnStart` is `false`.

**Documented stock Addressables 2.7.0 behaviour (source read in Stage 3B):** the hash file is used only when the catalog location carries hash dependencies (`ContentCatalogProvider.DetermineIdToLoad`, `AddressablesImpl.CheckForCatalogUpdates`): the remote hash is compared with a cached/local hash to decide whether to load a local, cached or remote catalog. With no dependencies on the catalog location, that code path is not taken.

**Hypotheses (not established)**
- Because FM's catalog location has no hash dependency, stock code would not read `catalog.hash` when loading `catalog.bin`, and an unchanged `catalog.hash` would not cause a rejection. This depends on FM's embedded Addressables matching stock 2.7.0 and on `catalog.hash` not being read by FM's own code or by Steam/launcher logic; neither was observed.
- Studio's existing tamper check uses file hashes of the catalog (`LEARNINGS`), so a patched catalog would be reported as a game update by Studio itself. That is Studio behaviour, not game behaviour.

**Not established:** whether the game validates `catalog.hash` or `catalog.bin` in any way; how `catalog.hash` is derived; whether anything else (Steam verification aside) checks the catalog.

## 5. What this stage does and does not establish

Established:
- The catalog CRC field can be rewritten in a copy by a 4-byte, structure-aware edit with no collateral change, and the result decodes with the same decoder as the original.
- The modified composition bundle's CRC `71f3eb63` was independently recomputed.

Not established (needs approval and runtime evidence, none of which was attempted):
- Whether FM's embedded loader enforces the CRC (stock does) and so whether a patched catalog is needed or sufficient.
- Whether the unchanged size field (933,527 vs the modified 941,549 bytes) matters. Stock 2.7.0's local path does not use `BundleSize` for loading (not verified for FM).
- Whether FM or Steam validate `catalog.bin` or `catalog.hash`.
- Whether FM reads a cached catalog copy from `LocalLow\...\com.unity.addressables` instead of the installed one (that folder exists on this machine; not inspected).
- Any in-game behaviour. Offline serialization success is not evidence of in-game success.

## 6. Unresolved structural questions

- The location record tail (+0x14 onward) and the rest of the catalog are still undecoded; this patch relies only on the verified CRC field.
- No catalog-wide checksum field was identified; absence of one in the decoded parts is not proof the game has none.

Stopped here. No installation, runtime experiment, Stage 3D or 3E work was started; explicit approval is needed before any of those.
