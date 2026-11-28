using System;
using System.IO;
using BepInEx;
using BepInEx.Configuration;
using BepInEx.Unity.IL2CPP;
using System.Runtime.Versioning;

[assembly: SupportedOSPlatform("windows")]

namespace Fm27.Atlas
{
    // Entry point. Distinct GUID and assembly name from FM27Inspector (app.hubert.fm27inspector); it never touches the Inspector's pipe or config, and writes only
    // outside the game folder. The plugin is a sensor: it records observations, and tools/atlas_join.py computes the joins.
    [BepInPlugin(Guid, "FM27 Atlas", Version)]
    public sealed class AtlasPlugin : BasePlugin
    {
        public const string Guid = "app.hubert.fm27atlas";
        public const string Version = "0.2.0-capture";
        internal static BepInEx.Logging.ManualLogSource Logger;
        internal static ConfigEntry<bool> Enabled;
        internal static ConfigEntry<string> OutputFolder;
        internal static ConfigEntry<double> BudgetMs;
        internal static ConfigEntry<int> DescendantObservations;

        public override void Load()
        {
            Logger = Log;
            Enabled = Config.Bind("Atlas", "Enabled", true, "Record hover observations (read-only).");
            OutputFolder = Config.Bind("Atlas", "OutputFolder", Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "FM27Atlas", "observations"),
                "Folder for observation files (JSON lines). Never inside the game folder.");
            BudgetMs = Config.Bind("Atlas", "MainThreadBudgetMs", 4.0, "Main-thread time budget per capture; descendant walks stop when it is spent.");
            DescendantObservations = Config.Bind("Atlas", "DescendantObservations", 8, "When the hovered element has at least 5 descendants, also record up to this many of them as separate observations (0 = off).");
            if (!Enabled.Value) { Log.LogInfo("[Atlas] disabled by config"); return; }

            Directory.CreateDirectory(OutputFolder.Value);
            string file = Path.Combine(OutputFolder.Value, "obs-" + DateTime.UtcNow.ToString("yyyyMMdd-HHmmss") + ".jsonl");
            AtlasTick.StartWriter(file);
            AtlasTick.Enqueue(new Json().Obj().Key("schema").V("fm27-atlas-session/1").Key("plugin").V(Guid).Key("version").V(Version)
                .Key("utc").V(DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ss.fffZ")).Key("budget_ms").V(BudgetMs.Value)
                .Key("descendant_observations").V(DescendantObservations.Value).Key("source_available").V(ElementReader.SourceAvailable)
                .Key("pseudo_states_enum").V(PseudoEnumNames()).EndObj().ToString());
            AddComponent<AtlasTick>();
            Log.LogInfo("[Atlas] " + Version + " loaded; observations -> " + file);
        }

        public override bool Unload() { AtlasTick.Stop(); return true; }

        // Evidence for the states decision: the member names of the enum behind VisualElement.m_PseudoStates on this build.
        private static string PseudoEnumNames()
        {
            try { return string.Join(",", Enum.GetNames(typeof(UnityEngine.UIElements.VisualElement).GetProperty("m_PseudoStates", System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance)?.PropertyType ?? typeof(int))); }
            catch (Exception e) { return "unreadable: " + e.GetType().Name; }
        }
    }
}
