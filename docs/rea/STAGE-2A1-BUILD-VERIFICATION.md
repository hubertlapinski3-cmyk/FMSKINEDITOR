# Stage 2A.1 — Steam-verified build baseline

Verification date: 2026-11-17  
Steam verification status: **Owner-confirmed**  
Scope: read-only identity check of the active Steam installation against the archived set-C manifest. No game files were changed and the game was not launched.

## 1. Installation identity and reported version

- Steam app: `Football Manager 27`, AppID `4530370`; installed under the sole Steam library found in `libraryfolders.vdf`.
- Active installation: `C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27`.
- Steam appmanifest build ID: `26620374`. This is Steam's depot/app build identifier, not the FM product version.
- FM version associated with this installation: **27.1.0.2505117**. The executable version previously reported by the game's inspector/startup observation is recorded in [BUILD-C-WHAT-MOVED.md](../BUILD-C-WHAT-MOVED.md). This check did not launch the game; it binds that prior version observation to this installation through matching core-file hashes. The Steam appmanifest alone does not report the FM product version.
- `fm.exe` file version resource reports Unity `6000.3.18.9883062`; it is not used as the FM product version.
- Current `fm_Data\StreamingAssets\aa\catalog.hash`: `ccf4d25f06156f55e54a3548a6a2bb2d`, equal to the set-C catalog hash.

Steam verification is owner-confirmed as requested. Steam's library metadata and game version strings are context only; file identity below is determined by SHA-256.

## 2. Core file comparison

| File | Current full path | Bytes | Current SHA-256 | Recorded set-C SHA-256 | Result |
|---|---|---:|---|---|---|
| `GameAssembly.dll` | `C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27\GameAssembly.dll` | 59,904,984 | `3f4a26c4869d6429d2e73c276adc64bdfaf6f3c86ce44fe0de93d14683a5d7e9` | `3f4a26c4869d6429d2e73c276adc64bdfaf6f3c86ce44fe0de93d14683a5d7e9` | **MATCH** |
| `global-metadata.dat` | `C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27\fm_Data\il2cpp_data\Metadata\global-metadata.dat` | 15,803,356 | `d6d7158370979a67dbc94db87ccfd7d624bb6d9ea7fba87b929ebd250ab02069` | `d6d7158370979a67dbc94db87ccfd7d624bb6d9ea7fba87b929ebd250ab02069` | **MATCH** |

Both files are byte-identical to the files used for the retained REA metadata inspection. This verifies the static metadata inputs against the current installation; it does not establish method invocation, runtime UI behavior, or skin editability.

## 3. UI AssetBundle comparison

The active Addressables directory is `C:\Program Files (x86)\Steam\steamapps\common\Football Manager 27\fm_Data\StreamingAssets\aa\StandaloneWindows64`. The baseline is `%USERPROFILE%\Documents\FMSKINSTUDIO\bundle-sets-20261117\set-C-ccf4d25f\MANIFEST.json` (SHA-256 `7ad45460ddf3711f1f2a5d256c11e8759756948e65e7f9485a61b94005f2e121`; manifest-declared source is the same active installation path; catalog hash `ccf4d25f06156f55e54a3548a6a2bb2d`).

All **44** selected UI bundles were present and matched the set-C manifest by both file size and SHA-256: **44 MATCH, 0 MISMATCH, 0 UNAVAILABLE**. The selection follows existing project inventory categories for VisualTreeAssets, styles, tile layouts, table factories/views, navigation, tactics, match, data, fonts, icons, textures, and backgrounds. Full hashes are recorded below.

