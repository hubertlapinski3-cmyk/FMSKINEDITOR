using System;
using System.Collections.Generic;
using System.Text.Json;
using UnityEngine;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // RT3: read-only `custom-layouts`. Where the game keeps custom (customised) grid layouts, and which custom compositions are alive in memory.
    // Only property getters and Unity's read-only object lookup are used: no method of GridLayoutManager is called (SaveCustomComposition,
    // ResetCustomLayout(s), GetCustomGridPath, ShowResetCustomLayoutsDialog and the register methods are never touched).
    //
    // Types and members (interop assemblies SI.Bindable.dll / SI.UI.dll; table printed by tools/gridtypes):
    //   SI.Bindable.GridLayoutManager (ManualSingleton).Instance, .CustomCompositionDirectoryPath {get;}, .ActiveBreakpoint {get;}
    //   SI.UI.GridComposition (ScriptableObject)         .IsCustom {get;}, .Source {get;}, .name, .GetInstanceID()
    //   SI.Bindable.BindableGridLayoutElement            .ActiveGridComposition   (to find which set holds a composition)
    //   SI.Bindable.ScalableBindableGridLayoutElement    .m_gridCompositionSet
    //   UnityEngine.Resources.FindObjectsOfTypeAll<T>()  (read-only lookup of loaded objects)
    internal static class CustomLayouts
    {
        internal static object Run(JsonElement p)
        {
            var info = new Dictionary<string, object>
            {
                ["customCompositionDirectoryPath"] = GridRead.Get("GridLayoutManager.CustomCompositionDirectoryPath",
                    () => SI.Bindable.GridLayoutManager.Instance.CustomCompositionDirectoryPath),
                ["activeBreakpoint"] = GridRead.Get("GridLayoutManager.ActiveBreakpoint", () => SI.Bindable.GridLayoutManager.Instance.ActiveBreakpoint.ToString()),
                ["managerHoldsCompositions"] = "unreachable: GridLayoutManager has no member that holds custom compositions (its members are settings, event sources and methods)",
                ["otherMembersFromTheTable"] = "not data: m_*ResetLayouts* are TranslationIDs, m_onResetCustomLayout and m_resetAllCustomLayoutsEventCallback are event sources; no method is called",
            };
            var sets = new Dictionary<int, string>();               // instance id of an active composition -> its composition set's name
            try { CollectSets(sets); } catch (Exception e) { info["setLookup"] = "unreachable: open panels' grid elements (" + e.GetType().Name + ")"; }
            info["customCompositions"] = GridRead.Get("Resources.FindObjectsOfTypeAll<GridComposition>", () =>
            {
                var all = Resources.FindObjectsOfTypeAll<SI.UI.GridComposition>();
                var rows = new List<object>();
                int total = 0;
                for (int i = 0; i < all.Length; i++)
                {
                    var c = all[i];
                    total++;
                    if (!GridRead.Get("IsCustom", () => c.IsCustom).Equals(true)) continue;
                    int id = c.GetInstanceID();
                    rows.Add(new Dictionary<string, object>
                    {
                        ["name"] = GridRead.Get("GridComposition.name", () => c.name),
                        ["instanceId"] = id,
                        ["compositionSet"] = sets.TryGetValue(id, out var set) ? set : "unreachable: not held by a grid element of an open panel (GridComposition has no set member)",
                        ["source"] = GridRead.Get("GridComposition.Source", () => { var s = c.Source; return s == null ? null : (object)new Dictionary<string, object> { ["name"] = s.name, ["instanceId"] = s.GetInstanceID() }; }),
                    });
                }
                return new Dictionary<string, object> { ["loadedGridCompositions"] = total, ["custom"] = rows };
            });
            return info;
        }

        private static void CollectSets(Dictionary<int, string> sets)
        {
            var pm = PanelRuntime.Manager();
            if (pm == null) return;
            foreach (string id in PanelRuntime.OpenIds(pm))
            {
                SI.Bindable.Panel panel = PanelRuntime.FindOpenPanel(pm, id, null, out string how);
                if (panel != null) Walk(panel, 0, sets);
            }
        }

        private static void Walk(VisualElement el, int depth, Dictionary<int, string> sets)
        {
            if (el == null || depth > 80) return;
            var g = Panels.Safe(() => el.TryCast<SI.Bindable.ScalableBindableGridLayoutElement>(), null);
            if (g != null)
            {
                try
                {
                    var comp = g.ActiveGridComposition;
                    var set = g.m_gridCompositionSet;
                    if (comp != null && set != null) sets[comp.GetInstanceID()] = set.name;
                }
                catch (Exception) { }
            }
            int n = el.hierarchy.childCount;
            for (int i = 0; i < n; i++) Walk(el.hierarchy.ElementAt(i), depth + 1, sets);
        }
    }
}
