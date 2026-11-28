using System;
using System.Collections.Generic;
using System.Linq;

namespace Crimson.Inspector
{
    // Q5: which title-bar dropdown opens the GAME menu (pure logic, no Unity types, so a plain dotnet test can compile it).
    // Q4 showed the old rule (first visible si-dropdown selection field in any *TitleBar panel) picked the Career profile
    // tab's dropdown when a profile was open. Rules: never a SecondaryTabDropdownButton, nor inside one, nor inside the
    // secondary navigation strip; among the rest prefer the owner's recorded game-menu click; verify the opened list
    // holds "Quit Game and Exit" within 2 s, else reject it and try the next one, at most 3.
    internal static class MenuPick
    {
        // The owner's recorded game-menu click (clicks 20261121-095147, line 18; OverviewTitleBar, si-dropdown__selection-field
        // + HasSIClickable), relative to its root: the "P<n>/" prefix is dropped because the root index changes between runs.
        internal const string RecordedRelativePath = "0/3/0/0/0/0/0/0/0/2/1/0/1/0/0/4/0/0/0/0";
        internal const int MaxCandidates = 3;
        internal const double ListWaitSeconds = 2.0;
        internal const string QuitItem = "Quit Game and Exit";

        internal sealed class Candidate
        {
            internal string Path;                       // absolute, "P<n>/..."
            internal IList<string> SelfAndAncestorNames; // element names from the candidate up to the root
            internal object Tag;                        // the VisualElement in the plugin
        }

        internal static string Relative(string path)
        {
            if (string.IsNullOrEmpty(path)) return "";
            int slash = path.IndexOf('/');
            return path.Length > 1 && path[0] == 'P' && slash > 0 && path.Substring(1, slash - 1).All(char.IsDigit) ? path.Substring(slash + 1) : path;
        }

        private static string Norm(string s) => new string((s ?? "").Where(char.IsLetterOrDigit).Select(char.ToLowerInvariant).ToArray());

        internal static bool IsSecondaryNav(IEnumerable<string> selfAndAncestorNames)
        {
            foreach (string n in selfAndAncestorNames ?? new string[0])
            {
                string k = Norm(n);
                if (k.Contains("secondarytabdropdownbutton") || k.Contains("secondarynavigation")) return true;
            }
            return false;
        }

        // Eligible candidates, the recorded one first, the rest in tree order; rejected ones (by relative path) are dropped.
        internal static List<Candidate> Order(IEnumerable<Candidate> all, ISet<string> rejectedRelative)
        {
            var eligible = all.Where(c => !IsSecondaryNav(c.SelfAndAncestorNames) && !rejectedRelative.Contains(Relative(c.Path))).ToList();
            return eligible.Where(c => Relative(c.Path) == RecordedRelativePath)
                           .Concat(eligible.Where(c => Relative(c.Path) != RecordedRelativePath)).ToList();
        }

        // Q9: a floating list counts only if it is NEW: not the list that was already open before the candidate was opened.
        internal static bool IsNewList(IList<string> before, IList<string> now)
        {
            if (now == null || now.Count == 0) return false;
            return before == null || before.Count == 0 || !before.SequenceEqual(now);
        }

        internal static bool ListHasQuit(IEnumerable<string> texts) => (texts ?? new string[0]).Any(t => (t ?? "").Trim() == QuitItem);

        // One quit attempt: counts rejected candidates; after MaxCandidates the existing fallbacks take over.
        internal sealed class Attempt
        {
            internal readonly HashSet<string> Rejected = new HashSet<string>();
            internal int Tried;
            internal bool Exhausted => Tried >= MaxCandidates;
            internal Candidate Next(IEnumerable<Candidate> all) => Exhausted ? null : Order(all, Rejected).FirstOrDefault();
            internal void Reject(Candidate c) { Rejected.Add(Relative(c.Path)); Tried++; }
        }
    }
}
