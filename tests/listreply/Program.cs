using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using Crimson.Inspector;

static void Check(bool ok, string what) { if (!ok) { Console.Error.WriteLine("FAIL " + what); Environment.Exit(1); } }

// 1. an item with a hitbox ancestor: the hitbox is found, however many levels up
var chain = new List<string[]> { new[] { "sitext", "body-md" }, new[] { "flex-row" }, new[] { "sub-dropdown-content-hitbox" }, new[] { "list" } };
Check(ListReply.HitboxIndex(chain) == 2, "hitbox found two levels up");
Check(ListReply.HitboxIndex(new[] { new[] { "sub-dropdown-content-hitbox" }, new[] { "x" } }) == 0, "the item itself can be the hitbox");
Check(ListReply.HitboxIndex(new[] { new[] { "a", "sub-dropdown-content-hitbox" }, new[] { "sub-dropdown-content-hitbox" } }) == 0, "the nearest hitbox wins");

// 2. an item with no hitbox
Check(ListReply.HitboxIndex(new[] { new[] { "sitext" }, new[] { "row" }, new string[0], null }) == -1, "no hitbox -> -1 (current behaviour is kept)");
Check(ListReply.HitboxIndex(new string[0][]) == -1, "empty chain -> -1");

// 3. the list-only reply built from synthetic items is plain data and serializes
var entries = new List<ListReply.Entry>
{
    new ListReply.Entry { Text = "Overview", Path = "P2/0/19/0/0/1/0/1/0", HasNavEntry = true, HitboxPath = "P2/0/19/0/0/1/0" },
    new ListReply.Entry { Text = "Eligibility", Path = "P2/0/19/0/0/2/0", HasNavEntry = true, HitboxPath = "P2/0/19/0/0/2" },
    new ListReply.Entry { Text = "Interaction", Path = "P2/0/19/0/0/3/0", HasNavEntry = false, HitboxPath = "" },
};
var reply = ListReply.ListOnly("PlayerReport/Personal", entries, new[] { "SquadScreen" }, new[] { "SquadScreen" }, new[] { "f1 +0ms request" });
string json = JsonSerializer.Serialize(new Dictionary<string, object> { ["v"] = 1, ["id"] = 7, ["result"] = reply });
using (var doc = JsonDocument.Parse(json))
{
    var items = doc.RootElement.GetProperty("result").GetProperty("items");
    Check(items.GetArrayLength() == 3, "three entries");
    Check(items[0].GetProperty("text").GetString() == "Overview", "text");
    Check(items[0].GetProperty("path").GetString() == "0/19/0/0/1/0/1/0", "relative path (P<n>/ stripped)");
    Check(items[0].GetProperty("hasNavEntry").GetBoolean() && !items[2].GetProperty("hasNavEntry").GetBoolean(), "has NavEntry yes/no");
    Check(items[1].GetProperty("hitboxPath").GetString() == "0/19/0/0/2" && items[2].GetProperty("hitboxPath").GetString() == "", "hitbox path");
    Check(doc.RootElement.GetProperty("result").GetProperty("steps").GetArrayLength() == 1, "steps carried");
}
// only strings, bools, lists and dictionaries: nothing a serializer could choke on
static bool Plain(object o) => o == null || o is string || o is bool || o is int || o is double || o is IEnumerable<string> || o is IEnumerable<double>
    || (o is IDictionary<string, object> d && d.Values.All(Plain)) || (o is IEnumerable<object> l && l.All(Plain)) || o is string[];
