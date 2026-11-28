using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Text.Json;
using System.Text.RegularExpressions;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // P1b: candidate matching is a pure function (no Unity calls) so its logic can be mirrored in tests.
    internal sealed class ProfileCandidate
    {
        public string Type;
        public string Name;
        public string Path;       // panel-root relative, no P<n>/
        public string Label;      // plain text, tags stripped
    }

    internal static class ProfileMatch
    {
        internal static List<ProfileCandidate> Select(IEnumerable<ProfileCandidate> candidates, string text)
        {
            var hits = new List<ProfileCandidate>();
            foreach (ProfileCandidate c in candidates)
            {
                if (c == null || c.Label == null || text == null) continue;
                if (string.Equals(c.Label.Trim(), text.Trim(), StringComparison.Ordinal)) hits.Add(c);
            }
            return hits;
        }
    }

    // 0.2.20-scan-nav: profile-tab resolves by the visible label, not by the session-dependent anchor path.
    internal static class ProfileTab
    {
        internal static object Invoke(JsonElement p)
        {
            Actions.RequireActions();
            ProfileTabEntry entry = Entry(Tools.Str(p, "id", null));
            var found = Resolve(entry);
            if (found.Item3.Count != 1)
                throw new ToolFault("profile_tab_match_count", "matched " + found.Item3.Count + " " + entry.Handler +
                    "(s) for " + entry.Id + ": " + Describe(found.Item3));
            List<string> before = OpenAssets();
            var d = new Deferred();
            var clock = Stopwatch.StartNew();
            object detail;
            if (entry.Handler == "SIButton")
            {
                int idx = found.Item2.IndexOf(found.Item3[0]);
                if (idx < 0) throw new ToolFault("profile_tab_cast_failed", "matched candidate is not in the element list");
                VisualElement el = found.Item1[idx];
                if (el == null) throw new ToolFault("profile_tab_cast_failed", "matched SIButton element is null");
                string how;
                try { how = Panels.InvokeNavigation(el, null); }
                catch (Exception e) { throw new ToolFault("profile_tab_cast_failed", e.GetType().Name + ": " + e.Message); }
                detail = new Dictionary<string, object> { ["handler"] = how,
                    ["candidate"] = found.Item3[0].Path, ["label"] = found.Item3[0].Label };
            }
            else
            {
                int idx = found.Item2.IndexOf(found.Item3[0]);
                var dd = found.Item1[idx] as SI.Bindable.SIDropdown;
                List<string> choices = Choices(dd);
                int count = Panels.Safe(() => dd.ChoicesCount, 0);
                if (choices.Count == 0 && count <= 0)
                    throw new ToolFault("options_unreadable", "no option list could be read from " + entry.Id);
                string selected = Panels.Safe(() => Ui.Text(dd), null);
                string method;
                if (choices.Count > 0)
                {
                    dd.TrySetSelectedValue(SI.Core.TypedValue.Create(choices[0]));
                    method = "TrySetSelectedValue";
                }
                else
                {
                    try { dd.SelectedIndex = 0; }
                    catch (Exception e) { throw new ToolFault("profile_tab_no_select_method", e.GetType().Name + ": " + e.Message); }
                    method = "SelectedIndex=0";
                }
                detail = new Dictionary<string, object>
                {
                    ["handler"] = "SIDropdown." + method,
                    ["options"] = choices, ["optionIndexes"] = Enumerable.Range(0, Math.Max(0, count)).ToList(),
                    ["selected"] = selected, ["selectedIndex"] = Panels.Safe(() => dd.SelectedIndex, -1),
                    ["candidate"] = found.Item3[0].Path, ["label"] = found.Item3[0].Label,
                };
            }
            d.Step = () =>
            {
                if (clock.ElapsedMilliseconds < 2000) return;
                List<string> after = OpenAssets();
                d.Result = new Dictionary<string, object>
                {
                    ["id"] = entry.Id, ["opens"] = entry.Opens, ["handler"] = entry.Handler,
                    ["panelsBefore"] = before, ["panelsAfter"] = after,
                    ["panelsOpened"] = after.FindAll(x => !before.Contains(x)),
                    ["panelsClosed"] = before.FindAll(x => !after.Contains(x)),
                    ["waitedMs"] = 2000, ["detail"] = detail,
                };
                d.Done = true;
            };
            return d;
        }

        internal static VisualElement FindOne(ProfileTabEntry entry)
        {
            var found = Resolve(entry);
            if (found.Item3.Count != 1)
                throw new ToolFault("profile_tab_match_count", "matched " + found.Item3.Count + " " + entry.Handler +
                    "(s) for " + entry.Id + ": " + Describe(found.Item3));
            return found.Item1[found.Item2.IndexOf(found.Item3[0])];
        }

        // P1b: resolve only. Returns every candidate of the handler type with its relative path, label and match.
        internal static object ResolveOnly(JsonElement p)
        {
            Actions.RequireActions();
            ProfileTabEntry entry = Entry(Tools.Str(p, "id", null));
            var found = Resolve(entry);
            var rows = new List<object>();
            for (int i = 0; i < found.Item2.Count; i++)
            {
                ProfileCandidate c = found.Item2[i];
                var row = new Dictionary<string, object>
                {
                    ["type"] = c.Type, ["name"] = c.Name, ["path"] = c.Path, ["label"] = c.Label,
                    ["match"] = found.Item3.Contains(c),
                };
                if (entry.Handler == "SIDropdown" && i < found.Item1.Count)
                {
                    var dd = Panels.Safe(() => found.Item1[i].TryCast<SI.Bindable.SIDropdown>(), null);
                    if (dd != null) row["dropdown"] = DropdownDump(found.Item1[i], dd);
                }
                rows.Add(row);
            }
            return new Dictionary<string, object>
            {
                ["id"] = entry.Id, ["handler"] = entry.Handler, ["text"] = entry.Text,
                ["candidateCount"] = found.Item2.Count, ["matchCount"] = found.Item3.Count,
                ["candidates"] = rows,
            };
        }

        internal static ProfileTabEntry Entry(string id)
        {
            if (!NavPolicy.Loaded) throw new ToolFault("policy_missing", "nav policy is not loaded");
            if (string.IsNullOrWhiteSpace(id)) throw new ToolFault("bad_request", "profile-tab needs the entry id");
            foreach (ProfileTabEntry e in NavPolicy.P.Allow?.ProfileTabs ?? new ProfileTabEntry[0])
                if (e != null && e.Id == id) return e;
            throw new ToolFault("not_allowed", "'" + id + "' is not a profileTabs entry");
        }

        // (all candidates of the handler type, the labels that match the entry text)
        internal static Tuple<List<VisualElement>, List<ProfileCandidate>, List<ProfileCandidate>> Resolve(ProfileTabEntry entry)
        {
            SI.Bindable.Panel panel = FindPanel(entry.Panel);
            if (panel == null) throw new ToolFault("panel_missing", "no open panel " + entry.Panel);
            var elems = new List<VisualElement>();
            var cands = new List<ProfileCandidate>();
            Collect(panel, entry, elems, cands, 0);
            return Tuple.Create(elems, cands, ProfileMatch.Select(cands, entry.Text));
        }

        private static void Collect(VisualElement el, ProfileTabEntry entry, List<VisualElement> elems,
                                    List<ProfileCandidate> cands, int depth)
        {
            if (el == null || depth > 80) return;
            bool handler = false;
            if (entry.Handler == "SIDropdown" && el.TryCast<SI.Bindable.SIDropdown>() != null) handler = true;
            if (entry.Handler == "SIButton" && el.TryCast<SI.Bindable.SIButton>() != null) handler = true;
            if (handler && (string.IsNullOrEmpty(entry.Element) || el.name == entry.Element))
            {
                string path = Panels.Safe(() => Ui.PathOf(el, Ui.Roots(), out _), null) ?? "";
                int slash = path.IndexOf('/');
                string rel = slash >= 0 ? path.Substring(slash + 1) : path;
                elems.Add(el);
                cands.Add(new ProfileCandidate
                {
                    Type = Panels.Safe(() => Ui.TypeName(el), ""),
                    Name = el.name ?? "",
                    Path = rel,
                    Label = FirstText(el),
                });
            }
            int n = Panels.Safe(() => el.hierarchy.childCount, 0);
            for (int i = 0; i < n; i++) Collect(el.hierarchy.ElementAt(i), entry, elems, cands, depth + 1);
        }

        // The first descendant SIText whose text, tags stripped, is non-empty.
        private static string FirstText(VisualElement el)
        {
            var sit = Panels.Safe(() => el.TryCast<SI.Bindable.SIText>(), null);
            if (sit != null)
            {
                string raw = Panels.Safe(() => Ui.Text(el), "") ?? "";
                string plain = Regex.Replace(raw, "<[^>]*>", "").Trim();
                if (plain.Length > 0) return plain;
            }
            int n = Panels.Safe(() => el.hierarchy.childCount, 0);
            for (int i = 0; i < n; i++)
            {
                string t = FirstText(el.hierarchy.ElementAt(i));
                if (!string.IsNullOrEmpty(t)) return t;
            }
            return "";
        }

        private static string Describe(List<ProfileCandidate> cs)
        {
            return string.Join("; ", cs.Select(c => c.Path + " [" + c.Label + "]"));
        }

        private static SI.Bindable.Panel FindPanel(string asset)
        {
            SI.Bindable.PanelManager pm = PanelRuntime.Manager();
            if (pm == null) return null;
            var panels = new Il2CppSystem.Collections.Generic.List<SI.Bindable.Panel>();
            pm.GetAllOpenPanels(panels);
            for (int i = 0; i < panels.Count; i++)
            {
                SI.Bindable.Panel panel = panels[i];
                if (panel == null) continue;
                if (Panels.Safe(() => panel.PanelID?.name, null) == asset ||
                    Panels.Safe(() => panel.name, null) == asset) return panel;
            }
            return null;
        }

        private static Dictionary<string, object> DropdownDump(VisualElement el, SI.Bindable.SIDropdown dd)
        {
            List<string> values = Choices(dd);
            var list = new List<object>();
            for (int i = 0; i < values.Count; i++) list.Add(new Dictionary<string, object> { ["index"] = i, ["value"] = values[i] });
            string link = "none";
            for (VisualElement a = el; a != null; a = a.hierarchy.parent)
                if (Panels.Safe(() => a.TryCast<SI.Bindable.NavigableLink>(), null) != null) { link = "ancestor:" + Ui.Label(a); break; }
            if (link == "none")
            {
                var stack = new Stack<VisualElement>();
                stack.Push(el);
                while (stack.Count > 0)
                {
                    VisualElement cur = stack.Pop();
                    if (Panels.Safe(() => cur.TryCast<SI.Bindable.NavigableLink>(), null) != null) { link = "descendant:" + Ui.Label(cur); break; }
                    int n = Panels.Safe(() => cur.hierarchy.childCount, 0);
                    for (int i = 0; i < n; i++) stack.Push(cur.hierarchy.ElementAt(i));
                }
            }
            return new Dictionary<string, object>
            {
                ["m_choicesCount"] = values.Count,
                ["m_choices"] = list,
                ["optionIndexes"] = Enumerable.Range(0, Math.Max(0, Panels.Safe(() => dd.ChoicesCount, 0))).ToList(),
                ["labelAccessor"] = values.Count > 0,
                ["ChoicesCount"] = Panels.Safe(() => dd.ChoicesCount, -1),
                ["SelectedIndex"] = Panels.Safe(() => dd.SelectedIndex, -1),
                ["selectionValueBinding"] = Panels.Safe(() => dd.SelectionValueBinding != null, false),
                ["navigableLink"] = link,
            };
        }

        private static List<string> Choices(SI.Bindable.SIDropdown dd)
        {
            var list = new List<string>();
            try
            {
                var f = typeof(SI.Bindable.SIDropdown).GetField("m_choices",
                    System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public);
                if (f?.GetValue(dd) is System.Collections.IEnumerable e)
                    foreach (object o in e) if (o != null) list.Add(o.ToString());
            }
            catch (Exception) { }
            return list;
        }

        private static List<string> OpenAssets()
        {
            var names = new List<string>();
            try
            {
                SI.Bindable.PanelManager pm = PanelRuntime.Manager();
                if (pm == null) return names;
                var panels = new Il2CppSystem.Collections.Generic.List<SI.Bindable.Panel>();
                pm.GetAllOpenPanels(panels);
                for (int i = 0; i < panels.Count; i++)
                {
                    SI.Bindable.Panel panel = panels[i];
                    if (panel == null) continue;
                    string n = Panels.Safe(() => panel.PanelID?.name, null);
                    if (string.IsNullOrEmpty(n)) n = Panels.Safe(() => panel.name, null);
                    if (!string.IsNullOrEmpty(n) && !names.Contains(n)) names.Add(n);
                }
            }
            catch (Exception) { }
            names.Sort();
            return names;
        }
    }
}
