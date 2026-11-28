using System;
using System.Collections.Generic;
using System.Linq;
using Crimson.Inspector;

static void Check(bool ok, string what) { if (!ok) { Console.Error.WriteLine("FAIL " + what); Environment.Exit(1); } }

static MenuPick.Candidate C(string path, params string[] names) =>
    new MenuPick.Candidate { Path = path, SelfAndAncestorNames = names.ToList() };

string recorded = "P2/" + MenuPick.RecordedRelativePath;
// 1. a profile tab dropdown (SecondaryTabDropdownButton, or inside the secondary navigation strip) is skipped
var careerTab = C("P4/0/3/0/0/0/0/2/0/1/1/0/0/1/0/0/0/0/0/0/6/0/0/0/0/0/0", "SelectionField", "SecondaryTabDropdownButton", "SecondaryNavigationBar");
var inStrip = C("P4/0/3/9/9", "SelectionField", "Something", "SecondaryNavigationBar");
var other = C("P4/0/3/5/5", "SelectionField", "OverviewTitleBar");
var order = MenuPick.Order(new[] { careerTab, inStrip, other }, new HashSet<string>());
Check(order.Count == 1 && order[0] == other, "secondary-navigation dropdowns are skipped");

// 2. the recorded path is preferred, whatever the root index (P2, P3, P4)
foreach (string prefix in new[] { "P2/", "P3/", "P4/" })
{
    var rec = C(prefix + MenuPick.RecordedRelativePath, "SelectionField", "OverviewTitleBar");
    var o = MenuPick.Order(new[] { other, rec }, new HashSet<string>());
    Check(o[0] == rec && o.Count == 2, "the recorded path is preferred under " + prefix);
}
Check(MenuPick.Relative("P12/0/3") == "0/3" && MenuPick.Relative("0/3") == "0/3", "relative path strips only a P<n>/ prefix");

// 3. a wrong list is rejected and the next candidate is accepted
var a = new MenuPick.Attempt();
var c1 = C("P4/0/3/5/5", "SelectionField", "OverviewTitleBar");
var c2 = C(recorded, "SelectionField", "OverviewTitleBar");
var first = a.Next(new[] { c1, c2 });
Check(first == c2, "the recorded candidate is tried first");
Check(!MenuPick.ListHasQuit(new[] { "Career Stats", "Milestones", "Biography" }), "a wrong list has no Quit Game and Exit");
a.Reject(first);
var second = a.Next(new[] { c1, c2 });
Check(second == c1 && !a.Exhausted, "after one rejection the next candidate is offered");
Check(MenuPick.ListHasQuit(new[] { "Settings", " Quit Game and Exit " }), "the right list is accepted");

// 4. three rejections lead to the fallback
var b = new MenuPick.Attempt();
var cs = new[] { C("P4/1", "SelectionField"), C("P4/2", "SelectionField"), C("P4/3", "SelectionField"), C("P4/4", "SelectionField") };
for (int i = 0; i < 3; i++) { var n = b.Next(cs); Check(n != null, "candidate " + (i + 1) + " is offered"); b.Reject(n); }
Check(b.Exhausted && b.Next(cs) == null, "three rejections exhaust the attempt (fallbacks take over), even with a 4th candidate left");
// 5. only a NEW list counts (Q9): the list that was already open before the candidate opened is ignored
var personal = new[] { "Overview", "Eligibility", "Interaction" };
var gameMenu = new[] { "Save Game", "Quit Game and Exit" };
Check(!MenuPick.IsNewList(personal, personal), "the same list as before is not new");
Check(MenuPick.IsNewList(personal, gameMenu), "a different list is new");
Check(MenuPick.IsNewList(new string[0], gameMenu) && MenuPick.IsNewList(null, gameMenu), "any list is new when nothing was open before");
Check(!MenuPick.IsNewList(personal, new string[0]) && !MenuPick.IsNewList(personal, null), "an empty floating root is not a list");
Console.WriteLine("ok");
