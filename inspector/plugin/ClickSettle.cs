namespace Crimson.Inspector
{
    // X1: pure settle decision for capture-after-click (no Unity types, so a plain dotnet test can compile it).
    // Settled = the signature (open panels + their texts) has not changed for QuietMs; timeout = MaxMs since the click.
    internal sealed class ClickSettle
    {
        internal const long QuietMs = 1000;
        internal const long MaxMs = 6000;
        private readonly long _start;
        private long _lastChange;
        private string _sig;

        internal ClickSettle(long nowMs, string sig) { _start = nowMs; _lastChange = nowMs; _sig = sig; }

        internal long Elapsed(long nowMs) => nowMs - _start;

        // null while still changing; "settled" or "timeout" once decided.
        internal string Observe(long nowMs, string sig)
        {
            if (sig != _sig) { _sig = sig; _lastChange = nowMs; }
            if (nowMs - _lastChange >= QuietMs) return "settled";
            if (nowMs - _start >= MaxMs) return "timeout";
            return null;
        }
    }

    // One capture at a time: a new click replaces the pending one and hands it back so it can be recorded as dropped.
    internal sealed class PendingSlot<T> where T : class
    {
        internal T Current { get; private set; }
        internal T Replace(T next) { T dropped = Current; Current = next; return dropped; }
        internal void Clear() { Current = null; }
    }
}
