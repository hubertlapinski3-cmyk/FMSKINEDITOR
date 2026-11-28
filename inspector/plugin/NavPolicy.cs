using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;

namespace Crimson.Inspector
{
    // 0.2.8-scan-nav: the navigation policy is DATA, not source. The plugin reads nav-policy.json once at
    // start-up; changing the lists or the load-card guard strings never needs a rebuild.
    //
    // Search order (first existing file wins):
    //   1. <BepInEx>\plugins\FM27Inspector\nav-policy.json      (the plugin folder)
    //   2. <folder containing FM27Inspector.dll>\nav-policy.json (the copy shipped next to the DLL)
    //   3. <BepInEx root>\nav-policy.json
    //   4. the repo file: <dir>\inspector\nav-policy.json found by walking up from the current directory,
    //      then by walking up from the DLL directory (at most 8 parents each)
    //
    // A missing or invalid file FAILS CLOSED: every navigation/click target is refused, read-only tools keep
    // working, and diagnostics names every path tried plus the parse/validation error. There is no compiled-in
    // fallback list: the only policy is the file that diagnostics reports.
    internal sealed class NavPolicyData
    {
        public string Schema { get; set; }
        public string Version { get; set; }
        public string Name { get; set; }
        public string Match { get; set; }
        public NavAllow Allow { get; set; }
        public NavDeny Deny { get; set; }
        public LoadCardPolicy LoadCardGuard { get; set; }
        public Dictionary<string, string[]> Views { get; set; }
        public string ViewsNote { get; set; }
        public DiscoveryPolicy Discovery { get; set; }
        public AutoScopePolicy AutoScope { get; set; }
        public NavTimeouts Timeouts { get; set; }
    }

    internal sealed class NavAllow
    {
        public string[] MainTabs { get; set; }
        public string[] MainPanels { get; set; }
        public string[] SubPanels { get; set; }
        public string[] ProfilePanels { get; set; }
        public string[] MainTabElements { get; set; }
        public string[] BackElements { get; set; }
        public string[] ContinueElements { get; set; }
        public string[] DropdownElements { get; set; }
        public string PlayerRowTemplate { get; set; }
        public string[] ElementRoles { get; set; }
        public string[] ExitFlow { get; set; }
        public LoadCardEntry[] LoadCards { get; set; }

        // 0.2.9-scan-nav: container-context tab bars. A tab/sub-tab is a control that lives inside one of
        // TabBars (exact container name) and inside that bar's EntryList (exact inner region), and whose own
        // nearest handler is SIButton, NavigableLink or SIDropdown.
        public TabBarPolicy[] TabBars { get; set; }
        public TabEntryPolicy[] Tabs { get; set; }
        public MoreOverflowPolicy MoreOverflow { get; set; }
        public TextLinkEntry[] TextLinks { get; set; }
        public ProfileTabEntry[] ProfileTabs { get; set; }
    }

    // P1: one profile tab entry (SIButton or SIDropdown) with its own anchor.
    internal sealed class ProfileTabEntry
    {
        public string Id { get; set; }
        public string Role { get; set; }
        public string Panel { get; set; }
        public string Handler { get; set; }
        public string Element { get; set; }
        public string Text { get; set; }
        public string Anchor { get; set; }
        public string Option { get; set; }
        public string Opens { get; set; }
    }

    // 0.2.18-scan-nav: the only rich-text link the scanner may invoke. Exact panel asset, SIText element name,
    // tag-stripped text and link id; any other request is refused.
    internal sealed class TextLinkEntry
    {
        public string Id { get; set; }
        public string Role { get; set; }              // "text-link"
        public string Panel { get; set; }
        public string Element { get; set; }
        public string Text { get; set; }
        public int LinkId { get; set; }
        public string Notes { get; set; }
    }

    // The secondary bar's "More" overflow: an SIDropdown whose own selection method switches sub-tabs.
    internal sealed class MoreOverflowPolicy
    {
        public string Name { get; set; }
        public string Ancestor { get; set; }
        public string Container { get; set; }
        public string EntryList { get; set; }
        public string Notes { get; set; }
    }

