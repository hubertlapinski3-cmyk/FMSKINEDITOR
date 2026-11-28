using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Text.Json;
using System.Text.RegularExpressions;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // 0.2.18-scan-nav: the narrow rich-text link action. The owner click on a player name lands on the SIText
    // (not a NavigableLink); the game's own path is SIText.InvokeLink(int) -> PersonReferenceClickedHandler.
    // This action is allowed only for the one policy entry (role "text-link"); it never dispatches an event and
    // never falls back to OnPointerUpLink or a bare ClickEvent.
    internal static class TextLink
    {
        internal static object Invoke(JsonElement p)
        {
            Actions.RequireActions();
            if (!NavPolicy.Loaded) throw new ToolFault("policy_missing", "nav policy is not loaded; text links are refused");
            string panelName = Tools.Str(p, "panel", null);
            string element = Tools.Str(p, "element", null);
            string text = Tools.Str(p, "text", null);
            int linkId = Tools.Int(p, "linkId", -1, 0, 1000000);
            if (string.IsNullOrWhiteSpace(panelName) || string.IsNullOrWhiteSpace(element) ||
                string.IsNullOrWhiteSpace(text) || linkId < 0)
                throw new ToolFault("bad_request", "panel, element, text and linkId are required");

            TextLinkEntry entry = null;
            foreach (TextLinkEntry e in NavPolicy.P.Allow?.TextLinks ?? new TextLinkEntry[0])
            {
                if (e == null || e.Role != "text-link") continue;
                if (e.Panel == panelName && e.Element == element && e.Text == text && e.LinkId == linkId) { entry = e; break; }
            }
            if (entry == null)
                throw new ToolFault("text_link_not_allowed", "no text-link entry for panel=" + panelName +
                    " element=" + element + " text='" + text + "' linkId=" + linkId);

            SI.Bindable.Panel panel = FindOpenPanel(panelName);
            if (panel == null) throw new ToolFault("text_link_panel_missing", "no open panel with asset " + panelName);

            var hits = new List<SI.Bindable.SIText>();
            Collect(panel, element, text, hits, 0);
            if (hits.Count != 1)
                throw new ToolFault("text_link_match_count", "matched " + hits.Count +
                    " SIText element(s) named '" + element + "' with text '" + text + "' in panel " + panelName);

            SI.Bindable.SIText target = hits[0];
            List<string> before = OpenAssets();
            bool hasActions;
            try { hasActions = target.LinkHasActions(linkId); }
            catch (Exception e) { throw new ToolFault("text_link_failed", e.GetType().Name + ": " + e.Message); }
            if (!hasActions)
                throw new ToolFault("text_link_no_actions", "LinkHasActions returned false for linkId " + linkId);
            try { target.InvokeLink(linkId); }
            catch (Exception e) { throw new ToolFault("text_link_failed", e.GetType().Name + ": " + e.Message); }

            var d = new Deferred();
            var clock = Stopwatch.StartNew();
            d.Step = () =>
            {
                if (clock.ElapsedMilliseconds < 2000) return;
                List<string> after = OpenAssets();
                d.Result = new Dictionary<string, object>
                {
                    ["panel"] = panelName,
                    ["element"] = element,
                    ["text"] = text,
                    ["linkId"] = linkId,
                    ["linkHasActions"] = hasActions,
                    ["panelsBefore"] = before,
                    ["panelsAfter"] = after,
                    ["panelsOpened"] = after.FindAll(x => !before.Contains(x)),
                    ["panelsClosed"] = before.FindAll(x => !after.Contains(x)),
                    ["waitedMs"] = 2000,
                };
                d.Done = true;
            };
            return d;
        }

        private static SI.Bindable.Panel FindOpenPanel(string assetName)
        {
            SI.Bindable.PanelManager pm = PanelRuntime.Manager();
            if (pm == null) return null;
            var panels = new Il2CppSystem.Collections.Generic.List<SI.Bindable.Panel>();
            pm.GetAllOpenPanels(panels);
            for (int i = 0; i < panels.Count; i++)
            {
                SI.Bindable.Panel panel = panels[i];
                if (panel == null) continue;
                string asset = Panels.Safe(() => panel.PanelID?.name, null);
                string id = Panels.Safe(() => panel.name, null);
                if (asset == assetName || id == assetName) return panel;
            }
            return null;
        }

        // Exactly the SIText named `element` whose text, tags stripped, equals `plain`. Names and text only.
        private static void Collect(VisualElement el, string element, string plain, List<SI.Bindable.SIText> hits, int depth)
        {
            if (el == null || depth > 80) return;
            SI.Bindable.SIText sit = Panels.Safe(() => el.TryCast<SI.Bindable.SIText>(), null);
            if (sit != null && string.Equals(el.name, element, StringComparison.Ordinal))
            {
                string raw = Panels.Safe(() => Ui.Text(el), "") ?? "";
                string stripped = Regex.Replace(raw, "<[^>]*>", "").Trim();
                if (string.Equals(stripped, plain.Trim(), StringComparison.Ordinal)) hits.Add(sit);
            }
            int count = Panels.Safe(() => el.hierarchy.childCount, 0);
            for (int i = 0; i < count; i++) Collect(el.hierarchy.ElementAt(i), element, plain, hits, depth + 1);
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
