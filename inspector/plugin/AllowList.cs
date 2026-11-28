using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // 0.2.8-scan-nav: EXACT-MATCH allow-list navigation. The lists themselves now live in nav-policy.json and
    // are loaded by NavPolicy at start-up; this class only applies them. There is no compiled-in policy fallback:
    // if the file is missing or invalid, every verdict refuses (fail closed).
    //
    // Matching is equality on the whole normalised name/id/class (Panels.Norm); there is no substring search and
    // no ancestor token deny. The deny list is a second exact belt, applied to the element's OWN name/type/classes
    // only, never to an ancestor.
    //
    // Load card (0.2.8): one exact SIButton#layout-tile-interaction-button.anchor-loadmostrecentsave is allowed as
    // role "load-card", and only when the captured card text passes the club-only guard in the policy. The guard
    // lives in LoadCard; this class only identifies the exact handler.
    internal static class AllowList
    {
        private static readonly string[] None = new string[0];

        internal static NavPolicyData P => NavPolicy.P;
        internal static NavAllow Allow => NavPolicy.P.Allow ?? new NavAllow();
        internal static NavDeny Deny => NavPolicy.P.Deny ?? new NavDeny();

        internal static string[] MainTabs => Allow.MainTabs ?? None;
        internal static string[] MainPanels => Allow.MainPanels ?? None;
        internal static string[] SubPanels => Allow.SubPanels ?? None;
        internal static string[] ProfilePanels => Allow.ProfilePanels ?? None;
        internal static string[] MainTabElements => Allow.MainTabElements ?? None;
        internal static string[] BackElements => Allow.BackElements ?? None;
        internal static string[] ContinueElements => Allow.ContinueElements ?? None;
        internal static string[] DropdownElements => Allow.DropdownElements ?? None;
        internal static string[] ElementRoles => Allow.ElementRoles ?? None;
        internal static string[] ExitFlow => Allow.ExitFlow ?? None;
        internal static string[] DeniedPanels => Deny.Panels ?? None;
        internal static string[] DeniedElements => Deny.Elements ?? None;
        internal static string[] DeniedElementClasses => Deny.ElementClasses ?? None;
        internal static LoadCardEntry[] LoadCards => Allow.LoadCards ?? new LoadCardEntry[0];
        internal static TabBarPolicy[] TabBars => Allow.TabBars ?? new TabBarPolicy[0];
        internal static TabEntryPolicy[] TabEntries => Allow.Tabs ?? new TabEntryPolicy[0];

        // The exact template container of a player-table name cell. The NavigableLink inside it is the target;
        // the container is only a locator, never clicked.
        internal static string PlayerRowTemplate => string.IsNullOrEmpty(Allow.PlayerRowTemplate)
            ? "player-name-button-template"
            : Allow.PlayerRowTemplate;

        internal static int DefaultTimeoutMs => NavPolicy.P.Timeouts != null && NavPolicy.P.Timeouts.DefaultMs > 0
            ? NavPolicy.P.Timeouts.DefaultMs : 20000;
        internal static int QuitTimeoutMs => NavPolicy.P.Timeouts != null && NavPolicy.P.Timeouts.QuitMs > 0
            ? NavPolicy.P.Timeouts.QuitMs : 8000;

        internal static Dictionary<string, string[]> Views =>
            NavPolicy.P.Views ?? new Dictionary<string, string[]>(StringComparer.OrdinalIgnoreCase);

        internal static int KnownViewCount =>
            Views.Values.Where(v => v != null).Sum(v => v.Length);

        internal static int SeedPanelCount => Views.Count;

        internal static string Describe() =>
            "policy " + (NavPolicy.Loaded ? "loaded from " + NavPolicy.LoadedPath : "NOT LOADED (fail closed)") +
            "; exact allow-list: main tabs [" + string.Join(", ", MainTabs) + "] and their exact element names [" +
            string.Join(", ", MainTabElements) + "]; main panels [" + string.Join(", ", MainPanels) + "]; sub-panels [" +
            string.Join(", ", SubPanels) + "]; player-profile panels only through the exact " + PlayerRowTemplate +
            " NavigableLink; tab bars [" + string.Join(", ", TabBars.Select(b => b.Name + "/" + b.EntryList)) +
            "] gate every tab/sub-tab: inside the container and its entry list, with a real SIButton, NavigableLink " +
            "or SIDropdown handler and an exact promoted entry [" + string.Join(", ", TabEntries.Select(t => t.Id)) +
            "]; secondary-tab dropdowns [" + string.Join(", ", DropdownElements) +
            "] selected through SIDropdown.TrySetSelectedValue; Back and Continue by exact name; one exact load card [" +
            string.Join(", ", LoadCards.Select(c => c.Id ?? (c.Type + "#" + c.Name))) +
            "] guarded by club/manager/save text; quit by ForceQuitGame(0). " +
            "Everything else is refused; matching is equality, never substring or ancestor text.";

        internal static LoadCardEntry LoadCardEntryFor(VisualElement el)
        {
            if (el == null || LoadCards.Length == 0) return null;
            string name = Panels.Norm(el.name);
            string type = Panels.Norm(Panels.Safe(() => Ui.TypeName(el), ""));
            List<string> classes = null;
            foreach (LoadCardEntry entry in LoadCards)
            {
                if (entry == null) continue;
                if (!string.IsNullOrEmpty(entry.Name) && name != Panels.Norm(entry.Name)) continue;
                if (!string.IsNullOrEmpty(entry.Type) && type != Panels.Norm(entry.Type)) continue;
                if (entry.Classes == null || entry.Classes.Length == 0) continue;
                if (classes == null)
                    classes = Panels.Safe(() => Ui.Classes(el), new List<string>())
                        .Select(c => (c ?? "").Trim().ToLowerInvariant()).ToList();
                bool all = true;
                foreach (string required in entry.Classes)
                {
                    string want = (required ?? "").Trim().ToLowerInvariant();
                    if (want.Length == 0 || !classes.Any(c => c == want)) { all = false; break; }
                }
                if (all) return entry;
            }
            return null;
        }

        internal static bool IsLoadCard(VisualElement el) => LoadCardEntryFor(el) != null;

        // Exact mapping from a panel/tab id to the element that opens it. This is what keeps `navigate {id: ...}`
        // working when the PanelManager registry is empty in this build.
        internal static string ElementNameForPanel(string id)
        {
            string raw = (id ?? "").Trim();
            string key = raw.StartsWith("Panel#", StringComparison.OrdinalIgnoreCase)
                ? Panels.Norm(raw.Substring(6))
                : Panels.Norm(raw);
            switch (key)
            {
                case "portal": case "portalscreen": return "PortalButton";
                case "squad": case "squadscreen": return "SquadButton";
                case "tactics": case "tacticsscreen": case "tacticalplannertool": return "TacticsButton";
                case "recruitment": case "recruitmentscreen": return "RecruitmentButton";
                case "training": case "trainingscreen": return "TrainingButton";
                case "club": case "clubscreen": return "ClubButton";
                case "clubtactics": case "clubtacticsscreen": return "ClubTacticsButton";
                case "loadcard": return LoadCards.Length == 0 ? null : LoadCards[0].Name;
                default: return null;
            }
        }

        internal static bool IsAllowedElementName(string name)
        {
            string n = Panels.Norm(name);
            if (n.Length == 0) return false;
            foreach (string x in MainTabElements) if (n == Panels.Norm(x)) return true;
            foreach (string x in BackElements) if (n == Panels.Norm(x)) return true;
            foreach (string x in ContinueElements) if (n == Panels.Norm(x)) return true;
            foreach (string x in DropdownElements) if (n == Panels.Norm(x)) return true;
            foreach (LoadCardEntry c in LoadCards) if (n == Panels.Norm(c.Name)) return true;
            return false;
        }

        // All exact element names that may open this id. Back/Continue have a few historical spellings; a node id
        // maps to exactly one main-tab button. No suffix or class guessing.
        internal static string[] ElementNamesForPanel(string id)
        {
            string n = Panels.Norm(id);
            if (n == "back" || n == "backbutton" || n == "backbuttonwidget") return BackElements;
            if (n == "continue" || n == "continuebutton" || n == "continuebuttonwidget") return ContinueElements;
            string one = ElementNameForPanel(id);
            return one == null ? new string[0] : new[] { one };
        }

        // Back and Continue are controls, not panels; navigate {id: "Back"|"Continue"} is allowed without a
        // panel-id check. Their role is still verified on the element itself.
        internal static bool NamedControl(string id)
        {
            string n = Panels.Norm(id);
            return n == "back" || n == "backbutton" || n == "backbuttonwidget" ||
                   n == "continue" || n == "continuebutton" || n == "continuebuttonwidget";
        }

        // ---- panels -----------------------------------------------------------------------------------------

        // null = allowed; otherwise a human-readable refusal that names the exact rule that refused it.
        internal static string PanelVerdict(string id, List<string> openPanels)
        {
            string how;
            return PanelVerdict(id, openPanels, out how);
        }

        internal static string PanelVerdict(string id, List<string> openPanels, out string how)
        {
            how = null;
            if (!NavPolicy.Loaded) return "policy not loaded (" + (NavPolicy.FaultKind ?? "policy_unavailable") + ")";
            string raw = (id ?? "").Trim();
            string n = raw.StartsWith("Panel#", StringComparison.OrdinalIgnoreCase)
                ? Panels.Norm(raw.Substring(6))
                : Panels.Norm(raw);
            if (n.Length == 0) return "empty id";

            foreach (string denied in DeniedPanels)
            {
                if (n == Panels.Norm(denied)) return "denied (exact panel id): " + denied;
            }

            foreach (string tab in MainTabs)
            {
                if (n == Panels.Norm(tab)) { how = "main-tab:" + tab; return null; }
            }
            foreach (string p in MainPanels)
            {
                if (n == Panels.Norm(p)) { how = "main-panel"; return null; }
            }
            foreach (string p in SubPanels)
            {
                if (n == Panels.Norm(p)) { how = "sub-panel"; return null; }
            }
            foreach (string p in ProfilePanels)
            {
                if (n == Panels.Norm(p)) return "player profile panels open only through the exact player-row NavigableLink";
            }
            if (n == "loadcard") return null;                       // handled as the exact load-card element, text-guarded
            return "not on the exact allow-list";
        }

        // True when a panel opened by a navigation is acceptable for the role that caused it. Anything not
        // listed is a new surface, so the caller abandons it with Back instead of confirming it.
        internal static bool OpenedAllowed(string id, string role, List<string> before)
        {
            string n = Panels.Norm(id);
            if (n.Length == 0) return true;
            if (PanelVerdict(id, before) == null) return true;
            if (role == "player-row")
            {
                foreach (string p in ProfilePanels)
                    if (n == Panels.Norm(p)) return true;
            }
            return false;
        }

        // ---- elements ----------------------------------------------------------------------------------------

        // null = allowed; otherwise a refusal. `exitFlow` is only true inside the quit flow.
        internal static string ElementVerdict(VisualElement el, bool exitFlow, out string role)
        {
            role = null;
            if (el == null) return "no element";
            if (!NavPolicy.Loaded) return "policy not loaded (" + (NavPolicy.FaultKind ?? "policy_unavailable") + ")";

            string denied = OwnDenied(el, out string category);
            if (denied != null) return "denied (exact own name/class, " + category + "): " + denied;

            if (IsLoadCard(el)) { role = "load-card"; return null; }
            if (IsBack(el)) { role = "back"; return null; }
            if (IsContinue(el)) { role = "continue"; return null; }

            string tab = MainTabOf(el);
            if (tab != null) { role = "main-tab:" + tab; return null; }

            // 0.2.9: a promoted, container-verified tab/sub-tab control.
            TabEntryPolicy entry = TabEntryOf(el, out TabBarPolicy bar);
            if (entry != null)
            {
                role = (entry.Kind == "tab" ? "tab:" : "sub-tab:") + entry.Id;
                return null;
            }

            if (IsMoreOverflow(el)) { role = "more-overflow"; return null; }

            string dropdown = SecondaryDropdownOf(el);
            if (dropdown != null) { role = "secondary-tab"; return null; }

            if (IsPlayerRow(el)) { role = "player-row"; return null; }
            return "not on the exact allow-list";
        }

        internal static bool IsBack(VisualElement el)
        {
            for (VisualElement a = el; a != null; a = a.hierarchy.parent)
            {
                string n = Panels.Norm(a.name);
                foreach (string x in BackElements) if (n == Panels.Norm(x)) return true;
            }
            return false;
        }

        internal static bool IsContinue(VisualElement el)
        {
            for (VisualElement a = el; a != null; a = a.hierarchy.parent)
            {
                string n = Panels.Norm(a.name);
                foreach (string x in ContinueElements) if (n == Panels.Norm(x)) return true;
            }
            return false;
        }

        internal static string MainTabOf(VisualElement el)
        {
            for (VisualElement a = el; a != null; a = a.hierarchy.parent)
            {
                string name = Panels.Norm(a.name);
                if (name == "clubtacticsbutton") return "Tactics";
                foreach (string tab in MainTabs)
                {
                    string t = Panels.Norm(tab);
                    string button = t + "button";
                    if (name == button || name == t) return tab;
                }
            }
            return null;
        }

        internal static string SecondaryDropdownOf(VisualElement el)
        {
            for (VisualElement a = el; a != null; a = a.hierarchy.parent)
            {
                string name = Panels.Norm(a.name);
                foreach (string x in DropdownElements) if (name == Panels.Norm(x)) return x;
            }
            return null;
        }

        internal static bool IsMoreOverflow(VisualElement el)
        {
            MoreOverflowPolicy m = Allow.MoreOverflow;
            if (m == null || el == null) return false;
            if (Panels.Norm(el.name) != Panels.Norm(m.Name)) return false;
            TabBarPolicy bar = TabBarOf(el);
            if (bar == null || Panels.Norm(bar.Name) != Panels.Norm(m.Container)) return false;
            if (Panels.Norm(bar.EntryList) != Panels.Norm(m.EntryList)) return false;
            return HasAncestorNamed(el, m.Ancestor);
        }

        // ---- 0.2.9 container-context tab classification ------------------------------------------------------

        // The tab-bar container this element lives in, or null. A control inside MainNav but outside its
        // ManagingClubButtons entry list (BackButton, ForwardButton, the clock, Continue, Search, Bookmarks) is
        // NOT a tab: being inside the outer container is necessary but never sufficient.
        internal static TabBarPolicy TabBarOf(VisualElement el)
        {
            for (VisualElement a = el; a != null; a = a.hierarchy.parent)
            {
                string name = Panels.Norm(a.name);
                foreach (TabBarPolicy bar in TabBars)
                {
                    if (name != Panels.Norm(bar.Name)) continue;
                    for (VisualElement b = el; b != null; b = b.hierarchy.parent)
                    {
                        if (Panels.Norm(b.name) == Panels.Norm(bar.EntryList)) return bar;
                        if (b.Pointer == a.Pointer) break;
                    }
                    return null;
                }
            }
            return null;
        }

        // The element's own nearest handler, but only the three the tab contract names. NavigatableVisualElement
        // is deliberately not a tab handler.
        internal static string TabHandlerOf(VisualElement el)
        {
            if (el == null) return null;
            if (el.TryCast<SI.Bindable.SIButton>() != null) return "SIButton";
            if (el.TryCast<SI.Bindable.NavigableLink>() != null) return "NavigableLink";
            if (el.TryCast<SI.Bindable.SIDropdown>() != null) return "SIDropdown";
            return null;
        }

        // The visible label of a tab control: its own text, else the exact concatenation of its descendants' text.
        internal static string TabText(VisualElement el)
        {
            string own = Panels.Safe(() => Ui.Text(el), "");
            if (!string.IsNullOrEmpty(own)) return own.Trim();
            return (Panels.TextBelow(el, 2) ?? "").Trim();
        }

        // The promoted entry this element is, or null. Container + entry list + own handler + exact identity.
        internal static TabEntryPolicy TabEntryOf(VisualElement el, out TabBarPolicy bar)
        {
            bar = TabBarOf(el);
            if (bar == null) return null;
            string handler = TabHandlerOf(el);
            if (handler == null) return null;
            string kind = bar.Role == "main" ? "tab" : "sub-tab";
            string name = el.name ?? "";
            string text = TabText(el);
            foreach (TabEntryPolicy t in TabEntries)
            {
                if (t == null || Panels.Norm(t.Kind) != Panels.Norm(kind)) continue;
                if (Panels.Norm(t.Container) != Panels.Norm(bar.Name)) continue;
                if (Panels.Norm(t.Handler) != Panels.Norm(handler)) continue;
                if (!string.IsNullOrWhiteSpace(t.ElementName) && Panels.Norm(t.ElementName) != Panels.Norm(name)) continue;
                if (!string.IsNullOrWhiteSpace(t.Text) && t.Text.Trim() != text) continue;
                if (!string.IsNullOrWhiteSpace(t.Ancestor) && !HasAncestorNamed(el, t.Ancestor)) continue;
                return t;
            }
            return null;
        }

        internal static bool HasAncestorNamed(VisualElement el, string name)
        {
            string want = Panels.Norm(name);
            for (VisualElement a = el; a != null; a = a.hierarchy.parent)
                if (Panels.Norm(a.name) == want) return true;
            return false;
        }

        internal static TabEntryPolicy TabEntryById(string id)
        {
            string want = Panels.Norm(id);
            foreach (TabEntryPolicy t in TabEntries)
                if (t != null && Panels.Norm(t.Id) == want) return t;
            return null;
        }

        // Nearest named ancestor of a control, used as discovery evidence and as a promoted-entry locator.
        internal static string NearestNamedAncestor(VisualElement el, string exceptA, string exceptB)
        {
            for (VisualElement a = el?.hierarchy.parent; a != null; a = a.hierarchy.parent)
            {
                string name = Panels.Norm(a.name);
                if (name.Length == 0) continue;
                if (name == Panels.Norm(exceptA) || name == Panels.Norm(exceptB)) continue;
                return a.name;
            }
            return "";
        }

        // One player-table row: the target is a NavigableLink (its own activation method is Submit) and its
        // exact locator template is player-name-button-template. The check is equality on that one ancestor
        // name, never a substring over the ancestor chain.
        internal static bool IsPlayerRow(VisualElement el)
        {
            bool link = false;
            for (VisualElement a = el; a != null; a = a.hierarchy.parent)
            {
                string type = Panels.Safe(() => Ui.TypeName(a), "");
                if (type == "NavigableLink") link = true;
                if (Panels.Norm(a.name) == Panels.Norm(PlayerRowTemplate)) return link;
            }
            return false;
        }

        private static string OwnDenied(VisualElement el, out string category)
        {
            category = null;
            if (el == null) return null;
            string name = Panels.Norm(el.name);
            string type = Panels.Norm(Panels.Safe(() => Ui.TypeName(el), ""));
            foreach (string denied in DeniedElements)
            {
                string d = Panels.Norm(denied);
                if ((name.Length != 0 && name == d) || (type.Length != 0 && type == d))
                {
                    category = "element name/type";
                    return denied;
                }
            }
            foreach (string cls in Panels.Safe(() => Ui.Classes(el), new List<string>()))
            {
                string c = (cls ?? "").Trim().ToLowerInvariant();
                foreach (string denied in DeniedElementClasses)
                {
                    if (c == denied) { category = "element class"; return denied; }
                }
            }
            return null;
        }
    }
}
