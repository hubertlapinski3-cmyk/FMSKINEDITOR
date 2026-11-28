using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Text.Json;
using System.Text.RegularExpressions;
using Il2CppInterop.Runtime;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UIElements;
using UObject = UnityEngine.Object;

namespace Crimson.Inspector
{
    // ALL1: live display metrics, Information Display runtime switcher, read-only link/id probe, and match pause.
    internal static class Display
    {
        private static readonly Regex LinkRx = new Regex("<link=\"([^\"]*)\">(.*?)</link>", RegexOptions.IgnoreCase | RegexOptions.Singleline);
        private static readonly Regex TagRx = new Regex("<[^>]*>");

        internal static object GetDisplay(JsonElement p)
        {
            return SnapshotDisplay();
        }

        internal static Dictionary<string, object> SnapshotDisplay()
        {
            var d = new Dictionary<string, object>
            {
                ["screenWidth"] = Screen.width,
                ["screenHeight"] = Screen.height,
                ["fullScreen"] = Screen.fullScreen,
                ["fullScreenMode"] = Screen.fullScreenMode.ToString(),
                ["scene"] = SceneManager.GetActiveScene().name,
            };

            var panels = UIElementsRuntimeUtility.GetSortedPlayerPanels();
            float panelScale = 1f;
            if (panels != null && panels.Count > 0)
                panelScale = Panels.Safe(() => panels[panels.Count - 1].scaledPixelsPerPoint, 1f);
            d["panelScale"] = panelScale;

            FM.UI.FMDocumentManager dm = FindDocumentManager();
            if (dm != null)
            {
                float mainScale = Panels.Safe(() => dm.MainPanelSettings != null ? dm.MainPanelSettings.scale : -1f, -1f);
                var refRes = Panels.Safe(() => dm.m_lastReferenceResolution, default(Vector2Int));
                float desired = Panels.Safe(() => dm.DesiredScreenScaling.Value, -1f);
                float lastMatch = Panels.Safe(() => dm.m_lastMatch, -1f);
                d["documentManager"] = new Dictionary<string, object>
                {
                    ["found"] = true,
                    ["mainPanelScale"] = mainScale,
                    ["lastReferenceResolution"] = new[] { refRes.x, refRes.y },
                    ["desiredScreenScaling"] = desired,
                    ["lastMatch"] = lastMatch,
                };
            }
            else
            {
                d["documentManager"] = new Dictionary<string, object> { ["found"] = false };
            }

            FM.UI.AdaptiveLayoutsDataHandler al = Panels.Safe(() => FM.UI.AdaptiveLayoutsDataHandler.Instance, null);
            if (al != null)
            {
                int idx = Panels.Safe(() => al.SelectedScalingLevel.Value, -1);
                int matchIdx = Panels.Safe(() => al.SelectedScalingLevelMatch.Value, -1);
                float cap = Panels.Safe(() => al.CurrentScaleCap, -1f);
                bool useMatch = Panels.Safe(() => al.UseMatchScaleSetting, false);
                bool medAvail = Panels.Safe(() => al.MediumOptionAvailable.Value, false);
                bool smallAvail = Panels.Safe(() => al.SmallOptionAvailable.Value, false);
                d["adaptiveLayouts"] = new Dictionary<string, object>
                {
                    ["found"] = true,
                    ["selectedScalingLevel"] = idx,
                    ["selectedScalingLevelName"] = IndexName(idx),
                    ["selectedScalingLevelMatch"] = matchIdx,
                    ["selectedScalingLevelMatchName"] = IndexName(matchIdx),
                    ["useMatchScaleSetting"] = useMatch,
                    ["currentScaleCap"] = cap,
                    ["mediumOptionAvailable"] = medAvail,
                    ["smallOptionAvailable"] = smallAvail,
                };
            }
            else
            {
                d["adaptiveLayouts"] = new Dictionary<string, object> { ["found"] = false };
            }

            SI.Bindable.GridLayoutManager gm = Panels.Safe(() => SI.Bindable.GridLayoutManager.Instance, null);
            if (gm != null)
            {
                string bp = Panels.Safe(() => gm.ActiveBreakpoint.ToString(), null);
                var data = Panels.Safe(() => gm.ActiveBreakpointData, null);
                d["gridLayout"] = new Dictionary<string, object>
                {
                    ["found"] = true,
                    ["activeBreakpoint"] = bp,
                    ["dataBreakpoint"] = data == null ? null : Panels.Safe(() => data.breakpoint.ToString(), null),
                    ["referenceWidth"] = data == null ? -1 : Panels.Safe(() => data.referenceWidth, -1),
                    ["referenceHeight"] = data == null ? -1 : Panels.Safe(() => data.referenceHeight, -1),
                    ["usesScalingSettings"] = data != null && Panels.Safe(() => data.usesScalingSettings, false),
                    ["fullscreenGridSize"] = data == null ? null : Panels.Safe(() => new[] { data.FullscreenGridSize.x, data.FullscreenGridSize.y }, null),
                };
            }
            else
            {
                d["gridLayout"] = new Dictionary<string, object> { ["found"] = false };
            }

            return d;
        }

