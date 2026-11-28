using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using System.Threading;
using UnityEngine;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // 0.2.5-scan-nav: quit is ForceQuitGame(0), the path that closed the game in 0.2.3. No menu/Exit/confirm flow.
    //
    // The reply is written before the quit runs. An Offline pipe reply never means the game quit: only an EXITED
    // PROCESS does, and that is the caller's check. If the process is still alive 15 s after ForceQuitGame, the
    // caller ends it and then restores the Dortmund save from %USERPROFILE%\Documents\FMSKINSTUDIO\scanner\saves-clean.
    internal static class Quit
    {
        internal const string KillPolicy =
            "ForceQuitGame(0) is the quit path. If fm.exe is still alive 15 s after it, the CALLER ends the process " +
            "and then restores the Dortmund save from %USERPROFILE%\\Documents\\FMSKINSTUDIO\\scanner\\saves-clean. " +
            "An Offline pipe reply never counts as a quit; only an exited process does.";

        private static int _fireFrame = -1;
        private static bool _fired;
        private static float _forceQuitAt = -1f;
        private static bool _appQuitCalled;
        private static int _quitDeadline;          // Environment.TickCount when the quit request was accepted
        private static Thread _guard;
        private static int _phase;                  // 1 = waiting for the quit dialog, 2 = confirmed/quit asked
        private static float _dialogAt;
        private static int _dialogChecks;
        private static int _menuPhase;              // 1 menu control, 2 Quit Game and Exit, 3 dialog, 0 done
        private static readonly List<object> _dialogLog = new List<object>();
        private static float _menuAt;
        private static int _menuChecks;
        private static string _stage = "none";
        private static bool _usedMenu;              // R3: the menu path runs only for an explicit quit option menu:true
        // Q5: candidate dropdowns for the game menu (see MenuPick)
        private static MenuPick.Attempt _attempt = new MenuPick.Attempt();
        private static MenuPick.Candidate _cand;
        private static float _candOpenedAt = -1f;
        // Q9: pre-quit close of a leftover floating list, and the list seen before a candidate was opened
        private static float _pcStart = -1f, _pcActivatedAt = -1f;
        private static List<string> _pcOrder;
        private static int _pcIndex;
        private static List<string> _listBefore = new List<string>();
        // Q3 (logging only)
        private static float _menuOpenedAt = -1f;
        internal static string LastHandler = "";
        private static readonly Dictionary<string, string> _lastNote = new Dictionary<string, string>();

        // logs a state line only when it differs from the previous one for the same key (no per-check spam)
        private static void Note(string key, string text)
        {
            if (_lastNote.TryGetValue(key, out string prev) && prev == text) return;
            _lastNote[key] = text;
            StepLog.QuitLog.Add(text);
        }

        // 0.2.11: the 0.2.10 proof still failed 0/3 and the log showed why: FM.UI.GlobalGameModule.ForceQuitGame
        // was NOT found, Application.Quit did not exit, and Environment.Exit(0) from the main thread returned
        // without terminating. The guard is a dedicated BACKGROUND thread (independent of Unity's frame loop) that
        // ends the process at +10 s, inside the caller's 15 s budget and with no save anywhere. It only runs after
        // an accepted quit request.
        internal static void StartGuard()
        {
            if (_guard != null) return;
            _guard = new Thread(GuardLoop) { IsBackground = true, Name = "fm27-quit-guard" };
            _guard.Start();
        }

        private static void GuardLoop()
        {
            while (true)
            {
                int start = Volatile.Read(ref _quitDeadline);
                if (start != 0 && unchecked(Environment.TickCount - start) >= 12000)
                {
                    StepLog.QuitLog.Add("guard: no exit 12 s after the quit request (stage " + _stage + "); killing every fm process, no save");
                    InspectorPlugin.Logger?.LogError("[Inspector] quit guard: no exit 8 s after the quit request (stage " + _stage + "); ending every fm.exe in this process family (no save)");
                    Actions.ActionLog("quit", null, null, "quit guard family-kill after ForceQuitGame/Application.Quit did not exit");
                    // The launcher and the player can both be fm.exe; ending only this one left the other alive in
                    // proof run 2. Kill the whole family, self included, and log it.
                    try
                    {
                        foreach (System.Diagnostics.Process p in System.Diagnostics.Process.GetProcessesByName("fm"))
                        {
                            try { StepLog.QuitLog.Add("guard: kill pid " + p.Id); Actions.ActionLog("quit", null, null, "quit guard kill pid " + p.Id); p.Kill(); }
                            catch (Exception) { }
                        }
                    }
                    catch (Exception) { }
                    Thread.Sleep(2000);
                }
                Thread.Sleep(250);
            }
        }


        // 0.2.10: proof launches showed ForceQuitGame(0) accepted but the process still alive 15 s later (0/3).
        // The escalation keeps the quit inside the plugin and inside the 15 s budget: ForceQuitGame, then
        // Application.Quit at +4 s, then Environment.Exit(0) at +9 s. No save is attempted anywhere.
        internal static bool ShuttingDown { get; set; }

        public static object Request(JsonElement p)
        {
            Actions.RequireActions();
            if (_fireFrame >= 0 && !_fired)
                throw new ToolFault("already_scheduled", "a quit is already scheduled for frame " + _fireFrame);
            _fired = false;
            _fireFrame = Time.frameCount + 2;
            _phase = 0;
            _dialogChecks = 0;
            // R3: ForceQuitGame(0) is the main quit (Q4, Q6, Q8, Q10 all ended through it, save unchanged, no kill). The menu path
            // (close a leftover list, then the owner's recorded game-menu click) stays in the code, reachable with {menu:true}.
            _usedMenu = Tools.Bool(p, "menu", false);
            _menuPhase = _usedMenu ? 14 : 0;
            _pcStart = -1f; _pcActivatedAt = -1f; _pcOrder = null; _pcIndex = 0;
            _menuChecks = 0;
            _menuAt = Time.realtimeSinceStartup;
            Volatile.Write(ref _quitDeadline, Environment.TickCount);
            _menuOpenedAt = -1f;
            _attempt = new MenuPick.Attempt();
            _cand = null;
            _lastNote.Clear();
            StepLog.QuitLog.Start();
            StepLog.QuitLog.Add("quit request accepted: " + (_usedMenu ? "menu path scheduled (menu:true)" : "main path ForceQuitGame(0), Application.Quit and the kill guard as fallbacks") +
                                ", fireFrame " + _fireFrame);
            return new System.Collections.Generic.Dictionary<string, object>
            {
                ["steps"] = StepLog.QuitLog.Lines,     // only the first line exists at reply time; the `steps` tool returns the rest
                ["scheduled"] = true,
                ["via"] = _usedMenu ? "menu" : "force-quit",
                ["api"] = _usedMenu ? "menu:true: title-bar menu -> 'Quit Game and Exit' -> GenericModalDialog (save-and-quit No / exit Yes)"
                                    : "main path: FM.UI.GlobalGameModule.ForceQuitGame(0)",
                ["stage"] = _usedMenu ? "menu" : "force-quit",
                ["fallbacks"] = _usedMenu ? new[] { "ForceQuitGame(0)", "Application.Quit()", "kill+restore+hashes" }
                                          : new[] { "Application.Quit()", "kill+restore+hashes" },
                ["dialogs"] = _dialogLog.ToArray(),
                ["frame"] = Time.frameCount,
                ["fireFrame"] = _fireFrame,
                ["killPolicy"] = KillPolicy,
                ["note"] = "the reply is written before the quit runs; only an exited process counts as a quit",
            };
        }

        // 0.2.8-scan-nav: a forced quit from inside a failed load confirmation. No save is attempted anywhere in this
        // class or in LoadCard; ForceQuitGame(0) is the only path. The caller still owns the 15 s process check.
        internal static void RequestForced(string reason)
        {
            _fired = false;
            _fireFrame = Time.frameCount + 2;
            Volatile.Write(ref _quitDeadline, Environment.TickCount);
            InspectorPlugin.Logger?.LogError("[Inspector] forced quit without saving: " + reason);
        }

        // 0.2.15: the owner's recorded primary quit path (clicks 13:05:41-13:05:48):
        //   title-bar menu control (SelectionField in *TitleBar) -> SIText "Quit Game and Exit" ->
        //   GenericModalDialog: "save and quit" => button text exactly "No"; "Are you sure you want to exit" => "Yes".
        // Exact identity/text only. Any mismatch falls back to ForceQuitGame/Application.Quit with the same dialog
        // handling; the 12 s guard is the last resort. English wording is a known limitation (fails safe).
        private static void MenuStep()
        {
            if (++_menuChecks % 10 != 0) return;
            float age = Time.realtimeSinceStartup - _menuAt;
            if (_menuPhase == 1)
            {
                List<MenuPick.Candidate> all = MenuCandidates();
                Note("cands", "phase1 title-bar dropdown candidates: " + DescribeCandidates(all));
                MenuPick.Candidate cand = _attempt.Next(all);
                if (cand == null)
                {
                    if (_attempt.Exhausted) GoSecondary(MenuPick.MaxCandidates + " menu candidates rejected: none opened a list with '" + MenuPick.QuitItem + "'");
                    else if (age >= 3f) GoSecondary("no eligible title-bar menu dropdown (secondary-navigation dropdowns are excluded)");
                    return;
                }
                VisualElement menu = (VisualElement)cand.Tag;
                StepLog.QuitLog.Add("phase1 trying candidate " + (_attempt.Tried + 1) + ": path=" + cand.Path +
                                    (MenuPick.Relative(cand.Path) == MenuPick.RecordedRelativePath ? " (the owner's recorded game-menu path)" : ""));
                _listBefore = FloatingProbe.Texts(300);       // Q9: only a list different from this one counts for the candidate
                bool opened = InvokeQuitHandler(menu);
                StepLog.QuitLog.Add("phase1 open the menu: handler=" + LastHandler + " result=" + opened);
                if (!opened)
                {
                    _attempt.Reject(cand);
                    StepLog.QuitLog.Add("phase1 candidate rejected: no invokable handler, path=" + cand.Path);
                    if (_attempt.Exhausted) GoSecondary(MenuPick.MaxCandidates + " menu candidates rejected");
                    return;
                }
                _cand = cand;
                _menuOpenedAt = Time.realtimeSinceStartup;
                _candOpenedAt = _menuOpenedAt;
                _menuPhase = 15;                    // verify that the opened list holds 'Quit Game and Exit' (every frame, in Tick)
                _stage = "menu-open";
                return;
            }
            if (_menuPhase == 2)
            {
                VisualElement item = FindByExactText("Quit Game and Exit");
                Note("item", "phase2 'Quit Game and Exit' found=" + (item != null) + (item != null
                    ? " type=" + Panels.Safe(() => Ui.TypeName(item), "?") + " path=" + Panels.Safe(() => Ui.PathOf(item, Ui.Roots(), out _), "?") : ""));
                if (item == null)
                {
                    if (age >= 10f) GoSecondary("'Quit Game and Exit' item not found after 10 s");
                    return;
                }
                bool clickedItem = ListRow.Click(item, StepLog.QuitLog);      // Q7: through the row's hitbox
                StepLog.QuitLog.Add("phase2 click 'Quit Game and Exit': result=" + clickedItem);
                if (!clickedItem)
                {
                    GoSecondary("'Quit Game and Exit' has no invokable handler");
                    return;
                }
                _stage = "menu-quit-item";
                InspectorPlugin.Logger?.LogInfo("[Inspector] quit: primary path - clicked 'Quit Game and Exit'");
                _menuPhase = 3; _menuAt = Time.realtimeSinceStartup;
                return;
            }
            if (_menuPhase == 3)
            {
                VisualElement dialog = FindQuitDialog();
                Note("dialog", "phase3 quit dialog found=" + (dialog != null));
                if (dialog != null)
                {
                    string clicked = ClickDialogButton(dialog);
                    if (clicked != null)
                    {
                        _stage = "menu-dialog-" + clicked;
                        InspectorPlugin.Logger?.LogInfo("[Inspector] quit: closed by the menu dialog, button '" + clicked + "'");
                        if (clicked == "No")
                        {
                            // the save dialog may be followed by the "Quit Game And Exit?" confirm dialog
                            _menuPhase = 3;
                            _menuAt = Time.realtimeSinceStartup;
                            return;
                        }
                        _menuPhase = 0;
                        return;
                    }
                }
                if (age >= 3f) GoSecondary(dialog == null ? "quit dialog not found" : "dialog wording not matched");
            }
        }

        private static void GoSecondary(string why)
        {
            _menuPhase = 0;
            _stage = "secondary:" + why;
            StepLog.QuitLog.Add("fallback: primary menu path abandoned because " + why + "; ForceQuitGame/Application.Quit next");
            _fired = false;
            _fireFrame = Time.frameCount;
            InspectorPlugin.Logger?.LogWarning("[Inspector] quit: primary path failed (" + why + "); falling back to ForceQuitGame/Application.Quit");
        }

        // Q5: every visible si-dropdown selection field in a *TitleBar panel (the old rule took the first one). MenuPick
        // then drops the secondary-navigation ones and orders the rest.
        private static List<MenuPick.Candidate> MenuCandidates()
        {
            var found = new List<MenuPick.Candidate>();
            foreach (Ui.Root root in Ui.Roots())
            {
                WalkQuit(root.Element, 0, el =>
                {
                    if (Panels.Norm(el.name) != "selectionfield") return true;
                    bool cls = false;
                    foreach (string c in Ui.Classes(el)) if (Panels.Norm(c) == "sidropdownselectionfield") { cls = true; break; }
                    if (!cls) return true;
                    if (!Panels.Safe(() => Ui.SelfVisible(el) && Ui.AncestorsVisible(el), false)) return true;
                    string panel = Panels.Norm(PanelIdOf(el));
                    if (panel.IndexOf("titlebar", StringComparison.Ordinal) < 0) return true;
                    var names = new List<string>();
                    for (VisualElement a = el; a != null; a = a.hierarchy.parent) names.Add(a.name ?? "");
                    found.Add(new MenuPick.Candidate { Path = Panels.Safe(() => Ui.PathOf(el, Ui.Roots(), out _), "") ?? "", SelfAndAncestorNames = names, Tag = el });
                    return true;
                });
            }
            return found;
        }

        private static string DescribeCandidates(List<MenuPick.Candidate> all)
        {
            var parts = new List<string>();
            foreach (MenuPick.Candidate c in all)
                parts.Add(MenuPick.Relative(c.Path) + (MenuPick.IsSecondaryNav(c.SelfAndAncestorNames) ? " [skipped: secondary navigation]"
                          : MenuPick.Relative(c.Path) == MenuPick.RecordedRelativePath ? " [recorded game-menu path]" : ""));
            return all.Count + " found: " + string.Join("; ", parts);
        }

        // Q9: at the start of the quit, close a floating list that a previous action left open (Q8: the Personal list stayed open
        // after a pick, so every menu candidate "opened" nothing new). Close it by activating the opener that opened it when known,
        // otherwise the profile tab dropdowns in turn; each gets 1 s to empty the floating root. Runs every frame.
        private static void PreClose()
        {
            float now = Time.realtimeSinceStartup;
            List<string> open = FloatingProbe.Texts(300);
            if (_pcStart < 0f)
            {
                _pcStart = now;
                StepLog.QuitLog.Add("pre-quit: floating-element-root has " + (open.Count > 0 ? "visible children, texts=[" + string.Join(" | ", open.GetRange(0, Math.Min(20, open.Count))) + "]" : "no visible children"));
            }
            if (open.Count == 0)
            {
                if (_pcActivatedAt >= 0f) StepLog.QuitLog.Add("pre-quit close: floating-element-root is empty " + (int)((now - _pcActivatedAt) * 1000) + " ms after the last activation");
                ListRow.LastOpener = null;
                _menuPhase = 1; _menuAt = now;
                return;
            }
            if (_pcOrder == null)
            {
                var tabs = new List<VisualElement>();
                foreach (MenuPick.Candidate c in MenuCandidates())
                    if (MenuPick.IsSecondaryNav(c.SelfAndAncestorNames)) tabs.Add((VisualElement)c.Tag);
                _pcOrder = ListReply.CloseOrder(ListRow.LastOpener != null, tabs.Count);
                _pcTabs = tabs;
                StepLog.QuitLog.Add("pre-quit close plan: " + (_pcOrder.Count == 0 ? "nothing to activate" : string.Join(", ", _pcOrder)) +
                                    (ListRow.LastOpener != null ? " (the opener that opened the list is known)" : " (opener unknown: trying profile tab dropdowns)"));
            }
            if (_pcActivatedAt >= 0f && now - _pcActivatedAt < ListReply.CloseWaitMs / 1000f) return;   // give it up to 1 s to empty
            if (_pcIndex >= _pcOrder.Count)
            {
                StepLog.QuitLog.Add("pre-quit close: floating-element-root still has visible children; going on (a candidate only counts with a new list)");
                _menuPhase = 1; _menuAt = now;
                return;
            }
            string which = _pcOrder[_pcIndex++];
            VisualElement target = which == "opener" ? ListRow.LastOpener : _pcTabs[int.Parse(which.Substring(3))];
            bool ok = InvokeQuitHandler(target);
            _pcActivatedAt = now;
            StepLog.QuitLog.Add("pre-quit close: activated " + which + " handler=" + LastHandler + " result=" + ok);
        }

        private static List<VisualElement> _pcTabs = new List<VisualElement>();

        // Runs every frame while a candidate's list is being checked: accept it when the floating list holds 'Quit Game and
        // Exit' within 2 s, else close it the same way, reject it and go back to phase 1 for the next candidate.
        private static void VerifyCandidate()
        {
            List<string> all = FloatingProbe.Texts(300);
            string first20 = string.Join(" | ", all.GetRange(0, Math.Min(20, all.Count)));
            if (!MenuPick.IsNewList(_listBefore, all)) all = new List<string>();     // Q9: the list that was already open does not count
            if (MenuPick.ListHasQuit(all))
            {
                StepLog.QuitLog.Add("candidate accepted: path=" + _cand.Path + " list texts=[" + first20 + "]");
                InspectorPlugin.Logger?.LogInfo("[Inspector] quit: primary path - opened the title-bar menu");
                _menuPhase = 2; _menuAt = Time.realtimeSinceStartup;
                return;
            }
            if (Time.realtimeSinceStartup - _candOpenedAt < (float)MenuPick.ListWaitSeconds) return;
            StepLog.QuitLog.Add("candidate rejected: path=" + _cand.Path + " no '" + MenuPick.QuitItem + "' within " + MenuPick.ListWaitSeconds +
                                " s; list texts=[" + first20 + "]");
            bool closed = InvokeQuitHandler((VisualElement)_cand.Tag);
            StepLog.QuitLog.Add("closed the rejected candidate's list: handler=" + LastHandler + " result=" + closed);
            _attempt.Reject(_cand);
            _cand = null;
            _menuOpenedAt = -1f;
            if (_attempt.Exhausted) GoSecondary(MenuPick.MaxCandidates + " menu candidates rejected: none opened a list with '" + MenuPick.QuitItem + "'");
            else { _menuPhase = 1; _menuAt = Time.realtimeSinceStartup; }
        }

        private static VisualElement FindByExactText(string text)
        {
            VisualElement hit = null;
            foreach (Ui.Root root in Ui.Roots())
            {
                WalkQuit(root.Element, 0, el =>
                {
                    string own = Panels.Safe(() => Ui.Text(el), "").Trim();
                    if (own != text) return true;
                    if (!Panels.Safe(() => Ui.SelfVisible(el) && Ui.AncestorsVisible(el), false)) return true;
                    hit = el;
                    return false;
                });
                if (hit != null) break;
            }
            return hit;
        }

        internal static bool InvokeQuitHandler(VisualElement el)
        {
            for (VisualElement a = el; a != null; a = a.hierarchy.parent)
            {
                SI.Bindable.SIButton button = a.TryCast<SI.Bindable.SIButton>();
                if (button != null)
                {
                    if (!button.IsInteractable()) { LastHandler = "SIButton '" + a.name + "' not interactable"; return false; }
                    LastHandler = "SIButton.SimulateButtonClick on '" + a.name + "'" + (a == el ? "" : " (ancestor of the target)");
                    button.SimulateButtonClick();
                    return true;
                }
                SI.Bindable.NavigableLink link = a.TryCast<SI.Bindable.NavigableLink>();
                if (link != null) { LastHandler = "NavigableLink.Submit on '" + a.name + "'"; link.Submit(); return true; }
                SI.UI.NavigatableVisualElement nav = a.TryCast<SI.UI.NavigatableVisualElement>();
                if (nav != null) { LastHandler = "NavigatableVisualElement.Submit on '" + a.name + "'"; nav.Submit(); return true; }
            }
            LastHandler = "none: no SIButton, NavigableLink or NavigatableVisualElement up the parent chain";
            return false;
        }

        private static VisualElement FindQuitDialog()
        {
            VisualElement dialog = null;
            foreach (Ui.Root root in Ui.Roots())
            {
                WalkQuit(root.Element, 0, el =>
                {
                    if (Panels.Norm(el.name) != "genericmodaldialog") return true;
                    string text = Panels.TextBelow(el, 4);
                    bool save = text.IndexOf("save and quit", StringComparison.OrdinalIgnoreCase) >= 0;
                    bool exit = text.IndexOf("Quit Game And Exit?", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                text.IndexOf("quit your current game and exit", StringComparison.OrdinalIgnoreCase) >= 0 ||
                                text.IndexOf("Are you sure you want to exit", StringComparison.OrdinalIgnoreCase) >= 0;
                    if (!save && !exit) { Note("dlgother", "phase3 GenericModalDialog seen, wording not matched: '" + text + "'"); return true; }
                    dialog = el;
                    return false;
                });
                if (dialog != null) break;
            }
            return dialog;
        }

        private static string ClickDialogButton(VisualElement dialog)
        {
            string text = Panels.TextBelow(dialog, 4);
            string want = text.IndexOf("save and quit", StringComparison.OrdinalIgnoreCase) >= 0 ? "No"
                        : (text.IndexOf("Quit Game And Exit?", StringComparison.OrdinalIgnoreCase) >= 0 ||
                           text.IndexOf("quit your current game and exit", StringComparison.OrdinalIgnoreCase) >= 0 ||
                           text.IndexOf("Are you sure you want to exit", StringComparison.OrdinalIgnoreCase) >= 0) ? "Yes"
                        : null;
            if (want == null) return null;
            var buttonTexts = new List<string>();
            WalkQuit(dialog, 0, el =>
            {
                if (el.TryCast<SI.Bindable.SIButton>() == null) return true;
                string bt = Panels.TextBelow(el, 2).Trim();
                if (bt.Length > 0) buttonTexts.Add(bt);
                return true;
            });
            _dialogLog.Add(new Dictionary<string, object>
            {
                ["text"] = text, ["buttons"] = buttonTexts, ["clicked"] = want,
            });
            StepLog.QuitLog.Add("phase3 dialog seen: text='" + text + "' buttons=[" + string.Join(",", buttonTexts) + "] will press '" + want + "'");
            InspectorPlugin.Logger?.LogInfo("[Inspector] quit dialog: text='" + text + "' buttons=[" +
                                            string.Join(",", buttonTexts) + "] clicked='" + want + "'");
            VisualElement button = null;
            WalkQuit(dialog, 0, el =>
            {
                if (el.TryCast<SI.Bindable.SIButton>() == null) return true;
                if (Panels.TextBelow(el, 2).Trim() != want) return true;
                button = el;
                return false;
            });
            if (button == null) return null;
            string path = Panels.Safe(() => Ui.PathOf(button, Ui.Roots(), out _), null);
            Actions.ActionLog("quit", path, want, "quit-dialog: exact button text '" + want + "'");
            InspectorPlugin.Logger?.LogInfo("[Inspector] quit: dialog matched; pressing its exact '" + want + "' button");
            button.TryCast<SI.Bindable.SIButton>().SimulateButtonClick();
            StepLog.QuitLog.Add("phase3 pressed '" + want + "' (SIButton.SimulateButtonClick)");
            return want;
        }

        private static string PanelIdOf(VisualElement el)
        {
            for (VisualElement a = el; a != null; a = a.hierarchy.parent)
            {
                SI.Bindable.Panel panel = Panels.Safe(() => a.TryCast<SI.Bindable.Panel>(), null);
                if (panel == null) continue;
                string id = Panels.Safe(() => panel.name, null);
                if (!string.IsNullOrEmpty(id)) return id;
                return Panels.Safe(() => panel.PanelID?.name, null);
            }
            return "";
        }

        internal static void Tick()
        {
            if (_menuOpenedAt >= 0f && Time.realtimeSinceStartup - _menuOpenedAt <= 3f)
                StepLog.QuitLog.Add("after open: " + FloatingProbe.Describe());     // Q3: every frame for 3 s after the open click
            if (_menuPhase == 14) { PreClose(); return; }
            if (_menuPhase == 15) { VerifyCandidate(); return; }
            if (_menuPhase > 0) { MenuStep(); return; }   // primary path owns the quit until it fails or completes
            Escalate();
            if (_fireFrame < 0 || Time.frameCount < _fireFrame) return;
            int frame = _fireFrame;
            _fireFrame = -1;
            if (_fired) return;
            _fired = true;
            try
            {
                InspectorPlugin.Logger.LogInfo("[Inspector] quit: ForceQuitGame(0) (frame " + frame + ")");
                // 0.2.14: restored the 0.2.8 direct interop call. 0.2.9/0.2.10 already failed WITH this call, so
                // this is not claimed as the fix: the kill guard stays the normal fallback and the next real close
                // by the owner is the test.
                bool reachable = false;
                try { reachable = SI.Core.ManualSingleton<FM.UI.GlobalGameModule>.Exists(); }
                catch (Exception e) { InspectorPlugin.Logger?.LogWarning("[Inspector] quit: GlobalGameModule not reachable (" + e.GetType().Name + ": " + e.Message + ")"); }
                StepLog.QuitLog.Add((_usedMenu ? "fallback ran: ForceQuitGame path" : "main path: ForceQuitGame(0)") + ", GlobalGameModule reachable=" + reachable);
                if (reachable)
                {
                    _stage = "force-quit";
                    StepLog.QuitLog.Add("calling ForceQuitGame(0)");
                    FM.UI.GlobalGameModule.ForceQuitGame(0);
                }
                else
                {
                    _stage = "application-quit-then-dialog";
                    StepLog.QuitLog.Add("calling Application.Quit() (GlobalGameModule not reachable)");
                    _appQuitCalled = true;
                    InspectorPlugin.Logger?.LogWarning("[Inspector] quit: GlobalGameModule not reachable; Application.Quit() before the dialog scan");
                    Application.Quit();
                }
                _forceQuitAt = Time.realtimeSinceStartup;
            }
            catch (Exception e)
            {
                InspectorPlugin.Logger.LogWarning("[Inspector] quit: ForceQuitGame failed (" + e.GetType().Name + ": " +
                                                  e.Message + "), falling back to Application.Quit()");
                _stage = "application-quit-after-exception";
                StepLog.QuitLog.Add("ForceQuitGame threw " + e.GetType().Name + ": " + e.Message + "; calling Application.Quit()");
                Application.Quit();
                _appQuitCalled = true;
                _forceQuitAt = Time.realtimeSinceStartup;
            }
        }

        // Runs every frame while a quit is in flight. Captured evidence (quit-dialog-20261120T111630Z.json) shows
        // the game opens Panel#GenericModalDialog with "Exit Game?" / "Are you sure you want to exit Football
        // Manager?" and two buttons: SIButton#buttons-button-primary-default (text "Yes") and
        // #buttons-button-secondary-default (text "No"). This exact Yes is clicked here and nowhere else.
        private static void Escalate()
        {
            if (_forceQuitAt < 0f) return;
            float age = Time.realtimeSinceStartup - _forceQuitAt;
            if (_phase == 0) { _phase = 1; _dialogAt = Time.realtimeSinceStartup; }
            if (_phase == 1)
            {
                if (++_dialogChecks % 10 != 0) return;              // scan every ~10 frames
                if (TryConfirmQuitDialog())
                {
                    _stage = "dialog-yes";
                    StepLog.QuitLog.Add("fallback dialog scan: confirmed the quit dialog (Yes)");
                    _phase = 2;
                    InspectorPlugin.Logger?.LogInfo("[Inspector] quit: closed by the captured dialog Yes");
                    return;
                }
                if (Time.realtimeSinceStartup - _dialogAt >= 10f)
                {
                    _phase = 2;
                    _stage = "no-dialog";
                    StepLog.QuitLog.Add("fallback dialog scan: no quit dialog within 10 s" + (_appQuitCalled ? " after Application.Quit" : "; calling Application.Quit()"));
                    if (!_appQuitCalled)
                    {
                        _appQuitCalled = true;
                        InspectorPlugin.Logger?.LogWarning("[Inspector] quit: no quit dialog within 10 s; Application.Quit()");
                        Application.Quit();
                    }
                    else
                    {
                        InspectorPlugin.Logger?.LogWarning("[Inspector] quit: no quit dialog within 10 s after Application.Quit");
                    }
                }
            }
        }

        private static bool TryConfirmQuitDialog()
        {
            VisualElement dialog = FindQuitDialog();
            if (dialog == null) return false;
            return ClickDialogButton(dialog) != null;
        }

        private static void WalkQuit(VisualElement el, int depth, Func<VisualElement, bool> visit)
        {
            if (el == null || depth > 60) return;
            if (!visit(el)) return;
            int n = el.hierarchy.childCount;
            for (int i = 0; i < n; i++) WalkQuit(el.hierarchy.ElementAt(i), depth + 1, visit);
        }

        internal static void MarkShuttingDown()
        {
            ShuttingDown = true;
            NavPolicy.Shutdown();
        }

    }
}

