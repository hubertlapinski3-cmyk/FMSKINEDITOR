using System;
using System.Collections.Generic;
using System.Linq;

namespace Crimson.Inspector
{
    // Q7: Unity-free pieces of the dropdown-list handling, so a plain dotnet test can compile and run them.
    //  - plain reply data for a list (text, relative path, has NavEntry, hitbox path), never a live game object: Q6 showed a
    //    reply carrying VisualElements cannot be serialized, so the reply was never written (every profile-subpage "timeout").
    //  - finding the hitbox row a list entry sits in (class sub-dropdown-content-hitbox), which is what the owner's real
    //    click landed on.
    // R3: the order in which a sub-page is selected through the open dropdown's own methods (never pointer events or ClickEvent),
    // and the rule for stopping: the first attempt that changes something ends the sequence.
    internal static class SelectPlan
    {
        // 4 is SIDropdown.TriggerSelectionEvent(int index): of the methods that handle a row being chosen (docs/rea/STAGE-5NAV-ROW-HANDLERS.md)
        // it is the one declared on the dropdown itself that takes a row index.
        internal static readonly string[] Order = { "TrySelectChoiceByValue", "SelectedIndex setter", "TrySetSelectedValue", "TriggerSelectionEvent(index)" };
        internal const int WaitMs = 500;

        // "selected" means the open panels, the selected value or the tab text changed. A change in SelectedIndex alone never counts:
        // Q11's plain setter moved the index (-1 to 1) and nothing else changed, which is "no change".
        internal static bool Changed(IEnumerable<string> panelsBefore, IEnumerable<string> panelsAfter, string valueBefore, string valueAfter,
                                     string tabTextBefore, string tabTextAfter)
        {
            bool panels = !new HashSet<string>(panelsBefore ?? new string[0]).SetEquals(panelsAfter ?? new string[0]);
            return panels || (valueBefore ?? "") != (valueAfter ?? "") || (tabTextBefore ?? "").Trim() != (tabTextAfter ?? "").Trim();
        }

        // Another attempt follows only if the last one changed nothing and an attempt is left.
        internal static bool Continue(int attemptsDone, bool lastChanged) => !lastChanged && attemptsDone < Order.Length;

        internal static string PickResult(string workedMethod) => workedMethod == null ? "none worked" : "selected via " + workedMethod;
    }

    internal static class ListReply
    {
        internal const string HitboxClass = "sub-dropdown-content-hitbox";

        internal sealed class Entry
        {
            internal string Text;
            internal string Path;          // absolute "P<n>/..." as the plugin computes it
            internal bool HasNavEntry;     // the text element is a NavEntry (a page); false for action rows
            internal string HitboxPath;    // absolute path of the nearest hitbox ancestor, "" when there is none
            internal float[] HitboxRect;   // OC1: the hitbox's rectangle x, y, width, height in UI (panel) units; null when there is no hitbox
            internal double Scale;         // OC1: the panel's scaledPixelsPerPoint, client pixels = UI units * Scale
        }

        // OC1: UI units to client pixels (UI units are not client pixels: 2560/2500 = 1.024 at 2560x1440).
        internal static double[] Center(float[] r) => new double[] { Math.Round(r[0] + r[2] / 2.0, 1), Math.Round(r[1] + r[3] / 2.0, 1) };
        internal static double[] ToClient(float[] r, double scale) => new[] { Math.Round(r[0] * scale, 1), Math.Round(r[1] * scale, 1), Math.Round(r[2] * scale, 1), Math.Round(r[3] * scale, 1) };

        // Index (0 = the element itself, 1 = its parent, ...) of the first element up the chain whose classes contain the
        // hitbox class; -1 when there is none. `classChains` lists the class names of the item, then of each ancestor.
        internal static int HitboxIndex(IEnumerable<IEnumerable<string>> classChains)
        {
            int i = 0;
            foreach (IEnumerable<string> classes in classChains)
            {
                if (classes != null && classes.Contains(HitboxClass)) return i;
                i++;
            }
            return -1;
        }

        private static string Relative(string path) => MenuPick.Relative(path);

        // Q9: after a pick the list normally closes by itself; if it still shows the same entries it is "still open".
        internal static bool StillOpen(IList<string> before, IList<string> now) =>
            now != null && now.Count > 0 && before != null && before.SequenceEqual(now);

        // "selected" if the open panels or the tab's selected text changed, otherwise "no change".
        internal static string PickResult(IEnumerable<string> panelsBefore, IEnumerable<string> panelsAfter, string tabTextBefore, string tabTextAfter)
        {
            bool panels = !new HashSet<string>(panelsBefore ?? new string[0]).SetEquals(panelsAfter ?? new string[0]);
            bool text = (tabTextBefore ?? "").Trim() != (tabTextAfter ?? "").Trim();
            return panels || text ? "selected" : "no change";
        }

        // Q9: which controls the pre-quit close activates, in order: the opener that opened the list when it is known,
        // otherwise the profile tab dropdowns (at most 3 tried), each given CloseWaitMs to empty the floating root.
        internal const int CloseWaitMs = 1000;
        internal static List<string> CloseOrder(bool openerKnown, int profileTabDropdowns)
        {
            var order = new List<string>();
            if (openerKnown) { order.Add("opener"); return order; }
            for (int i = 0; i < Math.Min(3, profileTabDropdowns); i++) order.Add("tab" + i);
            return order;
        }

        // One entry as plain data only: strings and a bool.
        internal static Dictionary<string, object> Plain(Entry e)
        {
            var d = new Dictionary<string, object>
            {
                ["text"] = e.Text ?? "",
                ["path"] = Relative(e.Path),
                ["hasNavEntry"] = e.HasNavEntry,
                ["hitboxPath"] = Relative(e.HitboxPath),
                ["hitboxRect"] = null, ["hitboxCenter"] = null, ["clientRect"] = null, ["clientCenter"] = null, ["scale"] = e.Scale,
            };
            if (e.HitboxRect != null && e.HitboxRect.Length == 4)
            {
                d["hitboxRect"] = e.HitboxRect.Select(v => Math.Round((double)v, 1)).ToArray();            // UI units
                d["hitboxCenter"] = Center(e.HitboxRect);                                                    // UI units
                double[] cr = ToClient(e.HitboxRect, e.Scale);
                d["clientRect"] = cr;                                                                        // client pixels
                d["clientCenter"] = new[] { Math.Round(cr[0] + cr[2] / 2.0, 1), Math.Round(cr[1] + cr[3] / 2.0, 1) };
            }
            return d;
        }

        internal static List<object> PlainList(IEnumerable<Entry> entries) => entries.Select(e => (object)Plain(e)).ToList();

        // The list-only reply of profile-subpage.
        internal static Dictionary<string, object> ListOnly(string tabId, IEnumerable<Entry> entries, IEnumerable<string> before,
                                                            IEnumerable<string> after, IEnumerable<string> steps)
        {
            return new Dictionary<string, object>
            {
                ["steps"] = (steps ?? new string[0]).ToArray(),
                ["id"] = tabId,
                ["items"] = PlainList(entries),
                ["picked"] = null,
                ["panelsBefore"] = (before ?? new string[0]).ToList(),
                ["panelsAfter"] = (after ?? new string[0]).ToList(),
            };
        }
    }
}