| Bundle | Bytes | SHA-256 |
|---|---:|---|
| `ui-backgrounds_assets_.bundle` | 34063148 | `ffe5ebc6d0aaa2331320ab933ee83fe64b668f95f2ea0bd31094b3f3c4ab47bd` |
| `ui-backgrounds_assets_1x.bundle` | 315615 | `636ea2ad85fdf49383566a1ffba4a1f40bbf64e9718bb75be466901a66ebb5a0` |
| `ui-backgrounds_assets_2x.bundle` | 499870 | `ba43c4862d5125d441720370021c81ee0d345f80579e9b64a1c35376faf50ba1` |
| `ui-backgrounds_assets_3x.bundle` | 921959 | `e374045f928270856258eae81680ea5a5a71aad303d9294aad2b56783ad65d1f` |
| `ui-backgrounds_assets_4x.bundle` | 1348264 | `20c5d91c7b49c2ae8b2deea0fc1b59345e640c51da8c97c72cb9f30bf8906713` |
| `ui-backgrounds_assets_common.bundle` | 64725925 | `6d116e98c667cc9f992c69a06ac8a0531eddef566628e92710542929b08df28d` |
| `ui-datacollections_assets_all.bundle` | 145994 | `8aa059224502d02f729dda92e8afebdc53ae78613577898a89d16cd0f6dd91cf` |
| `ui-fonts_assets_production.bundle` | 17533003 | `d79466d88b4b11fe6f012aaf1a97e5f5677c9e95aa96f46ef0937c810f2aacef` |
| `ui-globalnavigation_assets_all.bundle` | 23421 | `46a02128b767ddf7b02ab824ca56eba1b4380f129fab9827f25f2128a3ed629f` |
| `ui-icons_assets_.bundle` | 12799 | `b2bba9907ab77cc2512bbda405c6fa5b41e33729708fdab46d01b8bde6e6858e` |
| `ui-icons_assets_1x.bundle` | 344327 | `ea9cd04739c620f7f6320d70e0c5b3184ebc0c1dc1e0f7ee428f215f3cddad91` |
| `ui-icons_assets_2x.bundle` | 621807 | `a8ecfaba4ab900c6626cffc8621d847a9b2eec4c1b50a1a63ebbcefdcc851b6c` |
| `ui-icons_assets_3x.bundle` | 753114 | `844d0d20da7d1dd6674ae70f31f051f69a5a559800fc22a5871a1c84000fbed8` |
| `ui-icons_assets_4x.bundle` | 934450 | `372ad76a2fdee6809a5715399199733db4e153240bcce7de82294a4350444bd7` |
| `ui-icons_assets_common.bundle` | 1234116 | `7e85fd786afdafe04145356f599f929cbcfb3876a643ccdf796973173ceabe14` |
| `ui-iconspriteatlases_assets_1x.bundle` | 2131478 | `5423b87c51c175838404e0e19f9cb3d152bf008eaf2c2e7c2f6e1c305566a8a9` |
| `ui-iconspriteatlases_assets_2x.bundle` | 4742537 | `7f62813c3f09d7f6a2eb555451e008ab9e068f33b536eaffa0977241fedc0e5e` |
| `ui-iconspriteatlases_assets_3x.bundle` | 6855782 | `c0535401134b0fc2c7219283deb3c28b3f8eb5d96eb855ef827cd1eb051115d7` |
| `ui-iconspriteatlases_assets_4x.bundle` | 8820108 | `4495a63c7123e0691e02c7e30819f5c7305f3400eaf302aaddbb067562a16cfd` |
| `ui-managercreation_assets_all.bundle` | 150733 | `cbdf593416b1fc2647152f3573e71e65eb845731134229369db745d34a308b7c` |
| `ui-managercreationimages_assets_all.bundle` | 15143480 | `be19e3f09e32907f2f56bbc53f040f76c0fc3c6a2605f7e188e43ed9494dae17` |
| `ui-match_assets_all.bundle` | 10763 | `25cf70c557d2caf8257563420b6a8e45d0e033890fc9d479f7841cff2f6cdcab` |
| `ui-panelids_assets_all.bundle` | 86637 | `c1ff659fa38327b8a5f96316abb68783eab785587ca8afb01e323439ccc9411c` |
| `ui-staticdataentries_assets_all.bundle` | 38772 | `d36a897e5db683383ffde3f7f6faae3f90f393ad78e4f30e34a57a79d1b3b4c8` |
| `ui-styles_assets_.bundle` | 1908 | `1ca70c0d77d357b9b0f079f1ecf7ecc885123387517569df33b5146d22eea987` |
| `ui-styles_assets_1x.bundle` | 141859 | `bc7f093ea2e49e43b9c3ee8c0ae669062e11a336dc2a311adc4f843014a38c4f` |
| `ui-styles_assets_2x.bundle` | 179334 | `acfd796d88a0132d74611b85bc498c704dbe9ceaa386e168a14f11f369f8ccf5` |
| `ui-styles_assets_3x.bundle` | 297448 | `728b158fb5242d62a8d6830ed300326b258f84eb07309f5437f0c9f3f4fbdd05` |
| `ui-styles_assets_4x.bundle` | 446843 | `2fa3bc97b6fd4368af982d6a87e105cad3f244fb181c0b5a07c827b584eed6e6` |
| `ui-styles_assets_common.bundle` | 336995 | `8a95687e800f996b0234d7c5a039da17e578f14834eeb97054aeaf138870baea` |
| `ui-styles_assets_default.bundle` | 1142125 | `44f92ef5b5bc0537e3821cbf963aab2fa25563e1b9695895337d26cc0fc914a7` |
| `ui-styles_assets_match.bundle` | 14023 | `309a1834c44b3a5658f9488758f6b4e071bde8b9ebb02dabdd2a01880b834108` |
| `ui-tablefactories_assets_all.bundle` | 186035 | `0b4a3e6832df2a78d16ae0773e72038ff59b15590f967e2a2f4480d0b520fa73` |
| `ui-tableviews_assets_all.bundle` | 359788 | `398948cb49cf887623eed03db760fc35cd3ef44185cee4258498c6167df88aff` |
| `ui-tactics_assets_all.bundle` | 41603 | `9ed9b111b1287f4ce05b3c22ebfc4bccd3df09f14893562c2ebb668edb3594f3` |
| `ui-textures_assets_all.bundle` | 10844551 | `fc81e51a5a03ab3f6e736e1f71b3c03ebccc94afe5b54615a9048318def27c6e` |
| `ui-tileslayouts_assets_all.bundle` | 933527 | `569666607b04449dd48c00390615b196c0218889c406a6cb0d46d5754d0792e6` |
| `ui-visualfunctions_assets_all.bundle` | 688876 | `46e77b597b901cb099fcb231d0d21f24b9c563d31982514a99d858326830d2d6` |
| `ui-visualtreeassets_assets_fantasydraftvisualtreeassetpreload.bundle` | 174562 | `10d30e6c23a856daa109d4ca29091e0594a9533f8e92e7e63901ae15b8df90e3` |
| `ui-visualtreeassets_assets_gameworldvisualtreeassetpreload.bundle` | 9333802 | `1618945bc2fd70fa234d61ee35b4802012b56fdf3b2bbaca062bdaad732059d2` |
| `ui-visualtreeassets_assets_globalvisualtreeassetpreload.bundle` | 3714885 | `9912a5b1b264112739dff1487414725dd5277ad87bab5526291ea751b2859559` |
| `ui-visualtreeassets_assets_initvisualtreeassetpreload.bundle` | 19604 | `c38a51973f1e01f73c94b44ac3e487f2159fb426bbe48deaa0780420c201feab` |
| `ui-visualtreeassets_assets_introvisualtreeassetpreload.bundle` | 147264 | `43d2c751c7071565887f6b6d11432c004341e6d0f242168448bd02ed80c4d835` |
| `ui-visualtreeassets_assets_matchvisualtreeassetpreload.bundle` | 539034 | `25fad901a77a442afb2c04a967cb0338590aa6a8ca37d90d0b3846fbb2a0667e` |

