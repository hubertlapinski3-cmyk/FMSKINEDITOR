using System.Collections.Generic;
using UnityEngine.UIElements;
using UObject = UnityEngine.Object;

namespace Fm27.Atlas
{
    // One narrow accessor per game/engine type: how UI roots are found (the same two sources the Inspector uses, written again here, not shared).
    internal static class UiRoots
    {
        public static List<VisualElement> Find()
        {
            var seen = new HashSet<long>();
            var roots = new List<VisualElement>();
            foreach (UIDocument doc in UObject.FindObjectsByType<UIDocument>(UnityEngine.FindObjectsSortMode.None))
            {
                VisualElement tree = doc?.rootVisualElement?.panel?.visualTree;
                if (tree != null && seen.Add(tree.Pointer.ToInt64())) roots.Add(tree);
            }
            var panels = UIElementsRuntimeUtility.GetSortedPlayerPanels();
            if (panels != null)
                for (int i = 0; i < panels.Count; i++)
                {
                    VisualElement tree = panels[i]?.visualTree;
                    if (tree != null && seen.Add(tree.Pointer.ToInt64())) roots.Add(tree);
                }
            return roots;
        }
    }
}
