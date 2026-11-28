using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Text.Json;
using Il2CppInterop.Runtime;
using UnityEngine;
using UObject = UnityEngine.Object;

namespace Crimson.Inspector
{
    // Y5: open one sub-tab by the *serialized* PanelID.m_id (uint), optionally overriding the object id.
    // Lookup is read-only; the single write is the game's own GameWorldTabsAndBookmarksModule.OpenSubtab.
    // Every IL2CPP read is wrapped in Panels.Safe so a missing/bound-less field is a fault, never a native crash.
    //
    // LT2 A2: the PanelID is resolved FIRST (registry -> FindObjectsOfTypeAll -> Addressables by the
    // m_panelIDRef.m_AssetGUID from LT1 v3 A2), then the objectUniqueID is resolved, and BOTH results are
    // reported in the log, in any refusal detail and in the reply. `current-ids` exposes the module's
    // current object id and active panel so the caller can probe from the screen that supplies the id.
    internal static class OpenSubtab
    {
        internal const int InvalidObjectID = unchecked((int)0xffffffff);

        // LT1 v3 A2 (findings/LT1-A1-A2.md, section 2): the m_panelIDRef.m_AssetGUID keys resolved through
        // ui-panelids_assets_all.bundle's AssetBundle.m_Container to these exact PanelID.m_id values.
        // These are the ONLY GUIDs with a confirmed id chain; an unmatched m_id never loads an arbitrary key.
        internal static readonly Dictionary<uint, string> PanelIdGuids = new Dictionary<uint, string>
        {
            { 3051211776u, "9d324a9fbee18304cb7dbac45ecc0ee9" },   // ClubProfileCard
            { 5585921u,    "bfe8536ad46ef054cb5682ca44d91b0c" },   // ClubFinancesCard
        };

        // A loaded AssetReference handle must stay alive for the game to keep using the asset. We never Release it.
        private static readonly List<object> _addressableHandles = new List<object>();

        internal static object Invoke(JsonElement p)
        {
            // LT3 A1: `open-subtab <m_id> --dry-run` resolves both ids and returns without opening. It is a
            // read-only probe, so it does not need the write gate; the real open path below keeps the exact
            // same gate as navigate / profile-subpage / quit.
            bool dryRun = DryRunRequested(p);
            if (!dryRun) Actions.RequireActions();

            // m_id can exceed int.MaxValue (ClubProfileCard = 3051211776), so it must be parsed as uint.
            if (!Tools.TryUInt(p, "m_id", out uint mid) && !Tools.TryUInt(p, "id", out mid))
                throw Refuse("bad_request", "open-subtab needs m_id: the PanelID.m_id (uint, decimal or 0x hex); objectUniqueID not checked");
            if (mid == 0) throw Refuse("bad_request", "m_id must be non-zero; objectUniqueID not checked");

            SI.Bindable.PanelManager pm = PanelRuntime.Manager();
            if (pm == null) throw Refuse("panel_manager_missing", "SI.Bindable.PanelManager singleton is not available; objectUniqueID not checked");

            // A3: the registry (PanelManager.Panels) holds only loaded panels, so an unopened sub-page can be
            // absent there. Try it first, then enumerate every loaded PanelID asset, then (LT2 A2) load the
            // asset through Addressables by its confirmed m_panelIDRef.m_AssetGUID. The matched route is logged
            // and returned so a sweep can prove which lookup resolved the request.
            string panelRoute = "registry";
            string guidUsed = null;
            string reqGuid = Tools.Str(p, "guid", null);
            bool allowNone = Tools.Bool(p, "allowNone", false);
            SI.Bindable.PanelID pid = FindPanelId(pm, mid);
            if (pid == null)
            {
                pid = FindPanelIdAll(mid);
                panelRoute = "FindObjectsOfTypeAll";
            }
            if (pid == null)
            {
                pid = FindPanelIdAddressables(mid, reqGuid, out guidUsed);
                if (pid != null) panelRoute = "Addressables";
            }
            string panelName = pid == null ? null : Panels.Safe(() => pid.name, null) ?? mid.ToString(CultureInfo.InvariantCulture);
            var panelResult = new Dictionary<string, object>
            {
                ["resolved"] = pid != null,
                ["m_id"] = mid,
                ["panel"] = panelName,
                ["route"] = pid == null ? null : panelRoute,
                ["assetGuid"] = guidUsed,
                ["routesTried"] = new[] { "registry", "FindObjectsOfTypeAll", "Addressables" },
            };