## 4. Build-C comparison and final classification

- `GameAssembly.dll`: **MATCH**.
- `global-metadata.dat`: **MATCH**.
- `catalog.hash`: **MATCH**.
- Selected UI AssetBundles: **44 MATCH; 0 MISMATCH; 0 UNAVAILABLE** against the archived set-C manifest.
- **Final baseline classification: MATCH for the two REA core inputs and the 44 selected UI bundles.** The retained REA metadata Evidence is byte-identical, by its source file hashes, to the core files in the owner-confirmed Steam-verified installation.

## 5. Remaining limitations

- Steam verification is owner-confirmed; this task did not run Steam verification or launch/query the game.
- FM version `27.1.0.2505117` is the previously recorded game-reported version associated with these exact core hashes. The executable resource itself reports a Unity engine build, not the FM product version.
- This check compared the core files and 44 selected UI bundles, not every file in the installation or all 534 archived bundles. It does not independently prove that every installation file is vanilla.
- The install root contains additional directories including `BepInEx` and `FM Blog Classic Skin 112 Restore`; this pass did not inspect their contents or determine their runtime effects.
- Hash identity verifies static analysis inputs, not runtime behavior, call paths, execution, or skin editability.

No tests were run. Verification consisted of read-only path discovery, file-size/hash calculation, comparison to the recorded build-C hashes and archived set-C bundle manifest, and a read-only check of the Steam manifest/catalog metadata.
