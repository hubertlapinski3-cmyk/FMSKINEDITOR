"""FM Skin Builder (FMSB) skin folder import/export.

FMSB (AppData/Local/FM Skin Builder) ships skins as a folder of text files plus assets; its backend is a
PyInstaller CLI (`fm_skin_builder`) whose decompiled module strings define the format (SB1, docs/sb/SB1-FORMAT.md).
This module reads such a folder into a Studio project and writes one back, listing everything that cannot be
mapped by file and line. Nothing in the source folder is modified; no FMSB code is copied - the format is
implemented from its documented behaviour.

Folder layout (per its config.json schema_version 1):
  config.json            {"schema_version": 1, "name": str, "includes": [folder names]}
  styles/  css/          .uss/.css rule sheets, targeting game stylesheets via mapping.json {"<file>": ["<Sheet>", ...]}
  assets/**/mapping.json {"source.png": "Target" | ["T1", "Target_*"] | {"type": "vector", "targets": [...]}}
  assets/fonts/          .ttf/.otf replacements, matched to game fonts by file/target name
  table-views/*.json     {view/columns: [{columnID, widthOverride, ...}]}
  tile-layouts/*.json    grid layouts of screens (composition, tiles with cell placements)

Import routes: rule sheets -> styles editor sheets (scoped rules); resolved images -> image swaps (kind texture or
svg); resolved fonts -> font swaps (a token); table views -> table patches (set-width); tile layouts -> preserved
verbatim under skinbuilder/ and, where the workspace has a layout dump, each tile placement is checked by the
placement legality rules. Everything else is reported in `unmapped` with file and line.
"""
import fnmatch
import json
import re
import shutil
from pathlib import Path

from . import colour
from . import project as project_mod
from . import projfmt

CONFIG = "config.json"
CSS_DIRS = ("styles", "css")
FONT_EXT = (".ttf", ".otf")
HEAD_RE = re.compile(r"^\s*\{")
UNMAPPABLE_TABLE_OPS = ("hide-column", "show-column", "move-column")


class SkinProblem(ValueError):
    def __init__(self, problems):
        super().__init__("; ".join("%s:%s %s" % (p["file"], p.get("line", "?"), p["message"]) for p in problems[:5]))
        self.problems = problems


