"""The API's method table: one named, schema-checked method per engine operation. Each entry also records the HTTP route of the
first server, so the two surfaces can be proven equal (tests/test_api.py).

Kinds: "call" returns JSON; "job" queues work and returns {"job": id} (follow it with jobs.get / jobs.wait or the event stream);
"binary" returns {"content_type", "base64", "filename"?}; a method with a "data" parameter of type bytes takes it as base64."""
import base64

from .schema import describe, validate


class Method:
    def __init__(self, name, route, schema, attr, kind="call", doc="", body=None):
        self.name, self.route, self.schema, self.attr, self.kind, self.doc, self.body = name, route, schema, attr, kind, doc, body

    def info(self):
        return {"name": self.name, "kind": self.kind, "doc": self.doc, "params": describe(self.schema),
                "http": "%s %s" % self.route if self.route else None}


def _q(params):
    """Parameters as the string map the engine's handlers read (the query string of the first server)."""
    out = {}
    for k, v in params.items():
        if isinstance(v, bool):
            out[k] = "1" if v else "0"
        elif isinstance(v, list):
            out[k] = ",".join(str(x) for x in v)
        elif isinstance(v, (str, int, float)):
            out[k] = str(v)
    return out


def call(engine, method, params):
    """Validate and run one method. Returns the JSON-able result. Every project change the method makes is held and raised as ONE `render.invalidate` event per project
    when the call ends (skin_editor/changes.py)."""
    from .. import changes
    with changes.batch():
        return _call(engine, method, params)


def _call(engine, method, params):
    p = validate(method.schema, params)
    if method.attr is None:
        return NATIVE[method.name](engine, p)
    fn = getattr(engine, method.attr)
    if method.body == "data":
        res = fn(_q({k: v for k, v in p.items() if k != "data"}), bytes(p["data"]))
    elif method.body:
        res = fn(_q({k: v for k, v in p.items() if k != method.body}), p[method.body])
    else:
        res = fn(_q(p), p)
    if method.kind == "job":
        return {"job": res["id"], "label": res["label"]}
    if method.kind == "binary":
        out = {"content_type": res[1], "base64": base64.b64encode(res[0]).decode("ascii")}
        if len(res) == 3:
            out["filename"] = res[2]
        return out
    return res


def _jobs_wait(engine, p):
    return engine.jobs.wait(p["id"], p.get("timeout", 600)).view()


NATIVE = {
    "api.methods": lambda e, p: [m.info() for m in methods().values()],
    "jobs.list": lambda e, p: e.jobs.list(),
    "jobs.get": lambda e, p: e.jobs.get(p["id"]).view(),
    "jobs.wait": _jobs_wait,
    "jobs.cancel": lambda e, p: {"cancelled": e.jobs.cancel(p["id"])},
    "jobs.latest": lambda e, p: e.job,
}

