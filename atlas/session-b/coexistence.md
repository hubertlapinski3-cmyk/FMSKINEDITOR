# Coexistence facts (Session B, test 1)

## DLL hashes (sha256, taken 2026-11-16T12:02Z)
- `plugins/AutoDev/AutoDev.dll` ab059919cf7c77a571e47caeb6be0cf72c1ff18df5e1285c3c09b3a4ae1e098f
- `plugins/AutoDev/AutoDev.Domain.dll` da58fbcb519b6933d77a21112377842ede75154daba728aaebfe80efce0da3a6
- `plugins/AutoDevProbe/AutoDev.Probe.dll` cac20bec5c13de2550255bfe2e096233631709dbd22fac188ae1632d6791a17d
- `plugins/FM27Inspector/FM27Inspector.dll` 1c698c3db45dc59fcf01fda0c4a8a64819ddc6185982237898ff29638ffd7c6f
- `plugins/FM27Atlas/FM27Atlas.dll` 2fc6293fd737c23fa5deb2d46eebeffab0f56bea4683822eeaec3eab032c543c
- FM27Inspector.dll equals the contract's recorded hash (`1c698c3d…`): yes

## AutoDev binding to FM27Inspector's assembly identity: **no**
Method: System.Reflection.Metadata (a small .NET 8 reader; ILSpy is not installed). AutoDev 1.0.0, AutoDev.Domain 1.0.0 and AutoDev.Probe 0.1.0 have no assembly reference to FM27Inspector, no type reference whose name contains 'Inspector', and no user string mentioning Inspector or fm27. Their references are BepInEx, Harmony, Il2CppInterop and game assemblies (SI.*, FM.GamePlugin) only. A binding by reflection with a string built at run time is not excluded by a static check; none was seen.

## FM27Inspector (deployed 0.2.2): identity and tool families
- GUID `app.hubert.fm27inspector`, pipe `fm27-crimson-inspector`, assembly FM27Inspector 1.0.0.0 (the repo source says version 0.5.1-capture; the deployed binary reports 0.2.2, so the source is NOT the deployed binary).
- Tool families seen answering in this session: status (fm_status), read (fm_find, fm_get_screen, fm_get_styles, fm_describe, fm_colour_source, fm_dump_tree, fm_screenshot, fm_diagnostics), action (fm_click, fm_scroll; needs AllowActions=true, set by the owner's recorded waiver).
- Called during Session B with FM27Atlas loaded: fm_status, fm_find, fm_get_screen, fm_get_styles, fm_diagnostics, fm_dump_tree, fm_screenshot, fm_click (navigation only).

## AutoDev warnings at startup (verbatim, with FM27Atlas loaded)
    [Info   :   AutoDev] [Startup] AutoDev 1.0.0 loaded
    [Info   :   AutoDev] [Startup] game build key: 27.0.1.2503222|59530712 -> Unknown
    [Warning:   AutoDev] [Startup] Unknown game build (27.0.1.2503222|59530712): AutoDev is read-only. Add this key to [Run] KnownBuilds in hubert.autodev.cfg to allow writes.
    [Warning:   AutoDev] [Startup] self-check FAILED: event capture: FM.GamePlugin.GameInteropSubsystem.SendEvent - type not found
    [Info   :   AutoDev] [Startup] writes: schedule=True youth=True roles=False focus=False graduation=False workload=False onAdvance=False
    [Info   :   AutoDev] [Startup] reader and button driver started

Cause of the first two: AutoDev's own config lists KnownBuilds = KnownBuilds = 27.0.1.2494769|59515392 and the game is 27.0.1.2503222|59530712 (a game update, unrelated to Atlas).

## YoshiAlfieTileOrganiser.dll (checked at the owner's request, metadata only)
sha256 002153c89eaff81f62fc26b5a99db890eb31946d6525e7dcfaa04449c657b3c2, 44,544 bytes, assembly YoshiAlfieTileOrganiser 1.0.0.0. References BepInEx.Core, BepInEx.Unity.IL2CPP, Il2CppInterop.Runtime, SI.Bindable, SI.UI, UnityEngine.UIElementsModule/CoreModule, Il2Cppmscorlib, System.Linq; no Harmony. Types: Organiser, Plugin ([BepInPlugin]), TileRunner (LateUpdate), UI (MainRoot, Q, Shown, FindShownByClass, AddClasses). A Portal tile-layout editor (config keys PortalOverview Enabled / ResetLayout / HiddenTiles / TileSizes). Not used by FM27Atlas.

## Plugins folder state at the control run
At 20:36 local the owner moved every plugin out of BepInEx/plugins into BepInEx/plugins-parked; the control launch logged "0 plugins to load". (This is a stricter control than 'FM27Atlas disabled': no plugin at all, including AutoDev and FM27Inspector.)

## With-plugin leg launch (2026-11-16 ~21:46Z), all four plugins restored from Desktop\plugins (hashes equal the pinned ones)
- `LogOutput.log`: `4 plugins to load`; FM27 Atlas 0.2.0-capture, FM27 Crimson Inspector 0.2.2 (`actions: False`), AutoDev 1.0.0, AutoDev Probe 0.1.0 all loaded; 0 exceptions; PointerMoveEvent hooked on 5 roots.
- **AutoDev `self-check passed`** in this launch (the first launch logged `self-check FAILED: … SendEvent - type not found`). The `Unknown game build … read-only` warning is unchanged. So the earlier self-check failure was transient; the build-gate warning is not.
- The Inspector config was regenerated with defaults (sha256 `6743f150a7cd5fc7…`, AllowActions false, so `fm_click` is disabled, and DumpFolder defaults to `the Crimson workspace\workspace\notes\ui-dumps`). The contract's pinned config hash `ad6b2013…` is not the deployed config.
- Surface shape check against the earlier recorded outputs: fm_status (ms, plugin, game, unity, scene, roots, pid), fm_find (ms, matches, scanned, partial, snapshot, frame), fm_get_styles (label, classes, pseudo, resolved, inline, sheets, component), fm_dump_tree (ms, file, nodes, partial, snapshot), fm_diagnostics (roots, assemblies): same keys as before.
