using System.Collections.Generic;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // Q7: ClickListRow. A dropdown list entry is activated through its hitbox row (class sub-dropdown-content-hitbox): the
    // owner's recorded clicks on list items landed on that TemplateContainer, and Q6 showed that submitting the entry's own
    // text ancestor does nothing ("Quit Game and Exit" returned true but no dialog followed). The hitbox is activated with the
    // same handler walk Panels.InvokeNavigation uses. With no hitbox ancestor the previous behaviour is kept.
    internal static class ListRow
    {
        // Q9: the opener that opened the dropdown list that is currently open (set by ProfileSubpage, cleared when it closes it).
        internal static VisualElement LastOpener;

        internal static bool Click(VisualElement item, StepLog log)
        {
            var chain = new List<VisualElement>();
            var classes = new List<IEnumerable<string>>();
            for (VisualElement a = item; a != null; a = a.hierarchy.parent)
            {
                chain.Add(a);
                classes.Add(Ui.Classes(a));
            }
            int up = ListReply.HitboxIndex(classes);
            string itemPath = Panels.Safe(() => Ui.PathOf(item, Ui.Roots(), out _), "?");
            if (up < 0)
            {
                bool ok = Quit.InvokeQuitHandler(item);
                log.Add("ClickListRow: no hitbox; item path=" + itemPath + "; previous behaviour handler=" + Quit.LastHandler + " result=" + ok);
                return ok;
            }
            VisualElement hit = chain[up];
            string hitPath = Panels.Safe(() => Ui.PathOf(hit, Ui.Roots(), out _), "?");
            log.Add("ClickListRow: item path=" + itemPath + "; hitbox " + up + " level(s) up, type=" + Panels.Safe(() => Ui.TypeName(hit), "?") +
                    ", path=" + hitPath);
            try
            {
                string how = Panels.InvokeNavigation(hit, null);
                log.Add("ClickListRow: hitbox path=" + hitPath + " handler=" + how + " result=true");
                return true;
            }
            catch (ToolFault f)
            {
                log.Add("ClickListRow: hitbox path=" + hitPath + " handler walk faulted (" + f.Kind + ": " + f.Message + ") result=false");
                return false;
            }
        }
    }
}
