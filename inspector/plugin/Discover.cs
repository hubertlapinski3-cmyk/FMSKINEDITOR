using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.Json;
using UnityEngine;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // 0.2.9-scan-nav: classification is CONTAINER CONTEXT, not names or classes.
    //
    // A tab or sub-tab is a control that
    //   (a) lives inside a policy tab bar (exact container name, e.g. MainNav / SecondaryNavigationBar) AND
    //       inside that bar's exact entry-list region (e.g. ManagingClubButtons / SecondaryTabsList), and
    //   (b) carries a real handler on itself: SIButton, NavigableLink, or SIDropdown (selection).
    //
    // Everything else is recorded by what it actually is: NavigableLink -> nav-link, SIDropdown -> dropdown,
    // SIButton -> button. Non-control decoration (an SIImage, a style setter, a text node) is not a candidate at
    // all, so an image can no longer be reported as a sub-tab and BackButton (inside MainNav but OUTSIDE
    // ManagingClubButtons) can no longer be reported as a tab.
    //
    // The candidate list is written OUTSIDE the repository. It is evidence only: nothing here writes the policy
    // file and no candidate is ever auto-allowed.
    internal static class Discover
    {
        internal static object Run(JsonElement p, Budget budget)
        {
            NavPolicy.RequireLoaded();
            string only = Tools.Str(p, "panel", null);
            bool allOpen = Tools.Bool(p, "allOpen", true);
            int maxNodes = Tools.Int(p, "maxNodes", 20000, 100, 100000);
            int maxCandidates = Tools.Int(p, "maxCandidates", 4000, 1, 20000);
            bool includeText = Tools.Bool(p, "text", true);

            string policyBefore = NavPolicy.ShaFile(NavPolicy.LoadedPath);
            var panels = OpenPanels();
            if (panels.Count == 0) throw new ToolFault("not_found", "discover: no open panels to inspect");
            if (!string.IsNullOrWhiteSpace(only))
                panels = panels.Where(x => string.Equals(Panels.Norm(x.Id), Panels.Norm(only), StringComparison.Ordinal)).ToList();
            if (panels.Count == 0)
                throw new ToolFault("not_found", "discover: no open panel matches '" + only + "'");

            var panelRecords = new List<object>();
            var all = new List<Dictionary<string, object>>();
            List<Ui.Root> roots = Ui.Roots();
            var counts = new Dictionary<string, int>(StringComparer.OrdinalIgnoreCase);
            foreach (string kind in new[] { "tab", "sub-tab", "nav-link", "dropdown", "button", "unknown" })
                counts[kind] = 0;

            void Add(string panelId, string anchor, VisualElement el, string kind, List<object> into)
            {
                var rec = Identity(panelId, anchor, el, kind, includeText, roots);
                string key = panelId + "|" + rec["path"] + "|" + rec["name"] + "|" + rec["type"];
                if (all.Any(x => (string)x["key"] == key)) return;
                rec["key"] = key;
                all.Add(rec);
                into.Add(rec);
                counts[kind] = (counts.TryGetValue(kind, out int n) ? n : 0) + 1;
            }

            foreach (PanelRef panel in panels)
            {
                var found = new List<object>();
                var bars = new List<object>();
                int nodes = 0;
                bool partial = false;
                string panelPath = Panels.Safe(() => Ui.PathOf(panel.Element, roots, out _), null);
                if (string.IsNullOrEmpty(panelPath)) panelPath = "Panel#" + panel.Id;

                Walk(panel.Element, 0, el =>
                {
                    if (budget.Spent || ++nodes > maxNodes) { partial = true; return false; }
                    if (all.Count >= maxCandidates) { partial = true; return false; }
                    string kind = Classify(el, bars);
                    if (kind == null) return true;
                    Add(panel.Id, panelPath, el, kind, found);
                    return true;
                });

                // The tab bars live in the persistent title-bar panel, not inside the screen panel. Walk the
                // bar containers themselves (exact policy names) and attribute what they show to THIS panel, so a
                // visited screen's sub-tabs are discovered with it. Walking only the two containers keeps the
                // main-thread budget available even on an 8k-node screen.
                foreach (Ui.Root root in roots)
                {
                    WalkBars(root.Element, 0, bar =>
                    {
                        if (budget.Spent || ++nodes > maxNodes) { partial = true; return false; }
                        if (all.Count >= maxCandidates) { partial = true; return false; }
                        string kind = Classify(bar, bars);
                        if (kind == null) return true;
                        Add(panel.Id, panelPath, bar, kind, found);
                        return true;
                    });
                }

                var views = found
                    .Where(x => (string)((Dictionary<string, object>)x)["kind"] == "tab" ||
                                (string)((Dictionary<string, object>)x)["kind"] == "sub-tab")
                    .Select(x => ((Dictionary<string, object>)x)["view"] as string)
                    .Where(t => !string.IsNullOrWhiteSpace(t))
                    .Distinct(StringComparer.OrdinalIgnoreCase)
                    .ToList();
                panelRecords.Add(new Dictionary<string, object>
                {
                    ["panel"] = panel.Id,
                    ["anchor"] = panelPath,
                    ["count"] = found.Count,
                    ["viewsDiscovered"] = views,
                    ["tabBars"] = bars,
                    ["partial"] = partial,
                    ["candidates"] = found,
                });
            }

            // Second pass: UI outside an open Panel (the start-screen load card can be such a case).
            if (allOpen && all.Count < maxCandidates)
            {
                foreach (Ui.Root root in roots)
                {
                    string rootPath = Panels.Safe(() => Ui.PathOf(root.Element, roots, out _), null) ?? "P?";
                    var found = new List<object>();
                    var bars = new List<object>();
                    int nodes = 0;
                    bool partial = false;
                    Walk(root.Element, 0, el =>
                    {
                        if (budget.Spent || ++nodes > maxNodes) { partial = true; return false; }
                        if (all.Count >= maxCandidates) { partial = true; return false; }
                        string path = Panels.Safe(() => Ui.PathOf(el, roots, out _), null);
                        if (string.IsNullOrEmpty(path)) return true;
                        if (all.Any(x => string.Equals((string)x["path"], path, StringComparison.Ordinal))) return true;
                        string kind = Classify(el, bars);
                        if (kind == null) return true;
                        var rec = Identity("root:" + (root.Element.name ?? rootPath), rootPath, el, kind, includeText, roots);
                        rec["key"] = "root|" + path;
                        all.Add(rec);
                        found.Add(rec);
                        counts[kind] = (counts.TryGetValue(kind, out int n) ? n : 0) + 1;
                        return true;
                    });
                    if (found.Count > 0)
                        panelRecords.Add(new Dictionary<string, object>
                        {
                            ["panel"] = "root:" + (root.Element.name ?? rootPath),
                            ["anchor"] = rootPath,
                            ["count"] = found.Count,
                            ["viewsDiscovered"] = found
                                .Where(x => (string)((Dictionary<string, object>)x)["kind"] == "tab" ||
                                            (string)((Dictionary<string, object>)x)["kind"] == "sub-tab")
                                .Select(x => ((Dictionary<string, object>)x)["view"] as string)
                                .Where(t => !string.IsNullOrWhiteSpace(t))
                                .Distinct(StringComparer.OrdinalIgnoreCase).ToList(),
                            ["tabBars"] = bars,
                            ["partial"] = partial,
                            ["candidates"] = found,
                        });
                }
            }

            string stamp = DateTime.UtcNow.ToString("yyyyMMddTHHmmssZ", CultureInfo.InvariantCulture);
            string folder = CandidateFolder();
            Directory.CreateDirectory(folder);
            string name = Tools.Str(p, "file", null);
            string file = Path.Combine(folder, Ui.SafeFile(string.IsNullOrWhiteSpace(name) ? stamp : name) + ".json");

            string policyAfter = NavPolicy.ShaFile(NavPolicy.LoadedPath);
            var payload = new Dictionary<string, object>
            {
                ["schema"] = "fm27-nav-candidates/2",
                ["stamp"] = stamp,
                ["plugin"] = InspectorPlugin.Version,
                ["kind"] = "discovery-candidates",
                ["classifier"] = "container-context: inside a policy tab bar and its entry list AND an own SIButton/NavigableLink/SIDropdown handler",
                ["tabBars"] = AllowList.TabBars.Select(b => new Dictionary<string, object>
                {
                    ["name"] = b.Name, ["role"] = b.Role, ["entryList"] = b.EntryList,
                    ["proofPath"] = b.ProofPath, ["proof"] = b.Proof,
                }).ToArray(),
                ["neverAutoAllow"] = true,
                ["autoAllowed"] = new string[0],
                ["policyWritableByTool"] = false,
                ["policy"] = new Dictionary<string, object>
                {
                    ["path"] = NavPolicy.LoadedPath,
                    ["sha256"] = NavPolicy.Sha256,
                    ["sha256Before"] = policyBefore,
                    ["sha256After"] = policyAfter,
                    ["unchangedByTool"] = policyBefore != null && policyBefore == policyAfter,
                },
                ["candidateCount"] = all.Count,
                ["counts"] = counts,
                ["panels"] = panelRecords,
                ["notes"] = "Candidates are evidence only. This tool never writes the policy file; a candidate " +
                            "becomes navigable only after an explicit policy edit.",
            };
            string json = JsonSerializer.Serialize(payload, new JsonSerializerOptions { WriteIndented = true });
            File.WriteAllText(file, json);
            string sha = NavPolicy.ShaFile(file);

            Actions.ActionLog("discover", null, only, "ok candidates=" + all.Count + " file=" + file);
            return new Dictionary<string, object>
            {
                ["file"] = file,
                ["sha256"] = sha,
                ["stamp"] = stamp,
                ["candidateCount"] = all.Count,
                ["counts"] = counts,
                ["panels"] = panelRecords,
                ["tabBars"] = payload["tabBars"],
                ["neverAutoAllow"] = true,
                ["autoAllowed"] = new string[0],
                ["policyWritten"] = false,
                ["policy"] = payload["policy"],
                ["outsideRepo"] = folder,
                ["notes"] = "the full candidate list, with exact identities, is in `file`; it is not an allow-list",
            };
        }

        private sealed class PanelRef
        {
            public string Id;
            public VisualElement Element;
        }

        private static List<PanelRef> OpenPanels()
        {
            var list = new List<PanelRef>();
            var seen = new HashSet<long>();
            var pm = PanelRuntime.Manager();
            if (pm != null)
            {
                try
                {
                    var panels = new Il2CppSystem.Collections.Generic.List<SI.Bindable.Panel>();
                    pm.GetAllOpenPanels(panels);
                    for (int i = 0; i < panels.Count; i++)
                    {
                        SI.Bindable.Panel panel = panels[i];
                        if (panel == null || !seen.Add(panel.Pointer.ToInt64())) continue;
                        string id = Panels.Safe(() => panel.PanelID?.name, null);
                        if (string.IsNullOrEmpty(id)) id = Panels.Safe(() => panel.name, null);
                        if (string.IsNullOrEmpty(id)) id = "Panel#" + i;
                        list.Add(new PanelRef { Id = id, Element = panel });
                    }
                }
                catch (Exception e)
                {
                    InspectorPlugin.Logger?.LogWarning("[Inspector] discover: PanelManager failed (" + e.GetType().Name + ": " + e.Message + "), walking roots");
                }
            }
            if (list.Count == 0)
            {
                foreach (Ui.Root root in Ui.Roots())
                {
                    Walk(root.Element, 0, el =>
                    {
                        SI.Bindable.Panel panel = Panels.Safe(() => el.TryCast<SI.Bindable.Panel>(), null);
                        if (panel != null && seen.Add(panel.Pointer.ToInt64()))
                        {
                            string id = Panels.Safe(() => panel.PanelID?.name, null);
                            if (string.IsNullOrEmpty(id)) id = Panels.Safe(() => panel.name, null);
                            if (string.IsNullOrEmpty(id)) id = "Panel#" + (list.Count + 1);
                            list.Add(new PanelRef { Id = id, Element = panel });
                        }
                        return true;
                    });
                }
            }
            return list;
        }

        // Returns null when the element is not a navigation control at all. Kinds are decided by the element's
        // own handler plus container context; names and classes are never used.
        internal static string Classify(VisualElement el, List<object> bars)
        {
            string handler = AllowList.TabHandlerOf(el);
            if (handler == null) return null;

            TabBarPolicy bar = AllowList.TabBarOf(el);
            if (bar != null)
            {
                if (bar.Role == "main" && handler != "SIButton") return "dropdown";
                string barPath = Panels.Safe(() => Ui.PathOf(FindAncestorNamed(el, bar.Name), Ui.Roots(), out _), null);
                bool known = bars.Any(x => string.Equals((string)((Dictionary<string, object>)x)["name"], bar.Name, StringComparison.Ordinal));
                if (!known)
                    bars.Add(new Dictionary<string, object>
                    {
                        ["name"] = bar.Name,
                        ["role"] = bar.Role,
                        ["entryList"] = bar.EntryList,
                        ["path"] = barPath,
                    });
                return bar.Role == "main" ? "tab" : "sub-tab";
            }

            if (handler == "NavigableLink") return "nav-link";
            if (handler == "SIDropdown") return "dropdown";
            if (handler == "SIButton") return "button";
            return "unknown";
        }

        private static VisualElement FindAncestorNamed(VisualElement el, string name)
        {
            string want = Panels.Norm(name);
            for (VisualElement a = el; a != null; a = a.hierarchy.parent)
                if (Panels.Norm(a.name) == want) return a;
            return el;
        }

        // Every non-empty text under the control (template labels sit several wrappers down), de-duplicated.
        private static string TextSubtree(VisualElement el, int depth, int maxDepth, int maxChars)
        {
            if (el == null || depth > maxDepth) return "";
            var parts = new List<string>();
            void Collect(VisualElement cur, int d)
            {
                if (cur == null || d > maxDepth || parts.Count > 64) return;
                string t = Panels.Safe(() => Ui.Text(cur), "");
                if (!string.IsNullOrEmpty(t) && !parts.Contains(t)) parts.Add(t);
                int n = cur.hierarchy.childCount;
                for (int i = 0; i < n; i++) Collect(cur.hierarchy.ElementAt(i), d + 1);
            }
            Collect(el, depth);
            string s = string.Join(" ", parts).Trim();
            return s.Length <= maxChars ? s : s.Substring(0, maxChars);
        }

        // Walk only the policy's tab-bar containers, not whole roots.
        private static void WalkBars(VisualElement el, int depth, Func<VisualElement, bool> visit)
        {
            if (el == null || depth > 80) return;
            string name = el.name ?? "";
            foreach (TabBarPolicy bar in AllowList.TabBars)
            {
                if (Panels.Norm(name) == Panels.Norm(bar.Name))
                {
                    Walk(el, 0, visit);
                    return;
                }
            }
            int n = el.hierarchy.childCount;
            for (int i = 0; i < n; i++) WalkBars(el.hierarchy.ElementAt(i), depth + 1, visit);
        }

        private static Dictionary<string, object> Identity(string panel, string panelPath, VisualElement el, string kind, bool includeText, List<Ui.Root> roots)
        {
            Rect b = Panels.Safe(() => el.worldBound, default(Rect));
            var classes = Panels.Safe(() => Ui.Classes(el), new List<string>()) ?? new List<string>();
            string text = includeText ? Panels.Safe(() => Ui.Text(el), "") : "";
            if (string.IsNullOrEmpty(text) && includeText) text = TextSubtree(el, 0, 6, 256);
            TabBarPolicy bar = AllowList.TabBarOf(el);
            string ancestor = bar == null ? "" : AllowList.NearestNamedAncestor(el, bar.Name, bar.EntryList);
            string view = "";
            if (kind == "tab")
            {
                for (VisualElement a = el.hierarchy.parent; a != null; a = a.hierarchy.parent)
                {
                    string n = a.name ?? "";
                    if (n.Length > 6 && n.EndsWith("Button", StringComparison.Ordinal)) { view = n; break; }
                }
                if (view.Length == 0) view = text.Trim();
            }
            else if (kind == "sub-tab")
            {
                view = text.Trim();
            }
            var ancestors = new List<string>();
            for (VisualElement a = el.hierarchy.parent; a != null && ancestors.Count < 8; a = a.hierarchy.parent)
                if (!string.IsNullOrEmpty(a.name)) ancestors.Add(a.name);
            return new Dictionary<string, object>
            {
                ["panel"] = panel,
                ["panelPath"] = panelPath,
                ["path"] = Panels.Safe(() => Ui.PathOf(el, roots, out _), null) ?? (panelPath + "/?"),
                ["name"] = el.name ?? "",
                ["type"] = Panels.Safe(() => Ui.TypeName(el), ""),
                ["classes"] = classes,
                ["label"] = Panels.Safe(() => Ui.Label(el, classes), ""),
                ["text"] = text,
                ["view"] = view,
                ["kind"] = kind,
                ["handler"] = AllowList.TabHandlerOf(el) ?? "",
                ["container"] = bar?.Name ?? "",
                ["entryList"] = bar?.EntryList ?? "",
                ["barRole"] = bar?.Role ?? "",
                ["ancestor"] = ancestor,
                ["ancestors"] = ancestors,
                ["visible"] = Panels.Safe(() => Ui.SelfVisible(el) && Ui.AncestorsVisible(el), false),
                ["enabled"] = Panels.Safe(() => el.enabledInHierarchy, false),
                ["bounds"] = new[] { Ui.Num(b.x), Ui.Num(b.y), Ui.Num(b.width), Ui.Num(b.height) },
            };
        }

        private static string CandidateFolder()
        {
            string env = Environment.GetEnvironmentVariable("FM27_INSPECTOR_CANDIDATE_DIR");
            if (!string.IsNullOrWhiteSpace(env)) return env;
            string configured = NavPolicy.P.Discovery?.OutputFolder;
            if (!string.IsNullOrWhiteSpace(configured)) return configured;
            return Path.Combine(Path.GetTempPath(), "fm27-nav-candidates");
        }

        private static void Walk(VisualElement el, int depth, Func<VisualElement, bool> visit)
        {
            if (el == null || depth > 80) return;
            if (!visit(el)) return;
            int n = el.hierarchy.childCount;
            for (int i = 0; i < n; i++) Walk(el.hierarchy.ElementAt(i), depth + 1, visit);
        }
    }
}
