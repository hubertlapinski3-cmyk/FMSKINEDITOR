using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Text;
using UnityEngine;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // Q3: a per-action step log, logging only. One line per phase: frame number, milliseconds since the action started,
    // what was looked at and what happened. Lines go to the BepInEx log ("[Inspector] step <tag> ...") as they happen (so
    // they survive a kill), are kept in memory, and are returned by the read-only `steps` tool and in the action reply.
    internal sealed class StepLog
    {
        internal static readonly StepLog QuitLog = new StepLog("quit");
        internal static readonly StepLog SubpageLog = new StepLog("subpage");

        private readonly string _tag;
        private readonly object _lock = new object();
        private readonly List<string> _lines = new List<string>();
        private readonly Stopwatch _clock = Stopwatch.StartNew();
        private const int MaxLines = 3000;

        private StepLog(string tag) { _tag = tag; }

        internal void Start()
        {
            lock (_lock) { _lines.Clear(); _clock.Restart(); }
        }

        internal void Add(string what)
        {
            int frame = MainThread.IsMain ? Time.frameCount : -1;     // the quit guard runs on its own thread
            string line;
            lock (_lock)
            {
                line = "f" + frame + " +" + _clock.ElapsedMilliseconds + "ms " + what;
                if (_lines.Count < MaxLines) _lines.Add(line);
            }
            InspectorPlugin.Logger?.LogInfo("[Inspector] step " + _tag + " " + line);
        }

        internal string[] Lines { get { lock (_lock) return _lines.ToArray(); } }
    }

    // Looks for the game's floating-element-root (where open dropdown lists live) with a shallow, capped search so it
    // is cheap enough to run every frame.
    internal static class FloatingProbe
    {
        private static VisualElement _cached;

        private static VisualElement Find()
        {
            if (_cached != null && Panels.Safe(() => _cached.panel != null, false)) return _cached;
            _cached = null;
            foreach (Ui.Root root in Ui.Roots())
            {
                var queue = new Queue<KeyValuePair<VisualElement, int>>();
                queue.Enqueue(new KeyValuePair<VisualElement, int>(root.Element, 0));
                int seen = 0;
                while (queue.Count > 0 && seen < 5000)
                {
                    var kv = queue.Dequeue();
                    seen++;
                    if (kv.Key.name == "floating-element-root") return _cached = kv.Key;
                    if (kv.Value >= 6) continue;
                    int n = Panels.Safe(() => kv.Key.hierarchy.childCount, 0);
                    for (int i = 0; i < n; i++) queue.Enqueue(new KeyValuePair<VisualElement, int>(kv.Key.hierarchy.ElementAt(i), kv.Value + 1));
                }
            }
            return null;
        }

        // Q7: every text row under the floating root as plain data (no live objects), for the profile-subpage reply.
        internal static List<ListReply.Entry> Entries()
        {
            var list = new List<ListReply.Entry>();
            VisualElement root = Find();
            if (root != null) CollectEntries(root, 0, list);
            return list;
        }

        private static void CollectEntries(VisualElement el, int depth, List<ListReply.Entry> list)
        {
            if (el == null || depth > 30 || list.Count >= 100) return;
            string t = System.Text.RegularExpressions.Regex.Replace(Panels.Safe(() => Ui.Text(el), null) ?? "", "<[^>]*>", "").Trim();
            if (t.Length > 0)
            {
                var chain = new List<VisualElement>();
                var classes = new List<IEnumerable<string>>();
                for (VisualElement a = el; a != null; a = a.hierarchy.parent) { chain.Add(a); classes.Add(Ui.Classes(a)); }
                int up = ListReply.HitboxIndex(classes);
                float[] rect = null;
                double scale = 0;
                if (up >= 0)
                {
                    Rect wb = Panels.Safe(() => chain[up].worldBound, default(Rect));
                    if (wb.width > 0) rect = new[] { wb.x, wb.y, wb.width, wb.height };
                    scale = Panels.Safe(() => (double)chain[up].panel.scaledPixelsPerPoint, 0.0);
                }
                list.Add(new ListReply.Entry
                {
                    HitboxRect = rect,
                    Scale = scale,
                    Text = t,
                    Path = Panels.Safe(() => Ui.PathOf(el, Ui.Roots(), out _), "") ?? "",
                    HasNavEntry = Panels.Norm(el.name) == "naventry",
                    HitboxPath = up < 0 ? "" : (Panels.Safe(() => Ui.PathOf(chain[up], Ui.Roots(), out _), "") ?? ""),
                });
            }
            int n = Panels.Safe(() => el.hierarchy.childCount, 0);
            for (int i = 0; i < n; i++) CollectEntries(el.hierarchy.ElementAt(i), depth + 1, list);
        }

        // Q5: every text under the floating root (up to max), empty when there is no root or nothing visible in it.
        internal static List<string> Texts(int max)
        {
            var texts = new List<string>();
            VisualElement root = Find();
            if (root == null) return texts;
            int n = Panels.Safe(() => root.hierarchy.childCount, 0);
            for (int i = 0; i < n; i++)
            {
                VisualElement c = root.hierarchy.ElementAt(i);
                if (Panels.Safe(() => Ui.SelfVisible(c), false)) { CollectMax(c, 0, texts, max); }
            }
            return texts;
        }

        private static void CollectMax(VisualElement el, int depth, List<string> texts, int max)
        {
            if (el == null || depth > 30 || texts.Count >= max) return;
            string t = Panels.Safe(() => Ui.Text(el), null);
            if (!string.IsNullOrWhiteSpace(t)) texts.Add(t.Replace("\n", " ").Trim());
            int n = Panels.Safe(() => el.hierarchy.childCount, 0);
            for (int i = 0; i < n; i++) CollectMax(el.hierarchy.ElementAt(i), depth + 1, texts, max);
        }

        // "floating-element-root exists=<bool> visibleChildren=<n> texts=[first 20]"
        internal static string Describe()
        {
            VisualElement root = Find();
            if (root == null) return "floating-element-root exists=false";
            int n = Panels.Safe(() => root.hierarchy.childCount, 0), visible = 0;
            for (int i = 0; i < n; i++)
            {
                VisualElement c = root.hierarchy.ElementAt(i);
                if (Panels.Safe(() => Ui.SelfVisible(c), false)) visible++;
            }
            var texts = new List<string>();
            if (visible > 0) Collect(root, 0, texts);
            var sb = new StringBuilder();
            foreach (string t in texts) sb.Append(sb.Length == 0 ? "" : " | ").Append(t.Length > 60 ? t.Substring(0, 60) : t);
            return "floating-element-root exists=true visibleChildren=" + visible + " texts=[" + sb + "]";
        }

        private static void Collect(VisualElement el, int depth, List<string> texts)
        {
            if (el == null || depth > 30 || texts.Count >= 20) return;
            string t = Panels.Safe(() => Ui.Text(el), null);
            if (!string.IsNullOrWhiteSpace(t)) texts.Add(t.Replace("\n", " ").Trim());
            int n = Panels.Safe(() => el.hierarchy.childCount, 0);
            for (int i = 0; i < n; i++) Collect(el.hierarchy.ElementAt(i), depth + 1, texts);
        }
    }
}