    // 0.2.10: panels opened by an approved tab/sub-tab/More are in scope unless they are denied or match an
    // out-of-scope token category. Nothing is written back to the policy.
    internal sealed class AutoScopePolicy
    {
        public bool Enabled { get; set; }
        public string[] AppliesToRoles { get; set; }
        public Dictionary<string, string[]> OutOfScopeCategories { get; set; }
        public string Notes { get; set; }
    }

    // One tab-bar container, proven from the measured trees. `Container` is the outer element name (MainNav /
    // SecondaryNavigationBar); `EntryList` is the inner region that actually holds the tab controls, so chrome
    // such as BackButton (inside MainNav but outside ManagingClubButtons) and the Bookmarks list (inside
    // SecondaryNavigationBar but outside SecondaryTabsList) can never be classified as a tab.
    internal sealed class TabBarPolicy
    {
        public string Name { get; set; }
        public string Role { get; set; }              // "main" | "sub"
        public string EntryList { get; set; }
        public string ProofPath { get; set; }
        public string Proof { get; set; }
    }

    // One promoted tab control. Identity is the exact control (handler type + element name) inside the named bar
    // and entry list, optionally narrowed by label text and by the nearest named wrapper ancestor.
    internal sealed class TabEntryPolicy
    {
        public string Id { get; set; }
        public string Kind { get; set; }              // "tab" | "sub-tab"
        public string Container { get; set; }
        public string Handler { get; set; }           // SIButton | NavigableLink | SIDropdown
        public string ElementName { get; set; }
        public string Ancestor { get; set; }
        public string Text { get; set; }
        public string Panel { get; set; }
        public string Path { get; set; }
        public string Notes { get; set; }
    }

    internal sealed class NavDeny
    {
        public string[] Panels { get; set; }
        public string[] Elements { get; set; }
        public string[] ElementClasses { get; set; }
    }

    internal sealed class LoadCardEntry
    {
        public string Kind { get; set; }
        public string Type { get; set; }
        public string Name { get; set; }
        public string[] Classes { get; set; }
        public string Id { get; set; }
        public string Notes { get; set; }
    }

    internal sealed class LoadCardPolicy
    {
        // 0.2.8-scan-nav: when true only the club marker is required from the card text. The card shows club,
        // game date and "Last Saved", not the manager or the save name; managerMarker/saveMarker stay in the
        // policy as expected values and are only required when clubOnly is false.
        public bool ClubOnly { get; set; }
        public string ClubMarker { get; set; }
        public string ManagerMarker { get; set; }
        public string SaveMarker { get; set; }
        public string[] ConfirmAfterLoad { get; set; }
        public bool RequireLoadCardGone { get; set; }
        public int WaitMs { get; set; }
        public string OnMismatch { get; set; }
        public string Notes { get; set; }
    }

    internal sealed class DiscoveryPolicy
    {
        public string OutputFolder { get; set; }
        public bool NeverAutoAllow { get; set; }
        public bool PolicyWritableByTool { get; set; }
        public string[] Kinds { get; set; }
        public string Notes { get; set; }
    }

    internal sealed class NavTimeouts
    {
        public int DefaultMs { get; set; }
        public int QuitMs { get; set; }
        public int LoadMs { get; set; }
    }

    internal static class NavPolicy
    {
        internal const string Schema = "fm27-nav-policy/1";
        private static readonly string[] None = new string[0];

        private static NavPolicyData _p = Empty();

        // 0.2.10: POLICY HOT-RELOAD. The data file is re-read when its mtime/size changes (checked at most once a
        // second), so a promoted entry or a corrected guard takes effect in the RUNNING game with no restart. A
        // bad edit is never applied: the last good policy stays in force (fail closed for anything new) and a
        // `policy_reload_failed` fault names the file and the reason. Existing reads (`NavPolicy.P`) trigger the
        // freshness check, so every tool sees the current data without an extra call.
        internal static NavPolicyData P { get { EnsureFresh(); return _p; } }
        internal static bool Loaded { get; private set; }
        internal static string LoadedPath { get; private set; }
        internal static string Sha256 { get; private set; }
        internal static string Fault { get; private set; }
        internal static string FaultKind { get; private set; }
        internal static int ReloadCount { get; private set; }
        internal static int ReloadFailures { get; private set; }
        internal static string LastReloadUtc { get; private set; }
        internal static string LastReloadError { get; private set; }
        private static long _stampTicks = -1;
        private static long _stampLength = -1;
        private static DateTime _lastCheck = DateTime.MinValue;
        internal static readonly List<string> Searched = new List<string>();