        private static string IndexName(int idx)
        {
            if (idx == 0) return "Large";
            if (idx == 1) return "Medium";
            if (idx == 2) return "Small";
            return idx.ToString(CultureInfo.InvariantCulture);
        }

        private static bool TryParseInfoDisplayLevel(JsonElement p, out string canonical, out int index)
        {
            canonical = null;
            index = -1;
            string raw = Tools.Str(p, "level", null) ?? Tools.Str(p, "setting", null) ?? Tools.Str(p, "value", null);
            if (string.IsNullOrWhiteSpace(raw)) return false;
            string trimmed = raw.Trim();
            if (string.Equals(trimmed, "Large", StringComparison.OrdinalIgnoreCase)) { canonical = "Large"; index = 0; return true; }
            if (string.Equals(trimmed, "Medium", StringComparison.OrdinalIgnoreCase)) { canonical = "Medium"; index = 1; return true; }
            if (string.Equals(trimmed, "Small", StringComparison.OrdinalIgnoreCase)) { canonical = "Small"; index = 2; return true; }
            return false;
        }

        internal static object SetInfoDisplay(JsonElement p)
        {
            Actions.RequireActions();
            if (!TryParseInfoDisplayLevel(p, out string targetName, out int targetIndex))
                throw new ToolFault("bad_request", "set-info-display accepts Small, Medium, or Large only");

            FM.UI.AdaptiveLayoutsDataHandler al = Panels.Safe(() => FM.UI.AdaptiveLayoutsDataHandler.Instance, null);
            if (al == null)
                throw new ToolFault("adaptive_layouts_missing", "FM.UI.AdaptiveLayoutsDataHandler.Instance is null");

            var before = SnapshotDisplay();
            try
            {
                var s = al.SelectedScalingLevel;
                s.m_value = targetIndex;
                al.SelectedScalingLevel = s;
                s.Notify();

                var sm = al.SelectedScalingLevelMatch;
                sm.m_value = targetIndex;
                al.SelectedScalingLevelMatch = sm;
                sm.Notify();

                // Persist to SaveSettings so RestoreStateFromSavedSettings inside OnBreakpointChanged keeps it across panels.
                al.SaveStateToSettings();
                al.UpdateScreenScaling();

                FM.UI.FMDocumentManager dm = FindDocumentManager();
                if (dm != null)
                {
                    dm.RefreshScreenScaling();
                    dm.RecalculateScreenScaling();
                }
            }
            catch (Exception ex)
            {
                throw new ToolFault("set_info_display_error", ex.GetType().Name + ": " + ex.Message);
            }

