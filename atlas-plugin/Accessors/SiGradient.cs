using UnityEngine.UIElements;
using Il2CppInterop.Runtime;

namespace Fm27.Atlas
{
    // The one game-specific type read beyond UI Toolkit: SI.Bindable.SIGradient (the component that draws the Tactics gradient in code).
    // A patch that renames its members breaks only this file.
    internal static class SiGradient
    {
        // null when the element is not an SIGradient. Colours are #RRGGBBAA at 8-bit precision, like every other colour in an observation.
        public static (string start, string end, bool useCustomStyles)? Read(VisualElement el)
        {
            var g = el.TryCast<SI.Bindable.SIGradient>();
            if (g == null) return null;
            return (ElementReader.Hex8(g.m_startColour), ElementReader.Hex8(g.m_endColour), g.m_useCustomStyles);
        }
    }
}
