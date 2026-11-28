"""Diagnostics for USS text, for the editor's markers. Facts come from the installed game's own sheets (the style index): the set of
properties it uses, the tokens it defines, the classes its selectors name. Severity: error = the game or the build will reject or
misread it; warning = probably a mistake; info = may be fine (a class can exist only in a layout).

Each item: {line, col, end_col, severity, code, message, suggest?}. `suggest` is a replacement for the highlighted text (a quick fix).

Multi-file skins (LBL1/GV-FIX1 A6): resolve_skin() follows @import url("relative.uss") chains from a native skin folder, so
per-sheet diagnostics see variables defined in any sheet of the same skin, a missing import file is an error with file and line,
and packaging warnings (a TESTING sheet shipped in a release, token hues that break the skin's accent family, global
border-width zeroing) are reported."""
import difflib
import json
import re
from collections import Counter
from pathlib import Path

from . import colour, projfmt
from . import token_patch as tp

HEX = re.compile(r"#(?:[0-9A-Fa-f]{3,4}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$")
NUM = re.compile(r"^-?(?:\d+\.?\d*|\.\d+)([a-zA-Z%]*)$")
UNITS_OK = {"", "px", "%", "deg", "grad", "rad", "turn", "s", "ms"}
VAR = re.compile(r"var\(\s*(--[\w-]+)")
CLASS = re.compile(r"\.([A-Za-z_][\w-]*)")
IMPORT = re.compile(r"@import\s+url\(\s*[\"']([^\"')]+)[\"']\s*\)\s*;?")


def facts(index):
    """(property names, token names, class names) the game's sheets use. Cached on the index object."""
    f = getattr(index, "_ussdiag_facts", None)
    if f is None:
        props, tokens, classes = set(), set(), set()
        for sh in index.sheets:
            for r in sh["rules"]:
                for s in r["s"]:
                    classes.update(CLASS.findall(s))
                for name, _, _ in r["p"]:
                    (tokens if name.startswith("--") else props).add(name)
        f = (props, tokens | set(index.defs), classes)
        index._ussdiag_facts = f
    return f


def _find(text_lines, line, needle, start=0):
    """1-based (col, end_col) of needle on the given 1-based line, or (1, len) when it is not found."""
    s = text_lines[line - 1] if 0 < line <= len(text_lines) else ""
    i = s.find(needle, start)
    return (i + 1, i + 1 + len(needle)) if i >= 0 else (1, max(2, len(s) + 1))


def check(text, index=None, sheet=None, skin_tokens=None):
    """Diagnostics of one USS text. index=None: syntax only. sheet: the game sheet this file's rules go to (styles/<sheet>.uss);
    with it, a replace/remove that matches no game rule of that sheet is flagged. skin_tokens: token names defined anywhere in the
    same multi-file skin (they are treated as defined here). @import lines are never syntax errors."""
    lines = text.splitlines() or [""]
    out = []

    def add(line, needle, severity, code, message, suggest=None, start=0):
        col, end = _find(lines, line, needle, start)
        d = {"line": line, "col": col, "end_col": end, "severity": severity, "code": code, "message": message}
        if suggest is not None:
            d["suggest"] = suggest
        out.append(d)

    for i, ln in enumerate(lines, 1):                      # an @import is a directive, never a declaration
        m = IMPORT.search(ln)
        if m:
            add(i, m.group(0), "info", "import", 'imports "%s"' % m.group(1))
    text_no_imports = IMPORT.sub(lambda m: " " * len(m.group(0)), text)
    rules, problems = projfmt.parse_uss(text_no_imports, "<text>")
    for p in problems:
        add(p.get("line") or 1, "", "error", "syntax", p["message"])
    if index is None:
        return out
    props, tokens, classes = facts(index)
    own = {k for r in rules if r["selector"] == ":root" for k, _, _, _ in r["decls"] if k.startswith("--")}
    own |= set(skin_tokens or ())
    known = {s["name"] for s in index.sheets}
    for r in rules:
        if r.get("op") and sheet in known:
            from . import plan
            if plan._hits(index, sheet, r["selector"]) == 0:
                add(r["line"], r["selector"], "warning", "no-game-rule", "%s: the game sheet %s has no rule with exactly this selector (a build would fail its gate)" % (r["op"], sheet))
        if r["selector"] != ":root":
            for sel in r["selector"].split(","):
                subject = re.split(r"[\s>]+", sel.strip())[-1] if sel.strip() else ""
                for c in CLASS.findall(subject):
                    if c not in classes:
                        add(r["line"], "." + c, "info", "class-unused", "class .%s is not used by any game stylesheet (it may still exist in a layout)" % c)
        for name, value, _meta, line in r["decls"]:
            if name.startswith("--"):
                pass
            elif name not in props:
                near = difflib.get_close_matches(name, props, 1, 0.8)
                add(line, name, "warning", "unknown-property", "unknown property %s%s" % (name, " (did you mean %s?)" % near[0] if near else ""), near[0] if near else None)
            for ref in VAR.findall(value):
                if ref not in tokens and ref not in own:
                    near = difflib.get_close_matches(ref, tokens, 1, 0.85)
                    add(line, ref, "warning", "unknown-token", "token %s is not defined in the game's sheets or in this file%s" % (ref, " (did you mean %s?)" % near[0] if near else ""), near[0] if near else None)
            v = value.strip()
            if v.startswith("#") and not HEX.match(v):
                add(line, v, "error", "bad-colour", "not a colour: %s (use #RGB, #RRGGBB or #RRGGBBAA)" % v)
            elif v.startswith("rgb"):
                try:
                    if colour.parse(v) is None:
                        raise ValueError
                except ValueError:
                    add(line, v, "error", "bad-colour", "not a colour: %s" % v)
            else:
                for tok in v.split():
                    m = NUM.match(tok)
                    if m and m.group(1) not in UNITS_OK:
                        add(line, tok, "warning", "unit", "unit %r is not supported by USS (px, %%, deg, s, ms ...)" % m.group(1))
    return out


