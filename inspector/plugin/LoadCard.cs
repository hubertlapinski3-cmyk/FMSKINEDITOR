using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using UnityEngine;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // 0.2.8-scan-nav: the one exact load card. It is a real navigation target (role "load-card") but it may only
    // be clicked when the captured text of the card contains the policy's club marker:
    //   club    "Borussia Dortmund"
    // The card itself only shows the club, the game date and "Last Saved", so the manager and save-name strings
    // in the policy are expected values, not card requirements (and are only required if clubOnly is false).
    // There is NO save timestamp in the guard: "Last Saved ..." changes with every save.
    //
    // After the click the call does not return until the career's OWN captured text contains "Manager"
    // (title bar / manager profile; the load card must be gone, so the card's own text cannot confirm the load).
    // If that does not happen, ForceQuitGame(0) runs WITHOUT saving and the call faults `load_mismatch` with the
    // text that was seen. No other action can run in between because the deferred wait owns the request queue,
    // and Gate() refuses any action while a load is unconfirmed.
    internal static class LoadCard
    {
        private static bool _pending;
        private static int _pendingFrame;
        private static string _cardPath;
        private static string _cardText;

        internal static bool Pending => _pending;

        // Called before dispatch. A missing club marker refuses the click; the card is never clicked on a partial
        // match. With clubOnly (0.2.8) only the club name is required: the card has no manager or save-name text.
        internal static void Guard(VisualElement el)
        {
            NavPolicy.RequireLoaded();
            LoadCardPolicy g = NavPolicy.P.LoadCardGuard;
            if (g == null || string.IsNullOrWhiteSpace(g.ClubMarker) ||
                (!g.ClubOnly && (string.IsNullOrWhiteSpace(g.ManagerMarker) || string.IsNullOrWhiteSpace(g.SaveMarker))))
                throw new ToolFault("policy_invalid", "loadCardGuard markers are not configured; the load card is refused");

            _cardPath = Panels.Safe(() => Ui.PathOf(el, Ui.Roots(), out _), null);
            string text = CardText(el);
            var missing = new List<string>();
            if (!Contains(text, g.ClubMarker)) missing.Add("club='" + g.ClubMarker + "'");
            if (!g.ClubOnly)
            {
                if (!Contains(text, g.ManagerMarker)) missing.Add("manager='" + g.ManagerMarker + "'");
                if (!Contains(text, g.SaveMarker)) missing.Add("save='" + g.SaveMarker + "'");
            }
            if (missing.Count != 0)
            {
                Actions.ActionLog("load-card", _cardPath, g.ClubMarker,
                    "fault load_card_guard: missing " + string.Join(", ", missing));
                throw new ToolFault("load_card_guard",
                    "load card refused: captured text is missing " + string.Join(", ", missing) +
                    "; captured='" + Clip(text) + "'; the card was never clicked");
            }

            _cardText = text;
        }

        // Only after the handler was actually dispatched. A refused/failed dispatch leaves the plugin un-pending.
        internal static void MarkClicked()
        {
            _pending = true;
            _pendingFrame = Time.frameCount;
        }

        // Called after a load-card click has been dispatched. Returns a Deferred that confirms the career or quits.
        // The confirmation is the career's OWN text: the load card must be gone and "Manager" must be visible.
        internal static object AfterClick()
        {
            LoadCardPolicy g = NavPolicy.P.LoadCardGuard;
            if (g == null || g.ConfirmAfterLoad == null || g.ConfirmAfterLoad.Length == 0)
            {
                _pending = false;
                throw new ToolFault("policy_invalid", "loadCardGuard.confirmAfterLoad is empty; no post-load confirmation is possible");
            }
            int timeoutMs = g.WaitMs > 0 ? g.WaitMs : 60000;
            var d = new Deferred();
            var clock = Stopwatch.StartNew();
            d.Step = () =>
            {
                string seen = CaptureAllText(4000);
                bool cardGone = g == null || !g.RequireLoadCardGone || !AnyVisibleLoadCard();
                bool confirmed = cardGone && ContainsAll(seen, g.ConfirmAfterLoad);
                if (confirmed)
                {
                    _pending = false;
                    InspectorPlugin.Logger?.LogInfo("[Inspector] load-card: career confirmed after " +
                                                    clock.ElapsedMilliseconds + " ms");
                    d.Result = new Dictionary<string, object>
                    {
                        ["loadConfirmed"] = true,
                        ["via"] = "load-card",
                        ["role"] = "load-card",
                        ["cardText"] = Clip(_cardText),
                        ["seen"] = Clip(seen),
                        ["confirmedBy"] = g.ConfirmAfterLoad,
                        ["waitedMs"] = clock.ElapsedMilliseconds,
                        ["next"] = "the career is open; later actions are unlocked",
                    };
                    d.Done = true;
                    return;
                }
                if (clock.ElapsedMilliseconds > timeoutMs)
                {
                    _pending = false;
                    string why = "load_mismatch: the career was not confirmed within " + timeoutMs +
                                 " ms; expected [" + string.Join(", ", g.ConfirmAfterLoad ?? new string[0]) +
                                 "], loadCardGone=" + cardGone + ", seen='" + Clip(seen) + "'";
                    InspectorPlugin.Logger?.LogError("[Inspector] " + why + "; ForceQuitGame(0) WITHOUT saving");
                    Actions.ActionLog("load-card", _cardPath, null, why + "; ForceQuitGame(0) without saving");
                    Quit.RequestForced(why);                       // no save call anywhere in this path
                    d.Fault = new ToolFault("load_mismatch",
                        why + "; ForceQuitGame(0) without saving; stop");
                    d.Done = true;
                }
            };
            return d;
        }

        // Any write-capable action other than quit refuses while a load is unconfirmed.
        internal static void Gate(string what)
        {
            if (!_pending) return;
            throw new ToolFault("load_confirmation_pending",
                what + " refused: the load card was clicked at frame " + _pendingFrame +
                " and the career text has not shown 'Manager' yet; no other action is allowed");
        }

        internal static bool Contains(string haystack, string needle) =>
            !string.IsNullOrEmpty(needle) && (haystack ?? "").IndexOf(needle, StringComparison.OrdinalIgnoreCase) >= 0;

        internal static bool ContainsAll(string haystack, string[] needles)
        {
            if (needles == null || needles.Length == 0) return false;
            foreach (string n in needles) if (!Contains(haystack, n)) return false;
            return true;
        }

        // Captured text of the card: the element's own subtree (templates wrap the labels) plus the text of the
        // nearest few ancestors, so a tile whose text sits beside the handler is still read.
        internal static string CardText(VisualElement el)
        {
            var parts = new List<string>();
            CollectText(el, 0, 8, parts, 2000);
            // A card's labels often sit beside the handler inside a tile. Use the nearest tile ancestor's subtree,
            // otherwise the nearest four ancestors' own text.
            VisualElement tile = null;
            int up = 0;
            for (VisualElement a = el?.hierarchy.parent; a != null && up < 6; a = a.hierarchy.parent, up++)
            {
                string probe = ((a.name ?? "") + " " + string.Join(" ", Panels.Safe(() => Ui.Classes(a), new List<string>()))).ToLowerInvariant();
                if (probe.Contains("tile") || probe.Contains("card")) { tile = a; break; }
            }
            if (tile != null) CollectText(tile, 0, 8, parts, 3000);
            else
            {
                up = 0;
                for (VisualElement a = el?.hierarchy.parent; a != null && up < 4; a = a.hierarchy.parent, up++)
                {
                    string own = Panels.Safe(() => Ui.Text(a), "");
                    if (!string.IsNullOrEmpty(own)) parts.Add(own);
                }
            }
            return Clip(string.Join(" ", parts.Distinct()));
        }

        private static void CollectText(VisualElement el, int depth, int maxDepth, List<string> parts, int maxNodes)
        {
            if (el == null || depth > maxDepth || parts.Count >= maxNodes) return;
            string t = Panels.Safe(() => Ui.Text(el), "");
            if (!string.IsNullOrEmpty(t)) parts.Add(t);
            int n = el.hierarchy.childCount;
            for (int i = 0; i < n && parts.Count < maxNodes; i++)
                CollectText(el.hierarchy.ElementAt(i), depth + 1, maxDepth, parts, maxNodes);
        }

        internal static bool AnyVisibleLoadCard()
        {
            bool found = false;
            foreach (Ui.Root root in Ui.Roots())
            {
                Walk(root.Element, 0, el =>
                {
                    if (AllowList.IsLoadCard(el) && Panels.Safe(() => Ui.SelfVisible(el) && Ui.AncestorsVisible(el), false))
                    {
                        found = true;
                        return false;
                    }
                    return true;
                });
                if (found) break;
            }
            return found;
        }

        // Every non-empty text in the live UI, capped. This is the "captured text" the post-load confirmation reads;
        // it is also what load_mismatch reports so a run can see exactly what was on screen.
        internal static string CaptureAllText(int maxChars)
        {
            var parts = new List<string>();
            int budget = Math.Max(1, maxChars);
            int chars = 0;
            foreach (Ui.Root root in Ui.Roots())
            {
                Walk(root.Element, 0, el =>
                {
                    string t = Panels.Safe(() => Ui.Text(el), "");
                    if (!string.IsNullOrEmpty(t))
                    {
                        parts.Add(t);
                        chars += t.Length + 1;
                    }
                    return chars < budget;
                });
                if (chars >= budget) break;
            }
            return Clip(string.Join(" ", parts.Distinct()), maxChars);
        }

        private static void Walk(VisualElement el, int depth, Func<VisualElement, bool> visit)
        {
            if (el == null || depth > 80) return;
            if (!visit(el)) return;
            int n = el.hierarchy.childCount;
            for (int i = 0; i < n; i++) Walk(el.hierarchy.ElementAt(i), depth + 1, visit);
        }

        internal static string Clip(string s, int max = 1024)
        {
            if (string.IsNullOrEmpty(s)) return "";
            s = s.Replace('\r', ' ').Replace('\n', ' ');
            return s.Length <= max ? s : s.Substring(0, max) + "...";
        }

        // FS1 Check B: load the disposable Dortmund career by explicit save name from LoadGameBrowserFullscreen,
        // never via Continue, anchor-loadmostrecentsave, or last_saved_* preferences.
        internal static object LoadNamedSave(System.Text.Json.JsonElement p)
        {
            Actions.RequireActions();
            NavPolicy.RequireLoaded();
            string wantName = Tools.Str(p, "name", null);
            if (string.IsNullOrWhiteSpace(wantName) ||
                !Contains(wantName, "Manager") ||
                !Contains(wantName, "Borussia Dortmund") ||
                Contains(wantName, "Hubert"))
                throw new ToolFault("not_allowed", "load-named-save only permits 'Manager - Borussia Dortmund', got: '" + (wantName ?? "") + "'");

            LoadCardPolicy g = NavPolicy.P.LoadCardGuard;
            if (g == null || g.ConfirmAfterLoad == null || g.ConfirmAfterLoad.Length == 0)
                throw new ToolFault("policy_invalid", "loadCardGuard.confirmAfterLoad is empty");

            SI.Bindable.PanelManager pm = PanelRuntime.Manager();
            if (pm == null)
                throw new ToolFault("panel_manager_missing", "PanelManager singleton is unavailable");

            const uint LoadBrowserMid = 1929215744u;
            const string LoadBrowserGuid = "d3a705a512a3d98429487ba6135b3bf3";
            SI.Bindable.PanelID browserPid = OpenSubtab.FindPanelId(pm, LoadBrowserMid)
                ?? OpenSubtab.FindPanelIdAll(LoadBrowserMid)
                ?? OpenSubtab.FindPanelIdAddressables(LoadBrowserMid, LoadBrowserGuid, out _);
            if (browserPid == null)
                throw new ToolFault("panel_id_not_found", "LoadGameBrowserFullscreen PanelID (1929215744) could not be resolved");

            if (!Panels.Safe(() => pm.IsOpen(browserPid), false))
                pm.Open(browserPid, (SI.Bindable.Panel.TransitionCompleteCallback)null, "LoadGameBrowserFullscreen");

            int timeoutMs = Math.Max(g.WaitMs > 0 ? g.WaitMs : 60000, 90000);
            int phase = 0; // 0=find & click row, 1=wait FileSummaryDetails & click Load, 2=confirm career loaded
            int scrollSteps = 0;
            long phaseAtMs = 0;
            string selectedRowText = "";
            var clock = Stopwatch.StartNew();
            var d = new Deferred();
            d.Step = () =>
            {
                long elapsed = clock.ElapsedMilliseconds;
                if (elapsed > timeoutMs)
                {
                    _pending = false;
                    string seen = CaptureAllText(4000);
                    string why = "load_named_save timeout in phase " + phase + " after " + elapsed + " ms; seen='" + Clip(seen) + "'";
                    InspectorPlugin.Logger?.LogError("[Inspector] " + why + "; ForceQuitGame(0) WITHOUT saving");
                    Actions.ActionLog("load-named-save", null, wantName, why + "; ForceQuitGame(0) without saving");
                    Quit.RequestForced(why);
                    d.Fault = new ToolFault("load_mismatch", why);
                    d.Done = true;
                    return;
                }

                if (phase == 0)
                {
                    if (elapsed - phaseAtMs < 250) return;
                    phaseAtMs = elapsed;
                    VisualElement browserRoot = FindBrowserRoot();
                    if (browserRoot == null) return;
                    VisualElement rowHit = FindSaveRow(browserRoot, wantName, out string rowTxt);
                    if (rowHit == null)
                    {
                        if (scrollSteps < 10)
                        {
                            ScrollBrowser(browserRoot, 260f);
                            scrollSteps++;
                        }
                        return;
                    }
                    selectedRowText = rowTxt;
                    InvokeRow(rowHit);
                    InspectorPlugin.Logger?.LogInfo("[Inspector] load-named-save: clicked save row '" + Clip(rowTxt, 120) + "'");
                    phase = 1;
                    phaseAtMs = elapsed;
                    return;
                }

                if (phase == 1)
                {
                    if (elapsed - phaseAtMs < 350) return;
                    VisualElement browserRoot = FindBrowserRoot();
                    if (browserRoot == null) return;
                    VisualElement summary = FindNamedElement(browserRoot, "FileSummaryDetails");
                    string sumText = summary != null ? SubtreeText(summary) : "";
                    if (!Contains(sumText, "Manager") || !Contains(sumText, "Borussia Dortmund") || Contains(sumText, "Hubert"))
                    {
                        if (elapsed - phaseAtMs > 4000)
                        {
                            InspectorPlugin.Logger?.LogInfo("[Inspector] load-named-save: waiting FileSummaryDetails, got='" + Clip(sumText, 240) + "'");
                            VisualElement rowHit = FindSaveRow(browserRoot, wantName, out _);
                            if (rowHit != null) InvokeRow(rowHit);
                            phaseAtMs = elapsed;
                        }
                        return;
                    }
                    SI.Bindable.SIButton loadBtn = FindLoadPrimaryButton(browserRoot);
                    if (loadBtn == null || !loadBtn.IsInteractable()) return;
                    Actions.ActionLog("load-named-save", null, wantName, "ok clicking Load on confirmed summary");
                    loadBtn.SimulateButtonClick();
                    MarkClicked();
                    phase = 2;
                    phaseAtMs = elapsed;
                    return;
                }

                // phase == 2: wait until LoadGameBrowserFullscreen + LoadGameLoadingScreen close and career text confirms
                List<string> openIds = PanelRuntime.OpenIds(pm);
                bool browserOpen = openIds.Any(id => string.Equals(id, "LoadGameBrowserFullscreen", StringComparison.OrdinalIgnoreCase) ||
                                                     string.Equals(id, "LoadGameLoadingScreen", StringComparison.OrdinalIgnoreCase));
                string screenSeen = CaptureAllText(4000);
                if (!browserOpen && !AnyVisibleLoadCard() && ContainsAll(screenSeen, g.ConfirmAfterLoad))
                {
                    _pending = false;
                    InspectorPlugin.Logger?.LogInfo("[Inspector] load-named-save: career confirmed after " + elapsed + " ms");
                    d.Result = new Dictionary<string, object>
                    {
                        ["loadConfirmed"] = true,
                        ["via"] = "load-named-save",
                        ["saveName"] = wantName,
                        ["rowText"] = Clip(selectedRowText, 200),
                        ["confirmedBy"] = g.ConfirmAfterLoad,
                        ["waitedMs"] = elapsed,
                    };
                    d.Done = true;
                }
            };
            return d;
        }

        private static VisualElement FindBrowserRoot()
        {
            VisualElement found = null;
            foreach (Ui.Root root in Ui.Roots())
            {
                Walk(root.Element, 0, el =>
                {
                    string n = el.name ?? "";
                    if (n == "LoadGameBrowser" || n == "LoadGameBody" || n == "SaveAndLoadGameBody-Landscape" ||
                        n == "local-cloud-load-files-fm-menu" || n == "LoadGameBottomBar")
                    {
                        if (Panels.Safe(() => Ui.SelfVisible(el) && Ui.AncestorsVisible(el), false))
                        {
                            found = root.Element;
                            return false;
                        }
                    }
                    return true;
                });
                if (found != null) break;
            }
            return found;
        }

        private static VisualElement FindNamedElement(VisualElement root, string name)
        {
            VisualElement hit = null;
            Walk(root, 0, el =>
            {
                if (string.Equals(el.name, name, StringComparison.Ordinal) &&
                    Panels.Safe(() => Ui.SelfVisible(el) && Ui.AncestorsVisible(el), false))
                {
                    hit = el;
                    return false;
                }
                return true;
            });
            return hit;
        }

        private static VisualElement FindSaveRow(VisualElement browserRoot, string wantName, out string rowText)
        {
            VisualElement hit = null;
            string foundTxt = "";
            Walk(browserRoot, 0, el =>
            {
                if (!Panels.Safe(() => Ui.SelfVisible(el) && Ui.AncestorsVisible(el), false)) return true;
                string t = Panels.Safe(() => Ui.Text(el), "");
                if (string.IsNullOrEmpty(t)) return true;
                if (!Contains(t, wantName)) return true;
                if (Contains(t, "Hubert") || Contains(t, "(v0") || Contains(t, "auto save") || Contains(t, "backup")) return true;
                // Walk up to clickable row element or bounding row box
                VisualElement chosen = el;
                for (VisualElement a = el; a != null && a != browserRoot; a = a.hierarchy.parent)
                {
                    if (a.worldBound.height > 140) break;
                    if (a.worldBound.height >= 24 && a.worldBound.width >= 150)
                        chosen = a;
                    if (a.TryCast<SI.Bindable.SIButton>() != null ||
                        a.TryCast<SI.Bindable.NavigableLink>() != null ||
                        a.TryCast<SI.UI.NavigatableVisualElement>() != null)
                    {
                        chosen = a;
                        break;
                    }
                }
                hit = chosen;
                foundTxt = t;
                return false;
            });
            rowText = foundTxt;
            return hit;
        }

        private static void ScrollBrowser(VisualElement root, float deltaY)
        {
            Walk(root, 0, el =>
            {
                var sv = el.TryCast<ScrollView>();
                if (sv != null && Panels.Safe(() => Ui.SelfVisible(el) && Ui.AncestorsVisible(el), false))
                {
                    sv.scrollOffset = new Vector2(sv.scrollOffset.x, sv.scrollOffset.y + deltaY);
                    return false;
                }
                return true;
            });
        }

        private static string SubtreeText(VisualElement root)
        {
            if (root == null) return "";
            var parts = new List<string>();
            CollectText(root, 0, 12, parts, 1000);
            return Clip(string.Join(" ", parts.Distinct()), 2000);
        }

        private static void InvokeRow(VisualElement row)
        {
            string used = null;
            var inside = new List<string>();
            Walk(row, 0, el =>
            {
                string tn = Ui.TypeName(el);
                if (inside.Count < 16) inside.Add(tn + "#" + (el.name ?? ""));
                var sc = el.TryCast<SI.Bindable.StreamedTable.SelectionCell>();
                if (sc != null)
                {
                    int idx = Panels.Safe(() => sc.SelectionIndex, -1);
                    for (VisualElement a = el; a != null; a = a.hierarchy.parent)
                    {
                        var lv = a.TryCast<SI.Bindable.StreamedListView>();
                        if (lv != null && idx >= 0)
                        {
                            try
                            {
                                lv.SetListSelection(idx);
                                used = "StreamedListView.SetListSelection(" + idx + ")";
                                return false;
                            }
                            catch (Exception ex)
                            {
                                InspectorPlugin.Logger?.LogInfo("[Inspector] load-named-save: SetListSelection failed: " + ex.Message);
                            }
                            break;
                        }
                    }
                    try
                    {
                        var tog = sc.m_toggle;
                        if (tog != null) tog.value = true;
                    }
                    catch (Exception ex)
                    {
                        InspectorPlugin.Logger?.LogInfo("[Inspector] load-named-save: m_toggle failed: " + ex.Message);
                    }
                    foreach (EventBase evt in new EventBase[] {
                        PointerDownEvent.GetPooled(), PointerUpEvent.GetPooled(), ClickEvent.GetPooled(),
                    })
                    {
                        try { evt.target = el.Cast<IEventHandler>(); el.SendEvent(evt); }
                        catch (Exception ex) { InspectorPlugin.Logger?.LogInfo("[Inspector] load-named-save: SelectionCell SendEvent failed: " + ex.Message); }
                        finally { evt.Dispose(); }
                    }
                    used = "SelectionCell.SendEvent(idx=" + idx + ")";
                    return false;
                }
                if (tn.IndexOf("Radio", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    Type wt = Actions.Wrapper(tn);
                    if (wt != null)
                    {
                        try
                        {
                            object obj = Activator.CreateInstance(wt, new object[] { el.Pointer });
                            var prop = wt.GetProperty("value");
                            if (prop != null && prop.PropertyType == typeof(bool) && prop.CanWrite)
                            {
                                prop.SetValue(obj, true);
                                used = "child:" + tn + ".value=true";
                                return false;
                            }
                        }
                        catch (Exception ex)
                        {
                            InspectorPlugin.Logger?.LogInfo("[Inspector] load-named-save: Radio failed: " + ex.Message);
                        }
                    }
                }
                var btn = el.TryCast<SI.Bindable.SIButton>();
                if (btn != null && btn.IsInteractable()) { btn.SimulateButtonClick(); used = "child:SIButton:" + Ui.Label(el); return false; }
                var link = el.TryCast<SI.Bindable.NavigableLink>();
                if (link != null) { link.Submit(); used = "child:NavigableLink:" + Ui.Label(el); return false; }
                return true;
            });
            if (used == null)
            {
                var nav = row.TryCast<SI.UI.NavigatableVisualElement>();
                if (nav != null)
                {
                    nav.Submit();
                    used = "row:NavigatableVisualElement:" + Ui.Label(row);
                }
            }
            if (used == null)
            {
                used = "events:Pointer+Mouse+Click:" + Ui.TypeName(row);
                foreach (EventBase evt in new EventBase[] {
                    PointerDownEvent.GetPooled(), MouseDownEvent.GetPooled(),
                    PointerUpEvent.GetPooled(), MouseUpEvent.GetPooled(), ClickEvent.GetPooled(),
                })
                {
                    try { evt.target = row.Cast<IEventHandler>(); row.SendEvent(evt); }
                    finally { evt.Dispose(); }
                }
            }
            InspectorPlugin.Logger?.LogInfo("[Inspector] load-named-save: InvokeRow used " + used + " children=[" + string.Join(",", inside) + "]");
        }

        private static SI.Bindable.SIButton FindLoadPrimaryButton(VisualElement browserRoot)
        {
            VisualElement holder = FindNamedElement(browserRoot, "button-primary-leading-icon-label-0")
                ?? FindNamedElement(browserRoot, "LoadGameBottomBar")
                ?? browserRoot;
            SI.Bindable.SIButton hit = null;
            Walk(holder, 0, el =>
            {
                var btn = el.TryCast<SI.Bindable.SIButton>();
                if (btn != null && Panels.Safe(() => Ui.SelfVisible(el) && Ui.AncestorsVisible(el), false))
                {
                    string txt = CardText(el);
                    if (!Contains(txt, "Delete") && !Contains(txt, "Cancel") && !Contains(txt, "Save"))
                    {
                        hit = btn;
                        return false;
                    }
                }
                return true;
            });
            return hit;
        }
    }
}
