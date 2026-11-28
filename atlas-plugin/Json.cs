using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace Fm27.Atlas
{
    // A minimal JSON writer: observations are small flat records, and a dependency is one more thing that can fail to load beside the Inspector.
    internal sealed class Json
    {
        private readonly StringBuilder _sb = new StringBuilder(2048);
        private bool _first = true;
        private readonly Stack<bool> _stack = new Stack<bool>();

        public override string ToString() => _sb.ToString();

        private void Sep() { if (_stack.Count > 0) { if (_stack.Peek()) _sb.Append(','); else { _stack.Pop(); _stack.Push(true); } } }
        public Json Obj() { Sep(); _sb.Append('{'); _stack.Push(false); return this; }
        public Json EndObj() { _sb.Append('}'); _stack.Pop(); return this; }
        public Json Arr() { Sep(); _sb.Append('['); _stack.Push(false); return this; }
        public Json EndArr() { _sb.Append(']'); _stack.Pop(); return this; }
        public Json Key(string k) { Sep(); Str(k); _sb.Append(':'); _stack.Pop(); _stack.Push(false); return this; }

        private void Str(string s)
        {
            _sb.Append('"');
            foreach (char c in s)
            {
                switch (c)
                {
                    case '"': _sb.Append("\\\""); break;
                    case '\\': _sb.Append("\\\\"); break;
                    case '\n': _sb.Append("\\n"); break;
                    case '\r': _sb.Append("\\r"); break;
                    case '\t': _sb.Append("\\t"); break;
                    default:
                        if (c < 0x20) _sb.Append("\\u").Append(((int)c).ToString("x4")); else _sb.Append(c);
                        break;
                }
            }
            _sb.Append('"');
        }

        public Json V(string s) { Sep(); if (s == null) _sb.Append("null"); else Str(s); return this; }
        public Json V(long n) { Sep(); _sb.Append(n.ToString(CultureInfo.InvariantCulture)); return this; }
        public Json V(double n) { Sep(); _sb.Append(n.ToString("0.###", CultureInfo.InvariantCulture)); return this; }
        public Json V(bool b) { Sep(); _sb.Append(b ? "true" : "false"); return this; }
        public Json Null() { Sep(); _sb.Append("null"); return this; }
        public Json Strs(IEnumerable<string> xs) { Arr(); foreach (string x in xs) V(x); return EndArr(); }
    }
}
