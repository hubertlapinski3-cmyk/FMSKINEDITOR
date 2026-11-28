using System;
using System.Collections.Generic;
using System.Text.Json;
using UnityEngine;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // RT1: read-only `grid-read`. What the RUNNING game holds for every grid layout element of one panel: the composition set, the active breakpoint,
    // the active composition and, for every grid component, its element id, m_location, m_minSize and m_maxSize, plus the optional slices.
    // Only property getters of the interop types are used (no setter, no Submit/Invoke/Set method). A member that cannot be read is reported as
    // "unreachable: <member>"; nothing is guessed.
    //
    // LT2 A1 adds two read-only observation modes without removing the original panel-based one:
    //   list-open  -> every open panel, every GridLayout under it (nested layouts included), active composition name,
    //                Source (custom/bundle) and breakpoint;
    //   grid-read with composition/compositionName/name -> search every open panel and nested layout, return the full
    //                description (measured rect, Source, differences) of every element whose active composition matches.
    // The walk recurses through EVERY child, including children of a grid element, so a nested grid is never skipped.
    //
    // Types and members (all from the interop assemblies SI.Bindable.dll / SI.UI.dll, listed by tools/gridtypes):
    //   SI.Bindable.BindableGridLayoutElement          .ActiveGridComposition
    //   SI.Bindable.ScalableBindableGridLayoutElement  .m_gridCompositionSet
    //   SI.Bindable.GridLayoutManager (ManualSingleton).Instance, .ActiveBreakpoint
    //   SI.UI.GridComposition (ScriptableObject)       .GridBreakpoint, .ReflowMode, .LayoutMode, .IsCustom, .Source, .GridComponents, .OptionalSlices
    //   SI.UI.GridComponentPlacementInfo               .ElementID, .Location (RectInt), .MinSize, .MaxSize (Vector2Int), .IsOptional
    //   SI.UI.GridOptionalSlices                       .m_top/.m_bottom/.m_left/.m_right/.m_topLeft/.m_bottomLeft/.m_bottomRight/.m_topRight
    //   SI.UI.GridCompositionSet (ScriptableObject)    (name, instance id only)
    //   UnityEngine.Object                             .name, .GetInstanceID(); VisualElement .worldBound (measured rect)
    internal static class GridRead
    {
        // A1 argument handling: a composition query selects the composition-search mode; otherwise `panel`/`id`
        // selects the original panel mode; `panel` may additionally narrow a composition search to one panel.
        internal static string CompositionQuery(JsonElement p) =>
            Tools.Str(p, "composition", null) ?? Tools.Str(p, "compositionName", null) ?? Tools.Str(p, "name", null);

        internal static object Run(JsonElement p)
        {
            string composition = CompositionQuery(p);
            if (!string.IsNullOrWhiteSpace(composition)) return ByComposition(p, composition.Trim());
            return ByPanel(p);
        }

        // The original panel-based mode, unchanged in shape (additive keys only).
        private static object ByPanel(JsonElement p)
        {
            string id = Tools.Str(p, "panel", null) ?? Tools.Str(p, "id", null);
            if (string.IsNullOrWhiteSpace(id)) throw new ToolFault("bad_request", "panel is required (a panel id such as PlayerReport), or use composition/compositionName/name");
            var pm = PanelRuntime.Manager();
            if (pm == null) throw new ToolFault("no_panel_manager", "SI.Bindable.PanelManager is not reachable");
            SI.Bindable.Panel panel = PanelRuntime.FindOpenPanel(pm, id, null, out string how);
            if (panel == null) throw new ToolFault("not_found", "no open panel matches '" + id + "'; open=[" + string.Join(",", PanelRuntime.OpenIds(pm)) + "]");
            var grids = new List<object>();
            int max = Tools.Int(p, "maxGrids", 200, 1, 2000);
            bool truncated = false;
            Walk(panel, 0, null, grids, max, null, ref truncated);
            AnnotateNested(grids);
            var info = new Dictionary<string, object>
            {
                ["mode"] = "panel",
                ["panel"] = id,
                ["via"] = how,
                ["activeBreakpoint"] = Get("GridLayoutManager.ActiveBreakpoint", () => SI.Bindable.GridLayoutManager.Instance.ActiveBreakpoint.ToString()),
                ["grids"] = grids,
                ["count"] = grids.Count,
                ["maxGrids"] = max,
                ["truncated"] = truncated,
            };
            return info;
        }

        // A1: grid-read by composition name. Walks EVERY open panel (or just `panel` when supplied), including
        // nested layouts, and returns full descriptions (rect + Source + differences) of every match.
        internal static object ByComposition(JsonElement p, string composition)
        {
            var pm = PanelRuntime.Manager();
            if (pm == null) throw new ToolFault("no_panel_manager", "SI.Bindable.PanelManager is not reachable");
            string only = Tools.Str(p, "panel", null) ?? Tools.Str(p, "id", null);
            var ids = PanelRuntime.OpenIds(pm);
            var matches = new List<object>();
            var searched = new List<object>();
            int max = Tools.Int(p, "maxGrids", 200, 1, 2000);
            bool truncated = false;
            foreach (string id in ids)
            {
                if (!string.IsNullOrWhiteSpace(only) && !string.Equals(Panels.Norm(only), Panels.Norm(id), StringComparison.Ordinal)) continue;
                SI.Bindable.Panel panel = PanelRuntime.FindOpenPanel(pm, id, null, out string how);
                if (panel == null) continue;
                var found = new List<object>();
                Walk(panel, 0, null, found, max - matches.Count > 0 ? max - matches.Count : 0, composition, ref truncated);
                foreach (var row in found)
                {
                    var d = (Dictionary<string, object>)row;
                    d["panel"] = id;
                    d["panelVia"] = how;
                    d["matchedComposition"] = composition;
                    d["matchField"] = "activeGridComposition.name";
                    matches.Add(row);
                }
                searched.Add(new Dictionary<string, object> { ["panel"] = id, ["via"] = how, ["matches"] = found.Count });
                if (truncated && matches.Count >= max) break;
            }
            AnnotateNested(matches);
            return new Dictionary<string, object>
            {
                ["mode"] = "composition",
                ["composition"] = composition,
                ["matchRule"] = "the active GridComposition.name equals the query, ignoring case (whole string)",
                ["panelFilter"] = only,
                ["panelsSearched"] = searched,
                ["openPanels"] = ids,
                ["matches"] = matches,
                ["count"] = matches.Count,
                ["maxGrids"] = max,
                ["truncated"] = truncated,
                ["activeBreakpoint"] = Get("GridLayoutManager.ActiveBreakpoint", () => SI.Bindable.GridLayoutManager.Instance.ActiveBreakpoint.ToString()),
            };
        }

        // A1: `list-open` - one row per open panel, and a compact row for every GridLayout beneath it.
        // parentGrid/nested/nestedLayouts make the nested-layout inclusion explicit; no guess is added when a
        // member cannot be read (the "unreachable: ..." text from Get/Safe is carried through).
        internal static object ListOpen(JsonElement p)
        {
            var pm = PanelRuntime.Manager();
            if (pm == null) throw new ToolFault("no_panel_manager", "SI.Bindable.PanelManager is not reachable");
            string only = Tools.Str(p, "panel", null) ?? Tools.Str(p, "id", null);
            int max = Tools.Int(p, "maxGrids", 200, 1, 2000);
            var ids = PanelRuntime.OpenIds(pm);
            var panels = new List<object>();
            int total = 0;
            bool truncated = false;
            foreach (string id in ids)
            {
                if (!string.IsNullOrWhiteSpace(only) && !string.Equals(Panels.Norm(only), Panels.Norm(id), StringComparison.Ordinal)) continue;
                SI.Bindable.Panel panel = PanelRuntime.FindOpenPanel(pm, id, null, out string how);
                if (panel == null) continue;
                var grids = new List<object>();
                Walk(panel, 0, null, grids, max - total > 0 ? max - total : 0, null, ref truncated);
                AnnotateNested(grids);
                var rows = new List<object>();
                foreach (var g in grids) rows.Add(Summarise((Dictionary<string, object>)g));
                total += rows.Count;
                panels.Add(new Dictionary<string, object>
                {
                    ["panel"] = id,
                    ["name"] = id,
                    ["via"] = how,
                    ["grids"] = rows,
                    ["gridCount"] = rows.Count,
                });
            }
            return new Dictionary<string, object>
            {
                ["mode"] = "list-open",
                ["all"] = Tools.Bool(p, "all", true),
                ["panelFilter"] = only,
                ["openPanels"] = ids,
                ["panels"] = panels,
                ["panelCount"] = panels.Count,
                ["gridCount"] = total,
                ["maxGrids"] = max,
                ["truncated"] = truncated,
                ["activeBreakpoint"] = Get("GridLayoutManager.ActiveBreakpoint", () => SI.Bindable.GridLayoutManager.Instance.ActiveBreakpoint.ToString()),
                ["sourceRule"] = "source is 'custom' when GridComposition.IsCustom is true, otherwise 'bundle'; the base composition and its differences are in grid-read's full description",
            };
        }

        // Recurses through ALL children (including a grid element's children) so nested layouts are reported.
        // `composition == null` collects every grid; otherwise only matching grids are collected, but the walk
        // still descends through non-matching grids to find nested matches.
        private static void Walk(VisualElement el, int depth, string parentGrid, List<object> grids, int max,
                                 string composition, ref bool truncated)
        {
            if (el == null || depth > 80 || truncated) return;
            var g = Panels.Safe(() => el.TryCast<SI.Bindable.BindableGridLayoutElement>(), null);
            string path = null;
            bool isGrid = g != null;
            if (isGrid)
            {
                path = Panels.Safe(() => MenuPick.Relative(Ui.PathOf(el, Ui.Roots(), out _) ?? ""), "");
                if (composition == null || Matches(g, composition))
                {
                    if (grids.Count >= max) truncated = true;
                    else grids.Add(Describe(el, g, depth, parentGrid, path));
                }
            }
            int n = Panels.Safe(() => el.hierarchy.childCount, 0);
            for (int i = 0; i < n; i++)
                Walk(Panels.Safe(() => el.hierarchy.ElementAt(i), null), depth + 1, isGrid ? path : parentGrid,
                     grids, max, composition, ref truncated);
        }

        private static bool Matches(SI.Bindable.BindableGridLayoutElement g, string composition)
        {
            var comp = Panels.Safe(() => g.ActiveGridComposition, null);
            if (comp == null) return false;
            string name = Panels.Safe(() => comp.name, null);
            return name != null && string.Equals(name, composition, StringComparison.OrdinalIgnoreCase);
        }

        // A descendant count per grid, derived from the measured paths only (not from a guessed layout rule).
        private static void AnnotateNested(List<object> grids)
        {
            foreach (var row in grids)
            {
                var d = (Dictionary<string, object>)row;
                string path = d["path"] as string ?? "";
                int nested = 0;
                foreach (var other in grids)
                {
                    string op = ((Dictionary<string, object>)other)["path"] as string ?? "";
                    if (path.Length > 0 && op.StartsWith(path + "/", StringComparison.Ordinal)) nested++;
                }
                d["nestedLayouts"] = nested;
            }
        }

        private static object Summarise(Dictionary<string, object> d)
        {
            object comp = d.ContainsKey("compositionName") ? d["compositionName"] : d["composition"];
            return new Dictionary<string, object>
            {
                ["type"] = d["type"],
                ["name"] = d["name"],
                ["path"] = d["path"],
                ["depth"] = d["depth"],
                ["parentGrid"] = d["parentGrid"],
                ["nested"] = d["nested"],
                ["nestedLayouts"] = d["nestedLayouts"],
                ["composition"] = comp,
                ["source"] = d.ContainsKey("sourceKind") ? d["sourceKind"] : "unreachable: GridComposition.Source",
                ["breakpoint"] = d.ContainsKey("breakpoint") ? d["breakpoint"] : "unreachable: GridComposition.GridBreakpoint",
                ["rect"] = d["rect"],
            };
        }

        // a member read: the value, or the text "unreachable: <member>" (never a guess)
        internal static object Get(string member, Func<object> read)
        {
            try { var v = read(); return v ?? "unreachable: " + member + " (null)"; }
            catch (Exception e) { return "unreachable: " + member + " (" + e.GetType().Name + ")"; }
        }

        private static object Describe(VisualElement el, SI.Bindable.BindableGridLayoutElement g, int depth,
                                       string parentGrid, string path)
        {
            var d = new Dictionary<string, object>
            {
                ["type"] = Panels.Safe(() => Ui.TypeName(el), ""),
                ["name"] = el.name ?? "",
                ["path"] = path ?? Get("path", () => MenuPick.Relative(Ui.PathOf(el, Ui.Roots(), out _) ?? "")),
                ["depth"] = depth,
                ["parentGrid"] = parentGrid ?? "(none)",
                ["nested"] = parentGrid != null,
                // measured rect of the live element (read-only worldBound), not a value from a composition
                ["rect"] = Get("VisualElement.worldBound (measured)", () =>
                {
                    var r = el.worldBound;
                    return new Dictionary<string, object> { ["x"] = Ui.Num(r.x), ["y"] = Ui.Num(r.y),
                        ["width"] = Ui.Num(r.width), ["height"] = Ui.Num(r.height) };
                }),
            };
            var scalable = Panels.Safe(() => el.TryCast<SI.Bindable.ScalableBindableGridLayoutElement>(), null);
            if (scalable == null)
                d["compositionSet"] = "unreachable: not a ScalableBindableGridLayoutElement (no composition set member)";
            else
            {
                d["compositionSet"] = Get("ScalableBindableGridLayoutElement.m_gridCompositionSet", () =>
                {
                    var s = scalable.m_gridCompositionSet;
                    return s == null ? null : (object)new Dictionary<string, object>
                    {
                        ["name"] = s.name,
                        ["instanceId"] = s.GetInstanceID(),
                        ["assetPath"] = "unreachable: no asset path member on GridCompositionSet at runtime",
                    };
                });
            }
            SI.UI.GridComposition comp = null;
            try { comp = g.ActiveGridComposition; } catch (Exception e) { d["composition"] = "unreachable: BindableGridLayoutElement.ActiveGridComposition (" + e.GetType().Name + ")"; }
            if (comp == null) { if (!d.ContainsKey("composition")) d["composition"] = "unreachable: BindableGridLayoutElement.ActiveGridComposition (null)"; return d; }
            var active = DescribeComposition(comp);
            d["composition"] = active;
            d["compositionName"] = active["name"];
            d["breakpoint"] = active["breakpoint"];
            d["sourceKind"] = Get("GridComposition.IsCustom -> source", () => comp.IsCustom ? "custom" : "bundle");
            // RT2: the same fields for the active composition's Source object, and where they differ
            SI.UI.GridComposition src = null;
            try { src = comp.Source; } catch (Exception e) { d["sourceComposition"] = "unreachable: GridComposition.Source (" + e.GetType().Name + ")"; }
            if (src == null) { if (!d.ContainsKey("sourceComposition")) d["sourceComposition"] = "unreachable: GridComposition.Source (null)"; d["differences"] = "unreachable: Source"; return d; }
            var source = DescribeComposition(src);
            d["sourceComposition"] = source;
            d["differences"] = Diff(active, source);
            return d;
        }

        private static Dictionary<string, object> DescribeComposition(SI.UI.GridComposition comp)
        {
            var c = new Dictionary<string, object>
            {
                ["name"] = Get("GridComposition.name", () => comp.name),
                ["instanceId"] = Get("GridComposition.GetInstanceID", () => comp.GetInstanceID()),
                ["breakpoint"] = Get("GridComposition.GridBreakpoint", () => comp.GridBreakpoint.ToString()),
                ["reflowMode"] = Get("GridComposition.ReflowMode", () => comp.ReflowMode.ToString()),
                ["layoutMode"] = Get("GridComposition.LayoutMode", () => comp.LayoutMode.ToString()),
                ["isCustom"] = Get("GridComposition.IsCustom", () => comp.IsCustom),
                ["source"] = Get("GridComposition.Source", () => { var s = comp.Source; return s == null ? null : (object)new Dictionary<string, object> { ["name"] = s.name, ["instanceId"] = s.GetInstanceID() }; }),
                ["assetPath"] = "unreachable: no bundle or asset path member on GridComposition at runtime",
            };
            c["components"] = Get("GridComposition.GridComponents", () =>
            {
                var list = comp.GridComponents;
                var rows = new List<object>();
                for (int i = 0; i < list.Count; i++) rows.Add(Cell(list[i], i));
                return rows;
            });
            c["optionalSlices"] = Get("GridComposition.OptionalSlices", () =>
            {
                var o = comp.OptionalSlices;
                var d = new Dictionary<string, object>();
                d["top"] = Slice("m_top", () => o.m_top);
                d["bottom"] = Slice("m_bottom", () => o.m_bottom);
                d["left"] = Slice("m_left", () => o.m_left);
                d["right"] = Slice("m_right", () => o.m_right);
                d["topLeft"] = Slice("m_topLeft", () => o.m_topLeft);
                d["bottomLeft"] = Slice("m_bottomLeft", () => o.m_bottomLeft);
                d["bottomRight"] = Slice("m_bottomRight", () => o.m_bottomRight);
                d["topRight"] = Slice("m_topRight", () => o.m_topRight);
                return d;
            });
            return c;
        }

        // Source against active: per element id and field ("components"), and per optional region; a side that is not readable is named, never compared
        private static object Diff(Dictionary<string, object> active, Dictionary<string, object> source)
        {
            var diffs = new List<object>();
            var a = active["components"] as List<object>;
            var b = source["components"] as List<object>;
            if (a == null || b == null) return "unreachable: components of " + (a == null ? "the active composition" : "Source");
            var seen = new HashSet<string>();
            var byId = new Dictionary<string, Dictionary<string, object>>();
            foreach (var o in b) { var c = (Dictionary<string, object>)o; byId[Json(c["elementId"])] = c; }
            foreach (var o in a)
            {
                var c = (Dictionary<string, object>)o;
                string id = Json(c["elementId"]);
                if (!byId.TryGetValue(id, out var other)) { diffs.Add(new Dictionary<string, object> { ["elementId"] = id, ["field"] = "presence", ["active"] = "present", ["source"] = "absent" }); continue; }
                foreach (var f in new[] { "location", "minSize", "maxSize", "isOptional" })
                    if (Json(c[f]) != Json(other[f])) diffs.Add(new Dictionary<string, object> { ["elementId"] = id, ["field"] = f, ["active"] = c[f], ["source"] = other[f] });
                seen.Add(id);
            }
            foreach (var kv in byId) if (!seen.Contains(kv.Key)) diffs.Add(new Dictionary<string, object> { ["elementId"] = kv.Key, ["field"] = "presence", ["active"] = "absent", ["source"] = "present" });
            foreach (var f in new[] { "breakpoint", "reflowMode", "layoutMode", "isCustom", "optionalSlices" })
                if (Json(active[f]) != Json(source[f])) diffs.Add(new Dictionary<string, object> { ["elementId"] = "(composition)", ["field"] = f, ["active"] = active[f], ["source"] = source[f] });
            return diffs;
        }

        private static string Json(object o) => JsonSerializer.Serialize(o);

        private static object Slice(string member, Func<Il2CppSystem.Collections.Generic.List<SI.UI.GridComponentPlacementInfo>> read) =>
            Get("GridOptionalSlices." + member, () =>
            {
                var list = read();
                if (list == null) return null;
                var rows = new List<object>();
                for (int i = 0; i < list.Count; i++) rows.Add(Cell(list[i], i));
                return rows;
            });

        private static object Cell(SI.UI.GridComponentPlacementInfo c, int index) => new Dictionary<string, object>
        {
            ["index"] = index,
            ["elementId"] = Get("GridComponentPlacementInfo.ElementID", () => c.ElementID),
            ["location"] = Get("GridComponentPlacementInfo.Location", () => { var r = c.Location; return new Dictionary<string, object> { ["x"] = r.x, ["y"] = r.y, ["width"] = r.width, ["height"] = r.height }; }),
            ["minSize"] = Get("GridComponentPlacementInfo.MinSize", () => { var v = c.MinSize; return new Dictionary<string, object> { ["x"] = v.x, ["y"] = v.y }; }),
            ["maxSize"] = Get("GridComponentPlacementInfo.MaxSize", () => { var v = c.MaxSize; return new Dictionary<string, object> { ["x"] = v.x, ["y"] = v.y }; }),
            ["isOptional"] = Get("GridComponentPlacementInfo.IsOptional", () => c.IsOptional),
        };
    }
}