            var d = new Deferred();
            var clock = Stopwatch.StartNew();
            d.Step = () =>
            {
                if (clock.ElapsedMilliseconds < 400) return;
                d.Result = new Dictionary<string, object>
                {
                    ["requested"] = targetName,
                    ["targetIndex"] = targetIndex,
                    ["waitedMs"] = clock.ElapsedMilliseconds,
                    ["before"] = before,
                    ["after"] = SnapshotDisplay(),
                };
                d.Done = true;
            };
            return d;
        }

        // Read-only enumeration of clickable rich-text links & panel/grid metadata across open panels (no UI writes).
        internal static object ReadIds(JsonElement p)
        {
            SI.Bindable.PanelManager pm = PanelRuntime.Manager();
            if (pm == null) throw new ToolFault("no_panel_manager", "SI.Bindable.PanelManager is not reachable");
            string filter = Tools.Str(p, "panel", null);
            int maxLinks = Tools.Int(p, "maxLinks", 200, 1, 1000);
            var links = new List<object>();
            var openIds = PanelRuntime.OpenIds(pm);
            var panels = new Il2CppSystem.Collections.Generic.List<SI.Bindable.Panel>();
            pm.GetAllOpenPanels(panels);
            for (int i = 0; i < panels.Count && links.Count < maxLinks; i++)
            {
                SI.Bindable.Panel panel = panels[i];
                if (panel == null) continue;
                string pidName = Panels.Safe(() => panel.PanelID?.name, null) ?? Panels.Safe(() => panel.name, null) ?? "(unnamed)";
                if (!string.IsNullOrWhiteSpace(filter) && !string.Equals(Panels.Norm(filter), Panels.Norm(pidName), StringComparison.Ordinal))
                    continue;
                CollectLinks(panel, pidName, "", links, 0, maxLinks);
            }
            var cur = OpenSubtab.CurrentIds(p);
            return new Dictionary<string, object>
            {
                ["currentIds"] = cur,
                ["openPanels"] = openIds,
                ["links"] = links,
                ["linkCount"] = links.Count,
            };
        }

