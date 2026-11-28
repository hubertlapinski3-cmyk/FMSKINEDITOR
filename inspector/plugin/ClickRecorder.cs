using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using System.Text.RegularExpressions;
using BepInEx.Configuration;
using UnityEngine.UIElements;

namespace Crimson.Inspector
{
    // 0.2.14: RECORD-CLICKS MODE (off by default). A trickle-down pointer-down handler on every live UI root logs
    // the exact identity of whatever the OWNER clicks, so his real exit (button, dialog, Yes) is recorded when he
    // closes the game by hand. It never dispatches an event, never stops propagation and never clicks anything;
    // with the mode off no handler is registered at all.
    //
    // Output: <folder>/clicks-YYYYMMDD.jsonl, one JSON object per left pointer-down. The default folder is outside
    // the repository (rea-game-derived/clicks). Enabled by [Inspector] RecordClicks = true at start-up or by the
    // `record_clicks {enabled:true}` tool at runtime.
    internal static class ClickRecorder
    {
        internal const string DefaultFolder = @"%USERPROFILE%\Documents\FMSKINSTUDIO\rea-game-derived\clicks";

        private sealed class PendingClick
        {
            internal DateTime Due;
            internal Dictionary<string, object> Record;
        }

        private static ConfigEntry<bool> _enabled;
        private static ConfigEntry<string> _folder;
        private static readonly HashSet<long> Hooked = new HashSet<long>();
        private static readonly List<PendingClick> Pending = new List<PendingClick>();
        private static bool _overrideOn;
        private static string _overrideFolder;
        private static string _session = DateTime.Now.ToString("yyyyMMdd-HHmmss");
        private static long _count;

        internal static void Bind(ConfigFile config)
        {
            _enabled = config.Bind("Inspector", "RecordClicks", false,
                "Record every element the owner clicks (pointer-down) as JSONL outside the repo. Off by default; never clicks.");
            _folder = config.Bind("Inspector", "ClickLogFolder", DefaultFolder,
                "Folder for clicks-YYYYMMDD.jsonl. Must be outside the game and repository.");
        }

        internal static bool Enabled =>
            !string.IsNullOrEmpty(_overrideFolder) ? _overrideOn : (_enabled != null && _enabled.Value);

        internal static string Folder
        {
            get
            {
                string f = !string.IsNullOrEmpty(_overrideFolder) ? _overrideFolder
                    : (_folder != null && !string.IsNullOrWhiteSpace(_folder.Value) ? _folder.Value : DefaultFolder);
                return f;
            }
        }

        // V1b: every session writes into a dated subfolder under the fixed ClickLogFolder.
        internal static string SessionFolder => Path.Combine(Folder, _session);

        internal static object Set(bool enabled, string folder, bool capture = true)
        {
            ClickCapture.Enabled = capture;
            _overrideOn = enabled;
            _overrideFolder = string.IsNullOrWhiteSpace(folder) ? Folder : folder;
            if (enabled) Hooked.Clear();               // re-register on the next frame
            InspectorPlugin.Logger?.LogInfo("[Inspector] record-clicks " + (enabled ? "ON" : "OFF") + " -> " + Folder);
            return Describe();
        }

        internal static object Describe()
        {
            return new Dictionary<string, object>
            {
                ["enabled"] = Enabled,
                ["captureAfterClick"] = ClickCapture.Enabled,
                ["folder"] = Folder,
                ["file"] = Path.Combine(SessionFolder, "clicks-" + DateTime.Now.ToString("yyyyMMdd") + ".jsonl"),
                ["events"] = _count,
                ["hooks"] = Hooked.Count,
                ["rule"] = "left pointer-down only; logs identity; never dispatches, stops or clicks",
            };
        }

        // Called once per frame from InspectorTick while enabled; registers newly created roots only.
        internal static void EnsureHooked()
        {
            FlushPending();
            if (!Enabled) return;
            Dictionary<string, object> done = ClickCapture.Tick();   // X1: one capture step per frame
            if (done != null) { Complete(done); Write(done); }
            try
            {
                foreach (Ui.Root root in Ui.Roots())
                {
                    long key = root.Element.Pointer.ToInt64();
                    if (!Hooked.Add(key)) continue;
                    root.Element.RegisterCallback<PointerDownEvent>(
                        new Action<PointerDownEvent>(OnPointerDown), TrickleDown.TrickleDown);
                }
            }
            catch (Exception e)
            {
                InspectorPlugin.Logger?.LogWarning("[Inspector] record-clicks hook failed: " + e.Message);
            }
        }