G, P = "GET", "POST"
PROJ = {"project": "str", "bundle": "str", "path_id": "id"}
_TABLE = [
    # name, route, schema, engine attribute, kind, doc, body
    ("api.methods", None, {}, None, "call", "This table: every method with its parameters."),
    ("jobs.list", None, {}, None, "call", "All known jobs, oldest first."),
    ("jobs.get", None, {"id": "str"}, None, "call", "One job: state, progress, result or error."),
    ("jobs.wait", None, {"id": "str", "timeout": "num?"}, None, "call", "Block until the job finishes (or the timeout, seconds), then return it."),
    ("jobs.cancel", None, {"id": "str"}, None, "call", "Cancel a job that has not started, or ask a running cancellable job (an inventory scan) to stop."),
    ("jobs.latest", (G, "/api/job"), {}, None, "call", "The most recent job in the first frontend's shape."),

    ("app.state", (G, "/api/state"), {}, "state", "call", "Install, snapshot, index, tamper and project state."),
    ("app.quit", (P, "/api/quit"), {}, "quit", "call", "Stop the server."),
    ("game.detect", (P, "/api/detect"), {}, "do_detect", "call", "Search the store libraries for FM installs."),
    ("game.select", (P, "/api/config"), {"game_dir": "str"}, "set_game", "call", "Use this game folder."),
    ("snapshot.take", (P, "/api/snapshot"), {"force": "bool?"}, "snapshot", "call", "Copy the stock style bundles (game closed, stock files)."),
    ("snapshot.reread", None, {}, "snapshot_reread", "job", "The guided 'the game was updated' recovery, one button: a fresh vanilla snapshot (force) and a rebuilt style index. Refuses while a file this app installed is still in the game folder: verify in Steam first, then use this."),
    ("snapshot.record_reference", (P, "/api/reference-hashes"), {"force": "bool?"}, "reference_hashes", "call", "Record catalog and UI bundle hashes for an older snapshot."),
    ("index.build", (P, "/api/index"), {}, "do_index", "job", "Decode the snapshot's stylesheets into the style index."),

    ("tokens.list", (G, "/api/tokens"), {"q": "str?", "colours": "bool?"}, "tokens", "call", "Tokens by name, value or hex code."),
    ("tokens.get", (G, "/api/token"), {"name": "str"}, "token", "call", "One token: definitions per sheet, alias chain, reach."),
    ("literals.list", (G, "/api/literals"), {}, "literals", "call", "Colour literals with hit counts."),
    ("literals.get", (G, "/api/literal"), {"rgb": "str", "a": "num"}, "literal", "call", "Rules using one RGBA, and every alpha of its RGB."),

    ("project.list", (G, "/api/projects"), {}, "projects", "call", "Project names."),
    ("project.get", (G, "/api/project"), {"name": "str"}, "get_project", "call", "Load a project (a new one when it does not exist)."),
    ("project.save", (P, "/api/project"), {"project": "obj"}, "save_project", "call", "Validate and store a project.", "project"),
    ("project.routing", None, {"project": "str"}, "project_routing", "call", "A project's Playground build routing (effective route, whether it was chosen explicitly, the competition-sheet choice) with the trade-off in plain words. Read only."),
    ("project.set_routing", None, {"project": "str", "route_preference": ("opt", ("enum", ["skin_folder", "bundle"])), "edit_competition_sheets": "bool?", "layout_route": ("opt", ("enum", ["custom_layout", "bundle"])), "layout_engine": ("opt", ("enum", ["one_rule", "rea"])), "experimental_bundle_layout_edits": "bool?"}, "project_set_routing", "call", "Record an explicit build-routing choice (bundle changes game files when installed and can move tiles and edit the winning declaration; skin-folder changes no game file but cannot express those edits) and/or the separate competition-sheet choice (off by default). Saves through the normal project path."),
    ("project.files", None, {"project": "str"}, "pf_tree", "call", "Files of a folder project (path, kind, bytes); empty for a legacy project."),
    ("project.read_file", None, {"project": "str", "path": "str"}, "pf_read", "call", "One text file of a folder project."),
    ("project.write_file", None, {"project": "str", "path": "str", "text": "str"}, "pf_write", "call", "Store a text file exactly as given; returns the project's problems."),
    ("project.delete_file", None, {"project": "str", "path": "str"}, "pf_delete", "call", "Delete a file of a folder project (not the core files)."),
    ("project.problems", None, {"project": "str"}, "pf_problems", "call", "Compile a folder project and list problems (file, line, message)."),
    ("uss.diagnostics", None, {"text": "str", "sheet": "str?", "folder": "str?"}, "uss_diagnostics", "call", "Diagnostics of USS text: syntax, unknown property or token, bad colour, unit, unused class (with quick-fix suggestions). With folder: diagnostics of a WHOLE multi-file skin folder - @import chains resolved, skin-wide tokens treated as defined, missing imports as errors, packaging warnings (test sheet, hue family, border-width zeroing)."),
    ("game.sheets", None, {}, "game_sheets", "call", "The game's stylesheets (name, bundle, rule count)."),
    ("game.sheet", None, {"name": "str", "bundle": "str?"}, "game_sheet", "call", "One vanilla sheet printed as USS."),
    ("build.plan", None, {"project": "str", "target": ("opt", ("enum", ["native", "bundles"]))}, "build_plan", "call", "What a build would do and drop for a target, without writing anything."),
    ("project.import_native", None, {"path": "str", "name": "str"}, "pf_import_native", "call", "A native USS skin folder (skin.json + sheets + assets) as a project; the source is only read."),
    ("project.import_skinbuilder", None, {"path": "str", "name": "str"}, "pf_import_skinbuilder", "call", "An FM Skin Builder skin folder as a new project: rule sheets to the styles editor, resolved images to swaps, fonts to tokens, table views to table edits, tile layouts checked by the legality rules; everything unmappable is listed by file and line. The source is only read."),
    ("project.export_skinbuilder", None, {"project": "str", "path": "str"}, "pf_export_skinbuilder", "call", "The project as an FM Skin Builder skin folder (styles, assets, fonts, table views, tile layouts); what the format cannot express is listed by file and line. The project is not changed."),
    ("layouts.export_uxml", None, {"bundle": "str", "path_id": "id"}, "layouts_export_uxml", "call", "READ ONLY: one layout as UXML text with the proposed anchor comments (Type@name, Type@#id:pos for nameless elements). Nothing is written."),
    ("reports.style_usage", None, {}, "style_usage_report", "binary", "The style usage report as CSV: every class the game's rules define, the sheets and selectors that mention it, and the layouts whose elements carry it."),
    ("docs.checklist", None, {}, "docs_checklist", "call", "The in-game checklist (docs/INGAME-CHECKLIST.md) and its results block."),
    ("builds.list", None, {"project": "str?", "limit": "int?"}, "builds_list", "call", "Prepared packages: every build with a package.json (project, id, gate result, files with hashes, plan digest); `latest` marks what Install build would install."),
    ("layout.export_index", None, {"index": "str?", "game_build": "str?", "areas": "str?"}, "layout_export", "call", "Build the fmlayout-index/2 dump from the FM27_LayoutMCP sqlite index plus the game's composition bundles (cross-checked cell by cell against the bundles) and import it."),
    ("render.layouts", None, {"q": "str?", "limit": "int?"}, "render_layouts", "call", "The game's layouts (VisualTreeAssets) for the render browser: name, bundle, path id, element count, filtered by name; `total` is the number that match."),
    ("render.layout", None, {"bundle": "str?", "path_id": "id?", "name": "str?", "depth": "int?", "project": "str?", "skin": "bool?", "max_nodes": "int?", "open": ("opt", ("list", "str"))}, "render_layout", "call", "Offline render of one layout (an approximation, never the game's renderer): its element tree with template includes resolved by GUID, the matched rules per element in cascade order and the computed declarations, each flagged mapped, partial, unmapped or unknown; plus the sheet order, the named gaps and timings. Large layouts are cut to `max_nodes` nodes (default 1000, 0 = all): a collapsed node carries `collapsed`, its path in `open` expands it, and `truncated` says what was cut."),
        ("render.rule", None, {"sheet": "str", "rule": "int", "project": "str?", "skin": "bool?"}, "render_rule", "call", "One rule of the render's cascade as USS text and where it lives: a game rule is read-only, a project rule gives its file and line."),
    ("render.table", None, {"path_id": "id", "project": "str?", "skin": "bool?", "breakpoint": "int?"}, "render_table", "call", "A table view as a labelled placeholder table: its header row is the column order; with project (and skin not false) the project's column edits are applied."),
    ("render.screen", None, {"composition": "str", "width": "num", "height": "num", "reserved_right": "int?", "padding": "int?", "project": "str?", "skin": "bool?"}, "render_screen", "call", "A composition's cells placed on a grid container of width x height px, with measured pitch, tile layouts and flags; with project (and skin not false) the project's tile moves apply."),
    ("uidoc.join", None, {"composition": "str?", "bundle": "str?", "path_id": "id?"}, "uidoc_join", "call", "The (bundle, path_id, m_Id) join between the render nodes and the UiDocument nodes of one composition (named, or the one whose tile closure reaches the layout at bundle + path_id): per layout instance, every node's state - joined, not drawn with the reason (root, non-visual), or unmatched - and, for joined ones, the render position it was joined with. Read only; a top layout of the composition is addressable by UiDocument identity, an included layout stays on render-path addressing and the response says so."),
    ("uidoc.inspect", None, {"composition": "str?", "bundle": "str?", "path_id": "id?", "logical_id": "str?", "render_pos": "str?"}, "uidoc_inspect", "call", "The editable surface of one JOINED node: every computed property with its evidence class, source and token chain, which kinds the node accepts (colour, spacing, visibility), a selector proposal built from the element's own evidence WITH ITS MEASURED reach (layout.reach over the visual trees: a static lower bound), the two colour routes (token versus scoped rule) with what each would change, and the runtime-dependent caveat where a visibility edit is concerned. Read only."),
    ("uidoc.classify", None, {"composition": "str?", "bundle": "str?", "path_id": "id?", "logical_id": "str?", "render_pos": "str?", "kind": "str", "props": "obj", "route": "obj?", "sheet": "obj?", "selector": "str?", "reach": "obj?", "original": "obj?", "note": "str?"}, "uidoc_classify", "call", "Validate a PROPOSED edit of one joined node through the operation model: the candidate operation is built here from the node's own identity and validated by playops.validate - the backend owns every classification (route, scope, refusal) and the exact refusal text comes back when an edit is refused. Nothing is written: the operation is returned, never added to a session."),
    ("playground.session", None, {"project": "str"}, "playground_session", "call", "The project's Playground session: its operations (each with its validation and state), the effective projection onto the project fragments, and the per-state counts. Read only."),
    ("playground.add_operation", None, {"project": "str", "operation": "obj"}, "playground_add_operation", "call", "Record one operation (an fm-playop/1 record as uidoc.classify produced it) in the project's session: validated again on entry, supersession recorded, the session saved atomically; the effective projection comes back."),
    ("playground.undo", None, {"project": "str", "op_id": "str?"}, "playground_undo", "call", "Mark the newest applied operation (or the named one) reverted in the project's session; the record stays, the build no longer sees it."),
    ("playground.redo", None, {"project": "str", "op_id": "str"}, "playground_redo", "call", "Un-mark the named operation (a superseded record refuses and points at the newer edit)."),
    ("playground.revert", None, {"project": "str"}, "playground_revert", "call", "Mark every applied operation of the project's session reverted (the history is kept, nothing is deleted)."),
    ("playground.validate_move", None, {"composition": "str", "cell_index": "int", "geometry": "obj", "project": "str?", "resize": "bool?"}, "playground_validate_move", "call", "The overlap and bounds gate for a tile move or a RESIZE candidate (resize: true runs the same D2 overlap and grid limits without the move-only size block), run as the gesture moves: blocks, warnings and collisions (with the region named) from the placement validation against the imported dump, plus the project's other stored placements. Read only: nothing is stored."),
    ("playground.validate_add", None, {"composition": "str", "element_id": "str", "cell_index": "int", "geometry": "obj", "description": "obj"}, "playground_validate_add", "call", "The gate for ADDING a cell (verified in-game on aligned placements): the new element id must be unique within the composition, the new rectangle must overlap no cell, and the named tile description and configuration index must exist. Read only."),
    ("playground.build_operation", None, {"kind": "str", "composition": "str", "cell_index": "int?", "geometry": "obj?", "element_id": "str?", "max_size": "obj?", "description": "obj?", "tile": "obj?", "project": "str?"}, "playground_build_operation", "call", "The BACKEND builds the operation record for a screen-canvas gesture: the kind's gate runs first, then the record is assembled from the composition's own data and validated by the operation model; the browser never assembles an operation. The caller records it through playground.add_operation."),
    ("render.preview", None, {"screen": "str", "width": "int", "height": "int", "setting": "str?", "states": ("opt", ("list", "str")), "seed": "str?", "project": "str?", "simulated_visible": "bool?", "reserved_right": "int?", "game_states": "obj?", "custom_layouts": "obj?"}, "render_preview", "call", "The deterministic preview: the layout breakpoint composition selection from the MEASURED points (1024 -> Small, 1440 windowed Large UI -> Standard, 1920 -> Large; 2560x1440 fullscreen Small/Medium/Large Information Display sizes all select Large with 30x16, 25x13, and 20x11 grids), each storing the window mode and Information Display setting it was observed with - a measured width with a different requested setting, or a point whose setting was never recorded, is an ESTIMATE, never a measured claim; between the points an ESTIMATE naming the points it lies between. The breakpoint keys are read from the composition set's SERIALIZED m_gridBreakpointCompositionData; the layout dump is only a cross-check and every disagreement is a named gap. The grid is render.screen's formula, the hosts and the tree carry exactly one evidence flag per node (reconstructed / reconstructed with estimated geometry / simulated / runtime-only), the UI-state cascade applies the sheets' own pseudo rules on a separate path (the default render untouched), placeholders are seeded and never real data, the serialized optional slots are returned with their conditions and inverse flags; visibility follows the game states (default scenario: an ordinary career game, not in a match; game_states drives it; always preview data), the locked Information Display combinations are shown as locked by the game, the state switch options come from the sheets' declared pseudo rules and the measured runtime classes (unsupported states are absent, never shown), and the session's operations are drawn (buildable and candidate marked; pending for compositions not active at the chosen width). Read only."),
    ("render.preview_compare", None, {"screen": "str", "a_width": "int", "a_height": "int", "b_width": "int", "b_height": "int", "setting": "str?", "seed": "str?", "project": "str?", "simulated_visible": "bool?", "game_states": "obj?"}, "render_preview_compare", "call", "Side-by-side: two resolutions, each with its selected composition and its evidence label, plus the cell differences between them (appear / disappear / geometry change, cells matched by element id). Read only."),
    ("playground.preview_settings", None, {"project": "str", "settings": "obj?"}, "playground_preview_settings", "call", "Read (settings absent) or save the Playground preview settings in the project's own session, so resolution, UI setting, seed, state, simulated toggle and game states survive save-as/export/import/duplicate and a reload."),
    ("build.session", None, {"project": "str", "ts": "str?", "referrers": "obj?"}, "build_session", "call", "Build the Playground session from the verified stock snapshot (never the live game folder): every applied operation is routed by what has been proven (token overrides and scoped rules through the skin folder; tile MoveNode through the composition's own bundle; candidate and refused kinds refused with reasons), stale/unresolved operations and identity mismatches are refused, same-cell conflicts and the overlap gate on the composition after all moves run across the whole session, only target bundles are rebuilt, the built bundle's cell layer is compared with the intended moves exactly, the referrer bundles are reported as affected, the skin folder and the schema 2 package are written, and buildability is reported separately from installation readiness. 5G installs nothing."),
    ("playground.screens", None, {"profile": "str?"}, "playground_screens", "call", "The compositions that hold tiles, with their cells (element id, grid position and size, flags) and per-profile confidence labels, read from the imported layout dump."),
    ("playground.screen_index", None, {}, "playground_screen_index", "call", "Full screen index listing panel, composition set, breakpoints, skin variants, and editability per composition."),
    ("nav.tree", None, {}, "nav_tree", "call", "Game menu navigation tree from globalnavigation, linked to panel compositions per Information Display size, Match section, and capture/measurement status."),
    ("nav.screen", None, {"panel": "str", "profile": "str?", "ctx_id": "str?"}, "nav_screen", "call", "Screen content for Game view (captured cut-outs, Schematic fallback, or grid_only) with per-tile rectangles and cached PNG crops."),
    ("nav.captures_get", None, {}, "nav_captures_get", "call", "Read the configured captures_dir setting (empty by default)."),
    ("nav.captures_set", None, {"captures_dir": "str"}, "nav_captures_set", "call", "Set and persist the captures_dir setting in config.json."),
    ("nav.tile_tokens", None, {"panel": "str?", "element_id": "str?", "q": "str?"}, "nav_tile_tokens", "call", "Colour tokens reaching the selected tile or matching its element id."),
    ("playground.favourites", None, {}, "playground_favourites", "call", "Read the pinned Game Layouts favourites stored in the workspace."),
    ("playground.set_favourites", None, {"favourites": "list"}, "playground_set_favourites", "call", "Persist the pinned Game Layouts favourites in the workspace."),
    ("tables.list", None, {"q": "str?", "limit": "int?"}, "tables_list", "call", "The game's table views (ui-tableviews): name, path id, column count."),
    ("tables.view", None, {"path_id": "id", "project": "str?"}, "tables_view", "call", "One table view: its columns in order with width and flags, what each column's row cell draws (factory, default width, cell layout), the columns the factory could add; with a project, its patch file."),
    ("tables.usage", None, {"index": "str?"}, "tables_usage", "call", "Where table views are used: decode the view GUIDs from the layouts' InitFunction arguments in the FM27_LayoutMCP index (read-only) and store the map in the workspace; `tables.view` then returns `used_by` (layout, tile, compositions) and `used_by_summary`."),
    ("tables.edit", None, {"project": "str", "name": "str", "path_id": "id", "op": "obj"}, "tables_edit", "call", "Add a column edit (set-width, hide-column, show-column, move-column) to the project's patch file of a table view. Bundle target only."),
    ("tables.unedit", None, {"project": "str", "name": "str"}, "tables_unedit", "call", "Remove the patch file of a table view from the project."),
    ("layouts.list", None, {"q": "str?", "bundle": "str?", "limit": "int?"}, "layouts_list", "call", "The game's UXML layouts (VisualTreeAssets): bundle, name, path id, element count; filtered by name."),
    ("layouts.tree", None, {"bundle": "str", "path_id": "id", "project": "str?"}, "layouts_tree", "call", "One layout as an element tree (type, name, classes, attributes, inline style, bindings read-only), templates resolved one level; with a project, its patch file for that layout."),
    ("layouts.class_usage", None, {"class": "str"}, "layouts_class_usage", "call", "Where a USS class is used: layouts with elements carrying it, and the style rules that mention it."),
    ("layouts.edit", None, {"project": "str", "bundle": "str", "name": "str", "path_id": "id", "op": "obj"}, "layouts_edit", "call", "Add an edit (set-classes, set-inline, set-attr; addressed by element id plus a type/name guard) to the project's patch file of a layout. Bundle target only."),
    ("layouts.unedit", None, {"project": "str", "bundle": "str", "name": "str", "id": "int", "op": "str?"}, "layouts_unedit", "call", "Remove the edits of one element (or one op kind) from a layout's patch file."),
    ("font.tokens", None, {}, "font_tokens", "call", "The game's font-family tokens, the targets of a font swap."),
    ("font.set", None, {"project": "str", "token": "str", "path": "str"}, "font_set", "call", "Assign a .ttf/.otf file to a font token (native target: the export copies the font and writes the url() rule)."),
    ("font.remove", None, {"project": "str", "token": "str"}, "font_remove", "call", "Remove a font assignment."),
    ("inspector.status", None, {}, "inspector_status", "call", "Is the FM27 inspector pipe answering? {online, game, scene} or {online: false, reason}."),
    ("preview.live", None, {"project": "str"}, "preview_live", "call", "Live preview: write the project as a native skin skins/<name>-preview, ask the game to reload skins, screenshot it through the inspector. mode static + reason when the pipe is unavailable. Never touches bundles."),
    ("findings.get", None, {}, "findings_get", "call", "The Session 2 findings (the gallery themes in the game): themes, screens, a verdict per theme and screen, the findings, and which screenshots this workspace holds."),
    ("screens.list", None, {}, "screens_list", "call", "Game screenshots kept in the workspace (game-screens), for the tile organiser's backdrop; the folder is never part of a project or a skin."),
    ("screens.image", None, {"name": "str"}, "screens_image", "binary", "One game screenshot (PNG)."),
    ("screens.add", None, {"path": "str", "name": "str?", "replace": "bool?"}, "screens_add", "call", "Copy a PNG screenshot into the workspace's game-screens folder."),
    ("screens.remove", None, {"name": "str"}, "screens_remove", "call", "Delete one screenshot from the game-screens folder."),
    ("preview.live_image", None, {"path": "str"}, "preview_live_image", "binary", "A screenshot taken by preview.live."),
    ("update.status", None, {}, "update_status", "call", "Live game against the active version profile: same, catalog_changed (guided flow), tamper (bundle installs blocked) or no profile; plus the stored profiles."),
    ("update.profiles", None, {}, "update_profiles", "call", "Stored version profiles (id, build, catalog hash, counts)."),
    ("update.scan", None, {"build": "str?"}, "update_scan", "call", "Scan the vanilla snapshot into a version profile (tokens, sheets, rules, icon classes, hashes) stored under profiles/."),
    ("update.import_profile", None, {"path": "str", "build": "str?", "catalog_hash": "str?", "note": "str?"}, "update_import_profile", "call", "Scan a folder of stock style bundles of another game build (read-only) into a profile for diffing."),
    ("update.diff", None, {"old": "str", "new": "str", "project": "str?"}, "update_diff", "call", "Diff two profiles: tokens added/removed/changed/renamed, rules whose selector vanished or moved, sheets, icons, layouts; with a project, a state for each of its items (ok, target moved, target gone, vanilla value changed)."),
    ("update.autofix", None, {"project": "str", "old": "str", "new": "str"}, "update_autofix", "call", "Apply the auto-fixable (target moved) items to a project: token renames, rules moved to the sheet that now holds the game's rule, repointed images."),
    ("project.new_sheet", None, {"project": "str", "sheet": "str"}, "pf_new_sheet", "call", "Add an empty rule sheet styles/<sheet>.uss for a game stylesheet to a folder project."),
    ("project.delete", None, {"project": "str"}, "pf_remove", "call", "Remove a project from the list: the folder is moved to <workspace>/trash, not erased."),
    ("project.search", None, {"project": "str", "q": "str", "regex": "bool?", "case": "bool?"}, "pf_search", "call", "Find text in a folder project's text files."),
    ("project.create_folder", None, {"name": "str", "target": ("opt", ("enum", ["native", "bundles"])), "preset": "str?", "keep_club_colours": "bool?"}, "pf_create", "call",
     "New folder project: empty, or from a preset (written as a folder project with the chosen output from the start). keep_club_colours false turns the club-colour removal on."),
    ("native.preflight", None, {"project": "str"}, "native_preflight", "call", "What 'Put it in the game' would do, without doing it: the skin's name, what it carries (empty = nothing changed yet), the skins folder, first time or not."),
    ("native.put", None, {"project": "str"}, "native_put", "job", "Put the project in the game as a native skin (job; progress messages are plain words). Refuses a project that changes nothing."),
    ("native.remove", None, {"project": "str", "confirm": "bool?"}, "native_remove", "call", "Take a skin this editor wrote out of the skins folder (only a folder with the editor's marker; confirm must be true)."),
    ("theme.generate", None, {"background": "str", "accent": "str", "text": "str", "mode": ("opt", ("enum", ["dark", "light"]))}, "theme_generate", "call", "A theme from three colours, not written: what it writes and keeps, and the contrast check."),
    ("theme.create", None, {"name": "str", "background": "str", "accent": "str", "text": "str", "mode": ("opt", ("enum", ["dark", "light"])), "keep_club_colours": "bool?"}, "theme_create", "call", "Write a generated theme as a native folder project; refused when it fails the contrast check."),
    ("theme.gallery", None, {}, "theme_gallery", "call", "The gallery themes (inputs only, made by the same generator) with their contrast results."),
    ("simple.token_screens", None, {"token": "str"}, "simple_token_screens", "call", "On how many of the measured screens the shipped models hold an area this token paints: {screens, of, names}. Counts only."),
    ("share.save", None, {"project": "str", "path": "str", "studio_version": "str?", "overwrite": "bool?"}, "share_save", "call", "Save the skin as one file (a zip of its native skin folder, with the versions inside)."),
    ("share.inspect", None, {"path": "str"}, "share_inspect", "call", "What a skin file holds (name, versions, sheets, pictures, fonts, refused files); nothing is written."),
    ("share.open", None, {"path": "str", "name": "str"}, "share_open", "call", "Open a skin file as a new project, through the read-only native import; nothing is put into the game."),
    ("project.start_over_preview", None, {"project": "str"}, "start_over_preview", "call", "What Start over takes away."),
    ("project.start_over", None, {"project": "str", "confirm": "bool?"}, "start_over", "call", "Back to the game's look; the previous state goes to the workspace trash."),
    ("simple.pictures", None, {}, "simple_pictures", "call", "S6: the game's pictures a native skin can replace (wallpapers and USS-class icons), the wallpaper places, and where Look at it shows them."),
    ("simple.literal_info", None, {"rgb": "str", "a": "num?"}, "simple_literal_info", "call", "What a literal colour swap copies into a native skin: {uses, selectors, copied_rules, limit, offered}."),
    ("tokens.browse", None, {"used_only": "bool?"}, "browse_colours", "call", "Every colour token the game's rules use (all with used_only false): name, colour, number of rule paths it paints."),
    ("app.explain", None, {"message": "str"}, "explain", "call", "An engine message in plain words: {plain, details}."),
    ("project.migrate", None, {"project": "str"}, "pf_migrate", "call", "Convert a legacy <name>.skin.json into a project folder (verified round trip; the old file is kept as .migrated)."),
    ("project.create", (P, "/api/preset"), {"name": "str", "preset": "str?"}, "preset", "call", "New project, blank or from a preset."),

    ("build.bundles", (P, "/api/build"), {"name": "str", "allow_overlap": "bool?", "allow_unknown_impact": "bool?"}, "build", "job", "Patch fresh copies of the snapshot; gate; write packages. allow_overlap and allow_unknown_impact are deliberate, recorded overrides of the tile-overlap gate and the unresolved-impact block."),
    ("build.reach", (P, "/api/reach"), {"name": "str"}, "reach", "job", "Check scoped-rule selectors against the game layouts."),
    ("build.review", None, {"project": "str", "allow_overlap": "bool?", "allow_unknown_impact": "bool?"}, "build_review", "call", "What a bundle build would do, without writing: per-bundle typed adapter ops, validation findings (the tile-overlap gate), and the dependency-impact policy with buildability and installation readiness reported separately."),
    ("edit.adapters", None, {}, "edit_adapters", "call", "The typed asset adapters (stylesheet, composition, texture, sprite, font): the editable properties, the limitations and the evidence status of each."),
    ("edit.read", None, {"install_id": "str?", "bundle": "str", "path_id": "id"}, "edit_read", "call", "One asset read through its adapter (read only): identity, structured summary, fingerprint, properties, limitations, evidence."),
    ("install.profile_get", None, {"install_id": "str?"}, "install_profile_get", "call", "The stored installation profile (build, catalog, integrity files), its problems and how the folder differs now. Read only."),
    ("install.profile_select", None, {"game_dir": "str?", "role": ("opt", ("enum", ["installed", "copy", "test", "production"])), "game_build": "str?"}, "install_profile_select", "call", "Describe a game folder and store its profile (nothing is written to the game folder)."),
    ("inventory.scan", None, {"install_id": "str?", "verify": "bool?", "max_unverified_days": "int?"}, "inventory_scan", "job", "Inventory every bundle of the installation into the registry: size, hashes, uncompressed CRC-32, CAB, objects, dependencies, asset index. Read only, cancellable, incremental."),
    ("inventory.status", None, {"install_id": "str?"}, "inventory_status", "call", "Bundle counts by state, asset count and the last scan."),
    ("inventory.list", None, {"install_id": "str?", "q": "str?", "state": "str?", "kind": "str?", "crc_status": "str?", "limit": "int?", "offset": "int?"}, "inventory_list", "call", "The inventoried bundles, filtered, paged."),
    ("inventory.get", None, {"install_id": "str?", "path": "str"}, "inventory_get", "call", "One bundle record with its asset type counts."),
    ("registry.search", None, {"install_id": "str?", "q": "str?", "type": "str?", "bundle": "str?", "guid": "str?", "path_id": "id?", "panel_id": "str?", "ref_guid": "str?", "limit": "int?", "offset": "int?"}, "registry_search", "call", "Search the asset index by name, type, bundle, GUID, path id, panel id or referenced GUID."),
    ("registry.get", None, {"install_id": "str?", "bundle": "str", "cab": "str", "path_id": "id"}, "registry_get", "call", "One asset row by its key (bundle, CAB, path id)."),
    ("graph.build", None, {"install_id": "str?", "scope": ("opt", ("enum", ["ui", "all"])), "bundles": ("opt", ("list", "str")), "rebuild": "bool?"}, "graph_build", "job", "Build or refresh the asset dependency graph from the inventory: bundle dependencies, PPtrs through externals, GUID references. Read only, cancellable, incremental."),
    ("graph.status", None, {"install_id": "str?"}, "graph_status", "call", "Graph size: bundles by build state, edges by kind and resolution."),
    ("graph.uses", None, {"install_id": "str?", "bundle": "str", "cab": "str?", "path_id": "id?", "kinds": ("opt", ("list", "str")), "limit": "int?", "offset": "int?"}, "graph_uses", "call", "What an asset (or a bundle) uses: edges with provenance, resolution and direct/derived."),
    ("graph.used_by", None, {"install_id": "str?", "bundle": "str", "cab": "str?", "path_id": "id?", "kinds": ("opt", ("list", "str")), "limit": "int?", "offset": "int?"}, "graph_used_by", "call", "What uses an asset (or a bundle), including ambiguous references that list it as a candidate."),
    ("graph.reachable", None, {"install_id": "str?", "bundle": "str", "cab": "str", "path_id": "id", "direction": ("opt", ("enum", ["uses", "used_by"])), "max_depth": "int?", "max_nodes": "int?"}, "graph_reachable", "call", "Closure over resolved edges from one asset, with cycles and unresolved references listed."),
    ("graph.affected", None, {"install_id": "str?", "bundle": "str", "cab": "str", "path_id": "id", "edit_kind": ("enum", ["value", "reference", "identity"]), "new_targets": ("opt", ("list", "obj"))}, "graph_affected", "call", "Bundles an edit of one asset requires rebuilding, referrers that are only possibly affected, and what is unknown."),
    ("graph.screen", None, {"install_id": "str?", "panel_id": "str?", "bundle": "str?", "cab": "str?", "path_id": "id?", "max_depth": "int?", "max_nodes": "int?"}, "graph_screen", "call", "Screen-level UiDocument-style graph of a panel or asset, projected from the registry graph."),
    ("catalog.status", None, {"install_id": "str?"}, "catalog_status", "call", "The installation's catalog.bin and manifest.dat: identity, parse status, record counts, per-status bundle counts, and whether the stored annotation is stale. Read only."),
    ("catalog.annotate", None, {"install_id": "str?"}, "catalog_annotate", "job", "Fill every inventoried bundle's catalog record and manifest.dat columns (read only, cancellable): catalog CRC comparison per bundle and whole-file manifest lookup."),
    ("integrity.bundle", None, {"install_id": "str?", "path": "str"}, "integrity_bundle", "call", "One bundle's complete integrity record: hashes named for what they are, the catalog lookup separate from the CRC comparison, the manifest.dat lookup separate from both. Read only."),
    ("install.bundles", (P, "/api/install"), {"name": "str", "force": "bool?", "confirm_stale": "bool?"}, "do_install", "call", "Install the latest build with backup and verification."),
    ("install.preflight", None, {"project": "str", "install_id": "str?"}, "install_preflight", "call", "What installing the project's latest build would do, without writing anything: package validation, installation identity, per-file target states, integrity warnings and the confirmations needed. Blocked conditions cannot be confirmed away."),
    ("install.apply", None, {"project": "str", "install_id": "str?", "confirmations": ("opt", ("list", "str"))}, "install_apply", "job", "One installation transaction: verified backups, staged and atomically replaced files, post-write verification, durable journal. Cancellable before every destructive step; a cancelled or failed transaction is never reported as completed."),
    ("install.history", None, {"install_id": "str?", "limit": "int?"}, "install_history", "call", "The installation transactions of the installation, newest first, with recovery-required ones listed separately. Read only."),
    ("install.transaction", None, {"install_id": "str?", "tx_id": "str"}, "install_transaction", "call", "One transaction with its per-file operations, approved overrides and rollback state. Read only."),
    ("install.rollback", None, {"install_id": "str?", "tx_id": "str"}, "install_rollback", "job", "Roll one transaction back to its exact pre-installation state, verifying every restored file; an independently changed file is never overwritten."),
    ("install.recovery_scan", None, {"install_id": "str?"}, "install_recovery_scan", "call", "READ ONLY: the unfinished transactions, each assessed against the journal and the actual hashes on disk, with the safe actions and a recommendation. Nothing is modified."),
    ("install.recover", None, {"install_id": "str?", "tx_id": "str", "action": ("enum", ["rollback", "resume", "manual"])}, "install_recover", "job", "Explicit recovery of one unfinished transaction: rollback, resume (only where proven unambiguous, idempotent) or manual (marks it for a person, modifies nothing)."),
    ("customlayout.list", None, {}, "custom_layouts_list", "call", "READ ONLY: the screens customised in the game (files in the game's CustomGridCompositions folder, named by the composition) with the badge text and the warning for a bundle layout edit on such a screen."),
    ("playground.tile_set", None, {"composition": "str", "project": "str?"}, "playground_tile_set", "call", "The tiles available in one composition's own tile set (id, description object, configuration sizes): a SwapTile may only use these, plus any project-added sizes/tiles labelled 'added by project (bundle build required)'. Read only."),
    ("tiles.descriptions", None, {"q": "str?"}, "tiles_descriptions", "call", "List every TileDescription in ui-tileslayouts with its sizes and the UXML GUID each configuration uses."),
    ("tiles.element_sets", None, {"q": "str?"}, "tiles_element_sets", "call", "List every GridElementSet in ui-tileslayouts and the TileDescriptions it allows."),
    ("tiles.add_size", None, {"project": "str", "path_id": "id?", "description": "str?", "width": "int", "height": "int", "reuse_guid": "str?"}, "tiles_add_size", "call", "Record an add-tile-size project patch op on ui-tileslayouts, reusing an existing UXML GUID of that description."),
    ("tiles.set_allow", None, {"project": "str", "action": "str", "set_path_id": "id?", "element_set": "str?", "description_path_id": "id?", "description": "str?"}, "tiles_set_allow", "call", "Record a set-add-tile or set-remove-tile project patch op on a GridElementSet."),
    ("customlayout.preflight", None, {"project": "str"}, "customlayout_preflight", "call", "READ ONLY: what putting the latest build's custom-layout files into CustomGridCompositions under LocalLow would do: every file, each file already in the folder flagged (a screen customised in the game) and the confirmations needed to replace it."),
    ("customlayout.apply", None, {"project": "str", "confirmations": ("opt", ("list", "str"))}, "customlayout_apply", "call", "One custom-layout transaction: the folder backed up and verified, the files written through a temporary file and hash-checked, a journal kept. Refused unless every replace is confirmed and the game is closed."),
    ("customlayout.rollback", None, {"tx_id": "str"}, "customlayout_rollback", "call", "Roll one custom-layout transaction back to its exact earlier state: files it created are removed, the user's own files come back byte for byte, a file changed since is never overwritten."),
    ("customlayout.base", None, {"composition": "str", "profile": "str?"}, "customlayout_base", "call", "READ ONLY: the base custom-layout object for the canvas (the owner's file, otherwise the bundle composition), with every cell in its own space: main design cells and each optional-slice zone, plus the design grid and profile confidence."),
    ("customlayout.runtime", None, {"composition": "str", "object": "obj?", "edits": ("opt", ("list", "obj")), "project": "str?", "width": "int?", "height": "int?", "profile": "str?"}, "customlayout_runtime", "call", "READ ONLY: light runtime placement for the Game Layouts canvas at the active viewport profile (default 2560x1440 fullscreen, Small, Larger; windowed selectable). Returns only the cells and slots with their runtime rects and reasons, runtime problems and per-profile confidence."),
    ("customlayout.restore_before", None, {"tx_id": "str", "confirm": "bool?"}, "customlayout_restore_before", "call", "Put the game folder back to its state before one transaction, including when the game re-saved a file since Apply: the byte-exact backup comes back, or a file the transaction created is deleted. Without confirm it reports what changed and writes nothing."),
    ("customlayout.recovery_scan", None, {}, "customlayout_recovery_scan", "call", "READ ONLY: the unfinished custom-layout transactions, each assessed against the journal and the hashes on disk, with the safe action."),
    ("customlayout.mark_resolved", None, {"tx_id": "str"}, "customlayout_mark_resolved", "call", "Mark an unfinished transaction resolved by hand: the journal stops blocking Apply. Nothing is restored or deleted."),
    ("customlayout.apply_edits", None, {"project": "str", "composition": "str", "edits": ("list", "obj"), "confirmations": ("opt", ("list", "str")), "runtime": "obj?", "apply_to_breakpoints": "bool?"}, "customlayout_apply_edits", "call", "Build a valid custom-layout package from the Game Layouts canvas edits (x/y/w/h in their own space) and apply it through layouttx with a backup and journal. Refused if validation, a replacement confirmation, or the runtime overlap/off-grid check fails."),
    ("backup.list", (G, "/api/backups"), {}, "backups", "call", "Backup sets."),
    ("backup.restore", (P, "/api/restore"), {"backup": "str"}, "restore", "call", "Restore a backup set, or 'vanilla'."),
    ("native.info", (G, "/api/native/info"), {}, "native_info", "call", "The user skins folder, installed skins, wallpaper places."),
    ("native.export", (P, "/api/native/export"), {"project": "str", "id": "str?", "display": "str?", "dest": "str?"}, "native_export", "call", "Write the project as a native skin folder."),
    ("launcher.create", (P, "/api/launcher"), {"confirm": "bool?", "target_dir": "str?"}, "make_launcher", "call", "Plan or create the macOS launcher."),
    ("shell.open_folder", (P, "/api/open-folder"), {"path": "str"}, "open_folder", "call", "Open an export or skin folder in the file manager."),

    ("layout.state", (G, "/api/layout/state"), {}, "layout_state", "call", "The imported layout dump and its staleness."),
    ("layout.scan", None, {}, "layout_scan", "job", "Read the game's own UI bundles (VisualTreeAssets, composition sets and compositions, panel ids) and build/refresh the fmlayout-index/2 dump. Cancellable; a cancelled or failed read imports nothing, and the bundled hashes it records must match the snapshot's reference hashes."),
    ("layout.import", (P, "/api/layout/import"), {"data": "bytes", "name": "str?"}, "layout_import", "call", "Import a layout dump (fmlayout-index/2).", "data"),
    ("layout.screens", (G, "/api/layout/screens"), {"area": "str?", "q": "str?"}, "view_screens", "call", "Screens (panels) with areas."),
    ("layout.screen", (G, "/api/layout/screen"), {"panel": "str"}, "view_screen", "call", "One screen: layouts, compositions, cells."),
    ("layout.outline", (G, "/api/layout/outline"), {"layout": "int", "anc": ("opt", ("list", "int")), "q": "str?"}, "view_outline", "call", "Element outline of one layout."),
    ("where.token", (G, "/api/where/token"), {"name": "str"}, "where_token", "call", "Screens and areas a token paints."),
    ("where.literal", (G, "/api/where/literal"), {"rgb": "str", "a": "num"}, "where_literal", "call", "Screens and areas a literal paints."),
    ("where.search", (G, "/api/where/search"), {"q": "str?"}, "where_search", "call", "Where a class or selector is used."),
    ("placement.list", (G, "/api/placement/list"), {"project": "str"}, "placement_list", "call", "Stored placement edits."),
    ("placement.check", (P, "/api/placement/check"), {"project": "str", "edit": "obj"}, "placement_check", "call", "Validate one placement edit."),
    ("placement.add", (P, "/api/placement/add"), {"project": "str", "edit": "obj", "confirm": "bool?"}, "placement_add", "call", "Store a placement edit."),
    ("placement.remove", (P, "/api/placement/remove"), {"project": "str", "id": "str"}, "placement_remove", "call", "Remove a stored placement edit."),

    ("preview.model_names", (G, "/api/models"), {}, "models", "call", "Names of the measured screens."),
    ("preview.models", (G, "/api/preview/models"), {}, "preview_models", "call", "Measured screens with region counts."),
    ("preview.evaluate", (G, "/api/preview/model"), {"name": "str", "project": "str?"}, "preview_model", "call", "A screen's regions with vanilla and skin colours."),
    ("preview.image", (G, "/api/preview/image"), {"name": "str"}, "preview_image", "binary", "A measured screen's screenshot."),
    ("preview.suggest", (G, "/api/preview/suggest"), {"name": "str", "rgb": "str"}, "preview_suggest", "call", "Nearest tokens painting a screen."),
    ("verify.screenshot", (P, "/api/verify"), {"model": "str", "project": "str?", "data": "bytes"}, "do_verify", "call", "Compare an in-game screenshot with the expected colours.", "data"),

    ("images.catalog", (G, "/api/images/catalog"), {"refresh": "bool?"}, "images_catalog", "call", "Every texture, icon and SVG in the UI bundles."),
    ("images.thumb", (G, "/api/images/thumb"), {"bundle": "str", "path_id": "id"}, "images_thumb", "binary", "Thumbnail of one image."),
    ("images.source", (G, "/api/images/source"), {"project": "str", "file": "str"}, "images_source", "binary", "A project's stored replacement."),
    ("images.swap", (P, "/api/images/swap"), dict(PROJ, kind=("enum", ["texture", "svg", "icon"]), name="str?", fit=("opt", ("enum", ["cover", "contain", "stretch"])), data="bytes"), "images_swap", "call", "Store a replacement image for one slot.", "data"),
    ("images.swap_file", None, dict(PROJ, kind=("enum", ["texture", "svg", "icon"]), name="str?", fit=("opt", ("enum", ["cover", "contain", "stretch"])), path="str"), "images_swap_file", "call", "Like images.swap, reading the replacement from a local file path."),
    ("images.commit", None, dict(PROJ, kind=("enum", ["texture", "svg", "icon"]), name="str?", fit=("opt", ("enum", ["cover", "contain", "stretch"])), where=("opt", ("list", "str")), path="str?"), "images_commit", "call", "Commit the staged edit of one slot in a single write: replacement file (path; omit to keep the stored one), fit and where. Returns the project."),
    ("images.preview_file", None, {"path": "str"}, "images_preview_file", "binary", "A local image file as a PNG preview (for a staged, not yet stored replacement)."),
    ("images.fit", None, dict(PROJ, fit=("enum", ["cover", "contain", "stretch"])), "images_fit", "call", "Change how a stored replacement is fitted."),
    ("assets.conflicts", None, {"project": "str", "target": ("opt", ("enum", ["native", "bundles"]))}, "assets_conflicts", "call", "Conflict report of a project's image swaps: missing files, aspect and size problems, slots the game no longer has, wallpapers on the same place, icons a native skin cannot place."),
    ("images.remove", (P, "/api/images/remove"), dict(PROJ), "images_remove", "call", "Remove a swap."),
    ("images.where", (P, "/api/images/where"), dict(PROJ, where=("list", "str")), "images_where", "call", "Native skins: where a wallpaper swap is shown."),
    ("images.export", (G, "/api/images/export"), {"bundle": "str", "path_id": "id"}, "images_export", "binary", "One original at true size (PNG or zip)."),
    ("images.export_all", (P, "/api/images/export-all"), {"group": "str?", "kind": "str?", "q": "str?", "big": "bool?"}, "images_export_all", "job", "Export every image matching a filter."),

    ("compare.load", (P, "/api/compare/load"), {"path": "str"}, "compare_load", "call", "Load another skin (USS folder or bundles) for comparison."),
    ("compare.state", (G, "/api/compare/state"), {}, "compare_state", "call", "The loaded comparison."),
    ("compare.asset", (G, "/api/compare/asset"), {"file": "str"}, "compare_asset", "binary", "An image of the loaded USS skin."),
    ("compare.thumb", (G, "/api/compare/thumb"), {"side": ("enum", ["vanilla", "theirs"]), "bundle": "str", "path_id": "id"}, "compare_thumb", "binary", "Thumbnail of a differing image."),
    ("compare.import", (P, "/api/compare/import"), {"name": "str"}, "compare_import", "call", "New project from the comparison's colours."),
    ("skin.inspect", None, {"folder": "str", "stock_dir": "str?", "bundles": ("opt", ("list", "str"))}, "skin_inspect", "call", "Read-only diff of a third-party skin folder against stock bundles, grouped by screen and category. No write path."),
    ("skin.preview_composition", None, {"folder": "str", "composition": "str", "width": "int?", "height": "int?"}, "skin_preview_composition", "call", "Read-only rea runtime preview of one composition from an inspected skin folder at the pinned viewport."),
    ("skin.style_definitions", None, {"folder": "str", "stock_dir": "str?", "sheet": "str?", "q": "str?", "limit": "int?"}, "skin_style_definitions", "call", "Read-only list of classes/rules and variables in an inspected skin's StyleSheet."),
    ("styles.injected_get", None, {"project": "str"}, "styles_injected_get", "call", "Read a project's injected rules and variables targeting AlwaysAppliedStyleSheet."),
    ("styles.injected_save", None, {"project": "str", "text": "str"}, "styles_injected_save", "call", "Save AlwaysAppliedStyleSheet USS text and return diagnostics."),
    ("styles.import_from_skin", None, {"project": "str", "folder": "str", "kind": ("enum", ["class", "variable"]), "name": "str", "selector": "str?"}, "styles_import_from_skin", "call", "Import one class or variable from an inspected skin into AlwaysAppliedStyleSheet, tagged with source."),
]
def _build():
    return {row[0]: Method(row[0], row[1], dict(row[2]), row[3], row[4], row[5], row[6] if len(row) > 6 else None) for row in _TABLE}


METHODS = None


def methods():
    global METHODS
    if METHODS is None:
        METHODS = _build()
    return METHODS
