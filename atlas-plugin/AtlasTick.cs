using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Threading;
using UnityEngine;
using UnityEngine.UIElements;

namespace Fm27.Atlas
{
    // The callback only stores the target. Update does the work under its own budget and emits when the target changes. Propagation is never stopped.
    public sealed class AtlasTick : MonoBehaviour
    {
        public AtlasTick(IntPtr ptr) : base(ptr) { }

        private static readonly HashSet<long> Hooked = new HashSet<long>();
        private static VisualElement _target;
        private static long _lastKey;
        private int _scanIn;
        private static readonly ConcurrentQueue<string> Out = new ConcurrentQueue<string>();
        private static Thread _writer;
        private static volatile bool _stop;
        private static long _skipped, _emitted;

        internal static void StartWriter(string path)
        {
            _writer = new Thread(() =>
            {
                using (var w = new StreamWriter(path, true, new System.Text.UTF8Encoding(false)) { NewLine = "\n" })
                {
                    while (!_stop || !Out.IsEmpty)
                    {
                        if (Out.TryDequeue(out string line)) w.WriteLine(line); else { w.Flush(); Thread.Sleep(50); }
                    }
                    w.Flush();
                }
            }) { IsBackground = true, Name = "FM27Atlas-writer" };
            _writer.Start();
        }

        internal static void Enqueue(string line) { Out.Enqueue(line); }
        internal static void Stop() { _stop = true; }

        public void Update()
        {
            if (--_scanIn <= 0)
            {
                _scanIn = 120;
                foreach (VisualElement root in UiRoots.Find())
                {
                    if (!Hooked.Add(root.Pointer.ToInt64())) continue;
                    try
                    {
                        root.RegisterCallback<PointerMoveEvent>((EventCallback<PointerMoveEvent>)OnMove, TrickleDown.TrickleDown);
                        AtlasPlugin.Logger.LogInfo("[Atlas] PointerMoveEvent hooked on root " + root.name);
                    }
                    catch (Exception e)
                    {
                        AtlasPlugin.Logger.LogWarning("[Atlas] RegisterCallback<PointerMoveEvent> failed: " + e.GetType().Name + ": " + e.Message);
                    }
                }
            }

            VisualElement t = _target;
            if (t == null) return;
            long key = t.Pointer.ToInt64();
            if (key == _lastKey) return;
            _lastKey = key;
            try
            {
                var clock = Stopwatch.StartNew();
                double budget = AtlasPlugin.BudgetMs.Value;
                var r = Observer.Capture(t, null, clock, budget, true);
                Enqueue(r.Line);
                _emitted++;
                long parent = Observer.Seq;
                int limit = AtlasPlugin.DescendantObservations.Value;
                if (limit > 0 && r.DescendantCount >= 5)
                {
                    int n = 0;
                    foreach (VisualElement d in r.FirstDescendants)
                    {
                        if (n >= limit || clock.Elapsed.TotalMilliseconds > budget) { _skipped++; break; }
                        Enqueue(Observer.Capture(d, parent, clock, budget, false).Line);
                        n++;
                    }
                }
            }
            catch (Exception e)
            {
                AtlasPlugin.Logger.LogWarning("[Atlas] capture failed: " + e.GetType().Name + ": " + e.Message);
            }
        }

        // Stores the target only. No reads, no allocation beyond the cast, no StopPropagation, no PreventDefault.
        private static void OnMove(PointerMoveEvent evt)
        {
            try { VisualElement v = evt.target?.TryCast<VisualElement>(); if (v != null) _target = v; } catch { }
        }
    }
}
