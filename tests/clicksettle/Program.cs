using System;
using Crimson.Inspector;

static void Check(bool ok, string what) { if (!ok) { Console.Error.WriteLine("FAIL " + what); Environment.Exit(1); } }

// settled after a 1 s quiet period (changes at 0 and 500 ms restart it)
var s = new ClickSettle(0, "a");
Check(s.Observe(250, "a") == null, "quiet 250 ms is not settled");
Check(s.Observe(500, "b") == null, "change restarts the quiet period");
Check(s.Observe(1400, "b") == null, "900 ms since the change is not settled");
Check(s.Observe(1500, "b") == "settled", "1 s since the change is settled");
Check(s.Elapsed(1500) == 1500, "settle time is measured from the click");

// timeout at 6 s when the screen never stops changing
var t = new ClickSettle(0, "0");
string v = null;
for (long ms = 250; ms <= 6000 && v == null; ms += 250) v = t.Observe(ms, "x" + ms);
Check(v == "timeout", "a screen that keeps changing times out");
Check(t.Elapsed(6000) == 6000, "timeout at 6000 ms");
Check(new ClickSettle(0, "0").Observe(5999, "y") == null, "6 s not yet reached with a fresh change");
// a pending capture is cut off by a new click and handed back as dropped
var slot = new PendingSlot<string>();
Check(slot.Replace("click1") == null, "first click has nothing to drop");
Check(slot.Replace("click2") == "click1", "a new click drops the pending capture");
Check(slot.Current == "click2", "the new click is now pending");
slot.Clear();
Check(slot.Replace("click3") == null, "a finished capture is not dropped");
Console.WriteLine("ok");
