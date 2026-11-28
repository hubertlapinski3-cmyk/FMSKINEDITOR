using System;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;
using UnityEngine.UIElements;
using Il2CppInterop.Runtime;

namespace Fm27.Atlas
{
    // Every read of a UnityEngine.UIElements.VisualElement lives in this one file. After a game patch regenerates the interop assemblies, this is the file to fix.
    // IL2CPP interop: casts are TryCast<T>(), never the generic C# forms.
    internal static class ElementReader
    {
        // The ten resolvedStyle names the contract allows (docs/ATLAS-CONTRACT.md section 2); nothing more is read.
        public static readonly string[] StyleNames =
        {
            "color", "backgroundColor", "borderTopColor", "borderRightColor", "borderBottomColor", "borderLeftColor",
            "unityBackgroundImageTintColor", "opacity", "display", "visibility",
        };

        // PseudoStates bit values of UnityEngine.UIElements.PseudoStates (Active 1, Hover 2, Checked 8, Disabled 32, Focus 64, Root 128).
        // The enum has no Enabled or Selected member: Enabled is derived (not Disabled) and Selected is reported as unread. Both facts are logged at start.
        public const int Active = 1, Hover = 2, Checked = 8, Disabled = 32, Focus = 64, Root = 128;

        public static string TypeName(VisualElement el) => el.GetIl2CppType().Name;

        public static List<string> Classes(VisualElement el)
        {
            var list = new List<string>();
            var cl = el.m_ClassList;
            if (cl != null) for (int i = 0; i < cl.Count; i++) list.Add(cl[i]);
            return list;
        }

        public static int PseudoBits(VisualElement el) => (int)el.m_PseudoStates;

        public static List<string> States(int bits)
        {
            var s = new List<string>();
            if ((bits & Active) != 0) s.Add("active");
            if ((bits & Hover) != 0) s.Add("hover");
            if ((bits & Checked) != 0) s.Add("checked");
            if ((bits & Disabled) != 0) s.Add("disabled"); else s.Add("enabled");
            if ((bits & Focus) != 0) s.Add("focus");
            return s;
        }

        public static string Text(VisualElement el)
        {
            string t = el.TryCast<TextElement>()?.text;
            if (string.IsNullOrEmpty(t)) return null;
            return t.Length <= 2048 ? t : t.Substring(0, 2048);
        }

        public static string Hex8(Color c)
        {
            int Ch(float x) => Mathf.Clamp(Mathf.RoundToInt(x * 255f), 0, 255);
            return "#" + Ch(c.r).ToString("X2") + Ch(c.g).ToString("X2") + Ch(c.b).ToString("X2") + Ch(c.a).ToString("X2");
        }

        // Resolved style: the ten names, colours as #RRGGBBAA at 8-bit precision.
        public static List<KeyValuePair<string, string>> Resolved(VisualElement el)
        {
            IResolvedStyle r = el.resolvedStyle;
            return new List<KeyValuePair<string, string>>
            {
                new KeyValuePair<string, string>("color", Hex8(r.color)),
                new KeyValuePair<string, string>("backgroundColor", Hex8(r.backgroundColor)),
                new KeyValuePair<string, string>("borderTopColor", Hex8(r.borderTopColor)),
                new KeyValuePair<string, string>("borderRightColor", Hex8(r.borderRightColor)),
                new KeyValuePair<string, string>("borderBottomColor", Hex8(r.borderBottomColor)),
                new KeyValuePair<string, string>("borderLeftColor", Hex8(r.borderLeftColor)),
                new KeyValuePair<string, string>("unityBackgroundImageTintColor", Hex8(r.unityBackgroundImageTintColor)),
                new KeyValuePair<string, string>("opacity", r.opacity.ToString("0.###", System.Globalization.CultureInfo.InvariantCulture)),
                new KeyValuePair<string, string>("display", r.display.ToString()),
                new KeyValuePair<string, string>("visibility", r.visibility.ToString()),
            };
        }

        // Inline style: only the same ten names, only those the element carries (keyword Null = not set). The reading says an inline value exists; it cannot say whether
        // the layout or game code set it. That is decided offline, against the layout (tools/atlas_join.py).
        public static List<KeyValuePair<string, string>> Inline(VisualElement el)
        {
            IStyle s = el.style;
            var d = new List<KeyValuePair<string, string>>();
            void C(string n, StyleColor v) { if (v.keyword != StyleKeyword.Null) d.Add(new KeyValuePair<string, string>(n, v.keyword == StyleKeyword.Undefined ? Hex8(v.value) : v.keyword.ToString())); }
            C("color", s.color); C("backgroundColor", s.backgroundColor);
            C("borderTopColor", s.borderTopColor); C("borderRightColor", s.borderRightColor);
            C("borderBottomColor", s.borderBottomColor); C("borderLeftColor", s.borderLeftColor);
            C("unityBackgroundImageTintColor", s.unityBackgroundImageTintColor);
            if (s.opacity.keyword != StyleKeyword.Null) d.Add(new KeyValuePair<string, string>("opacity", s.opacity.keyword == StyleKeyword.Undefined ? s.opacity.value.ToString("0.###", System.Globalization.CultureInfo.InvariantCulture) : s.opacity.keyword.ToString()));
            if (s.display.keyword != StyleKeyword.Null) d.Add(new KeyValuePair<string, string>("display", s.display.keyword == StyleKeyword.Undefined ? s.display.value.ToString() : s.display.keyword.ToString()));
            if (s.visibility.keyword != StyleKeyword.Null) d.Add(new KeyValuePair<string, string>("visibility", s.visibility.keyword == StyleKeyword.Undefined ? s.visibility.value.ToString() : s.visibility.keyword.ToString()));
            return d;
        }

        // The VisualTreeAsset an instantiated subtree came from (set on the instance root). Looked up by name at run time; absent on this build = null and the log says so.
        private static bool _looked;
        private static PropertyInfo _prop;
        private static MemberInfo _hash;
        public static bool SourceAvailable { get { Look(); return _prop != null; } }
        private static void Look()
        {
            if (_looked) return;
            _looked = true;
            const BindingFlags all = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
            _prop = typeof(VisualElement).GetProperty("visualTreeAssetSource", all);
            foreach (MemberInfo m in typeof(VisualTreeAsset).GetMembers(all))
                if ((m is PropertyInfo || m is FieldInfo) && m.Name.IndexOf("contenthash", StringComparison.OrdinalIgnoreCase) >= 0) { _hash = m; break; }
        }

        public static (string name, string hash)? Source(VisualElement el)
        {
            Look();
            if (_prop == null) return null;
            object o = _prop.GetValue(el);
            if (o == null) return null;
            string name = (o as UnityEngine.Object)?.name ?? o.ToString();
            string hash = null;
            if (_hash != null)
            {
                try { object h = _hash is PropertyInfo pi ? pi.GetValue(o) : ((FieldInfo)_hash).GetValue(o); hash = h?.ToString(); } catch { }
            }
            return (name, hash);
        }

        public static VisualElement Parent(VisualElement el) => el.hierarchy.parent;
        public static int ChildCount(VisualElement el) => el.hierarchy.childCount;
        public static VisualElement Child(VisualElement el, int i) => el.hierarchy.ElementAt(i);
    }
}