        internal static NavPolicyData Empty() => new NavPolicyData
        {
            Schema = Schema,
            Version = "none",
            Match = "fail-closed: no policy loaded",
            Allow = new NavAllow
            {
                MainTabs = None, MainPanels = None, SubPanels = None, ProfilePanels = None,
                MainTabElements = None, BackElements = None, ContinueElements = None, DropdownElements = None,
                PlayerRowTemplate = "", ElementRoles = None, ExitFlow = None, LoadCards = new LoadCardEntry[0],
                TabBars = new TabBarPolicy[0], Tabs = new TabEntryPolicy[0], MoreOverflow = null,
            },
            Deny = new NavDeny { Panels = None, Elements = None, ElementClasses = None },
            LoadCardGuard = new LoadCardPolicy
            {
                ClubOnly = true, ClubMarker = "", ManagerMarker = "", SaveMarker = "", ConfirmAfterLoad = None,
                RequireLoadCardGone = true, WaitMs = 60000, OnMismatch = "",
            },
            Views = new Dictionary<string, string[]>(StringComparer.OrdinalIgnoreCase),
            Discovery = new DiscoveryPolicy { NeverAutoAllow = true, PolicyWritableByTool = false, Kinds = None },
            Timeouts = new NavTimeouts { DefaultMs = 20000, QuitMs = 8000, LoadMs = 60000 },
        };

        // Called once from InspectorPlugin.Load. Never throws: a broken policy is a diagnosed fail-closed state.
        internal static void Load()
        {
            Searched.Clear();
            Loaded = false;
            LoadedPath = null;
            Sha256 = null;
            Fault = null;
            FaultKind = null;
            ReloadCount = 0;
            ReloadFailures = 0;
            LastReloadUtc = null;
            LastReloadError = null;
            _stampTicks = -1;
            _stampLength = -1;
            _lastCheck = DateTime.MinValue;

            List<string> candidates = SearchPaths();
            foreach (string path in candidates)
            {
                Searched.Add(path);
                if (!File.Exists(path)) continue;
                try
                {
                    byte[] bytes = File.ReadAllBytes(path);
                    string sha = Sha(bytes);
                    string text = System.Text.Encoding.UTF8.GetString(bytes).TrimStart('\uFEFF');
                    NavPolicyData data = JsonSerializer.Deserialize<NavPolicyData>(text, new JsonSerializerOptions
                    {
                        PropertyNameCaseInsensitive = true,
                        ReadCommentHandling = JsonCommentHandling.Skip,
                        AllowTrailingCommas = true,
                    });
                    string why = Validate(data);
                    if (why != null)
                    {
                        _p = Empty();
                        FaultKind = "policy_invalid";
                        Fault = "policy_invalid at " + path + ": " + why +
                                ". Navigation is refused (fail closed). Paths tried: " + string.Join("; ", Searched);
                        InspectorPlugin.Logger?.LogError("[Inspector] " + Fault);
                        RememberStamp(path);
                        return;
                    }
                    _p = data;
                    Loaded = true;
                    LoadedPath = path;
                    Sha256 = sha;
                    RememberStamp(path);
                    InspectorPlugin.Logger?.LogInfo("[Inspector] nav policy loaded: " + path + " sha256=" + sha);
                    return;
                }
                catch (Exception e)
                {
                    _p = Empty();
                    FaultKind = "policy_invalid";
                    Fault = "policy_invalid at " + path + " (" + e.GetType().Name + ": " + e.Message +
                            "). Navigation is refused (fail closed). Paths tried: " + string.Join("; ", Searched);
                    InspectorPlugin.Logger?.LogError("[Inspector] " + Fault);
                    RememberStamp(path);
                    return;
                }
            }

            _p = Empty();
            FaultKind = "policy_missing";
            Fault = "policy_missing: no nav-policy.json at any of the searched paths (" + string.Join("; ", Searched) +
                    "). Navigation is refused (fail closed).";
            InspectorPlugin.Logger?.LogError("[Inspector] " + Fault);
        }

