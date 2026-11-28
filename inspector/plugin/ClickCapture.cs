using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using UnityEngine;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // X1: capture-after-click. After an owner click, sample the open panels + their texts every 250 ms until they
    // have been quiet for 1 s (max 6 s), then write, one step per frame: the text capture, one panel tree per open
    // panel (the same panel_tree data measure_all_hosts reads) and a full-size screenshot. Never blocks a frame beyond
    // one bounded sample or one panel walk; never clicks.
    internal static class ClickCapture
    {
        internal static bool Enabled = true;
        private const int SampleMs = 250;

        private sealed class Job
        {
            internal int N;
            internal Dictionary<string, object> Record;
            internal Stopwatch Clock = Stopwatch.StartNew();
            internal ClickSettle Settle;
            internal long LastSample = -SampleMs;
            internal object LastIndex;
            internal string Verdict;
            internal long SettleMs;
            internal List<string> PanelIds;
            internal int Step;
            internal bool FloatingDone;
            internal List<string> Files = new List<string>();
        }

        private static readonly PendingSlot<Job> Slot = new PendingSlot<Job>();
        private static Job _job => Slot.Current;
        private static int _n;

        // A new click: a pending capture is dropped (its line is written as "dropped-by-new-click"); returns it or null.
        internal static Dictionary<string, object> Begin(Dictionary<string, object> record)
        {
            if (!Enabled) return null;
            _n++;
            record["captureN"] = _n;
            Job old = Slot.Replace(new Job { N = _n, Record = record });
            if (old == null) return null;
            old.Record["captureState"] = "dropped-by-new-click";
            old.Record["captureFiles"] = old.Files;
            return old.Record;
        }

        // Called every frame. Returns the finished record (to be written by the recorder) or null.
        internal static Dictionary<string, object> Tick()
        {
            Job j = _job;
            if (j == null) return null;
            try
            {
                if (j.Verdict == null)
                {
                    long now = j.Clock.ElapsedMilliseconds;
                    if (now - j.LastSample < SampleMs) return null;
                    j.LastSample = now;
                    var p = JsonDocument.Parse("{\"texts\":true,\"maxTexts\":8000,\"textMs\":400}");
                    j.LastIndex = Panels.Index(p.RootElement, new Budget(Stopwatch.StartNew(), 400));
                    string sig = Signature(j.LastIndex) + "|" + FloatingSignature();
                    if (j.Settle == null) { j.Settle = new ClickSettle(now, sig); return null; }
                    j.Verdict = j.Settle.Observe(now, sig);
                    if (j.Verdict == null) return null;
                    j.SettleMs = j.Settle.Elapsed(now);
                    j.PanelIds = PanelIds(j.LastIndex);
                    WriteJson(j, "texts", j.LastIndex);
                    return null;
                }
                if (!j.FloatingDone)
                {
                    j.FloatingDone = true;        // F1: the open dropdown's floating list, saved as its own file
                    object f = FloatingCapture(j.Record);
                    if (f != null) WriteJson(j, "floating", f);
                    return null;
                }
                if (j.Step < j.PanelIds.Count)
                {
                    string id = j.PanelIds[j.Step++];
                    try
                    {
                        var p = JsonDocument.Parse(JsonSerializer.Serialize(new Dictionary<string, object>
                            { ["id"] = id, ["maxNodes"] = 20000, ["maxMs"] = 1500 }));
                        WriteJson(j, "tree-" + Ui.SafeFile(id), Panels.Tree(p.RootElement, new Budget(Stopwatch.StartNew(), 1500)));
                    }
                    catch (Exception e) { j.Files.Add("tree-" + id + ": " + e.GetType().Name); }
                    return null;
                }
                string png = Path.Combine(ClickRecorder.SessionFolder, "click-" + j.N.ToString("D3") + ".png");
                ScreenCapture.CaptureScreenshot(png);          // written by Unity at the end of this frame
                j.Files.Add(Path.GetFileName(png));
                return Finish(j, j.Verdict);
            }
            catch (Exception e)
            {
                InspectorPlugin.Logger?.LogWarning("[Inspector] click capture failed: " + e.Message);
                return Finish(j, "error: " + e.GetType().Name);
            }
        }

        private static Dictionary<string, object> Finish(Job j, string state)
        {
            Slot.Clear();
            j.Record["captureState"] = state;
            j.Record["settleMs"] = j.SettleMs;
            j.Record["captureFiles"] = j.Files;
            return j.Record;
        }

        private static void WriteJson(Job j, string kind, object data)
        {
            Directory.CreateDirectory(ClickRecorder.SessionFolder);
            string name = "click-" + j.N.ToString("D3") + "-" + kind + ".json";
            File.WriteAllText(Path.Combine(ClickRecorder.SessionFolder, name), JsonSerializer.Serialize(data));
            j.Files.Add(name);
        }

        // ---- F1: floating-element-root (where the game puts open dropdown lists) ----
        private static VisualElement _floating;

        private static VisualElement FloatingRoot()
        {
            if (_floating != null && Panels.Safe(() => _floating.panel != null, false)) return _floating;
            _floating = null;
            int seen = 0;
            foreach (Ui.Root root in Ui.Roots())
            {
                var queue = new Queue<VisualElement>();
                queue.Enqueue(root.Element);
                while (queue.Count > 0 && seen < 20000)
                {
                    VisualElement el = queue.Dequeue();
                    seen++;
                    if (el.name == "floating-element-root") return _floating = el;
                    int n = Panels.Safe(() => el.hierarchy.childCount, 0);
                    for (int i = 0; i < n; i++) queue.Enqueue(el.hierarchy.ElementAt(i));
                }
            }
            return null;
        }

        private static bool HasVisibleChildren(VisualElement root)
        {
            int n = Panels.Safe(() => root.hierarchy.childCount, 0);
            for (int i = 0; i < n; i++)
            {
                VisualElement c = root.hierarchy.ElementAt(i);
                if (Panels.Safe(() => Ui.SelfVisible(c), false)) return true;
            }
            return false;
        }

        // Every text under the floating root, in tree order: name, type, path relative to the root, text.
        private static List<object> FloatingTexts(VisualElement root)
        {
            var list = new List<object>();
            Collect(root, "", 0, list);
            return list;
        }

        private static void Collect(VisualElement el, string path, int depth, List<object> list)
        {
            if (el == null || depth > 30 || list.Count >= 400) return;
            string t = Panels.Safe(() => Ui.Text(el), null);
            if (!string.IsNullOrWhiteSpace(t))
                list.Add(new Dictionary<string, object> { ["name"] = el.name ?? "", ["type"] = Panels.Safe(() => Ui.TypeName(el), ""),
                                                          ["path"] = path, ["text"] = t });
            int n = Panels.Safe(() => el.hierarchy.childCount, 0);
            for (int i = 0; i < n; i++) Collect(el.hierarchy.ElementAt(i), path.Length == 0 ? i.ToString() : path + "/" + i, depth + 1, list);
        }

        private static string FloatingSignature()
        {
            VisualElement root = FloatingRoot();
            if (root == null || !HasVisibleChildren(root)) return "";
            return JsonSerializer.Serialize(FloatingTexts(root));
        }

        // null when there is no floating root or nothing visible in it (the record says which).
        private static object FloatingCapture(Dictionary<string, object> record)
        {
            VisualElement root = FloatingRoot();
            if (root == null) { record["floating"] = "root not found"; return null; }
            if (!HasVisibleChildren(root)) { record["floating"] = "empty"; return null; }
            List<object> texts = FloatingTexts(root);
            record["floating"] = "listed " + texts.Count + " texts";
            return new Dictionary<string, object>
            {
                ["rootPath"] = Panels.Safe(() => Ui.PathOf(root, Ui.Roots(), out _), null),
                ["texts"] = texts,
            };
        }

        private static List<string> PanelIds(object index)
        {
            var ids = new List<string>();
            if (index is Dictionary<string, object> d && d.TryGetValue("panels", out object po) && po is List<object> ps)
                foreach (object o in ps)
                    if (o is Dictionary<string, object> r && r.TryGetValue("id", out object id) && id is string s && s.Length > 0 && !ids.Contains(s))
                        ids.Add(s);
            return ids;
        }

        // Panel ids plus every panel's texts, hashed: equal signature = same screen content.
        private static string Signature(object index)
        {
            var sb = new StringBuilder();
            if (index is Dictionary<string, object> d && d.TryGetValue("panels", out object po) && po is List<object> ps)
                foreach (object o in ps)
                {
                    if (!(o is Dictionary<string, object> r)) continue;
                    sb.Append(r.TryGetValue("id", out object id) ? id : "?").Append('|');
                    if (r.TryGetValue("texts", out object t)) sb.Append(JsonSerializer.Serialize(t));
                    sb.Append('\n');
                }
            using (var sha = SHA1.Create())
                return Convert.ToBase64String(sha.ComputeHash(Encoding.UTF8.GetBytes(sb.ToString())));
        }
    }
}
