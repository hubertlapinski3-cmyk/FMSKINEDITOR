using System;
using System.Collections.Generic;

namespace Crimson.Inspector
{
    // 0.2.10: AUTO-SCOPE. A panel opened by an approved tab, sub-tab or the More overflow is in scope without a
    // policy entry, so a tab's own content panel (PlayerSearchReport, TacticalEffectivenessCard, ClubProfileCard,
    // PortalMessagesTool, ...) no longer counts as an allow-list gap. Two hard limits remain:
    //   - the exact deny list always refuses (Preferences, Online, Workshop, save management, dialogs by name);
    //   - the out-of-scope categories (dialogs, match day, intro, phone, fantasy draft, tooltips) refuse by token.
    // An auto-scoped panel is recorded with the opener and never written into the policy.
    internal static class AutoScope
    {
        // Manual token search: AllowList keeps its no-Contains/no-IndexOf contract; this class may use IndexOf.
        internal static bool AppliesTo(string role)
        {
            if (string.IsNullOrEmpty(role)) return false;
            foreach (string r in NavPolicy.P.AutoScope?.AppliesToRoles ?? new string[0])
                if (string.Equals(role, r, StringComparison.OrdinalIgnoreCase)) return true;
            return role.StartsWith("tab:", StringComparison.OrdinalIgnoreCase) ||
                   role.StartsWith("sub-tab:", StringComparison.OrdinalIgnoreCase) ||
                   role.StartsWith("main-tab:", StringComparison.OrdinalIgnoreCase);
        }

        // null = in scope. Otherwise the exact refusal reason (category + token).
        internal static string Verdict(string panelId, out string category)
        {
            category = null;
            if (NavPolicy.P.AutoScope == null || !NavPolicy.P.AutoScope.Enabled) return "auto-scope disabled";
            string id = Panels.Norm(panelId);
            if (id.Length == 0) return "empty panel id";
            foreach (string denied in AllowList.DeniedPanels)
                if (id == Panels.Norm(denied)) { category = "deny list"; return "denied (exact panel id): " + denied; }
            var cats = NavPolicy.P.AutoScope.OutOfScopeCategories;
            if (cats != null)
            {
                foreach (KeyValuePair<string, string[]> kv in cats)
                {
                    if (kv.Value == null) continue;
                    foreach (string token in kv.Value)
                    {
                        string t = Panels.Norm(token);
                        if (t.Length > 0 && id.IndexOf(t, StringComparison.Ordinal) >= 0)
                        {
                            category = kv.Key;
                            return "out of scope (" + kv.Key + "): matched '" + token + "'";
                        }
                    }
                }
            }
            return null;
        }

        internal static string Describe()
        {
            AutoScopePolicy a = NavPolicy.P.AutoScope;
            if (a == null) return "auto-scope not configured";
            var cats = new List<string>();
            if (a.OutOfScopeCategories != null)
                foreach (KeyValuePair<string, string[]> kv in a.OutOfScopeCategories)
                    cats.Add(kv.Key + "=" + string.Join("|", kv.Value ?? new string[0]));
            return "auto-scope " + (a.Enabled ? "on" : "off") +
                   "; applies to [" + string.Join(", ", a.AppliesToRoles ?? new string[0]) + "]" +
                   "; exact deny list first; out-of-scope: " + string.Join("; ", cats);
        }
    }
}
