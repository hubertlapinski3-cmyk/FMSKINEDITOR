using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Linq;
using System.Text.Json;
using UnityEngine;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // 0.2.6-scan-nav: the one-session sweep's index, its EXACT-MATCH allow-list navigation, and the panel tree
    // reader. Every UI read/write here runs on the main thread through RequestQueue.RunOne -> Tools.Run.
    //
    // `panels` is read-only and uses the game's own PanelManager (SI.Bindable.PanelManager, a ManualSingleton) to list
    // every open panel, including floating overlays such as a player profile. Each panel also carries its own text
    // capture (every SIText/label element with non-empty text, path and label), so a date or title is read from the UI.
    //
    // `panel_tree` walks ONE panel's own subtree through PanelManager's open-panel object (the Panel *is* a
    // VisualElement), not through the walked MainUIDocument, so panels `screen` never reaches (CompetitionFixturesTool,
    // Watermark, GameVersion) are still readable.
    //
    // `navigate` is write-capable and gated by [Inspector] AllowActions. It accepts only AllowList targets: main tabs,
    // their sub-tabs, one player-table row, Back, Continue and (through `flow: "exit"`) the game's exit flow. Every
    // call has a hard deadline (default 20 s); on expiry it faults `timeout` and attempts the Back button. A dialog
    // the allow-list does not contain is abandoned via Back, never confirmed.
    internal static class Panels
    {
        internal static object Index(JsonElement p, Budget budget)
        {
            List<Ui.Root> roots = Ui.Roots();
            var open = new List<object>();
            string via = "panel_manager";
            bool partial = false;
            bool wantTexts = Tools.Bool(p, "texts", true);
            int maxTexts = Tools.Int(p, "maxTexts", 4000, 0, 20000);
            int textMs = Tools.Int(p, "textMs", 1500, 50, 5000);
            var textClock = Stopwatch.StartNew();

            var pm = PanelRuntime.Manager();
            if (pm != null)
            {
                try
                {
                    var panels = new Il2CppSystem.Collections.Generic.List<SI.Bindable.Panel>();
                    pm.GetAllOpenPanels(panels);
                    var seen = new HashSet<long>();
                    for (int i = 0; i < panels.Count; i++)
                    {
                        SI.Bindable.Panel panel = panels[i];
                        if (panel == null || !seen.Add(panel.Pointer.ToInt64())) continue;
                        Dictionary<string, object> rec = (Dictionary<string, object>)PanelRuntime.Describe(panel, roots);
                        if (wantTexts) PanelRuntime.AddTexts(rec, panel, maxTexts, textClock, textMs, ref partial);
                        open.Add(rec);
                    }
                }
                catch (Exception e)
                {
                    via = "snapshot";
                    InspectorPlugin.Logger.LogWarning("[Inspector] panels: PanelManager failed (" + e.GetType().Name + ": " + e.Message + "), using the visual tree");
                }
            }
            else via = "snapshot";

            if (via == "snapshot")
            {
                Snap snap = Snap.Get(budget);
                partial = snap.Partial;
                var seen = new HashSet<long>();
                foreach (Snap.Node nd in snap.Nodes)
                {
                    if (nd.Type != "Panel" || !seen.Add(nd.El.Pointer.ToInt64())) continue;
                    Dictionary<string, object> rec = (Dictionary<string, object>)PanelRuntime.Describe(nd, roots);
                    if (wantTexts)
                    {
                        SI.Bindable.Panel panel = Safe(() => nd.El.TryCast<SI.Bindable.Panel>(), null);
                        if (panel != null) PanelRuntime.AddTexts(rec, panel, maxTexts, textClock, textMs, ref partial);
                    }
                    open.Add(rec);
                }
            }

            var rootList = new List<object>();
            for (int i = 0; i < roots.Count; i++)
            {
                VisualElement el = roots[i].Element;
                Rect b = el.worldBound;
                rootList.Add(new Dictionary<string, object>
                {
                    ["path"] = "P" + i,
                    ["source"] = roots[i].Source,
                    ["type"] = Ui.TypeName(el),
                    ["name"] = el.name ?? "",
                    ["isPanelRoot"] = Ui.TypeName(el) == "PanelRootElement",
                    ["visible"] = Safe(() => Ui.SelfVisible(el), false),
                    ["rect"] = new[] { Ui.Num(b.x), Ui.Num(b.y), Ui.Num(b.width), Ui.Num(b.height) },
                });
            }

            return new Dictionary<string, object>
            {
                ["panels"] = open,
                ["count"] = open.Count,
                ["roots"] = rootList,
                ["via"] = via,
                ["frame"] = Time.frameCount,
                ["partial"] = partial,
                ["text_count"] = open.Sum(o =>
                {
                    var rec = (Dictionary<string, object>)o;
                    return rec.TryGetValue("text_count", out object tc) ? (int)tc : 0;
                }),
                ["help"] = "one entry per open inner Panel (label Panel#<Name>, e.g. Panel#SquadScreen); PanelRootElement " +
                           "entries are only layers and are listed in roots; navigate {id} opens a panel by the <Name> part; " +
                           "each panel carries texts[] {path,label,text} for every SIText/label element with non-empty text",
            };
        }

        // Read-only: one panel's own subtree, reached through PanelManager's open-panel object. Every element is
        // returned with path, label, classes, rect and visible; text is added only when non-empty.
        internal static object Tree(JsonElement p, Budget budget)
        {
            string id = Tools.Str(p, "id", null);
            string path = Tools.Str(p, "path", null);
            if (string.IsNullOrWhiteSpace(id) && string.IsNullOrWhiteSpace(path))
                throw new ToolFault("bad_request", "id is required (a panel name such as Panel#PortalScreen, PortalScreen or CompetitionFixturesTool)");
            int max = Tools.Int(p, "maxNodes", 20000, 1, 50000);
            int limitMs = Tools.Int(p, "maxMs", 1500, 50, 5000);

            var pm = PanelRuntime.Manager();
            if (pm == null) throw new ToolFault("no_panel_manager", "SI.Bindable.PanelManager is not reachable; use `panels` to see the snapshot view");

            string how;
            SI.Bindable.Panel panel = PanelRuntime.FindOpenPanel(pm, id, path, out how);
            if (panel == null)
            {
                var openIds = PanelRuntime.OpenIds(pm);
                string registered = null;
                try
                {
                    var ids = new List<string>();
                    var list = pm.Panels;
                    for (int i = 0; i < list.Count && ids.Count < 300; i++)
                    {
                        string n = Safe(() => list[i]?.name, null);
                        if (!string.IsNullOrEmpty(n)) ids.Add(n);
                    }
                    registered = string.Join(", ", ids);
                }
                catch (Exception) { }
                throw new ToolFault("not_found",
                    "no open panel matches '" + (id ?? path) + "'; open=[" + string.Join(",", openIds) + "]" +
                    (string.IsNullOrEmpty(registered) ? "" : "; registered={" + registered + "}"));
            }

            string panelId = Safe(() => panel.name, null);
            if (string.IsNullOrEmpty(panelId)) panelId = Safe(() => panel.PanelID?.name, null);
            List<Ui.Root> roots = Ui.Roots();
            int rootIndex;
            string abs = Ui.PathOf(panel, roots, out rootIndex);
            string prefix = string.IsNullOrEmpty(abs) ? "Panel#" + panelId : abs;

            var clock = Stopwatch.StartNew();
            var nodes = new List<object>();
            int visibleCount = 0, textCount = 0;
            bool partial = false;

            WalkTree(panel, prefix, 0, max, clock, limitMs, nodes, ref visibleCount, ref textCount, ref partial);

            Rect b = Safe(() => panel.worldBound, default(Rect));
            return new Dictionary<string, object>
            {
                ["id"] = panelId,
                ["panelAsset"] = Safe(() => panel.PanelID?.name, null),
                ["requested"] = id ?? path,
                ["matchedBy"] = how,
                ["via"] = "panel_manager",
                ["reachedThrough"] = "SI.Bindable.Panel (the panel's own VisualElement), not the walked document",
                ["path"] = abs,
                ["prefix"] = prefix,
                ["root"] = rootIndex < 0 ? null : "P" + rootIndex,
                ["rect"] = new[] { Ui.Num(b.x), Ui.Num(b.y), Ui.Num(b.width), Ui.Num(b.height) },
                ["visible"] = Safe(() => Ui.SelfVisible(panel) && Ui.AncestorsVisible(panel), false),
                ["state"] = Safe(() => panel.CurrentState.ToString(), null),
                ["nodes"] = nodes,
                ["count"] = nodes.Count,
                ["visible_count"] = visibleCount,
                ["text_count"] = textCount,
                ["partial"] = partial,
                ["frame"] = Time.frameCount,
                ["help"] = "path is absolute (P<root>/...) when the panel is reachable from a root, otherwise Panel#<id>/... " +
                           "relative to this panel; text is present only when non-empty",
            };
        }

        internal static object Navigate(JsonElement p, Budget budget)
        {
            Actions.RequireActions();
            LoadCard.Gate("navigate");
            NavPolicy.RequireLoaded();
            if (string.Equals(Tools.Str(p, "flow", null), "exit", StringComparison.OrdinalIgnoreCase))
                return Quit.Request(p);                                   // the one allowed dialog flow

            string id = Tools.Str(p, "id", null);
            string path = Tools.Str(p, "path", null);
            string entryId = Tools.Str(p, "entry", null);
            string playerRow = Tools.Str(p, "playerRow", null);
            string option = Tools.Str(p, "option", null);
            if (!string.IsNullOrWhiteSpace(playerRow))
                return NavigatePlayerRow(playerRow.Trim(), Tools.Int(p, "timeoutMs", 12000, 1000, 60000));
            if (!string.IsNullOrWhiteSpace(entryId))
                return NavigateEntry(entryId.Trim(), option, Tools.Str(p, "expect", null),
                                     Tools.Int(p, "timeoutMs", ListTimeoutMs(), 1000, 60000));
            if (string.IsNullOrWhiteSpace(id) && string.IsNullOrWhiteSpace(path))
                throw new ToolFault("bad_request", "id, entry or path is required");
            int timeoutMs = Tools.Int(p, "timeoutMs", AllowList.DefaultTimeoutMs, 1000, 60000);

            var pm = PanelRuntime.Manager();
            List<string> before = PanelRuntime.OpenIds(pm);
            bool namedControl = !string.IsNullOrWhiteSpace(id) && AllowList.NamedControl(id);

            if (!string.IsNullOrWhiteSpace(id) && !namedControl)
            {
                string why = AllowList.PanelVerdict(id, before);
                if (why != null)
                    throw new ToolFault("not_allowed", "panel '" + id + "' refused: " + why + ". " + AllowList.Describe());
            }

            if (!string.IsNullOrWhiteSpace(path))
            {
                VisualElement el = Ui.Resolve(path);
                string why = AllowList.ElementVerdict(el, false, out string role);
                if (why != null)
                    throw new ToolFault("not_allowed", "target " + Ui.Label(el) + " refused: " + why + ". " + AllowList.Describe());
                string expect = Tools.Str(p, "expect", null);
                return NavigateClick(el, expect, id, path, role, before, timeoutMs, option);
            }

            if (pm != null && !namedControl)
            {
                try
                {
                    SI.Bindable.PanelID panelId = PanelRuntime.FindPanelId(pm, id);
                    if (panelId != null)
                    {
                        string name = Safe(() => panelId.name, id);
                        if (pm.IsOpen(panelId))
                            return new Dictionary<string, object>
                            {
                                ["navigated"] = false, ["alreadyOpen"] = true, ["via"] = "panel_manager", ["id"] = name,
                                ["allowed"] = "main-tab/sub-tab",
                            };

                        SI.Bindable.Panel opened = pm.Open(panelId, (SI.Bindable.Panel.TransitionCompleteCallback)null, id);
                        bool isOpen = Safe(() => pm.IsOpen(panelId), false);
                        var after = PanelRuntime.OpenIds(pm);
                        if (isOpen)
                        {
                            ActionLog("navigate", null, id, "ok panel_manager " + name);
                            return new Dictionary<string, object>
                            {
                                ["navigated"] = true, ["requested"] = true, ["verified"] = true, ["via"] = "panel_manager",
                                ["id"] = name, ["instance"] = opened == null ? null : Safe(() => opened.InstanceName, null),
                                ["openPanels"] = after, ["allowed"] = "main-tab/sub-tab",
                            };
                        }
                        // The panel was requested but the transition has not landed yet. Wait under the deadline.
                        return NavWait.ForPanel(name, "panel_manager", before, timeoutMs);
                    }
                }
                catch (ToolFault) { throw; }
                catch (Exception e)
                {
                    InspectorPlugin.Logger.LogWarning("[Inspector] navigate: PanelManager path failed for '" + id + "' (" + e.GetType().Name + ": " + e.Message + "), trying an allow-listed nav element");
                }
            }

            return NavigateByElement(id, before, pm, timeoutMs, option);
        }

        // 0.2.10: the player row is found and SUBMITTED in one step, by identity, on the live tree. No path is
        // stored or reused: a virtualised table re-renders between calls, which is what made the old path route
        // land on Portal or fail with not_found.
        private static object NavigatePlayerRow(string fragment, int timeoutMs)
        {
            VisualElement hit = null;
            string hitText = null;
            var seen = new HashSet<long>();
            foreach (Ui.Root root in Ui.Roots())
            {
                Walk(root.Element, 0, el =>
                {
                    if (!seen.Add(el.Pointer.ToInt64())) return true;
                    if (el.TryCast<SI.Bindable.NavigableLink>() == null) return true;
                    if (!AllowList.IsPlayerRow(el)) return true;
                    if (!Safe(() => Ui.SelfVisible(el) && Ui.AncestorsVisible(el), false)) return true;
                    string text = Safe(() => Ui.Text(el), "");
                    if (string.IsNullOrEmpty(text)) text = TextBelow(el, 2);
                    if (text.IndexOf(fragment, StringComparison.OrdinalIgnoreCase) < 0) return true;
                    hit = el; hitText = text;
                    return false;
                });
                if (hit != null) break;
            }
            if (hit == null)
                throw new ToolFault("not_found", "no visible player-row NavigableLink whose text contains '" + fragment + "'");

            var before = PanelRuntime.OpenIds(PanelRuntime.Manager());
            var link = hit.TryCast<SI.Bindable.NavigableLink>();
            if (link == null || !AllowList.IsPlayerRow(hit))
                throw new ToolFault("not_allowed", "the live row link no longer satisfies the player-row identity");
            string rowPath = Safe(() => Ui.PathOf(hit, Ui.Roots(), out _), null);
            link.Submit();

            var d = new Deferred();
            var clock = Stopwatch.StartNew();
            d.Step = () =>
            {
                var now = PanelRuntime.OpenIds(PanelRuntime.Manager());
                var added = now.Where(x => !before.Any(b => Norm(b) == Norm(x))).ToList();
                bool profile = added.Any(x => Norm(x).StartsWith("playerreport", StringComparison.Ordinal) ||
                                              Norm(x).StartsWith("nonplayer", StringComparison.Ordinal));
                if (added.Count > 0 || clock.ElapsedMilliseconds > timeoutMs)
                {
                    ActionLog("navigate", rowPath, fragment, "player-row live submit; opened=[" +
                              string.Join(",", added) + "] profile=" + profile);
                    d.Result = new Dictionary<string, object>
                    {
                        ["navigated"] = true, ["verified"] = added.Count > 0, ["via"] = "player-row-live",
                        ["handler"] = "NavigableLink.Submit", ["role"] = "player-row",
                        ["rowText"] = Panels.Safe(() => Clip(hitText), null), ["path"] = rowPath,
                        ["openPanels"] = now, ["newPanels"] = added, ["profileOpened"] = profile,
                        ["waitedMs"] = clock.ElapsedMilliseconds,
                    };
                    d.Done = true;
                }
            };
            return d;
        }

        private static string Clip(string s) =>
            string.IsNullOrEmpty(s) ? s : (s.Length <= 160 ? s : s.Substring(0, 160) + "...");

        // 0.2.9: navigate through a PROMOTED tab entry (policy allow.tabs). The entry is resolved against the live
        // tree and must still satisfy the container gate: inside its named tab bar and entry list, with its own
        // exact handler and identity. Nothing here widens the allow-list: an entry that is not in the policy is
        // refused, and the resolved element still passes ElementVerdict.
        private static object NavigateEntry(string entryId, string option, string expect, int timeoutMs)
        {
            NavPolicy.RequireLoaded();
            TabEntryPolicy entry = AllowList.TabEntryById(entryId);
            if (entry == null)
                throw new ToolFault("not_allowed", "'" + entryId + "' is not a promoted tab entry. " + AllowList.Describe());

            var hits = new List<VisualElement>();
            var seen = new HashSet<long>();
            foreach (Ui.Root root in Ui.Roots())
            {
                Walk(root.Element, 0, el =>
                {
                    if (!seen.Add(el.Pointer.ToInt64())) return true;
                    if (AllowList.TabHandlerOf(el) == null) return true;
                    if (!string.Equals(AllowList.TabHandlerOf(el), entry.Handler, StringComparison.Ordinal)) return true;
                    TabBarPolicy bar;
                    TabEntryPolicy match = AllowList.TabEntryOf(el, out bar);
                    if (match == null || !string.Equals(match.Id, entry.Id, StringComparison.Ordinal)) return true;
                    if (!Safe(() => Ui.SelfVisible(el) && Ui.AncestorsVisible(el), false)) return true;
                    hits.Add(el);
                    return hits.Count < 8;
                });
                if (hits.Count >= 8) break;
            }

            if (hits.Count == 0)
                throw new ToolFault("not_found", "promoted entry '" + entry.Id + "' (" + entry.Kind + " " +
                    entry.Handler + " inside " + entry.Container + ") is not present or not visible on the current screen");
            if (hits.Count > 1)
                throw new ToolFault("ambiguous_target", "promoted entry '" + entry.Id + "' matches " + hits.Count +
                    " live controls: " + string.Join(", ", hits.Select(x => Ui.Label(x))));

            VisualElement target = hits[0];
            var before = PanelRuntime.OpenIds(PanelRuntime.Manager());
            string why = AllowList.ElementVerdict(target, false, out string role);
            if (why != null)
                throw new ToolFault("not_allowed", "promoted entry '" + entry.Id + "' resolved to " + Ui.Label(target) +
                    " but was refused: " + why);
            string path = Safe(() => Ui.PathOf(target, Ui.Roots(), out _), null);
            string want = !string.IsNullOrWhiteSpace(expect) ? expect : entry.Text;
            if (string.IsNullOrWhiteSpace(want)) want = entry.ElementName;
            if (entry.Handler == "SIDropdown" && string.IsNullOrWhiteSpace(option)) option = entry.Text;
            object r = NavigateClick(target, want, entry.Id, path, role, before, timeoutMs, option);
            Actions.ActionLog("navigate", path, entry.Id, "ok promoted-entry " + entry.Kind + " handler=" + entry.Handler +
                " container=" + entry.Container);
            return r;
        }

        private static int ListTimeoutMs() => AllowList.DefaultTimeoutMs;

        // Last resort: one exact navigation element, but only when it passes the exact allow-list. Matching is
        // equality on the mapped element name (SquadScreen -> SquadButton) or on the literal id; no suffix,
        // class or substring search.
        private static object NavigateByElement(string id, List<string> before, SI.Bindable.PanelManager pm, int timeoutMs, string option)
        {
            string[] mapped = AllowList.ElementNamesForPanel(id);
            var wants = new HashSet<string>(mapped.Select(Norm));
            if (wants.Count == 0 && AllowList.IsAllowedElementName(id)) wants.Add(Norm(id));
            if (wants.Count == 0)
                throw new ToolFault("not_allowed", "'" + id + "' is not an exact allow-listed element name. " + AllowList.Describe());

            var hits = new List<VisualElement>();
            var seen = new HashSet<long>();
            bool partial = false;

            foreach (Ui.Root root in Ui.Roots())
            {
                Walk(root.Element, 0, el =>
                {
                    if (!seen.Add(el.Pointer.ToInt64())) return true;
                    if (!wants.Contains(Norm(el.name))) return true;
                    if (HandlerReason(el) == null) return true;
                    if (AllowList.ElementVerdict(el, false, out _) != null) return true;
                    hits.Add(el);
                    return hits.Count < 8;
                });
                if (hits.Count >= 8) break;
            }

            if (hits.Count == 1)
            {
                VisualElement el = hits[0];
                string expect = string.IsNullOrEmpty(el.name) ? id : el.name;
                AllowList.ElementVerdict(el, false, out string role);
                return NavigateClick(el, expect, id, null, role, before, timeoutMs, option);
            }

            if (hits.Count > 1)
            {
                var choices = hits.Select(el => Ui.Label(el)).ToList();
                throw new ToolFault("ambiguous_target", "'" + id + "' matches " + hits.Count + " exact allow-listed elements: " + string.Join(", ", choices) + "; pass path + expect instead");
            }

            string available = null;
            if (pm != null)
            {
                try
                {
                    var ids = new List<string>();
                    var list = pm.Panels;
                    for (int i = 0; i < list.Count && ids.Count < 200; i++)
                    {
                        string n = Safe(() => list[i]?.name, null);
                        if (!string.IsNullOrEmpty(n)) ids.Add(n);
                    }
                    available = string.Join(", ", ids);
                }
                catch (Exception) { }
            }
            throw new ToolFault("not_found",
                "no exact allow-listed open/registered panel and no exact allow-listed element [" + string.Join(", ", wants) + "] for '" + id + "'" + (partial ? " (tree scan hit the time budget; retry panels first)" : "") +
                (string.IsNullOrEmpty(available) ? "" : "; registered panel ids: " + available));
        }

        // Invokes the game's own handler (SIButton.SimulateButtonClick, NavigableLink.Submit,
        // SIDropdown.TrySetSelectedValue or NavigatableVisualElement.Submit), then lets NavWait confirm the
        // transition under the deadline. A bare pooled ClickEvent is never used.
        private static object NavigateClick(VisualElement el, string expect, string id, string path, string role,
                                            List<string> before, int timeoutMs, string option)
        {
            string label = Ui.Label(el), text = Ui.Text(el);
            if (!string.IsNullOrWhiteSpace(expect) &&
                label.IndexOf(expect, StringComparison.OrdinalIgnoreCase) < 0 && text.IndexOf(expect, StringComparison.OrdinalIgnoreCase) < 0)
                throw new ToolFault("expect_mismatch", "element is " + label + " text='" + text + "', which does not contain '" + expect + "'");
            if (!Ui.SelfVisible(el) || !Ui.AncestorsVisible(el)) throw new ToolFault("not_visible", "element is not visible");
            if (!el.enabledInHierarchy) throw new ToolFault("disabled", "element is disabled");

            if (role == "load-card")
            {
                LoadCard.Guard(el);
                string loadHandler = InvokeNavigation(el, option);
                LoadCard.MarkClicked();
                Actions.ActionLog("navigate", path, id, "ok load-card " + loadHandler + " role=load-card");
                return LoadCard.AfterClick();
            }

            string handler = InvokeNavigation(el, option);
            var after = PanelRuntime.OpenIds(PanelRuntime.Manager());

            // A dropdown selection is synchronous and usually keeps the same panel id (it swaps the content of
            // the current screen). It is not a panel-open transition, so do not wait for one.
            if (handler.StartsWith("SIDropdown.", StringComparison.Ordinal))
            {
                var auto = new List<object>();
                string refused = NewUnallowedStatic(before, after, role, auto);
                if (refused != null)
                {
                    string back = TryBack();
                    throw new ToolFault("not_allowed", "dropdown selection opened '" + refused + "'; " + back);
                }
                bool changed = !Same(before, after);
                ActionLog("navigate", path, id, "ok " + handler + " role=" + role + " option=" + option);
                return new Dictionary<string, object>
                {
                    ["navigated"] = true, ["verified"] = changed, ["via"] = "SIDropdown", ["handler"] = handler,
                    ["role"] = role, ["allowed"] = role, ["label"] = label, ["id"] = id, ["option"] = option,
                    ["openPanels"] = after, ["autoScoped"] = auto,
                    ["how"] = "SIDropdown.TrySetSelectedValue dispatched (content selection)",
                };
            }

            string target = id;
            bool targetOpen = !string.IsNullOrEmpty(target) && after.Any(x => Norm(x) == Norm(target));
            if (!Same(before, after) || targetOpen)
            {
                ActionLog("navigate", path, id, "ok " + handler + " role=" + role);
                return new Dictionary<string, object>
                {
                    ["navigated"] = true, ["verified"] = true, ["via"] = "element", ["handler"] = handler,
                    ["role"] = role, ["allowed"] = role, ["label"] = label, ["id"] = target, ["openPanels"] = after,
                    ["option"] = option,
                };
            }

            // The click was dispatched but the transition may take frames (a panel show/close transition). Wait under
            // the per-screen deadline instead of reporting success or no_change.
            return NavWait.ForElement(el, role, before, handler, target, path, timeoutMs);
        }

        // 0.2.10: a new panel is acceptable when it is allow-listed OR auto-scoped by its opener role (tab /
        // sub-tab / More). The exact deny list and the out-of-scope categories are checked inside AutoScope.
        internal static string NewUnallowedStatic(List<string> before, List<string> now, string role, List<object> auto)
        {
            foreach (string id in now)
            {
                if (before.Any(x => Norm(x) == Norm(id))) continue;
                if (AllowList.OpenedAllowed(id, role, before)) continue;
                if (AutoScope.AppliesTo(role))
                {
                    string why = AutoScope.Verdict(id, out string category);
                    if (why == null)
                    {
                        auto.Add(new Dictionary<string, object>
                        {
                            ["panel"] = id, ["opener"] = role, ["category"] = "in-scope",
                        });
                        ActionLog("auto-scope", null, id, "in scope via " + role);
                        continue;
                    }
                    return id + ": " + why;
                }
                return id + ": not on the exact allow-list and the opener role '" + role + "' cannot auto-scope";
            }
            return null;
        }

        private static bool Same(List<string> a, List<string> b)
        {
            if (a.Count != b.Count) return false;
            for (int i = 0; i < a.Count; i++) if (a[i] != b[i]) return false;
            return true;
        }

        // Does this element (or a close ancestor/descendant) carry the game's own click/navigation handler?
        internal static string HandlerReason(VisualElement el)
        {
            for (VisualElement a = el; a != null; a = a.hierarchy.parent)
            {
                if (a.TryCast<SI.Bindable.NavigableLink>() != null) return "NavigableLink";
                if (a.TryCast<SI.Bindable.SIDropdown>() != null) return "SIDropdown";
                if (a.TryCast<SI.Bindable.SIButton>() != null) return "SIButton";
                if (a.TryCast<SI.UI.NavigatableVisualElement>() != null) return "NavigatableVisualElement";
            }
            return HasHandlerBelow(el, 0) ? "handler-below" : null;
        }

        private static bool HasHandlerBelow(VisualElement el, int depth)
        {
            if (depth > 4) return false;
            int n = el.hierarchy.childCount;
            for (int i = 0; i < n; i++)
            {
                VisualElement c = el.hierarchy.ElementAt(i);
                if (c.TryCast<SI.Bindable.NavigableLink>() != null || c.TryCast<SI.Bindable.SIDropdown>() != null ||
                    c.TryCast<SI.Bindable.SIButton>() != null || c.TryCast<SI.UI.NavigatableVisualElement>() != null) return true;
                if (HasHandlerBelow(c, depth + 1)) return true;
            }
            return false;
        }

        private static void Walk(VisualElement el, int depth, Func<VisualElement, bool> visit)
        {
            if (el == null || depth > 80) return;
            if (!visit(el)) return;
            int n = el.hierarchy.childCount;
            for (int i = 0; i < n; i++) Walk(el.hierarchy.ElementAt(i), depth + 1, visit);
        }

        // Nearest handler first, then a handler inside the target's own subtree (template containers often wrap one).
        // A NavigableLink is activated with its own Submit(); a SIDropdown with its own selection method.
        internal static string InvokeNavigation(VisualElement el, string option)
        {
            for (VisualElement a = el; a != null; a = a.hierarchy.parent)
            {
                SI.Bindable.NavigableLink link = a.TryCast<SI.Bindable.NavigableLink>();
                if (link != null)
                {
                    link.Submit();
                    return "NavigableLink.Submit:" + Ui.Label(a);
                }
                SI.Bindable.SIDropdown dropdown = a.TryCast<SI.Bindable.SIDropdown>();
                if (dropdown != null)
                {
                    if (string.IsNullOrWhiteSpace(option))
                        throw new ToolFault("bad_request", "the target is a SIDropdown; pass option with the exact choice text so its own selection method is used");
                    dropdown.TrySetSelectedValue(SI.Core.TypedValue.Create(option));
                    return "SIDropdown.TrySetSelectedValue:" + option + " on " + Ui.Label(a);
                }
                SI.Bindable.SIButton button = a.TryCast<SI.Bindable.SIButton>();
                if (button != null)
                {
                    if (!button.IsInteractable()) throw new ToolFault("disabled", "FM reports the button is not interactable");
                    button.SimulateButtonClick();
                    return "SIButton.SimulateButtonClick:" + Ui.Label(a);
                }
                SI.UI.NavigatableVisualElement nav = a.TryCast<SI.UI.NavigatableVisualElement>();
                if (nav != null)
                {
                    nav.Submit();
                    return "NavigatableVisualElement.Submit:" + Ui.Label(a);
                }
            }
            return InvokeNavigationDescendant(el, 0, option) ??
                throw new ToolFault("no_handler", "no SIButton, NavigableLink, SIDropdown or NavigatableVisualElement at or under " +
                    Ui.Label(el) + "; a bare ClickEvent is never dispatched");
        }

        private static string InvokeNavigationDescendant(VisualElement el, int depth, string option)
        {
            if (depth > 4) return null;
            int n = el.hierarchy.childCount;
            for (int i = 0; i < n; i++)
            {
                VisualElement c = el.hierarchy.ElementAt(i);
                SI.Bindable.NavigableLink link = c.TryCast<SI.Bindable.NavigableLink>();
                if (link != null)
                {
                    link.Submit();
                    return "NavigableLink.Submit:" + Ui.Label(c);
                }
                SI.Bindable.SIDropdown dropdown = c.TryCast<SI.Bindable.SIDropdown>();
                if (dropdown != null)
                {
                    if (string.IsNullOrWhiteSpace(option))
                        throw new ToolFault("bad_request", "a SIDropdown is under the target; pass option with the exact choice text");
                    dropdown.TrySetSelectedValue(SI.Core.TypedValue.Create(option));
                    return "SIDropdown.TrySetSelectedValue:" + option + " on " + Ui.Label(c);
                }
                SI.Bindable.SIButton button = c.TryCast<SI.Bindable.SIButton>();
                if (button != null)
                {
                    if (!button.IsInteractable()) throw new ToolFault("disabled", "FM reports the button is not interactable");
                    button.SimulateButtonClick();
                    return "SIButton.SimulateButtonClick:" + Ui.Label(c);
                }
                SI.UI.NavigatableVisualElement nav = c.TryCast<SI.UI.NavigatableVisualElement>();
                if (nav != null)
                {
                    nav.Submit();
                    return "NavigatableVisualElement.Submit:" + Ui.Label(c);
                }
                string inner = InvokeNavigationDescendant(c, depth + 1, option);
                if (inner != null) return inner;
            }
            return null;
        }

        // ---- Back -------------------------------------------------------------------------------------------

        // The one way out of an unexpected screen/dialog. Never confirms anything.
        internal static string TryBack()
        {
            VisualElement back = null;
            foreach (Ui.Root root in Ui.Roots())
            {
                Walk(root.Element, 0, el =>
                {
                    if (AllowList.IsBack(el) && HandlerReason(el) != null && Safe(() => Ui.SelfVisible(el) && Ui.AncestorsVisible(el), false))
                    {
                        back = el;
                        return false;
                    }
                    return true;
                });
                if (back != null) break;
            }
            if (back == null) return "Back attempted: no visible Back button found";
            try
            {
                string how = InvokeNavigation(back, null);
                return "Back attempted: " + how;
            }
            catch (ToolFault f) { return "Back attempted: failed (" + f.Kind + ": " + f.Message + ")"; }
            catch (Exception e) { return "Back attempted: failed (" + e.GetType().Name + ": " + e.Message + ")"; }
        }

        internal static string TextBelow(VisualElement el, int depth)
        {
            var parts = new List<string>();
            TextBelow(el, depth, parts);
            if (parts.Count == 0) return "";
            string s = string.Join(" ", parts).Trim();
            return s.Length <= 512 ? s : s.Substring(0, 512);
        }

        private static void TextBelow(VisualElement el, int depth, List<string> parts)
        {
            if (el == null || depth < 0) return;
            string t = Safe(() => Ui.Text(el), "");
            if (!string.IsNullOrEmpty(t)) parts.Add(t);
            int n = el.hierarchy.childCount;
            for (int i = 0; i < n; i++) TextBelow(el.hierarchy.ElementAt(i), depth - 1, parts);
        }

        // ---- text capture -----------------------------------------------------------------------------------

        // Walk a panel's own subtree and return every element, adding text only when it is non-empty.
        private static void WalkTree(VisualElement el, string path, int depth, int max, Stopwatch clock, int limitMs,
                                     List<object> nodes, ref int visibleCount, ref int textCount, ref bool partial)
        {
            if (el == null || depth > 80) return;
            if (nodes.Count >= max || clock.ElapsedMilliseconds > limitMs) { partial = true; return; }
            bool visible = Safe(() => Ui.SelfVisible(el), false);
            if (visible) visibleCount++;
            Rect b = Safe(() => el.worldBound, default(Rect));
            var classes = Ui.Classes(el);
            var rec = new Dictionary<string, object>
            {
                ["path"] = path,
                ["label"] = Ui.Label(el, classes),
                ["name"] = el.name ?? "",
                ["type"] = Ui.TypeName(el),
                ["classes"] = classes,
                ["rect"] = new[] { Ui.Num(b.x), Ui.Num(b.y), Ui.Num(b.width), Ui.Num(b.height) },
                ["visible"] = visible,
                ["depth"] = depth,
            };
            string text = Safe(() => Ui.Text(el), "");
            if (!string.IsNullOrEmpty(text))
            {
                rec["text"] = text;
                textCount++;
            }
            nodes.Add(rec);
            int n = el.hierarchy.childCount;
            for (int i = 0; i < n; i++)
            {
                if (nodes.Count >= max || clock.ElapsedMilliseconds > limitMs) { partial = true; return; }
                WalkTree(el.hierarchy.ElementAt(i), path + "/" + i, depth + 1, max, clock, limitMs, nodes,
                    ref visibleCount, ref textCount, ref partial);
            }
        }

        private static void ActionLog(string tool, string path, string expect, string result) =>
            Actions.ActionLog(tool, path, expect, result);

        internal static string Norm(string s) =>
            new string((s ?? "").Where(char.IsLetterOrDigit).Select(char.ToLowerInvariant).ToArray());

        internal static T Safe<T>(Func<T> read, T fallback)
        {
            try { return read(); } catch (Exception) { return fallback; }
        }

        // Reads JSON from the pipeline of one navigate call: the view operation's fields, never the whole tree.
        internal static string Str(JsonElement p, string key, string fallback) => Tools.Str(p, key, fallback);

        // ---- deadline / Back state machine ------------------------------------------------------------------

        // A navigate that has been dispatched but not yet confirmed. One step per frame; at the deadline it clicks
        // Back and faults `timeout`. If a dialog the allow-list does not contain appears, Back is clicked and the
        // call faults `not_allowed`; a confirmation is never dispatched.
        internal sealed class NavWait
        {
            public static object ForPanel(string id, string via, List<string> before, int timeoutMs)
            {
                var d = new Deferred();
                var clock = Stopwatch.StartNew();
                var auto = new List<object>();
                d.Step = () =>
                {
                    var pm = PanelRuntime.Manager();
                    var now = PanelRuntime.OpenIds(pm);
                    string opened = NewUnallowed(before, now, "main-tab", auto);
                    if (opened != null)
                    {
                        string back = TryBack();
                        d.Fault = new ToolFault("not_allowed", "navigation opened '" + opened + "'; " + back);
                        d.Done = true; return;
                    }
                    if (now.Any(x => Norm(x) == Norm(id)))
                    {
                        d.Result = new Dictionary<string, object>
                        {
                            ["navigated"] = true, ["requested"] = true, ["verified"] = true, ["via"] = via,
                            ["id"] = id, ["openPanels"] = now, ["waitedMs"] = clock.ElapsedMilliseconds,
                            ["autoScoped"] = auto,
                        };
                        d.Done = true; return;
                    }
                    if (clock.ElapsedMilliseconds > timeoutMs)
                    {
                        string back = TryBack();
                        d.Fault = new ToolFault("timeout", "panel '" + id + "' was not open after " + timeoutMs + " ms; " + back +
                            "; openPanels=[" + string.Join(",", now) + "]");
                        d.Done = true;
                    }
                };
                return d;
            }

            public static object ForElement(VisualElement el, string role, List<string> before, string handler,
                                            string target, string path, int timeoutMs)
            {
                var d = new Deferred();
                var clock = Stopwatch.StartNew();
                var auto = new List<object>();
                d.Step = () =>
                {
                    var pm = PanelRuntime.Manager();
                    var now = PanelRuntime.OpenIds(pm);
                    string opened = NewUnallowed(before, now, role, auto);
                    if (opened != null)
                    {
                        string back = TryBack();
                        d.Fault = new ToolFault("not_allowed", "navigation opened '" + opened + "'; " + back);
                        d.Done = true; return;
                    }
                    bool changed = !Same(before, now);
                    bool targetOpen = !string.IsNullOrEmpty(target) && now.Any(x => Norm(x) == Norm(target));
                    bool active = ElementActive(el);
                    if (changed || targetOpen || active)
                    {
                        ActionLog("navigate", path, target, "ok " + handler + " role=" + role + " waited=" + clock.ElapsedMilliseconds + "ms");
                        d.Result = new Dictionary<string, object>
                        {
                            ["navigated"] = true, ["verified"] = true, ["via"] = "element", ["handler"] = handler,
                            ["role"] = role, ["allowed"] = role, ["id"] = target, ["openPanels"] = now,
                            ["waitedMs"] = clock.ElapsedMilliseconds, ["autoScoped"] = auto,
                            ["how"] = active && !changed ? "target became active (same panel)" : "open-panel set changed",
                        };
                        d.Done = true; return;
                    }
                    if (clock.ElapsedMilliseconds > timeoutMs)
                    {
                        string back = TryBack();
                        d.Fault = new ToolFault("timeout", "no observable change within " + timeoutMs + " ms after " + handler +
                            "; " + back + "; openPanels=[" + string.Join(",", now) + "]");
                        d.Done = true;
                    }
                };
                return d;
            }

            private static bool ElementActive(VisualElement el)
            {
                // The clicked control usually gains an active/selected class while the panel id stays the same
                // (sub-tabs). This is a cheap read of the held element, not a tree walk.
                if (el == null) return false;
                foreach (string c in Ui.Classes(el))
                {
                    string n = Norm(c);
                    if (n.Contains("active") || n.Contains("selected") || n.Contains("current")) return true;
                }
                return false;
            }

            private static string NewUnallowed(List<string> before, List<string> now, string role, List<object> auto) =>
                NewUnallowedStatic(before, now, role, auto);
        }
    }

    // Thin, defensive access to the game's own panel and panel-id objects. Every read is guarded: a missing or
    // not-yet-initialised manager is a normal offline state, never a fault inside `panels`.
    internal static class PanelRuntime
    {
        internal static SI.Bindable.PanelManager Manager()
        {
            try { return SI.Core.ManualSingleton<SI.Bindable.PanelManager>.Instance; }
            catch (Exception) { return null; }
        }

        internal static List<string> OpenIds(SI.Bindable.PanelManager pm)
        {
            var ids = new List<string>();
            if (pm == null) return ids;
            try
            {
                var panels = new Il2CppSystem.Collections.Generic.List<SI.Bindable.Panel>();
                pm.GetAllOpenPanels(panels);
                for (int i = 0; i < panels.Count; i++)
                {
                    SI.Bindable.Panel panel = panels[i];
                    if (panel == null) continue;
                    string n = panel.name;
                    if (string.IsNullOrEmpty(n)) n = Panels.Safe(() => panel.PanelID?.name, null);
                    if (!string.IsNullOrEmpty(n) && !ids.Contains(n)) ids.Add(n);
                }
            }
            catch (Exception) { }
            return ids;
        }

        internal static SI.Bindable.PanelID FindPanelId(SI.Bindable.PanelManager pm, string id)
        {
            string want = Panels.Norm(id);
            var list = pm.Panels;
            for (int i = 0; i < list.Count; i++)
            {
                SI.Bindable.PanelID pid = list[i];
                if (pid == null) continue;
                string name = Panels.Safe(() => pid.name, null);
                string text = Panels.Safe(() => pid.ToString(), null);
                uint num = Panels.Safe(() => pid.ID, 0u);
                if (Panels.Norm(name) == want || Panels.Norm(text) == want || num.ToString(CultureInfo.InvariantCulture) == id) return pid;
            }
            return null;
        }

        // panel_tree resolution: only open panels, via PanelManager's own object. `id` may be Panel#Name, Name, the
        // PanelID asset name or (with `path`) an absolute path to a panel element.
        internal static SI.Bindable.Panel FindOpenPanel(SI.Bindable.PanelManager pm, string id, string path, out string how)
        {
            how = null;
            if (!string.IsNullOrEmpty(path))
            {
                VisualElement el = Ui.Resolve(path);
                for (VisualElement a = el; a != null; a = a.hierarchy.parent)
                {
                    SI.Bindable.Panel p = Panels.Safe(() => a.TryCast<SI.Bindable.Panel>(), null);
                    if (p != null) { how = "path"; return p; }
                }
            }

            string want = Panels.Norm(id);
            if (want.StartsWith("panel", StringComparison.Ordinal)) want = want.Substring(5);
            if (want.Length == 0) return null;

            var panels = new Il2CppSystem.Collections.Generic.List<SI.Bindable.Panel>();
            try { pm.GetAllOpenPanels(panels); } catch (Exception) { return null; }
            for (int i = 0; i < panels.Count; i++)
            {
                SI.Bindable.Panel p = panels[i];
                if (p == null) continue;
                string name = Panels.Norm(Panels.Safe(() => p.name, null));
                string asset = Panels.Norm(Panels.Safe(() => p.PanelID?.name, null));
                string instance = Panels.Norm(Panels.Safe(() => p.InstanceName, null));
                if (name == want || asset == want || instance == want)
                {
                    how = name == want ? "open-panel name" : asset == want ? "open-panel PanelID asset" : "open-panel instance";
                    return p;
                }
            }

            // PanelManager's own lookup, for a registered PanelID that is open under a different component name.
            SI.Bindable.PanelID pid = FindPanelId(pm, id);
            if (pid != null)
            {
                SI.Bindable.Panel open = null;
                try
                {
                    if (pm.TryGetOpenPanel(pid, out open) && open != null)
                    {
                        how = "PanelManager.TryGetOpenPanel";
                        return open;
                    }
                }
                catch (Exception) { }
            }
            return null;
        }

        internal static object Describe(SI.Bindable.Panel p, List<Ui.Root> roots, int? rootFromPath = null, string pathFromSnapshot = null, Snap.Node node = null)
        {
            // The sweep indexes the Panel component name (Panel#SquadScreen -> SquadScreen), exactly as the
            // game names it live; the PanelID asset name is kept separately as panelAsset.
            string id = p.name;
            string asset = Panels.Safe(() => p.PanelID?.name, null);
            if (string.IsNullOrEmpty(id)) id = asset;
            uint pid = Panels.Safe(() => p.PanelID.ID, 0u);
            uint identifier = Panels.Safe(() => p.Identifier, 0u);
            string instance = Panels.Safe(() => p.InstanceName, null);
            string state = Panels.Safe(() => p.CurrentState.ToString(), null);
            string path = pathFromSnapshot;
            int root = rootFromPath ?? -1;
            if (path == null)
            {
                path = Ui.PathOf(p, roots, out root);
            }
            Rect b = Panels.Safe(() => p.worldBound, default(Rect));
            bool self = Panels.Safe(() => Ui.SelfVisible(p), false);
            bool inherited = Panels.Safe(() => Ui.AncestorsVisible(p), false);
            string parentId = null;
            try
            {
                for (VisualElement a = p.hierarchy.parent; a != null; a = a.hierarchy.parent)
                {
                    SI.Bindable.Panel parent = a.TryCast<SI.Bindable.Panel>();
                    if (parent != null)
                    {
                        parentId = Panels.Safe(() => parent.PanelID?.name, null) ?? parent.name;
                        break;
                    }
                }
            }
            catch (Exception) { }

            string rootName = root >= 0 && root < roots.Count ? roots[root].Element.name : null;
            return new Dictionary<string, object>
            {
                ["id"] = id,
                ["label"] = "Panel#" + id,
                ["panelAsset"] = asset,
                ["panelId"] = pid,
                ["identifier"] = identifier,
                ["instance"] = instance,
                ["state"] = state,
                ["path"] = path,
                ["root"] = root < 0 ? null : "P" + root,
                ["rootName"] = rootName,
                ["rootSource"] = root >= 0 && root < roots.Count ? roots[root].Source : null,
                ["visible"] = self && inherited,
                ["selfVisible"] = self,
                ["rect"] = new[] { Ui.Num(b.x), Ui.Num(b.y), Ui.Num(b.width), Ui.Num(b.height) },
                ["parentPanel"] = parentId,
                ["topLevel"] = parentId == null,
                ["classes"] = Ui.Classes(p),
            };
        }

        // 0.2.4-scan-nav: text capture for `panels`. Every SIText/label element with non-empty resolved text gets an
        // entry {path,label,text}; a panel that is not reachable from a root uses Panel#<id> as the path prefix.
        internal static void AddTexts(Dictionary<string, object> rec, SI.Bindable.Panel panel, int maxTexts,
                                      Stopwatch clock, int limitMs, ref bool partial)
        {
            var texts = new List<object>();
            string prefix = (string)rec["path"];
            if (string.IsNullOrEmpty(prefix)) prefix = "Panel#" + (string)rec["id"];
            if (maxTexts > 0)
            {
                WalkTexts(panel, prefix, 0, maxTexts, clock, limitMs, texts, ref partial);
            }
            rec["texts"] = texts;
            rec["text_count"] = texts.Count;
        }

        private static void WalkTexts(VisualElement el, string path, int depth, int max, Stopwatch clock, int limitMs,
                                      List<object> texts, ref bool partial)
        {
            if (el == null || depth > 80) return;
            if (texts.Count >= max || clock.ElapsedMilliseconds > limitMs) { partial = true; return; }
            string text = Panels.Safe(() => Ui.Text(el), "");
            if (!string.IsNullOrEmpty(text))
            {
                texts.Add(new Dictionary<string, object>
                {
                    ["path"] = path,
                    ["label"] = Panels.Safe(() => Ui.Label(el), null),
                    ["text"] = text,
                });
            }
            int n = el.hierarchy.childCount;
            for (int i = 0; i < n; i++)
                WalkTexts(el.hierarchy.ElementAt(i), path + "/" + i, depth + 1, max, clock, limitMs, texts, ref partial);
        }

        internal static object Describe(Snap.Node nd, List<Ui.Root> roots)
        {
            int root = -1;
            string path = nd.Path;
            if (path.StartsWith("P", StringComparison.Ordinal))
            {
                int slash = path.IndexOf('/');
                int.TryParse(slash < 0 ? path.Substring(1) : path.Substring(1, slash - 1), out root);
            }
            SI.Bindable.Panel panel = Panels.Safe(() => nd.El.TryCast<SI.Bindable.Panel>(), null);
            if (panel != null) return Describe(panel, roots, root, path, nd);
            return new Dictionary<string, object>
            {
                ["id"] = nd.Name,
                ["path"] = path,
                ["root"] = root < 0 ? null : "P" + root,
                ["rootSource"] = root >= 0 && root < roots.Count ? roots[root].Source : null,
                ["visible"] = nd.Visible,
                ["rect"] = new[] { Ui.Num(nd.X), Ui.Num(nd.Y), Ui.Num(nd.W), Ui.Num(nd.H) },
                ["classes"] = nd.Classes,
            };
        }
    }
}