def _j(path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (ValueError, OSError):
        return default


def _unmapped(file, line, what):
    return {"file": file, "line": line, "message": what}


# ---------------------------------------------------------------- read the folder (pure)
def read_folder(src):
    """The skin folder parsed: {config, sheets, assets, fonts, tables, tile_layouts, problems}. Read only."""
    src = Path(src)
    problems = []
    cfg = _j(src / CONFIG)
    if not isinstance(cfg, dict):
        raise SkinProblem([_unmapped(CONFIG, 1, "config.json is missing or not valid JSON")])
    sheets = []
    for d in CSS_DIRS:
        dd = src / d
        if not dd.is_dir():
            continue
        mapping = _j(dd / "mapping.json", {}) or {}
        for f in sorted(dd.iterdir()):
            if f.suffix.lower() not in (".uss", ".css"):
                continue
            t = mapping.get(f.name)
            targets = (t or {}).get("sheets") if isinstance(t, dict) else t
            if not isinstance(targets, list) or not targets:
                targets = []
                problems.append(_unmapped(d + "/" + f.name, 1,
                                          "no game stylesheet target in %s/mapping.json: the sheet is not imported" % d))
            sheets.append({"file": d + "/" + f.name, "sheets": [str(s) for s in targets]})
    assets = []
    for mf in sorted(src.rglob("mapping.json")):
        if mf.parent in (src / "styles", src / "css", src) or "fonts" in mf.parent.parts:
            continue
        rel = mf.parent.relative_to(src).as_posix()
        m = _j(mf, {})
        if not isinstance(m, dict):
            problems.append(_unmapped(rel + "/mapping.json", 1, "not valid JSON"))
            continue
        for n, (source, target) in enumerate(sorted(m.items())):
            if isinstance(target, dict):
                targets, kind = target.get("targets") or [], "svg" if target.get("type") == "vector" else None
            elif isinstance(target, list):
                targets, kind = target, None
            else:
                targets, kind = [target], None
            img = src / rel / source
            if not img.is_file():
                problems.append(_unmapped(rel + "/mapping.json", n + 1, "source file is missing: %s" % source))
                continue
            if kind is None:
                kind = "svg" if img.suffix.lower() == ".svg" else "texture"
            assets.append({"file": rel + "/" + source, "targets": [str(t) for t in targets], "kind": kind,
                           "line": n + 1, "mapping": rel + "/mapping.json"})
    fonts = []
    fdir = src / "assets" / "fonts"
    if fdir.is_dir():
        for f in sorted(fdir.rglob("*")):
            if f.is_file() and f.suffix.lower() in FONT_EXT:
                head = f.open("rb").read(4)
                ok = head in (b"\x00\x01\x00\x00", b"OTTO", b"true")
                fmt = {b"OTTO": "otf", b"\x00\x01\x00\x00": "ttf", b"true": "ttf"}.get(head, "unknown")
                fonts.append({"file": "assets/fonts/" + f.relative_to(fdir).as_posix(), "name": f.stem,
                              "format": fmt, "valid": ok})
    tables = []
    tdir = src / "table-views"
    if tdir.is_dir():
        for f in sorted(tdir.glob("*.json")):
            doc = _j(f)
            if not isinstance(doc, dict):
                problems.append(_unmapped("table-views/" + f.name, 1, "not valid JSON"))
                continue
            cols = doc.get("columns") or doc.get("view", {}).get("columns") if isinstance(doc.get("view"), dict) else doc.get("columns")
            if not isinstance(cols, list):
                problems.append(_unmapped("table-views/" + f.name, 1, "no columns list"))
                continue
            tables.append({"file": "table-views/" + f.name, "name": doc.get("view", {}).get("name") if isinstance(doc.get("view"), dict) else doc.get("name") or f.stem,
                           "columns": cols})
    tiles = []
    ldir = src / "tile-layouts"
    if ldir.is_dir():
        for f in sorted(ldir.glob("*.json")):
            doc = _j(f)
            if not isinstance(doc, dict):
                problems.append(_unmapped("tile-layouts/" + f.name, 1, "not valid JSON"))
                continue
            tiles.append({"file": "tile-layouts/" + f.name, "doc": doc})
    return {"root": src, "config": cfg, "sheets": sheets, "assets": assets, "fonts": fonts,
            "tables": tables, "tile_layouts": tiles, "problems": problems}


# ---------------------------------------------------------------- import
def _resolve_targets(targets, catalog):
    """Target names (exact first, then fnmatch wildcards like Target_*) -> [(matched name, catalog rows)]."""
    out = []
    for t in targets:
        if t in catalog:
            out.append((t, [(t, catalog[t])]))
            continue
        pat = [k for k in catalog if fnmatch.fnmatch(k, t)]
        if not pat:
            return None                                   # an unresolved target: the whole mapping is unmapped
        out.append((t, [(k, catalog[k]) for k in pat]))
    return out


def import_skin(ws, src, name, resolver=None):
    """An FMSB skin folder as a new Studio folder project. resolver: {images: {name: [{bundle, path_id, kind}]},
    font: {target name: token}} - the engine builds it from the image catalog and the font tokens; None skips
    resolution. Returns {project, imported, unmapped}; raises SkinProblem when the folder cannot be read at all."""
    skin = read_folder(src)
    resolver = resolver or {"images": {}, "font": {}}
    unmapped = list(skin["problems"])
    if not project_mod.NAME_RE.fullmatch(name):
        raise ValueError("bad project name")
    if projfmt.is_folder(ws, name):
        raise ValueError("a project named %s already exists" % name)
    p = project_mod.new(name)
    counts = {"sheets": 0, "images": 0, "fonts": 0, "tables": 0, "tile_layouts": 0}
    for s in skin["sheets"]:
        text = (skin["root"] / s["file"]).read_text(encoding="utf-8-sig")
        sheet = s["sheets"][0]
        rules, pr = projfmt.parse_uss(text, s["file"])
        for x in pr:
            unmapped.append(x)
        usable = 0
        for r in rules:
            if r["selector"] == ":root" or any(k.startswith("--") for k, _v, _m, _l in r["decls"]):
                for k, v, meta, ln in r["decls"]:
                    if not k.startswith("--"):
                        continue
                    p["token_overrides"] = [o for o in p["token_overrides"] if o["token"] != k]
                    p["token_overrides"].append(dict({"token": k, "value": colour.canonical(v)}, **meta))
            if r["selector"] == ":root":
                continue
            decls = [(k, v, meta, ln) for k, v, meta, ln in r["decls"] if not k.startswith("--")]
            if not decls:
                continue
            if not r["decls"]:
                continue
            p["scoped_rules"].append(dict({"sheet": sheet, "selector": r["selector"],
                                           "props": {k: colour.canonical(v) for k, v, meta, ln in decls}}, **r["meta"]))
            usable += 1
        if usable:
            counts["sheets"] += 1
    proj_d = projfmt.folder(ws, name)
    taken = set()
    for a in skin["assets"]:
        rows = _resolve_targets(a["targets"], resolver.get("images") or {})
        if rows is None:
            unmapped.append(_unmapped(a["mapping"], a.get("line", 1),
                                      "no game image matches %s in the image catalog: %s not imported" % (a["targets"], a["file"])))
            continue
        dest = "images/" + _unique(taken, Path(a["file"]).name)
        for t, groups in rows:
            for key, rs in groups:
                for r in rs:
                    p["image_swaps"].append({"bundle": r["bundle"], "path_id": r["path_id"], "name": key,
                                             "kind": "svg" if (a["kind"] == "svg" and r["kind"] == "svg") else r["kind"],
                                             "source": dest[len("images/"):],
                                             **({"fit": r["fit"]} if r.get("fit") else {})})
                    counts["images"] += 1
    taken = set()
    for f in skin["fonts"]:
        if not f["valid"]:
            unmapped.append(_unmapped(f["file"], 1, "font magic bytes do not say ttf/otf: not imported"))
            continue
        token = (resolver.get("font") or {}).get(f["name"])
        if not token:
            unmapped.append(_unmapped(f["file"], 1, "no game font token matches %r: not imported" % f["name"]))
            continue
        dest = "fonts/" + _unique(taken, Path(f["file"]).name)
        p["font_swaps"].append({"token": token, "source": dest[len("fonts/"):], "_copy": str(skin["root"] / f["file"])})
        counts["fonts"] += 1
    font_copies = {e.pop("_copy"): e["source"] for e in p["font_swaps"] if "_copy" in e}
    for t in skin["tables"]:
        ops, bad = [], []
        for i, c in enumerate(t["columns"]):
            if not isinstance(c, dict) or not c.get("columnID"):
                bad.append((i + 1, "a column without columnID"))
                continue
            w = c.get("widthOverride")
            if isinstance(w, (int, float)) and not isinstance(w, bool) and w:
                ops.append({"op": "set-width", "column": c["columnID"], "width": w})
            for k in ("minWidthOverride", "required", "sortingDisabled"):
                if c.get(k) is not None and k != "widthOverride":
                    pass                                   # expressible as set-width/hide only; the rest is dropped below
        if bad:
            for ln, what in bad:
                unmapped.append(_unmapped(t["file"], ln, what))
        if ops:
            try:
                from . import tables as tables_mod
                doc = tables_mod.validate_doc({"schema": 1, "view": {"bundle": "ui-tableviews_assets_all.bundle",
                                                                     "name": t["name"]}, "ops": ops})
                p.setdefault("table_patches", []).append(doc)
                counts["tables"] += 1
            except ValueError as ex:
                unmapped.append(_unmapped(t["file"], 1, str(ex)))
        for i, c in enumerate(t["columns"]):
            if isinstance(c, dict) and any(k in c for k in ("minWidthOverride", "required", "sortingDisabled")):
                unmapped.append(_unmapped(t["file"], i + 2,
                                          "column flags (min width, required, sorting) have no Studio table op: dropped"))
    checked = _tile_legality(ws, skin["tile_layouts"], unmapped)
    if checked is not None:
        p["tile_placement"] = p.get("tile_placement", []) + checked["placements"]
        counts["tile_layouts"] = checked["files"]
    else:
        keep = proj_d / "skinbuilder" / "tile-layouts"
        keep.mkdir(parents=True, exist_ok=True)
        for t in skin["tile_layouts"]:
            shutil.copyfile(skin["root"] / t["file"], keep / Path(t["file"]).name)
            unmapped.append(_unmapped(t["file"], 1,
                                      "tile layout preserved in skinbuilder/tile-layouts (no layout dump in this workspace: placements were not checked)"))
        counts["tile_layouts"] = 0
    projfmt.write(ws, p)
    (proj_d / "fonts").mkdir(exist_ok=True)
    for src, source in font_copies.items():
        dst = proj_d / "fonts" / source
        if not dst.is_file():
            shutil.copyfile(src, dst)
    for a in skin["assets"]:
        dst = proj_d / "images" / Path(a["file"]).name
        if not dst.is_file():
            shutil.copyfile(skin["root"] / a["file"], dst)
    return {"project": name, "imported": counts, "unmapped": unmapped}


def _tile_legality(ws, tile_layouts, unmapped):
    """Tile placements checked against the imported layout dump's grid (placement.check), or None when no dump exists."""
    from . import placement
    if not tile_layouts:
        return {"placements": [], "files": 0}
    try:
        if not placement.can_edit(ws)["ok"]:
            return None
        grid = placement._grid(ws)
    except (AttributeError, OSError):
        return None
    if grid is None:
        return None
    placements, files = [], 0
    for t in tile_layouts:
        comp = t["doc"].get("composition") or t["doc"].get("layout") or ""
        tiles = t["doc"].get("tiles") or t["doc"].get("placements") or []
        if not comp or not isinstance(tiles, list):
            unmapped.append(_unmapped(t["file"], 1, "no composition name or tiles list: not imported"))
            continue
        files += 1
        for i, c in enumerate(tiles):
            if not isinstance(c, dict):
                unmapped.append(_unmapped(t["file"], i + 2, "a placement without fields"))
                continue
            edit = {"composition": comp, "cell_index": c.get("cell_index", c.get("cellIndex", c.get("cell"))),
                    "geometry": c.get("geometry") or {"w": c.get("w"), "h": c.get("h")},
                    "tile": {"description": c.get("tile") or c.get("description")}}
            try:
                r = placement.check(grid, edit, placements)
            except Exception as ex:
                unmapped.append(_unmapped(t["file"], i + 2, "placement could not be checked: %s" % ex))
                continue
            if r.get("blocks"):
                unmapped.append(_unmapped(t["file"], i + 2, "tile placement blocked by the legality rules: %s" % "; ".join(r["blocks"])))
            else:
                placements.append(edit)
    return {"placements": placements, "files": files}


def _unique(taken, name):
    cand, n = name, 1
    while cand.lower() in taken:
        n += 1
        cand = "%s-%d%s" % (Path(name).stem, n, Path(name).suffix)
    taken.add(cand.lower())
    return cand


# ---------------------------------------------------------------- export
def export_skin(ws, project, dest, index=None):
    """The project as an FMSB skin folder (what the format can express); the rest is listed in `unmapped`."""
    p = project_mod.load(ws, project)
    dest = Path(dest)
    if dest.exists():
        raise ValueError("%s already exists" % dest)
    dest.mkdir(parents=True)
    unmapped = []
    includes = ["styles", "graphics", "fonts", "panels", "table-views", "tile-layouts"]
    (dest / "styles").mkdir()
    name = p["name"]
    if p.get("token_overrides"):
        (dest / "styles" / "tokens.uss").write_text(projfmt.tokens_text(p), encoding="utf-8", newline="\n")
    by_sheet = {}
    for e in p.get("scoped_rules", []):
        by_sheet.setdefault(e["sheet"], []).append(e)
    mapping = {}
    for sheet, rules in sorted(by_sheet.items()):
        fn = re.sub(r"[^\w.-]", "_", sheet)[:60] + ".uss"
        (dest / "styles" / fn).write_text(projfmt.rules_text(sheet, rules), encoding="utf-8", newline="\n")
        mapping[fn] = {"sheets": [sheet]}
    if mapping:
        (dest / "styles" / "mapping.json").write_text(json.dumps(mapping, indent=2) + "\n", encoding="utf-8", newline="\n")
    gdir = dest / "assets" / "graphics"
    taken = set()
    img_map = {}
    for e in p.get("image_swaps", []):
        src = projfmt.folder(ws, project) / "images" / e["source"]
        if not src.is_file():
            unmapped.append(_unmapped("images/" + e["source"], 1, "replacement file is missing: not exported"))
            continue
        dest_rel = _unique(taken, Path(e["source"]).name)
        gdir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, gdir / dest_rel)
        img_map.setdefault("assets/graphics/mapping.json", {}).setdefault(dest_rel, []).append(e.get("name") or e["path_id"])
    for mf, m in img_map.items():
        f = dest / mf
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(m, indent=2) + "\n", encoding="utf-8", newline="\n")
    fdir = dest / "assets" / "fonts"
    proj_fonts = projfmt.folder(ws, project) / "fonts"
    for e in p.get("font_swaps", []):
        src = proj_fonts / e["source"]
        if not src.is_file():
            unmapped.append(_unmapped("fonts/" + e["source"], 1, "font file is missing: not exported"))
            continue
        fdir.mkdir(parents=True, exist_ok=True)
        target = e["token"].rsplit("/", 1)[-1]
        shutil.copyfile(src, fdir / (target + src.suffix.lower()))     # FMSB matches by font name
    tdir = dest / "table-views"
    for d in p.get("table_patches", []):
        cols, partial = [], False
        for op in d["ops"]:
            if op["op"] == "set-width":
                cols.append({"columnID": op["column"], "widthOverride": op["width"]})
            else:
                partial = True
        if partial:
            unmapped.append(_unmapped("tables/%s.patch.json" % d["view"]["name"], 1,
                                      "hide/show/move ops have no FMSB table-view form: only widths are exported"))
        if cols:
            tdir.mkdir(exist_ok=True)
            (tdir / (re.sub(r"[^\w.-]", "_", d["view"]["name"])[:60] + ".json")).write_text(
                json.dumps({"schema_version": 1, "name": d["view"]["name"], "columns": cols}, indent=2) + "\n",
                encoding="utf-8", newline="\n")
    placements = p.get("tile_placement") or []
    if placements:
        by_comp = {}
        for e in placements:
            by_comp.setdefault(e.get("composition", ""), []).append(
                {"tile": (e.get("tile") or {}).get("description"), "cell_index": e.get("cell_index"), "geometry": e.get("geometry")})
        ldir = dest / "tile-layouts"
        ldir.mkdir(exist_ok=True)
        for comp, tiles in by_comp.items():
            (ldir / (re.sub(r"[^\w.-]", "_", comp)[:60] + ".json")).write_text(
                json.dumps({"schema_version": 1, "composition": comp, "tiles": tiles}, indent=2) + "\n",
                encoding="utf-8", newline="\n")
    for e in p.get("scoped_rules", []):
        if e.get("op") in ("remove",):
            unmapped.append(_unmapped("styles", 1, "remove: %s has no FMSB form: not exported" % e["selector"]))
    for e in p.get("layout_patches", []):
        unmapped.append(_unmapped("layouts/%s" % e["layout"]["name"], 1,
                                  "per-element UXML edits have no FMSB form (its panels/ are whole UXML files): not exported"))
    (dest / CONFIG).write_text(json.dumps({"schema_version": 1, "name": name, "includes": includes}, indent=2) + "\n",
                               encoding="utf-8", newline="\n")
    return {"path": str(dest), "unmapped": unmapped}