            global::GameWorldTabsAndBookmarksModule mod = Module();

            // A2: resolve the object id AFTER the PanelID, but resolve it independently so both results can be
            // reported even when one of them fails. A present objectUniqueID wins; otherwise the module's
            // current secondary-tab state is used (the field OpenSubtab itself compares param_3 against).
            int objectUniqueID;
            string oidSource;
            if (Tools.TryInt(p, "objectUniqueID", out objectUniqueID))
                oidSource = "request";
            else if (mod != null)
            {
                objectUniqueID = Panels.Safe(() => mod.m_currentSecondaryTabObjectUniqueID, InvalidObjectID);
                oidSource = "module.m_currentSecondaryTabObjectUniqueID";
            }
            else
            {
                objectUniqueID = InvalidObjectID;
                oidSource = "unavailable: module_missing";
            }
            bool oidChecked = oidSource != "unavailable: module_missing";
            bool oidValid = oidChecked && objectUniqueID != InvalidObjectID;
            var oidResult = new Dictionary<string, object>
            {
                ["resolved"] = oidValid,
                ["objectUniqueID"] = objectUniqueID,
                ["objectUniqueIDHex"] = "0x" + ((uint)objectUniqueID).ToString("x8", CultureInfo.InvariantCulture),
                ["source"] = oidSource,
                ["checked"] = oidChecked,
                ["invalidSentinel"] = oidChecked && objectUniqueID == InvalidObjectID,
            };

            string before = ActivePanel(mod, pm);
            string actionPhrase = dryRun ? "NOT calling OpenSubtab (dry-run)" : "calling OpenSubtab";
            // A3/A2: the pre-write log carries BOTH resolutions, the lookup route, the object id source and the
            // source screen, so a sweep can tie the write back to the screen that requested it. LT3 A1: the
            // phrase states whether the write actually follows, so a dry-run is never logged as an open.
            InspectorPlugin.Logger?.LogInfo("[Inspector] open-subtab: m_id=" + mid.ToString(CultureInfo.InvariantCulture) +
                " panel=" + panelName + " panelLookupRoute=" + panelRoute +
                " panelIdResolution=" + PanelText(panelResult) +
                " objectUniqueID=" + objectUniqueID.ToString(CultureInfo.InvariantCulture) +
                " (" + oidSource + ") objectIdResolution=" + OidText(oidResult) +
                " sourceScreen=" + before + " secondaryTab=true; " + actionPhrase + "; activePanel before=" + before);

