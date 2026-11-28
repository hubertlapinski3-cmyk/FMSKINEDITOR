using System;
using System.Collections.Generic;
using System.Text.Json;
using UnityEngine;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // OC1: read-only `pick-at`. Which element is topmost under a point, and its ancestors up to the floating root, so the runner can
    // check it is about to click the intended list row before it moves the real mouse. Never changes anything.
    // The point is in UI (panel) units by default; UI units are NOT client pixels: pixels = UI * scaledPixelsPerPoint (2560/2500 = 1.024
    // measured at 2560x1440). `space: "client"` takes client pixels and divides by the panel's scale.
    internal static class PickAt
    {
        internal static object Run(JsonElement p)
        {
            double x = Num(p, "x"), y = Num(p, "y");
            bool client = Tools.Str(p, "space", "ui") == "client";
            var panels = UIElementsRuntimeUtility.GetSortedPlayerPanels();     // ascending sort order: the last one is on top
            var info = new Dictionary<string, object>
            {
                ["point"] = new[] { x, y },
                ["space"] = client ? "client" : "ui",
                ["screen"] = new[] { Screen.width, Screen.height },
                ["picked"] = null,
            };
            for (int i = (panels?.Count ?? 0) - 1; i >= 0; i--)
            {
                BaseRuntimePanel panel = panels[i];
                if (panel == null) continue;
                float scale = Panels.Safe(() => panel.scaledPixelsPerPoint, 1f);
                var ui = client ? new Vector2((float)(x / scale), (float)(y / scale)) : new Vector2((float)x, (float)y);
                VisualElement hit = Panels.Safe(() => panel.Pick(ui, -1), null);
                if (hit == null) continue;
                info["uiPoint"] = new[] { Math.Round(ui.x, 2), Math.Round(ui.y, 2) };
                info["scale"] = scale;
                info["panelIndex"] = i;
                info["picked"] = Describe(hit);
                var chain = new List<object>();
                for (VisualElement a = hit.hierarchy.parent; a != null && chain.Count < 60; a = a.hierarchy.parent)
                {
                    chain.Add(Describe(a));
                    if (a.name == "floating-element-root") break;
                }
                info["ancestors"] = chain;
                return info;
            }
            return info;
        }

        private static Dictionary<string, object> Describe(VisualElement el) => new Dictionary<string, object>
        {
            ["type"] = Panels.Safe(() => Ui.TypeName(el), ""),
            ["name"] = el.name ?? "",
            ["classes"] = Ui.Classes(el),
            ["path"] = MenuPick.Relative(Panels.Safe(() => Ui.PathOf(el, Ui.Roots(), out _), "") ?? ""),
        };

        private static double Num(JsonElement p, string key)
        {
            if (p.ValueKind == JsonValueKind.Object && p.TryGetProperty(key, out JsonElement v) && v.ValueKind == JsonValueKind.Number) return v.GetDouble();
            throw new ToolFault("bad_request", "pick-at needs a numeric " + key);
        }
    }
}