# ---------------------------------------------------------------- UXML text (read-only export, SB1 part 3)
def uxml_text(tree, anchors=True):
    """One layout (the dict layouts.tree returns) as UXML text. READ ONLY: anchors are comments, never attributes.
    An anchor is `Type@name` (or `Type@#id:pos` for a nameless element): stable across resolutions where FMSB's
    name-or-binding-plus-position is ambiguous for repeated nameless elements, and readable where Studio's patch
    guards (integer m_Id plus type/name) are not. The write path would match anchors exactly like the comments say."""
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           '<!-- Read-only export by FM Skin Studio. Anchor comments are proposals (Type@name, or Type@#m_Id:pos for a nameless element);',
            '     nothing here is written back. Template includes are resolved one level and marked. -->']
    if tree.get("usings"):
        for alias, u in sorted(tree["usings"].items()):
            out.append("<!-- using: %s -> %s (path_id %s) -->" % (alias, u.get("path") or u.get("path_id"), u.get("path_id")))

    def emit(e, indent, pos):
        pad = "  " * indent
        anchor = "%s@%s" % (e["type"], e["name"]) if e.get("name") else "%s@#%s:%d" % (e["type"], e["id"], pos)
        if anchors:
            out.append("%s<!-- anchor: %s -->" % (pad, anchor))
        if e["kind"] == "template":
            out.append("%s<Template src=\"%s\">" % (pad, e.get("template", "")))
        else:
            cls = (" class=\"%s\"" % " ".join(e["classes"])) if e.get("classes") else ""
            style = ""
            if e.get("inline"):
                style = " style=\"%s\"" % "; ".join("%s: %s" % kv for kv in e["inline"])
            out.append("%s<%s%s%s>" % (pad, e["type"].split(":")[-1], cls, style))
        kids = e.get("children") or []
        if e.get("included"):
            inc = e["included"]
            out.append("%s  <!-- included template %s (%s, path_id %s) resolves below -->" % (pad, inc["name"], inc["bundle"], inc["path_id"]))
            emit(inc["root"], indent + 1, 1)
        for i, c in enumerate(kids, 1):
            emit(c, indent + 1, i)
        tag = "Template" if e["kind"] == "template" else e["type"].split(":")[-1]
        out.append("%s</%s>" % (pad, tag))

    emit(tree["root"], 0, 1)
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- style usage CSV (SB1 part 3)
def style_usage_csv(index, layout_rows):
    """CSV: every USS class the game's rules define, with the sheets and rules that mention it and the layouts
    whose elements carry it. `index.sheets` = [{name, rules: [{s: [selectors], p: [(prop, val, meta)]}]},
    `layout_rows` = the Layouts.list() rows ({name, bundle, path_id, classes})."""
    defs = {}                                     # class -> [{sheet, selector}]
    for sh in index.sheets:
        for r in sh["rules"]:
            for sel in r["s"]:
                for c in set(re.findall(r"\.([A-Za-z_][\w-]*)", sel)):
                    defs.setdefault(c, []).append({"sheet": sh["name"], "selector": sel})
    uses = {}
    for row in layout_rows:
        for c, n in row.get("classes", {}).items():
            uses.setdefault(c, []).append((row["name"], row["bundle"], n))
    lines = ["class,defined_in_sheets,selectors,layouts_using,elements_using,used"]
    for c in sorted(set(defs) | set(uses)):
        d = defs.get(c, [])
        u = uses.get(c, [])
        lines.append(",".join([c,
                               " ".join(sorted({x["sheet"] for x in d})),
                               str(len(d)),
                               str(len(u)),
                               str(sum(n for _, _, n in u)),
                               "yes" if u else "no"]))
    return "\r\n".join(lines) + "\r\n"