        internal static void RequireLoaded()
        {
            EnsureFresh();
            if (Loaded) return;
            throw new ToolFault(FaultKind ?? "policy_unavailable",
                "navigation is refused because no valid nav policy is loaded: " + (Fault ?? "unknown policy fault"));
        }

        // 0.2.10 hot reload: re-read the loaded policy when its mtime/size changes. Never throws.
        //   - good edit: applied immediately; LoadedPath/Sha256/fault state update as at start-up;
        //   - bad edit: NOT applied; the last good policy stays in force and `policy_reload_failed` names the file.
        internal static void EnsureFresh()
        {
            if (Quit.ShuttingDown) return;
            DateTime now = DateTime.UtcNow;
            if ((now - _lastCheck).TotalMilliseconds < 1000) return;
            _lastCheck = now;

            string path = LoadedPath;
            if (string.IsNullOrEmpty(path))
            {
                foreach (string candidate in SearchPaths())
                {
                    if (!File.Exists(candidate)) continue;
                    path = candidate;
                    break;
                }
                if (path == null) return;
            }

            long ticks, length;
            try
            {
                FileInfo fi = new FileInfo(path);
                if (!fi.Exists)
                {
                    if (Loaded) ReloadFailed(path, "the file disappeared");
                    return;
                }
                ticks = fi.LastWriteTimeUtc.Ticks;
                length = fi.Length;
            }
            catch (Exception e)
            {
                if (Loaded) ReloadFailed(path, e.GetType().Name + ": " + e.Message);
                return;
            }
            if (ticks == _stampTicks && length == _stampLength) return;

            try
            {
                byte[] bytes = File.ReadAllBytes(path);
                string sha = Sha(bytes);
                if (Loaded && string.Equals(sha, Sha256, StringComparison.Ordinal))
                {
                    RememberStamp(path);                         // touched only; content is the loaded content
                    return;
                }
                string text = System.Text.Encoding.UTF8.GetString(bytes).TrimStart('\uFEFF');
                NavPolicyData data = JsonSerializer.Deserialize<NavPolicyData>(text, new JsonSerializerOptions
                {
                    PropertyNameCaseInsensitive = true,
                    ReadCommentHandling = JsonCommentHandling.Skip,
                    AllowTrailingCommas = true,
                });
                string why = Validate(data);
                if (why != null)
                {
                    ReloadFailed(path, "policy_invalid: " + why);
                    return;
                }
                _p = data;
                Loaded = true;
                LoadedPath = path;
                Sha256 = sha;
                Fault = null;
                FaultKind = null;
                ReloadCount++;
                LastReloadUtc = DateTime.UtcNow.ToString("o");
                LastReloadError = null;
                RememberStamp(path);
                InspectorPlugin.Logger?.LogInfo("[Inspector] nav policy HOT-RELOADED: " + path + " sha256=" + sha);
            }
            catch (Exception e)
            {
                ReloadFailed(path, e.GetType().Name + ": " + e.Message);
            }
        }

        private static void ReloadFailed(string path, string why)
        {
            ReloadFailures++;
            LastReloadError = why;
            FaultKind = "policy_reload_failed";
            Fault = "policy_reload_failed at " + path + ": " + why + ". The last good policy is still in force" +
                    (Loaded ? " (loaded from " + LoadedPath + ", sha256 " + Sha256 + ")" : " but none was loaded (fail closed)") +
                    "; the bad edit was NOT applied.";
            RememberStamp(path);
            InspectorPlugin.Logger?.LogError("[Inspector] " + Fault);
        }

        // 0.2.10: quit begins; the hot-reload check must not touch the filesystem during shutdown.
        internal static void Shutdown() { Quit.ShuttingDown = true; }

        private static void RememberStamp(string path)
        {
            try
            {
                FileInfo fi = new FileInfo(path);
                if (!fi.Exists) { _stampTicks = -1; _stampLength = -1; return; }
                _stampTicks = fi.LastWriteTimeUtc.Ticks;
                _stampLength = fi.Length;
            }
            catch (Exception)
            {
                _stampTicks = -1;
                _stampLength = -1;
            }
        }