        // 0.2.17: the click line is completed 1.5 s later so it can carry the panels the click opened/closed.
        private static void FlushPending()
        {
            if (Pending.Count == 0) return;
            DateTime now = DateTime.UtcNow;
            for (int i = 0; i < Pending.Count;)
            {
                if (Pending[i].Due > now) { i++; continue; }
                Dictionary<string, object> rec = Pending[i].Record;
                Complete(rec);
                Write(rec);
                Pending.RemoveAt(i);
            }
        }

        private static void Complete(Dictionary<string, object> rec)
        {
            var before = rec["panelsBefore"] as List<string> ?? new List<string>();
            var after = OpenPanelAssets();
            rec["panelsAfter"] = after;
            rec["panelsOpened"] = after.FindAll(x => !before.Contains(x));
            rec["panelsClosed"] = before.FindAll(x => !after.Contains(x));
        }

        // The game's panelAsset names (PanelID?.name), sorted; the panelId (panel.name) is deliberately NOT used here.
        private static List<string> OpenPanelAssets()
        {
            var names = new List<string>();
            try
            {
                SI.Bindable.PanelManager pm = PanelRuntime.Manager();
                if (pm == null) return names;
                var panels = new Il2CppSystem.Collections.Generic.List<SI.Bindable.Panel>();
                pm.GetAllOpenPanels(panels);
                for (int i = 0; i < panels.Count; i++)
                {
                    SI.Bindable.Panel panel = panels[i];
                    if (panel == null) continue;
                    string n = Panels.Safe(() => panel.PanelID?.name, null);
                    if (string.IsNullOrEmpty(n)) n = Panels.Safe(() => panel.name, null);
                    if (!string.IsNullOrEmpty(n) && !names.Contains(n)) names.Add(n);
                }
            }
            catch (Exception) { }
            names.Sort();
            return names;
        }

        private static void Write(Dictionary<string, object> rec)
        {
            string folder = SessionFolder;
            Directory.CreateDirectory(folder);
            string file = Path.Combine(folder, "clicks-" + DateTime.Now.ToString("yyyyMMdd") + ".jsonl");
            File.AppendAllText(file, JsonSerializer.Serialize(rec) + Environment.NewLine);
            _count++;
        }

        private static void OnPointerDown(PointerDownEvent evt)
        {
            try
            {
                if (!Enabled || evt == null || evt.button != 0) return;
                VisualElement el = evt.target == null ? null : evt.target.TryCast<VisualElement>();
                if (el == null) return;

                var classes = Ui.Classes(el);
                string text = Ui.Text(el);
                if (string.IsNullOrEmpty(text)) text = Panels.TextBelow(el, 2);
                var rec = new Dictionary<string, object>
                {
                    ["ts"] = DateTimeOffset.Now.ToString("o"),
                    ["source"] = "owner-click",
                    ["panel"] = PanelIdOf(el, out string asset),
                    ["panelAsset"] = asset,
                    ["path"] = Panels.Safe(() => Ui.PathOf(el, Ui.Roots(), out _), null),
                    ["name"] = el.name ?? "",
                    ["type"] = Panels.Safe(() => Ui.TypeName(el), ""),
                    ["classes"] = classes,
                    ["text"] = text,
                    ["label"] = Panels.Safe(() => Ui.Label(el, classes), ""),
                    ["button"] = evt.button,
                    ["clickCount"] = evt.clickCount,
                    ["panelsBefore"] = OpenPanelAssets(),
                };
                Match link = Regex.Match(text ?? "", "<link=\"([^\"]+)\"");
                if (link.Success)
                {
                    rec["textLinkId"] = link.Groups[1].Value;
                    rec["textPlain"] = Regex.Replace(text ?? "", "<[^>]*>", "");
                }
                if (ClickCapture.Enabled)
                {
                    Dictionary<string, object> dropped = ClickCapture.Begin(rec);   // X1: the line is written when the capture ends
                    if (dropped != null) { Complete(dropped); Write(dropped); }
                }
                else Pending.Add(new PendingClick { Due = DateTime.UtcNow.AddSeconds(1.5), Record = rec });
            }
            catch (Exception)
            {
                // recording must never disturb the click
            }
        }

        private static string PanelIdOf(VisualElement el, out string asset)
        {
            asset = null;
            for (VisualElement a = el; a != null; a = a.hierarchy.parent)
            {
                SI.Bindable.Panel panel = Panels.Safe(() => a.TryCast<SI.Bindable.Panel>(), null);
                if (panel == null) continue;
                asset = Panels.Safe(() => panel.PanelID?.name, null);
                string id = Panels.Safe(() => panel.name, null);
                return string.IsNullOrEmpty(id) ? asset : id;
            }
            return "(no panel)";
        }
    }
}
