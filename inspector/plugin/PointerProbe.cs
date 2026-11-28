using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // OC4: the pointer position as the GAME sees it (read only), so the runner can check its real mouse movement reached the game. pointerScreen is the
    // raw screen pixel position (origin bottom left, as Unity reports it); pointerUi converts it to UI (panel) units with the top panel's scale and a
    // top-left origin, the units of every element rectangle.
    internal static class PointerProbe
    {
        internal static void Add(Dictionary<string, object> d)
        {
            Vector2? screen = null;
            string source = null;
            try
            {
                var mouse = UnityEngine.InputSystem.Mouse.current;
                if (mouse != null) { screen = mouse.position.ReadValue(); source = "InputSystem"; }
            }
            catch (Exception) { }
            if (screen == null)
            {
                try { screen = Input.mousePosition; source = "Input"; }
                catch (Exception) { }
            }
            d["pointerSource"] = source;
            d["screen"] = new[] { Screen.width, Screen.height };
            if (screen == null) { d["pointerScreen"] = null; d["pointerUi"] = null; return; }
            Vector2 v = screen.Value;
            d["pointerScreen"] = new[] { Math.Round(v.x, 1), Math.Round(v.y, 1) };
            var panels = UIElementsRuntimeUtility.GetSortedPlayerPanels();
            float scale = 1f;
            if (panels != null && panels.Count > 0) scale = Panels.Safe(() => panels[panels.Count - 1].scaledPixelsPerPoint, 1f);
            d["scale"] = scale;
            d["pointerUi"] = new[] { Math.Round(v.x / scale, 1), Math.Round((Screen.height - v.y) / scale, 1) };
        }
    }
}