Check(Plain(reply), "the reply holds plain data only");
// 4. close-after-pick logic (Q9)
var listA = new[] { "Overview", "Eligibility", "Interaction" };
Check(ListReply.StillOpen(listA, listA), "the same entries after the wait: still open");
Check(!ListReply.StillOpen(listA, new string[0]) && !ListReply.StillOpen(listA, new[] { "Other" }), "an empty or different floating list: closed by the pick itself");
Check(ListReply.PickResult(new[] { "PlayerReport" }, new[] { "HomegrownStatusTool", "PlayerReport" }, "Personal", "Personal") == "selected", "a panel opened: selected");
Check(ListReply.PickResult(new[] { "PlayerReport" }, new[] { "PlayerReport" }, "Personal", " Eligibility ") == "selected", "the tab's selected text changed: selected");
Check(ListReply.PickResult(new[] { "PlayerReport", "SquadScreen" }, new[] { "SquadScreen", "PlayerReport" }, "Personal", "Personal") == "no change", "same panels (any order) and same text: no change");
// 5. pre-quit close plan (Q9): the known opener, otherwise the profile tab dropdowns, at most 3
Check(ListReply.CloseOrder(true, 7).SequenceEqual(new[] { "opener" }), "known opener: only the opener");
Check(ListReply.CloseOrder(false, 7).SequenceEqual(new[] { "tab0", "tab1", "tab2" }), "unknown opener: up to 3 profile tab dropdowns");
Check(ListReply.CloseOrder(false, 0).Count == 0 && ListReply.CloseOrder(false, 2).Count == 2, "no tab dropdowns: nothing to activate");
Check(ListReply.CloseWaitMs == 1000, "each activation gets 1 s to empty the floating root");
// 6. selection through the dropdown's own methods (R3, R4): attempt order, the "selected" check, and the stop rule
Check(SelectPlan.Order.SequenceEqual(new[] { "TrySelectChoiceByValue", "SelectedIndex setter", "TrySetSelectedValue", "TriggerSelectionEvent(index)" }), "attempt order (4 attempts)");
Check(SelectPlan.WaitMs == 500, "each attempt gets 500 ms");
var same = new[] { "A", "B" };
Check(!SelectPlan.Changed(same, new[] { "B", "A" }, "x", "x", "Personal", "Personal"), "nothing changed (panel order does not matter)");
Check(SelectPlan.Changed(new[] { "A" }, new[] { "A", "HomegrownStatusTool" }, "x", "x", "Personal", "Personal"), "a panel opened: selected");
Check(SelectPlan.Changed(same, same, "x", "y", "Personal", "Personal"), "the selected value changed: selected");
Check(SelectPlan.Changed(same, same, "x", "x", "Personal", " Eligibility "), "the tab text changed: selected");
Check(!SelectPlan.Changed(same, same, "", "", "", ""), "the Q11 case (SelectedIndex -1 to 1, panels, value and tab text all the same): no change");
// the Changed check has no index parameter at all, so an index change alone cannot count; PickResult for the Q11 case:
Check(SelectPlan.PickResult(SelectPlan.Changed(same, same, "SI.Core.ReferenceTypedValue, ", "SI.Core.ReferenceTypedValue, ", "", "") ? "x" : null) == "none worked", "Q11: no change means none worked");
// simulate the runner: which attempts run when attempt k (0-based) is the first to be called selected (-1 = none)
static List<string> Run(int firstChanging)
{
    var ran = new List<string>();
    int done = 0; bool changed = false;
    ran.Add(SelectPlan.Order[0]); done = 1; changed = firstChanging == 0;
    while (SelectPlan.Continue(done, changed)) { ran.Add(SelectPlan.Order[done]); changed = firstChanging == done; done++; }
    return ran;
}
Check(Run(0).Count == 1, "the first attempt works: the others are not tried");
Check(Run(1).SequenceEqual(new[] { "TrySelectChoiceByValue", "SelectedIndex setter" }), "the second works: the third and fourth are not tried");
Check(Run(2).Count == 3, "the third works: the fourth is not tried");
Check(Run(3).Count == 4, "the fourth works: all four ran");
Check(Run(-1).Count == 4 && Run(-1).Last() == "TriggerSelectionEvent(index)", "none works: all four ran in order, then stop");
Check(SelectPlan.PickResult("TriggerSelectionEvent(index)") == "selected via TriggerSelectionEvent(index)" && SelectPlan.PickResult(null) == "none worked", "pick result text");
// 7. row rectangles in the reply (OC1): UI units and client pixels, UI units are not pixels
var withRect = new ListReply.Entry { Text = "Eligibility", Path = "P2/0/19/1", HasNavEntry = true, HitboxPath = "P2/0/19", HitboxRect = new float[] { 10f, 20f, 30f, 40f }, Scale = 2.0 };
var pr = ListReply.Plain(withRect);
Check(((double[])pr["hitboxRect"]).SequenceEqual(new[] { 10.0, 20.0, 30.0, 40.0 }), "hitbox rectangle in UI units");
Check(((double[])pr["hitboxCenter"]).SequenceEqual(new[] { 25.0, 40.0 }), "hitbox centre in UI units");
Check(((double[])pr["clientRect"]).SequenceEqual(new[] { 20.0, 40.0, 60.0, 80.0 }), "client rectangle = UI * scale");
Check(((double[])pr["clientCenter"]).SequenceEqual(new[] { 50.0, 80.0 }), "client centre");
var noRect = ListReply.Plain(new ListReply.Entry { Text = "Interaction", Path = "P2/0/19/3", HasNavEntry = false, HitboxPath = "" });
Check(noRect["hitboxRect"] == null && noRect["hitboxCenter"] == null && noRect["clientCenter"] == null, "no hitbox, no rectangle");
using (var d2 = JsonDocument.Parse(JsonSerializer.Serialize(new Dictionary<string, object> { ["r"] = pr })))
    Check(d2.RootElement.GetProperty("r").GetProperty("clientCenter")[0].GetDouble() == 50.0, "the rectangle fields serialize");
Console.WriteLine("ok");