            // LT3 A1 dry-run: everything above already resolved the PanelID (with its route) and the
            // objectUniqueID (with its source). Report them and stop: no module write, no deferred result.
            if (dryRun)
            {
                string detail = "dry-run m_id=" + mid.ToString(CultureInfo.InvariantCulture) +
                    "; panelId=" + PanelText(panelResult) + "; objectId=" + OidText(oidResult) +
                    "; panelLookupRoute=" + (pid == null ? "(none)" : panelRoute) +
                    "; objectUniqueIDSource=" + oidSource;
                if (pid == null)
                    throw Refuse("dry_run_panel_id_not_found", detail);
                if (mod == null)
                    throw Refuse("dry_run_module_missing", detail);
                if (objectUniqueID == InvalidObjectID)
                    throw Refuse("dry_run_invalid_object_id", detail);
                InspectorPlugin.Logger?.LogInfo("[Inspector] open-subtab dry-run: resolved m_id=" +
                    mid.ToString(CultureInfo.InvariantCulture) + " panel=" + panelName +
                    " panelLookupRoute=" + panelRoute + " objectUniqueID=" +
                    objectUniqueID.ToString(CultureInfo.InvariantCulture) + " (" + oidSource +
                    ") sourceScreen=" + before + "; NOT calling OpenSubtab");
                return new Dictionary<string, object>
                {
                    ["mode"] = "dry-run",
                    ["m_id"] = mid,
                    ["panel"] = panelName,
                    ["panelLookupRoute"] = pid == null ? null : panelRoute,
                    ["routesTried"] = new[] { "registry", "FindObjectsOfTypeAll", "Addressables" },
                    ["assetGuid"] = guidUsed,
                    ["objectUniqueID"] = objectUniqueID,
                    ["objectUniqueIDHex"] = "0x" + ((uint)objectUniqueID).ToString("x8", CultureInfo.InvariantCulture),
                    ["objectUniqueIDSource"] = oidSource,
                    ["panelIdResolution"] = panelResult,
                    ["objectIdResolution"] = oidResult,
                    ["sourceScreen"] = before,
                    ["opened"] = false,
                    ["note"] = "dry-run: no OpenSubtab call; nothing was opened",
                };
            }

            if (pid == null)
                throw Refuse("panel_id_not_found", "no PanelID (registry, FindObjectsOfTypeAll or Addressables) has m_id=" +
                    mid.ToString(CultureInfo.InvariantCulture) + "; panelId=" + PanelText(panelResult) +
                    "; objectId=" + OidText(oidResult));
            if (mod == null)
                throw Refuse("module_missing", "no live GameWorldTabsAndBookmarksModule ScriptableObject; panelId=" +
                    PanelText(panelResult) + "; objectId=" + OidText(oidResult));
            if (objectUniqueID == InvalidObjectID && !allowNone)
                throw Refuse("invalid_object_id", "objectUniqueID is 0xffffffff (InvalidObjectID) from " + oidSource +
                    "; panelId=" + PanelText(panelResult) + "; objectId=" + OidText(oidResult));

            try
            {
                mod.OpenSubtab(pid, objectUniqueID, true);
            }
            catch (Exception ex)
            {
                throw Refuse("open_subtab_error", ex.GetType().Name + ": " + ex.Message + "; panelId=" + PanelText(panelResult));
            }

            // OpenSubtab queues an event rather than switching panels inside the call, so observe the result
            // a few frames later on the same main thread instead of reporting a stale panel name.
            var d = new Deferred();
            var clock = Stopwatch.StartNew();
            d.Step = () =>
            {
                if (clock.ElapsedMilliseconds < 500) return;
                string after = ActivePanel(mod, pm);
                InspectorPlugin.Logger?.LogInfo("[Inspector] open-subtab: result active panel=" + after +
                    " (before=" + before + ") ms=" + clock.ElapsedMilliseconds.ToString(CultureInfo.InvariantCulture));
                d.Result = new Dictionary<string, object>
                {
                    ["m_id"] = mid,
                    ["panel"] = panelName,
                    ["objectUniqueID"] = objectUniqueID,
                    ["objectUniqueIDSource"] = oidSource,
                    ["panelLookupRoute"] = panelRoute,
                    ["panelIdResolution"] = panelResult,
                    ["objectIdResolution"] = oidResult,
                    ["sourceScreen"] = before,
                    ["secondaryTab"] = true,
                    ["activePanelBefore"] = before,
                    ["activePanel"] = after,
                    ["waitedMs"] = clock.ElapsedMilliseconds,
                };
                d.Done = true;
            };
            return d;
        }