        private static void CollectLinks(VisualElement el, string panelName, string path, List<object> outList, int depth, int maxLinks)
        {
            if (el == null || depth > 60 || outList.Count >= maxLinks) return;
            SI.Bindable.SIText sit = Panels.Safe(() => el.TryCast<SI.Bindable.SIText>(), null);
            if (sit != null && Ui.SelfVisible(el))
            {
                var edList = Panels.Safe(() => sit.EmbeddedData, null);
                var serializedRecords = SerializeEmbeddedRecords(edList);
                string raw = Panels.Safe(() => Ui.Text(el), "") ?? "";
                if (raw.IndexOf("<link=", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    var m = LinkRx.Matches(raw);
                    for (int k = 0; k < m.Count && outList.Count < maxLinks; k++)
                    {
                        string linkId = m[k].Groups[1].Value;
                        string inner = TagRx.Replace(m[k].Groups[2].Value, "").Trim();
                        if (!string.IsNullOrEmpty(inner))
                        {
                            bool hasInt = int.TryParse(linkId, NumberStyles.Integer, CultureInfo.InvariantCulture, out int lid);
                            object matchedRec = null;
                            if (serializedRecords != null && hasInt && lid >= 0 && lid < serializedRecords.Count)
                                matchedRec = serializedRecords[lid];
                            var entry = new Dictionary<string, object>
                            {
                                ["panel"] = panelName,
                                ["element"] = el.name,
                                ["path"] = path,
                                ["linkId"] = hasInt ? (object)lid : linkId,
                                ["text"] = inner,
                            };
                            if (matchedRec != null)
                                entry["embeddedData"] = matchedRec;
                            else if (serializedRecords != null && serializedRecords.Count > 0)
                                entry["allEmbeddedData"] = serializedRecords;
                            outList.Add(entry);
                        }
                    }
                }
                else if (serializedRecords != null && serializedRecords.Count > 0 && outList.Count < maxLinks)
                {
                    outList.Add(new Dictionary<string, object>
                    {
                        ["panel"] = panelName,
                        ["element"] = el.name,
                        ["path"] = path,
                        ["linkId"] = null,
                        ["text"] = TagRx.Replace(raw, "").Trim(),
                        ["allEmbeddedData"] = serializedRecords,
                    });
                }
            }
            int count = Panels.Safe(() => el.hierarchy.childCount, 0);
            for (int i = 0; i < count && outList.Count < maxLinks; i++)
            {
                string childPath = string.IsNullOrEmpty(path) ? i.ToString(CultureInfo.InvariantCulture) : path + "/" + i.ToString(CultureInfo.InvariantCulture);
                CollectLinks(el.hierarchy.ElementAt(i), panelName, childPath, outList, depth + 1, maxLinks);
            }
        }

        private static List<Dictionary<string, object>> SerializeEmbeddedRecords(Il2CppSystem.Collections.Generic.List<SI.Core.Record> records)
        {
            if (records == null) return null;
            int cnt = Panels.Safe(() => records.Count, 0);
            if (cnt <= 0) return null;
            var res = new List<Dictionary<string, object>>();
            for (int r = 0; r < cnt; r++)
            {
                SI.Core.Record rec = Panels.Safe(() => records[r], null);
                if (rec == null)
                {
                    res.Add(null);
                    continue;
                }
                uint dtype = Panels.Safe(() => FM.UI.EmbeddedDataHandler.GetDataTypeFromRecord(rec), 0u);
                var fields = new Dictionary<string, string>();
                try
                {
                    var en = rec.GetEnumerator();
                    while (en.MoveNext())
                    {
                        var kv = en.Current;
                        string keyStr = kv.Key.ToString(CultureInfo.InvariantCulture);
                        string valStr = Panels.Safe(() => kv.Value != null ? (kv.Value.AsString() ?? "") : "", "");
                        fields[keyStr] = valStr;
                    }
                }
                catch (Exception) { }
                res.Add(new Dictionary<string, object>
                {
                    ["dataType"] = dtype,
                    ["fields"] = fields,
                });
            }
            return res;
        }

        private static readonly HashSet<string> SafeEntityRefs = new HashSet<string>(StringComparer.Ordinal)
        {
            "FM.UI.PersonReference",
            "FM.UI.CompReference",
            "FM.UI.NationReference",
            "FM.UI.TeamReference",
            "FM.UI.ClubReference",
        };

        // ALL1: invokes ONE visible SIText <link> whose EmbeddedData is a read-only entity reference (Person/Comp/Nation/Team/Club).
        internal static object InvokeEntityLink(JsonElement p)
        {
            Actions.RequireActions();
            string panelName = Tools.Str(p, "panel", null);
            string text = Tools.Str(p, "text", null);
            string refFilter = Tools.Str(p, "referenceType", null);
            if (string.IsNullOrWhiteSpace(panelName) || string.IsNullOrWhiteSpace(text))
                throw new ToolFault("bad_request", "panel and text are required");

            SI.Bindable.PanelManager pm = PanelRuntime.Manager();
            if (pm == null) throw new ToolFault("no_panel_manager", "SI.Bindable.PanelManager is not reachable");
            var panels = new Il2CppSystem.Collections.Generic.List<SI.Bindable.Panel>();
            pm.GetAllOpenPanels(panels);
            SI.Bindable.Panel targetPanel = null;
            for (int i = 0; i < panels.Count; i++)
            {
                var pan = panels[i];
                if (pan == null) continue;
                string pn = Panels.Safe(() => pan.PanelID?.name, null) ?? Panels.Safe(() => pan.name, null) ?? "";
                if (string.Equals(Panels.Norm(pn), Panels.Norm(panelName), StringComparison.Ordinal))
                {
                    targetPanel = pan;
                    break;
                }
            }
            if (targetPanel == null)
                throw new ToolFault("entity_link_panel_missing", "panel not open: " + panelName);

            SI.Bindable.SIText hitText = null;
            int hitLinkId = -1;
            string hitRefType = null;
            FindEntityLink(targetPanel, text.Trim(), refFilter, ref hitText, ref hitLinkId, ref hitRefType, 0);
            if (hitText == null || hitLinkId < 0)
                throw new ToolFault("entity_link_not_found", "no safe entity link matching text='" + text + "' on panel " + panelName);

            bool hasActions = Panels.Safe(() => hitText.LinkHasActions(hitLinkId), false);
            if (!hasActions)
                throw new ToolFault("entity_link_no_actions", "LinkHasActions returned false for linkId=" + hitLinkId);

            hitText.InvokeLink(hitLinkId);
            var d = new Deferred();
            var clock = Stopwatch.StartNew();
            d.Step = () =>
            {
                if (clock.ElapsedMilliseconds < 1200) return;
                d.Result = new Dictionary<string, object>
                {
                    ["panel"] = panelName,
                    ["text"] = text,
                    ["linkId"] = hitLinkId,
                    ["referenceType"] = hitRefType,
                    ["currentIds"] = OpenSubtab.CurrentIds(default),
                    ["openPanels"] = PanelRuntime.OpenIds(pm),
                    ["waitedMs"] = clock.ElapsedMilliseconds,
                };
                d.Done = true;
            };
            return d;
        }

        private static void FindEntityLink(
            VisualElement el,
            string wantText,
            string refFilter,
            ref SI.Bindable.SIText hitText,
            ref int hitLinkId,
            ref string hitRefType,
            int depth)
        {
            if (el == null || depth > 60 || hitText != null) return;
            SI.Bindable.SIText sit = Panels.Safe(() => el.TryCast<SI.Bindable.SIText>(), null);
            if (sit != null && Ui.SelfVisible(el))
            {
                string raw = Panels.Safe(() => Ui.Text(el), "") ?? "";
                if (raw.IndexOf("<link=", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    var edList = Panels.Safe(() => sit.EmbeddedData, null);
                    var recs = SerializeEmbeddedRecords(edList);
                    var m = LinkRx.Matches(raw);
                    for (int k = 0; k < m.Count; k++)
                    {
                        if (!int.TryParse(m[k].Groups[1].Value, NumberStyles.Integer, CultureInfo.InvariantCulture, out int lid))
                            continue;
                        string inner = TagRx.Replace(m[k].Groups[2].Value, "").Trim();
                        if (!string.Equals(inner, wantText, StringComparison.OrdinalIgnoreCase))
                            continue;
                        string rtype = null;
                        if (recs != null && lid >= 0 && lid < recs.Count && recs[lid] != null)
                        {
                            var fields = recs[lid]["fields"] as Dictionary<string, string>;
                            if (fields != null && fields.TryGetValue("825307424", out string rt))
                                rtype = rt;
                        }
                        if (string.IsNullOrEmpty(rtype) || !SafeEntityRefs.Contains(rtype))
                            continue;
                        if (!string.IsNullOrEmpty(refFilter) && !string.Equals(rtype, refFilter, StringComparison.OrdinalIgnoreCase))
                            continue;
                        hitText = sit;
                        hitLinkId = lid;
                        hitRefType = rtype;
                        return;
                    }
                }
            }
            int count = Panels.Safe(() => el.hierarchy.childCount, 0);
            for (int i = 0; i < count && hitText == null; i++)
                FindEntityLink(el.hierarchy.ElementAt(i), wantText, refFilter, ref hitText, ref hitLinkId, ref hitRefType, depth + 1);
        }

        internal static object MatchPause(JsonElement p)
        {
            Actions.RequireActions();
            string scene = SceneManager.GetActiveScene().name;
            FM.Match.MatchPlaybackController mpc = FindFirst<FM.Match.MatchPlaybackController>();
            FM.Match.FMMatchUIComponent ui = FindFirst<FM.Match.FMMatchUIComponent>();
            if (mpc == null && ui == null)
            {
                return new Dictionary<string, object>
                {
                    ["found"] = false,
                    ["scene"] = scene,
                    ["reason"] = "no MatchPlaybackController or FMMatchUIComponent active",
                };
            }
            bool beforePlaying = mpc != null && Panels.Safe(() => mpc.Playing.Value, false);
            bool beforePaused = mpc != null && Panels.Safe(() => mpc.IsPausedLocally, false);
            bool toggled = false;
            try
            {
                if (ui != null && (beforePlaying || !beforePaused))
                {
                    ui.TogglePlayPause(false, false);
                    toggled = true;
                }
                else if (mpc != null)
                {
                    mpc.IsPausedLocally = true;
                }
            }
            catch (Exception ex)
            {
                throw new ToolFault("match_pause_error", ex.GetType().Name + ": " + ex.Message);
            }

            var d = new Deferred();
            var clock = Stopwatch.StartNew();
            d.Step = () =>
            {
                if (clock.ElapsedMilliseconds < 300) return;
                bool afterPlaying = mpc != null && Panels.Safe(() => mpc.Playing.Value, false);
                bool afterPaused = mpc != null && Panels.Safe(() => mpc.IsPausedLocally, false);
                d.Result = new Dictionary<string, object>
                {
                    ["found"] = true,
                    ["scene"] = scene,
                    ["toggled"] = toggled,
                    ["playingBefore"] = beforePlaying,
                    ["pausedLocallyBefore"] = beforePaused,
                    ["playingAfter"] = afterPlaying,
                    ["pausedLocallyAfter"] = afterPaused,
                    ["waitedMs"] = clock.ElapsedMilliseconds,
                };
                d.Done = true;
            };
            return d;
        }

        private static readonly string[] SafeAdvanceTexts =
        {
            "review team selection",
            "go to match",
            "play match",
            "kick off",
            "start match",
            "enter match",
            "submit team",
            "submit",
            "continue",
            "skip team talk",
            "end team talk",
            "skip",
            "next",
            "confirm",
            "proceed",
            "yes",
            "ok",
        };

        private static readonly string[] BlockedButtonTokens =
        {
            "save", "quit", "exit", "resign", "retire", "delete", "workshop", "online", "preferences", "holiday"
        };

        // ALL1 S2: find and click the Continue / non-saving match-entry SIButton, refusing any Save/Quit/Online control.
        internal static object MatchContinue(JsonElement p)
        {
            Actions.RequireActions();
            SI.Bindable.PanelManager pm = PanelRuntime.Manager();
            if (pm == null) throw new ToolFault("no_panel_manager", "SI.Bindable.PanelManager is not reachable");

            var panels = new Il2CppSystem.Collections.Generic.List<SI.Bindable.Panel>();
            pm.GetAllOpenPanels(panels);

            var candidates = new List<Tuple<int, string, string, SI.Bindable.SIButton>>();
            var visibleSummary = new List<Dictionary<string, object>>();

            for (int i = panels.Count - 1; i >= 0; i--)
            {
                var pan = panels[i];
                if (pan == null) continue;
                string panName = Panels.Safe(() => pan.PanelID?.name, null) ?? Panels.Safe(() => pan.name, null) ?? "";
                CollectButtons(pan, panName, candidates, visibleSummary, 0);
            }

            if (candidates.Count == 0)
            {
                return new Dictionary<string, object>
                {
                    ["clicked"] = false,
                    ["reason"] = "no_safe_advance_button",
                    ["visibleButtons"] = visibleSummary,
                };
            }

            candidates.Sort((a, b) => a.Item1.CompareTo(b.Item1));
            var best = candidates[0];
            best.Item4.SimulateButtonClick();
            return new Dictionary<string, object>
            {
                ["clicked"] = true,
                ["priority"] = best.Item1,
                ["panel"] = best.Item2,
                ["label"] = best.Item3,
                ["visibleButtons"] = visibleSummary,
            };
        }

        private static void CollectButtons(
            VisualElement el,
            string panelName,
            List<Tuple<int, string, string, SI.Bindable.SIButton>> candidates,
            List<Dictionary<string, object>> visibleSummary,
            int depth)
        {
            if (el == null || depth > 60) return;
            if (!Ui.SelfVisible(el)) return;

            var btn = Panels.Safe(() => el.TryCast<SI.Bindable.SIButton>(), null);
            if (btn != null && Panels.Safe(() => el.enabledInHierarchy, false) && Panels.Safe(() => btn.IsInteractable(), false))
            {
                string ename = el.name ?? "";
                string txt = GatherText(el).Trim();
                string combined = (ename + " " + txt).ToLowerInvariant();
                bool blocked = false;
                for (int b = 0; b < BlockedButtonTokens.Length; b++)
                {
                    if (combined.Contains(BlockedButtonTokens[b])) { blocked = true; break; }
                }

                if (visibleSummary.Count < 40 && (!string.IsNullOrEmpty(txt) || ename.IndexOf("Continue", StringComparison.OrdinalIgnoreCase) >= 0))
                {
                    visibleSummary.Add(new Dictionary<string, object>
                    {
                        ["panel"] = panelName,
                        ["name"] = ename,
                        ["text"] = txt,
                        ["blocked"] = blocked,
                    });
                }

                if (!blocked)
                {
                    int prio = int.MaxValue;
                    if (string.Equals(ename, "ContinueButton", StringComparison.OrdinalIgnoreCase) ||
                        string.Equals(ename, "ContinueButtonWidget", StringComparison.OrdinalIgnoreCase) ||
                        string.Equals(ename, "Continue", StringComparison.OrdinalIgnoreCase) ||
                        string.Equals(ename, "continue-button", StringComparison.OrdinalIgnoreCase))
                    {
                        prio = 0;
                    }
                    else
                    {
                        string lowTxt = TagRx.Replace(txt, "").Trim().ToLowerInvariant();
                        for (int s = 0; s < SafeAdvanceTexts.Length; s++)
                        {
                            if (lowTxt == SafeAdvanceTexts[s] || lowTxt.Contains(SafeAdvanceTexts[s]))
                            {
                                prio = 10 + s;
                                break;
                            }
                        }
                    }
                    if (prio < int.MaxValue)
                    {
                        if (panelName.IndexOf("Dialog", StringComparison.OrdinalIgnoreCase) >= 0 ||
                            panelName.IndexOf("Modal", StringComparison.OrdinalIgnoreCase) >= 0)
                        {
                            prio -= 100;
                        }
                        candidates.Add(Tuple.Create(prio, panelName, ename + " (" + txt + ")", btn));
                    }
                }
            }

            int count = Panels.Safe(() => el.hierarchy.childCount, 0);
            for (int i = 0; i < count; i++)
                CollectButtons(el.hierarchy.ElementAt(i), panelName, candidates, visibleSummary, depth + 1);
        }

        private static string GatherText(VisualElement el)
        {
            if (el == null) return "";
            string own = Panels.Safe(() => Ui.Text(el), "") ?? "";
            if (!string.IsNullOrWhiteSpace(own)) return own;
            int count = Panels.Safe(() => el.hierarchy.childCount, 0);
            for (int i = 0; i < count; i++)
            {
                string sub = GatherText(el.hierarchy.ElementAt(i));
                if (!string.IsNullOrWhiteSpace(sub)) return sub;
            }
            return "";
        }

        private static FM.UI.FMDocumentManager FindDocumentManager() => FindFirst<FM.UI.FMDocumentManager>();

        private static T FindFirst<T>() where T : UObject
        {
            try
            {
                var all = UObject.FindObjectsOfTypeAll(Il2CppType.Of<T>());
                if (all != null)
                {
                    for (int i = 0; i < all.Count; i++)
                    {
                        UObject o = all[i];
                        if (o == null) continue;
                        T typed = o.TryCast<T>();
                        if (typed != null) return typed;
                    }
                }
            }
            catch (Exception) { }
            return null;
        }
    }
}