        // Exact search order. Kept as a method so diagnostics and tests can read the same list the loader uses.
        internal static List<string> SearchPaths()
        {
            var list = new List<string>();
            var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            void Add(string p)
            {
                if (string.IsNullOrWhiteSpace(p)) return;
                string full;
                try { full = Path.GetFullPath(p); } catch (Exception) { full = p; }
                if (seen.Add(full)) list.Add(full);
            }

            string pluginPath = Safe(() => BepInEx.Paths.PluginPath, null);
            Add(pluginPath == null ? null : Path.Combine(pluginPath, "FM27Inspector", "nav-policy.json"));

            string dllDir = Safe(() => Path.GetDirectoryName(typeof(NavPolicy).Assembly.Location), null);
            if (string.IsNullOrWhiteSpace(dllDir)) dllDir = AppContext.BaseDirectory;
            Add(dllDir == null ? null : Path.Combine(dllDir, "nav-policy.json"));

            string root = Safe(() => BepInEx.Paths.BepInExRootPath, null);
            Add(root == null ? null : Path.Combine(root, "nav-policy.json"));

            // Repo fallback: walk up from the process directory, then from the DLL directory.
            foreach (string start in new[] { Safe(() => Directory.GetCurrentDirectory(), null), dllDir })
            {
                string dir = start;
                for (int i = 0; i < 8 && !string.IsNullOrWhiteSpace(dir); i++)
                {
                    Add(Path.Combine(dir, "inspector", "nav-policy.json"));
                    DirectoryInfo parent = Safe(() => Directory.GetParent(dir), null);
                    dir = parent?.FullName;
                }
            }
            return list;
        }

        internal static string Sha(byte[] bytes)
        {
            using (SHA256 sha = SHA256.Create())
                return string.Concat(sha.ComputeHash(bytes).Select(b => b.ToString("X2")));
        }

        internal static string ShaFile(string path)
        {
            try { return File.Exists(path) ? Sha(File.ReadAllBytes(path)) : null; }
            catch (Exception) { return null; }
        }