        // A2: read-only state of the module for the probe. No write, no AllowActions gate (the shared
        // Tools.Run main-thread dispatcher still applies). Run open-subtab from the screen that supplies this id.
        internal static object CurrentIds(JsonElement p)
        {
            SI.Bindable.PanelManager pm = PanelRuntime.Manager();
            global::GameWorldTabsAndBookmarksModule mod = Module();
            int current = Panels.Safe(() => mod.m_currentSecondaryTabObjectUniqueID, InvalidObjectID);
            string active = mod == null ? "(none)" : ActivePanel(mod, pm);
            return new Dictionary<string, object>
            {
                ["tool"] = "current-ids",
                ["moduleAvailable"] = mod != null,
                ["panelManagerAvailable"] = pm != null,
                ["m_currentSecondaryTabObjectUniqueID"] = current,
                ["objectUniqueIDHex"] = "0x" + ((uint)current).ToString("x8", CultureInfo.InvariantCulture),
                ["objectUniqueIDValid"] = mod != null && current != InvalidObjectID,
                ["activePanel"] = active,
                ["usage"] = "run open-subtab with m_id from the screen that supplies this id; omit objectUniqueID to use this value",
                ["filter"] = Tools.Str(p, "panel", null),
            };
        }

        // LT3 A1: every read of these report dictionaries goes through Field(...). A key that is not present
        // now becomes a named fault ('reply_shape_mismatch') instead of a raw KeyNotFoundException. This also
        // fixes the LT2 crash: OidText used to index d["valid"] while oidResult stores that flag as "resolved".
        private static object Field(Dictionary<string, object> d, string key, string context)
        {
            object value;
            if (d == null || !d.TryGetValue(key, out value))
                throw Refuse("reply_shape_mismatch", context + " reply is missing key '" + key + "'");
            return value;
        }

        private static string PanelText(Dictionary<string, object> d)
        {
            object guid = Field(d, "assetGuid", "panelId");
            return "resolved=" + Field(d, "resolved", "panelId") + ",name=" + Field(d, "panel", "panelId") +
                ",route=" + Field(d, "route", "panelId") + ",m_id=" + Field(d, "m_id", "panelId") +
                (guid == null ? "" : ",guid=" + guid);
        }

        private static string OidText(Dictionary<string, object> d) =>
            // the flag is stored as "resolved" in oidResult (CurrentIds exposes the alias objectUniqueIDValid)
            "valid=" + Field(d, "resolved", "objectId") + ",value=" + Field(d, "objectUniqueID", "objectId") +
            ",hex=" + Field(d, "objectUniqueIDHex", "objectId") + ",source=" + Field(d, "source", "objectId");

        // The scanner CLI spells the flag `--dry-run`; the pipe only sees a JSON object. Accept every spelling
        // a caller may use, as a JSON bool or the string "true"/"1", and never treat a missing key as set.
        private static bool DryRunRequested(JsonElement p)
        {
            if (p.ValueKind != JsonValueKind.Object) return false;
            foreach (string key in new[] { "--dry-run", "dry-run", "dry_run", "dryRun", "dryrun" })
            {
                if (Tools.Bool(p, key, false)) return true;
                string s = Tools.Str(p, key, null);
                if (s != null && (string.Equals(s, "true", StringComparison.OrdinalIgnoreCase) || s == "1")) return true;
            }
            return false;
        }

        private static ToolFault Refuse(string kind, string detail)
        {
            InspectorPlugin.Logger?.LogWarning("[Inspector] open-subtab refused: " + detail);
            return new ToolFault(kind, detail);
        }

        // PanelID.m_id is a serialized uint field (getter 0x2c2b00, decompiled/2c2b00.c); the PanelManager's
        // Panels list is the live registry of every loaded PanelID asset. This is the m_id -> object route.
        internal static SI.Bindable.PanelID FindPanelId(SI.Bindable.PanelManager pm, uint mid)
        {
            var list = Panels.Safe(() => pm.Panels, null);
            if (list == null) return null;
            for (int i = 0; i < list.Count; i++)
            {
                SI.Bindable.PanelID pid = list[i];
                if (pid == null) continue;
                if (Panels.Safe(() => pid.m_id, 0u) == mid) return pid;
            }
            return null;
        }

