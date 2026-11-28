using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Text.Json;
using System.Text.RegularExpressions;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // V1a/R3: open a profile tab's floating list and read it, or pick an entry by exact text. The list is opened with the same
    // navigatable activation the title-bar menu uses. A pick selects through the OPEN dropdown's own methods (TrySelectChoiceByValue,
    // then the SelectedIndex setter, then TrySetSelectedValue; the first that changes something wins), never with synthetic pointer
    // or click events: those crashed the game before, and activating the row (Q6, Q10) selected nothing.
    internal static class ProfileSubpage
    {
        internal static object Invoke(JsonElement p)
        {
            Actions.RequireActions();
            StepLog log = StepLog.SubpageLog;
            log.Start();
            ProfileTabEntry entry = ProfileTab.Entry(Tools.Str(p, "id", null));
            log.Add("request: tab '" + entry.Id + "' handler " + entry.Handler + ", text " + (Tools.Str(p, "text", null) ?? "(none: list only)"));
            if (entry.Handler != "SIDropdown")
                throw new ToolFault("bad_handler", "profile-subpage only handles dropdown tabs");
            string sub = Tools.Str(p, "text", null);
            bool keepOpen = Tools.Bool(p, "keepOpen", false);          // OC1: list-only that leaves the list open so a real click can follow
            VisualElement tab = ProfileTab.FindOne(entry);
            log.Add("tab element found: type " + Panels.Safe(() => Ui.TypeName(tab), "?") + " path " + Panels.Safe(() => Ui.PathOf(tab, Ui.Roots(), out _), "?"));
            VisualElement field = SelectionField(tab);
            VisualElement opener = field ?? tab;
            log.Add("opener: " + (field != null ? "SelectionField inside the tab" : "the tab element itself (no SelectionField)"));
            List<string> before = OpenAssets();
            log.Add("open panels before: " + string.Join(",", before));
            string tabTextBefore = Panels.Safe(() => Panels.TextBelow(tab, 3), "") ?? "";
            bool opened = Quit.InvokeQuitHandler(opener);
            log.Add("open the list: handler=" + Quit.LastHandler + " result=" + opened);
            if (!opened)
                throw new ToolFault("profile_subpage_open_failed", "the tab list opener has no invokable handler");
            ListRow.LastOpener = opener;            // Q9: the quit closes a leftover list through this opener

            var d = new Deferred();
            var clock = Stopwatch.StartNew();
            bool picked = false;
            // R3: selection through the open dropdown's own methods
            bool selecting = false;
            int attempt = -1, idx = -1, indexBaseline = -1;
            string tabTextBaseline = "";
            long attemptAt = 0;
            string workedMethod = null, lastResult = "", valueBaseline = "";
            List<string> panelsBaseline = null;
            SI.Bindable.SIDropdown dd = null;
            Il2CppSystem.Collections.Generic.List<SI.Core.TypedValue> choices = null;
            var attempts = new List<object>();
            Action<int> startAttempt = null;
            bool closeChecked = false;
            List<string> listBeforePick = null;
            List<Dictionary<string, object>> items = null;
            int frames = 0;
            long lastScan = -1000;
            startAttempt = n =>
            {
                panelsBaseline = OpenAssets();
                indexBaseline = Panels.Safe(() => dd.SelectedIndex, -1);
                valueBaseline = Panels.Safe(() => dd.SelectedValue.ToString(), "?");
                tabTextBaseline = Panels.Safe(() => Panels.TextBelow(tab, 3), "") ?? "";
                string result;
                try
                {
                    SI.Core.TypedValue choice = choices[idx];
                    if (n == 0) result = "returned " + dd.TrySelectChoiceByValue(choice);
                    else if (n == 1) { dd.SelectedIndex = idx; result = "set"; }
                    else if (n == 2) { dd.TrySetSelectedValue(choice); result = "called"; }
                    else { dd.TriggerSelectionEvent(idx); result = "called on the main thread=" + MainThread.IsMain; }   // attempt 4, SIDropdown.TriggerSelectionEvent(Int32 index)
                }
                catch (Exception e) { result = "threw " + e.GetType().Name + ": " + e.Message; }
                log.Add("selection attempt " + (n + 1) + " " + SelectPlan.Order[n] + " with m_choices[" + idx + "]: " + result);
                attempt = n; attemptAt = clock.ElapsedMilliseconds; lastResult = result;
            };
            d.Step = () =>
            {
                frames++;
                if (items == null && clock.ElapsedMilliseconds <= 3000) log.Add("wait for the list, frame " + frames + ": " + FloatingProbe.Describe());
                if (items == null)
                {
                    // shortcut: full-tree walk throttled to every 150 ms, not per frame; scan only the floating root once its name is verified live.
                    if (clock.ElapsedMilliseconds - lastScan < 150 && clock.ElapsedMilliseconds < 3000) return;
                    lastScan = clock.ElapsedMilliseconds;
                    items = NavEntries();
                    log.Add("NavEntry scan: count=" + items.Count + (items.Count > 0 ? " texts=[" + string.Join(" | ", items.GetRange(0, Math.Min(20, items.Count)).ConvertAll(x => (string)x["text"])) + "]" : ""));
                    if (items.Count == 0 && clock.ElapsedMilliseconds < 3000) { items = null; return; }
                    if (items.Count == 0)
                    {
                        Quit.InvokeQuitHandler(opener);
                        log.Add("fault: no NavEntry appeared within 3 s (closing the list)");
                        d.Fault = new ToolFault("subpage_list_empty", "no NavEntry appeared within 3 s (frames=" + frames + ", ms=" + clock.ElapsedMilliseconds + ")");
                        d.Done = true;
                        return;
                    }
                    if (string.IsNullOrWhiteSpace(sub))
                    {
                        List<ListReply.Entry> rows = FloatingProbe.Entries();     // plain data, read while the list is still open
                        if (keepOpen) log.Add("list-only: " + rows.Count + " rows read as plain data; the list is left open (keepOpen)");
                        else
                        {
                            Quit.InvokeQuitHandler(opener);
                            ListRow.LastOpener = null;
                            log.Add("list-only: closed the list again (handler=" + Quit.LastHandler + "); " + rows.Count + " rows read as plain data");
                        }
                        d.Result = ListReply.ListOnly(entry.Id, rows, before, OpenAssets(), log.Lines);   // Q7: no live game objects in a reply
                        d.Done = true;
                        return;
                    }
                    log.Add("list-only request or match: wanted text '" + (sub ?? "") + "'");
                    var hits = new List<VisualElement>();
                    foreach (Dictionary<string, object> it in items)
                        if (string.Equals((string)it["text"], sub.Trim(), StringComparison.Ordinal)) hits.Add((VisualElement)it["element"]);
                    log.Add("match count: " + hits.Count);
                    if (hits.Count != 1)
                    {
                        Quit.InvokeQuitHandler(opener);
                        d.Fault = new ToolFault("subpage_match_count", "matched " + hits.Count + " NavEntry(s) with text '" + sub + "'");
                        d.Done = true;
                        return;
                    }
                    List<ListReply.Entry> rowsNow = FloatingProbe.Entries();           // read while the list is still open
                    var plainRows = ListReply.PlainList(rowsNow);
                    listBeforePick = FloatingProbe.Texts(300);
                    // R3: no click at all. The list is open, so the dropdown should have loaded its choices; log them, then select
                    // through the dropdown's own methods (no synthetic pointer or click events).
                    dd = tab.TryCast<SI.Bindable.SIDropdown>();
                    if (dd == null)
                    {
                        log.Add("fault: the tab element is not an SIDropdown");
                        Quit.InvokeQuitHandler(opener); ListRow.LastOpener = null;
                        d.Fault = new ToolFault("not_a_dropdown", "the profile tab element does not cast to SI.Bindable.SIDropdown");
                        d.Done = true;
                        return;
                    }
                    choices = Panels.Safe(() => dd.m_choices, null);
                    int count = choices == null ? -1 : Panels.Safe(() => choices.Count, -1);
                    log.Add("dropdown while open: m_choices.Count=" + count + " ChoicesCount=" + Panels.Safe(() => dd.ChoicesCount, -1) +
                            " SelectedIndex=" + Panels.Safe(() => dd.SelectedIndex, -1) + " IsOpen=" + Panels.Safe(() => dd.IsOpen, false) +
                            " SelectedValue='" + Panels.Safe(() => dd.SelectedValue.ToString(), "?") + "'");
                    for (int i = 0; i < count; i++)
                    {
                        int k = i;
                        log.Add("m_choices[" + k + "]: value='" + Panels.Safe(() => choices[k].ToString(), "?") + "' GetChoiceSelectionValue='" +
                                Panels.Safe(() => SI.Bindable.SIDropdown.GetChoiceSelectionValue(choices[k]).ToString(), "?") + "'");
                    }
                    if (count <= 0)
                    {
                        log.Add("fault: m_choices is empty while the list is open (closing the list)");
                        Quit.InvokeQuitHandler(opener); ListRow.LastOpener = null;
                        d.Fault = new ToolFault("choices_empty_while_open", "the dropdown reports no choices while its list is open (m_choices.Count=" + count + ")");
                        d.Done = true;
                        return;
                    }
                    idx = rowsNow.FindIndex(e => string.Equals(e.Text, sub.Trim(), StringComparison.Ordinal));
                    log.Add("matched entry '" + sub.Trim() + "' is row " + idx + " of " + rowsNow.Count + " list rows");
                    if (idx < 0 || idx >= count)
                    {
                        log.Add("fault: row index " + idx + " has no m_choices item (count " + count + ")");
                        Quit.InvokeQuitHandler(opener); ListRow.LastOpener = null;
                        d.Fault = new ToolFault("choice_index_out_of_range", "row " + idx + " but m_choices.Count=" + count);
                        d.Done = true;
                        return;
                    }
                    d.Result = new Dictionary<string, object> { ["id"] = entry.Id, ["items"] = plainRows, ["picked"] = sub };
                    selecting = true;
                    startAttempt(0);
                    return;
                }
                if (selecting)
                {
                    if (clock.ElapsedMilliseconds - attemptAt < SelectPlan.WaitMs) return;      // give each attempt 500 ms to show an effect
                    List<string> panelsNow = OpenAssets();
                    int indexNow = Panels.Safe(() => dd.SelectedIndex, -1);
                    string valueNow = Panels.Safe(() => dd.SelectedValue.ToString(), "?");
                    string tabTextNow = Panels.Safe(() => Panels.TextBelow(tab, 3), "") ?? "";
                    bool changed = SelectPlan.Changed(panelsBaseline, panelsNow, valueBaseline, valueNow, tabTextBaseline, tabTextNow);   // SelectedIndex alone never counts
                    string what = "open panels [" + string.Join(",", panelsBaseline) + "] -> [" + string.Join(",", panelsNow) + "]; SelectedIndex " +
                                  indexBaseline + " -> " + indexNow + " (not counted); SelectedValue '" + valueBaseline + "' -> '" + valueNow + "'; tab text '" + tabTextBaseline + "' -> '" + tabTextNow + "'";
                    log.Add("selection attempt " + (attempt + 1) + " " + SelectPlan.Order[attempt] + ": " + (changed ? "CHANGED" : "no change") + " (" + what + ")");
                    attempts.Add(new Dictionary<string, object> { ["method"] = SelectPlan.Order[attempt], ["result"] = lastResult, ["changed"] = changed, ["what"] = what });
                    if (changed) workedMethod = SelectPlan.Order[attempt];
                    if (SelectPlan.Continue(attempt + 1, changed)) { startAttempt(attempt + 1); return; }
                    selecting = false;
                    picked = true;
                    clock.Restart();
                    return;
                }
                if (picked && !closeChecked && clock.ElapsedMilliseconds >= 500)
                {
                    closeChecked = true;          // Q9: a real selection closes the list; if the same entries are still showing, close it
                    List<string> now = FloatingProbe.Texts(300);
                    if (ListReply.StillOpen(listBeforePick, now))
                    {
                        log.Add("list still open after pick");
                        bool closed = Quit.InvokeQuitHandler(opener);
                        log.Add("closed the list by activating the opener again: handler=" + Quit.LastHandler + " result=" + closed);
                    }
                    else log.Add("list closed by the pick itself (floating texts now: " + now.Count + ")");
                    ListRow.LastOpener = null;
                }
                if (picked && clock.ElapsedMilliseconds < 2000) return;
                var after = OpenAssets();
                log.Add("open panels after: " + string.Join(",", after));
                var res = (Dictionary<string, object>)d.Result;
                string tabTextAfter = Panels.Safe(() => Panels.TextBelow(tab, 3), "") ?? "";
                string pickResult = SelectPlan.PickResult(workedMethod);
                log.Add("pick result: " + pickResult + " (tab text '" + tabTextBefore + "' -> '" + tabTextAfter + "')");
                res["steps"] = log.Lines;
                res["pickResult"] = pickResult;
                res["pickMethod"] = workedMethod;
                res["attempts"] = attempts;
                res["panelsBefore"] = before; res["panelsAfter"] = after;
                res["panelsOpened"] = after.FindAll(x => !before.Contains(x));
                res["panelsClosed"] = before.FindAll(x => !after.Contains(x));
                d.Result = res;
                d.Done = true;
            };
            return d;
        }

        private static VisualElement SelectionField(VisualElement el)
        {
            if (el == null) return null;
            if (Panels.Norm(el.name) == "selectionfield") return el;
            int n = Panels.Safe(() => el.hierarchy.childCount, 0);
            for (int i = 0; i < n; i++)
            {
                var hit = SelectionField(el.hierarchy.ElementAt(i));
                if (hit != null) return hit;
            }
            return null;
        }

        private static List<Dictionary<string, object>> NavEntries()
        {
            var list = new List<Dictionary<string, object>>();
            foreach (Ui.Root root in Ui.Roots())
            {
                Walk(root.Element, list, 0);
                if (list.Count > 0) break;
            }
            return list;
        }

        private static void Walk(VisualElement el, List<Dictionary<string, object>> list, int depth)
        {
            if (el == null || depth > 40) return;
            if (Panels.Norm(el.name) == "naventry")
            {
                string text = Regex.Replace(Panels.TextBelow(el, 2) ?? "", "<[^>]*>", "").Trim();
                if (text.Length > 0)
                {
                    string path = Panels.Safe(() => Ui.PathOf(el, Ui.Roots(), out _), null) ?? "";
                    int slash = path.IndexOf('/');
                    list.Add(new Dictionary<string, object> { ["element"] = el, ["text"] = text,
                        ["path"] = slash >= 0 ? path.Substring(slash + 1) : path });
                }
                return;
            }
            int n = Panels.Safe(() => el.hierarchy.childCount, 0);
            for (int i = 0; i < n; i++) Walk(el.hierarchy.ElementAt(i), list, depth + 1);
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