# ---------------------------------------------------------------- multi-file skins
def resolve_skin(folder, manifest_sheets=None):
    """The sheets of a native skin folder in load order, with @import url("relative.uss") chains resolved relative to the
    importing sheet (cycle-guarded). Returns (ordered [(rel_path, text)], missing) where missing = [{file, line, path}]."""
    folder = Path(folder)
    ordered, seen, missing = [], set(), []
    manifest = {}
    if (folder / "skin.json").is_file():
        try:
            manifest = json.loads((folder / "skin.json").read_text(encoding="utf-8-sig"))
        except ValueError:
            manifest = {}

    def load(rel, from_dir=None):
        rel = rel.replace("\\", "/").lstrip("/")
        key = rel.lower()
        if key in seen:
            return
        seen.add(key)
        f = folder / rel                                   # skin-root relative (the convention CTRL uses)
        if not f.is_file() and from_dir is not None:
            f = from_dir / rel                             # fallback: relative to the importing sheet
        if not f.is_file():
            missing.append({"file": rel, "line": 1, "path": rel})
            return
        text = f.read_text(encoding="utf-8-sig", errors="replace")
        ordered.append((rel, text))
        for m in IMPORT.finditer(text):
            load(m.group(1), from_dir=f.parent)

    for name in (manifest.get("Sheets") or []):
        load(name)
    if not ordered:                                        # no manifest (or it listed nothing): every top-level sheet
        for f in sorted(folder.glob("*.uss")):
            load(f.name)
    return ordered, missing


def _hue_family(c):
    """(hue degrees, saturation) of a colour.parse() tuple."""
    import colorsys
    r, g, b = c[0] / 255.0, c[1] / 255.0, c[2] / 255.0
    h, _l, s = colorsys.rgb_to_hls(r, g, b)
    return int(h * 360), s


def packaging_warnings(folder, sheets):
    """Release-packaging warnings for a multi-file skin: a TESTING/test sheet in the load order, token values whose hue
    breaks the skin's dominant accent family, and global border-width zeroing. All report-only."""
    out = []
    for pos, (rel, text) in enumerate(sheets):
        if re.search(r"(^|[/\\])(testing|test)\.uss$", rel, re.I):
            out.append({"file": rel, "line": 1, "severity": "warning", "code": "test-sheet",
                        "message": "a sheet named like a test sheet (TESTING/test) is loaded into the release skin (position %d)" % (pos + 1)})
    token_values = {}
    for rel, text in sheets:
        rules, _problems = projfmt.parse_uss(text, rel)
        for r in rules:
            if r["selector"] == ":root":
                for k, v, _meta, _line in r["decls"]:
                    if k.startswith("--"):
                        token_values.setdefault(k, v)
            for k, v, _meta, _line in r["decls"]:
                if k == "border-width" and v.strip() in ("0", "0px"):
                    out.append({"file": rel, "line": 1, "severity": "warning", "code": "border-width-zero",
                                "message": "border-width set to 0 (CTRL-style global border zeroing runs through the --border-width-* tokens; check the intent)"})
    for k, v in sorted(token_values.items()):
        if re.fullmatch(r"--border-width[\w-]*", k) and v.strip() in ("0", "0px"):
            out.append({"file": "styles", "line": 1, "severity": "warning", "code": "border-width-zero",
                        "message": "token %s zeroes border widths globally (every game hairline border disappears)" % k})
    hues = []
    for k, v in token_values.items():
        c = colour.parse(v)
        if c:
            try:
                h, s = _hue_family(c)
                if s > 0.25:
                    hues.append((k, h))
            except Exception:
                pass
    if hues:
        buckets = Counter((h // 30) * 30 for _k, h in hues)
        dom_hue, dom_n = max(buckets.items(), key=lambda kv: kv[1])
        if dom_n >= 4:
            for k, h in hues:
                if min(abs(h - dom_hue), 360 - abs(h - dom_hue)) > 60:
                    out.append({"file": "styles", "line": 1, "severity": "warning", "code": "hue-family",
                                "message": "token %s sits %d deg outside the skin's dominant accent family (report only, not blocked)" % (k, min(abs(h - dom_hue), 360 - abs(h - dom_hue)))})
    return out


def check_skin_folder(folder, index=None):
    """Diagnostics for a whole multi-file skin folder: every sheet in load order with the skin's own tokens treated as
    defined, missing imports as errors, and the packaging warnings. Returns {diagnostics, packaging, missing, sheets}."""
    sheets, missing = resolve_skin(folder)
    all_tokens = set()
    for _rel, text in sheets:
        rules, _problems = projfmt.parse_uss(text, "<text>")
        for r in rules:
            if r["selector"] == ":root":
                all_tokens.update(k for k, _v, _meta, _line in r["decls"] if k.startswith("--"))
    diagnostics = []
    for rel, text in sheets:
        for d in check(text, index, None, skin_tokens=all_tokens):
            diagnostics.append(dict(d, file=rel))
    packaging = packaging_warnings(folder, sheets)
    return {"diagnostics": diagnostics, "packaging": packaging, "missing_imports": missing,
            "sheets": [rel for rel, _t in sheets]}