        // A3 fallback: PanelManager.Panels contains only *loaded* panels, so an unopened sub-page can yield
        // panel_id_not_found from the registry route alone. Enumerating every loaded PanelID asset reaches those
        // too. Same defensive pattern as Module(): typed Il2CppType.Of<T>() + TryCast<T>(), all reads via Panels.Safe.
        internal static SI.Bindable.PanelID FindPanelIdAll(uint mid)
        {
            try
            {
                var all = UObject.FindObjectsOfTypeAll(Il2CppType.Of<SI.Bindable.PanelID>());
                if (all != null)
                    for (int i = 0; i < all.Count; i++)
                    {
                        UObject obj = all[i];
                        if (obj == null) continue;
                        SI.Bindable.PanelID pid = obj.TryCast<SI.Bindable.PanelID>();
                        if (pid == null) continue;
                        if (Panels.Safe(() => pid.m_id, 0u) == mid) return pid;
                    }
            }
            catch (Exception) { }
            return null;
        }

        // LT2 A2 third route: only when both in-memory routes miss, load the PanelID through Addressables using
        // the m_panelIDRef.m_AssetGUID confirmed in LT1 v3 A2. A GUID with no confirmed id chain is never tried,
        // and a loaded asset whose m_id differs is never returned. Nothing is released: the asset must stay loaded.
        internal static SI.Bindable.PanelID FindPanelIdAddressables(uint mid, string reqGuid, out string guid)
        {
            guid = null;
            string key = null;
            if (PanelIdGuids.TryGetValue(mid, out string mapped) && !string.IsNullOrEmpty(mapped))
                key = mapped;
            else if (!string.IsNullOrWhiteSpace(reqGuid) && reqGuid.Trim().Length == 32)
                key = reqGuid.Trim();
            if (string.IsNullOrEmpty(key)) return null;
            guid = key;
            try
            {
                var handle = UnityEngine.AddressableAssets.Addressables.LoadAssetAsync<SI.Bindable.PanelID>(key);
                if (!handle.IsValid()) return null;
                _addressableHandles.Add(handle);                 // keep the loaded asset alive; never Release it
                SI.Bindable.PanelID pid = handle.WaitForCompletion();
                if (pid == null) return null;
                if (Panels.Safe(() => pid.m_id, 0u) != mid) return null;   // never open a different panel
                return pid;
            }
            catch (Exception e)
            {
                InspectorPlugin.Logger?.LogWarning("[Inspector] open-subtab Addressables load failed for guid " +
                    key + ": " + e.GetType().Name);
                return null;
            }
        }

        // The module is a UnityEngine.ScriptableObject, not a ManualSingleton. Resources' object enumeration
        // (Object.FindObjectsOfTypeAll(Type)) is the route that finds the one loaded module asset.
        internal static global::GameWorldTabsAndBookmarksModule Module()
        {
            try
            {
                var all = UObject.FindObjectsOfTypeAll(Il2CppType.Of<global::GameWorldTabsAndBookmarksModule>());
                if (all != null)
                    for (int i = 0; i < all.Count; i++)
                    {
                        UObject obj = all[i];
                        if (obj == null) continue;
                        global::GameWorldTabsAndBookmarksModule mod = obj.TryCast<global::GameWorldTabsAndBookmarksModule>();
                        if (mod != null) return mod;
                    }
            }
            catch (Exception) { }
            return null;
        }

        private static string ActivePanel(global::GameWorldTabsAndBookmarksModule mod, SI.Bindable.PanelManager pm)
        {
            string name = Panels.Safe(() => mod.m_currentOpenPanel.Value?.name, null);
            if (!string.IsNullOrEmpty(name)) return name;
            var panels = new Il2CppSystem.Collections.Generic.List<SI.Bindable.Panel>();
            try
            {
                pm.GetAllOpenPanels(panels);
                for (int i = panels.Count - 1; i >= 0; i--)
                {
                    name = Panels.Safe(() => panels[i]?.PanelID?.name, null);
                    if (!string.IsNullOrEmpty(name)) return name;
                }
            }
            catch (Exception) { }
            return "(none)";
        }
    }
}
