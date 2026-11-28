using System;
using System.Collections.Generic;
using System.Diagnostics;
using UnityEngine.UIElements;

namespace Fm27.Atlas
{
    // Builds one observation record (fm27-atlas-observation/1) for an element. It reads facts and runs no rule matcher: the join (inline / rule / markup / code,
    // with Cascade) is computed offline by tools/atlas_join.py from this record. A field the plugin did not read is absent or null, never inferred.
    internal static class Observer
    {
        public const string Schema = "fm27-atlas-observation/1";
        private const int MaxPath = 160;

        public static long Seq;

        public sealed class Result { public string Line; public int DescendantCount; public bool Partial; public List<VisualElement> FirstDescendants = new List<VisualElement>(); }

        public static Result Capture(VisualElement el, long? parentSeq, Stopwatch clock, double budgetMs, bool wantDescendants)
        {
            var res = new Result();
            long seq = ++Seq;
            var j = new Json().Obj();
            j.Key("schema").V(Schema).Key("seq").V(seq).Key("frame").V(UnityEngine.Time.frameCount)
             .Key("utc").V(DateTime.UtcNow.ToString("yyyy-MM-ddTHH:mm:ss.fffZ"));
            j.Key("parent_seq"); if (parentSeq.HasValue) j.V(parentSeq.Value); else j.Null();

            // element + path (root first, the element last, per-node classes and states)
            var chain = new List<VisualElement>();
            for (VisualElement a = el; a != null && chain.Count < MaxPath; a = ElementReader.Parent(a)) chain.Add(a);
            chain.Reverse();
            int bits = ElementReader.PseudoBits(el);
            j.Key("element").Obj().Key("name").V(el.name ?? "").Key("type").V(ElementReader.TypeName(el)).Key("classes").Strs(ElementReader.Classes(el));
            j.Key("pseudo_bits").V(bits).Key("path").Arr();
            foreach (VisualElement n in chain)
            {
                j.Obj().Key("type").V(ElementReader.TypeName(n)).Key("name").V(n.name ?? "").Key("classes").Strs(ElementReader.Classes(n))
                 .Key("states").Strs(ElementReader.States(ElementReader.PseudoBits(n))).EndObj();
            }
            j.EndArr().EndObj();

            j.Key("unread_states").Strs(new[] { "selected" });          // the PseudoStates enum has no Selected member on this build (logged at start)

            j.Key("resolvedStyle").Obj();
            foreach (var kv in ElementReader.Resolved(el)) j.Key(kv.Key).V(kv.Value);
            j.EndObj();
            j.Key("inline").Obj();
            foreach (var kv in ElementReader.Inline(el)) j.Key(kv.Key).V(kv.Value);
            j.EndObj();
            j.Key("text").V(ElementReader.Text(el));

            var g = SiGradient.Read(el);
            j.Key("gradient"); if (g.HasValue) j.Obj().Key("start").V(g.Value.start).Key("end").V(g.Value.end).Key("useCustomStyles").V(g.Value.useCustomStyles).EndObj(); else j.Null();

            // nearest instantiated asset (name and hash) walking up: a hint for the offline join, not the layout answer (the index decides that, by element name)
            j.Key("source");
            int up = 0; (string name, string hash)? src = null;
            for (VisualElement a = el; a != null && up < MaxPath; a = ElementReader.Parent(a), up++) { src = ElementReader.Source(a); if (src.HasValue) break; }
            if (src.HasValue) j.Obj().Key("name").V(src.Value.name).Key("hash").V(src.Value.hash).Key("levels_up").V(up).EndObj(); else j.Null();

            // descendants of the hovered element (test 3): a bounded breadth-first walk, depth 3, at most 200 nodes, stopped by the budget
            int count = 0; bool complete = true; var names = new List<string>();
            if (wantDescendants)
            {
                var queue = new Queue<(VisualElement, int)>();
                for (int i = 0, n = ElementReader.ChildCount(el); i < n; i++) queue.Enqueue((ElementReader.Child(el, i), 1));
                while (queue.Count > 0)
                {
                    if (count >= 200 || clock.Elapsed.TotalMilliseconds > budgetMs) { complete = false; break; }
                    var (d, depth) = queue.Dequeue();
                    count++;
                    if (names.Count < 40) names.Add(ElementReader.TypeName(d) + "#" + (d.name ?? ""));
                    if (res.FirstDescendants.Count < 64) res.FirstDescendants.Add(d);
                    if (depth < 3) for (int i = 0, n = ElementReader.ChildCount(d); i < n; i++) queue.Enqueue((ElementReader.Child(d, i), depth + 1));
                }
                if (queue.Count > 0) complete = false;
            }
            j.Key("descendants").Obj().Key("count").V(count).Key("depth").V(3).Key("complete").V(complete).Key("first").Strs(names).EndObj();
            res.DescendantCount = count;
            res.Partial = !complete || clock.Elapsed.TotalMilliseconds > budgetMs;
            j.Key("partial").V(res.Partial).Key("capture_ms").V(clock.Elapsed.TotalMilliseconds).EndObj();
            res.Line = j.ToString();
            return res;
        }
    }
}