        private static string Validate(NavPolicyData d)
        {
            if (d == null) return "empty document";
            if (!string.Equals(d.Schema, Schema, StringComparison.Ordinal)) return "schema is '" + d.Schema + "', expected '" + Schema + "'";
            if (d.Allow == null) return "missing allow object";
            if (d.Deny == null) return "missing deny object";
            if (d.LoadCardGuard == null) return "missing loadCardGuard object";
            if (d.Timeouts == null) return "missing timeouts object";
            if (Empty(d.Allow.MainTabs)) return "allow.mainTabs is empty";
            if (Empty(d.Allow.MainPanels)) return "allow.mainPanels is empty";
            if (Empty(d.Allow.MainTabElements)) return "allow.mainTabElements is empty";
            if (Empty(d.Deny.Panels)) return "deny.panels is empty";
            if (Empty(d.Deny.Elements)) return "deny.elements is empty";
            if (Empty(d.Allow.LoadCards)) return "allow.loadCards is empty";
            if (d.AutoScope == null) return "missing autoScope object";
            if (d.AutoScope.AppliesToRoles == null || d.AutoScope.AppliesToRoles.Length == 0)
                return "autoScope.appliesToRoles is empty";
            if (d.AutoScope.OutOfScopeCategories == null || d.AutoScope.OutOfScopeCategories.Count == 0)
                return "autoScope.outOfScopeCategories is empty";
            if (d.Allow.MoreOverflow != null)
            {
                if (string.IsNullOrWhiteSpace(d.Allow.MoreOverflow.Name) ||
                    string.IsNullOrWhiteSpace(d.Allow.MoreOverflow.Ancestor) ||
                    string.IsNullOrWhiteSpace(d.Allow.MoreOverflow.Container))
                    return "allow.moreOverflow needs name, ancestor and container";
            }
            if (Empty(d.Allow.TabBars)) return "allow.tabBars is empty: tab classification is container-context only";
            foreach (TabBarPolicy bar in d.Allow.TabBars)
            {
                if (bar == null || string.IsNullOrWhiteSpace(bar.Name) || string.IsNullOrWhiteSpace(bar.EntryList))
                    return "allow.tabBars entry must have an exact name and entryList";
                if (bar.Role != "main" && bar.Role != "sub")
                    return "allow.tabBars role must be 'main' or 'sub', not '" + bar.Role + "'";
            }
            if (d.Allow.Tabs != null)
            {
                var ids = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                foreach (TabEntryPolicy t in d.Allow.Tabs)
                {
                    if (t == null || string.IsNullOrWhiteSpace(t.Id) || !ids.Add(t.Id))
                        return "allow.tabs every entry needs a unique id";
                    if (t.Kind != "tab" && t.Kind != "sub-tab")
                        return "allow.tabs '" + t.Id + "' kind must be 'tab' or 'sub-tab'";
                    if (string.IsNullOrWhiteSpace(t.Container) || string.IsNullOrWhiteSpace(t.Handler))
                        return "allow.tabs '" + t.Id + "' needs container and handler";
                    if (string.IsNullOrWhiteSpace(t.ElementName) && string.IsNullOrWhiteSpace(t.Text))
                        return "allow.tabs '" + t.Id + "' needs an elementName or text identity";
                }
            }
            foreach (LoadCardEntry c in d.Allow.LoadCards)
            {
                if (c == null || string.IsNullOrWhiteSpace(c.Name) || Empty(c.Classes))
                    return "allow.loadCards entry must have a name and at least one exact class";
            }
            if (string.IsNullOrWhiteSpace(d.LoadCardGuard.ClubMarker)) return "loadCardGuard.clubMarker is empty";
            if (string.IsNullOrWhiteSpace(d.LoadCardGuard.ManagerMarker)) return "loadCardGuard.managerMarker is empty";
            if (string.IsNullOrWhiteSpace(d.LoadCardGuard.SaveMarker)) return "loadCardGuard.saveMarker is empty";
            if (Empty(d.LoadCardGuard.ConfirmAfterLoad)) return "loadCardGuard.confirmAfterLoad is empty";
            if (!d.LoadCardGuard.ConfirmAfterLoad.Any(m => !string.IsNullOrWhiteSpace(m) &&
                m.IndexOf("Manager", StringComparison.OrdinalIgnoreCase) >= 0))
                return "loadCardGuard.confirmAfterLoad must contain the manager name 'Manager'; a load is confirmed by the career's own text";
            foreach (string forbidden in new[] { "Last Saved", "last saved" })
            {
                if (d.LoadCardGuard.ClubMarker.Contains(forbidden) || d.LoadCardGuard.ManagerMarker.Contains(forbidden) ||
                    d.LoadCardGuard.SaveMarker.Contains(forbidden))
                    return "loadCardGuard markers must not use a 'Last Saved' timestamp; the date changes with every save";
            }
            return null;
        }

        private static bool Empty(string[] a) => a == null || a.Length == 0;
        private static bool Empty<T>(T[] a) => a == null || a.Length == 0;

        internal static T Safe<T>(Func<T> read, T fallback)
        {
            try { return read(); } catch (Exception) { return fallback; }
        }

        internal static object Describe()
        {
            EnsureFresh();
            return new Dictionary<string, object>
            {
                ["schema"] = Schema,
                ["loaded"] = Loaded,
                ["path"] = LoadedPath,
                ["sha256"] = Sha256,
                ["state"] = Loaded ? (FaultKind == "policy_reload_failed" ? "loaded-last-good" : "loaded") : (FaultKind ?? "policy_unavailable"),
                ["fault"] = Fault,
                ["searchOrder"] = SearchPaths(),
                ["searched"] = Searched.ToArray(),
                ["source"] = "nav-policy.json is the only policy source; the plugin has no compiled-in allow/deny lists",
                ["failClosed"] = "a missing or invalid file refuses every click/navigate (policy_missing / policy_invalid); read-only tools keep working",
                ["hotReload"] = new Dictionary<string, object>
                {
                    ["enabled"] = true,
                    ["trigger"] = "file mtime/size change, checked at most once per second on any policy read",
                    ["badEdit"] = "NOT applied; the last good policy stays in force and the fault names the file",
                    ["reloads"] = ReloadCount,
                    ["failures"] = ReloadFailures,
                    ["lastReloadUtc"] = LastReloadUtc,
                    ["lastError"] = LastReloadError,
                },
            };
        }
    }
}

