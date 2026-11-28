import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { rpc } from './engine'
import LayoutCanvas from './LayoutCanvas'

type SchematicNode = { x: number; y: number; w: number; h: number; classes?: string[]; name?: string }

export interface NavTileItem {
  cell_index: number
  element_id: string
  composition: string
  profile: string
  grid: [number, number, number, number]
  rect: [number, number, number, number]
  source_kind: string
  confidence: string
  slot_zone?: string | null
  build_label?: string
  capture_date?: string
  cutout_data_url?: string
  default_view?: 'cutout' | 'schematic'
  schematic?: { schematic_data_url?: string | null; uxml_resolved: boolean; uxml_reason?: string; caption?: string; element_count?: number; nodes?: SchematicNode[] }
}

export interface NavScreenData {
  panel: string
  profile: string
  level: 'captured' | 'schematic' | 'grid_only'
  composition: string
  composition_set: string
  content_rect: [number, number, number, number]
  grid: [number, number]
  confidence: string
  source_kind: string
  build_label: string
  capture_date: string
  background_data_url?: string | null
  tiles: NavTileItem[]
  cached?: boolean
  elapsed_ms?: number
}

export interface NavItem {
  label: string
  panel: string
  guid: string
  context: string
  composition_set: string
  compositions_by_profile: Record<string, string | null>
  status: {
    captured_profiles: string[]
    measured: boolean
    measured_profiles: string[]
    rebuilt: boolean
    not_reached_reason: string | null
    build_label: string
  }
  children: NavItem[]
}

export interface NavTopEntry {
  id: string
  label: string
  panel: string
  guid: string
  context: string
  composition_set: string
  compositions_by_profile: Record<string, string | null>
  status: NavItem['status']
  primary: boolean
  hide_from_nav_bar: boolean
  items: NavItem[]
}

export interface NavTreeData {
  top_entries: NavTopEntry[]
  match_section: { id: string; label: string; items: (NavItem & { captured?: boolean })[] }
  more_screens?: { area: string; items: NavItem[] }[]
  counts: {
    top_entries: number
    primary_top_entries: number
    dropdown_and_subtab_items: number
    linked_menu_items?: number
    linked_to_compositions: number
    match_section_items: number
    match_captured?: number
    in_more_screens?: number
    not_reached_total: number
  }
  not_reached_by_reason: Record<string, number>
  captures_dir: string
  build_label: string
  sample_contexts: Record<string, { id: string; label: string }[]>
}

interface TokenChoice {
  name: string
  value: string
  reach: number
  nodes?: { name: string; classes: string[] }[]
}

interface LiteralChoice {
  hex: string
  elements: number
  nodes?: { name: string; classes: string[] }[]
}

interface Props {
  project: string | null
  profile: string
  expSlotEdits: boolean
  onProfileChange: (profile: string) => void
  onOpenStylesEditor: (tokenName: string, hexValue: string) => void
  say: (s: string) => void
}

export const GAME_VIEW_PROFILES = [
  { label: 'Small', value: '2560x1440 fullscreen, Small, Larger' },
  { label: 'Medium', value: '2560x1440 fullscreen, Medium, Larger' },
  { label: 'Large', value: '2560x1440 fullscreen, Large, Larger' },
] as const

const LAST_SCREEN_KEY = 'fm27.gameView.lastScreen'
const LAST_PROFILE_KEY = 'fm27.gameView.lastProfile'

function loadLastScreen(): { panel: string; topId: string; label: string } {
  try {
    const raw = window.localStorage.getItem(LAST_SCREEN_KEY)
    const parsed = raw ? JSON.parse(raw) : null
    if (parsed && typeof parsed.panel === 'string' && parsed.panel) return parsed
  } catch { /* ignore */ }
  return { panel: 'PortalScreen', topId: 'PortalSubtabs', label: 'Portal' }
}

export default function GameView({ project, profile, expSlotEdits, onProfileChange, onOpenStylesEditor, say }: Props) {
  const initialScreen = useMemo(loadLastScreen, [])
  const [tree, setTree] = useState<NavTreeData | null>(null)
  const [treeErr, setTreeErr] = useState<string>('')
  const [activeTopId, setActiveTopId] = useState<string>(initialScreen.topId)
  const [openDropdown, setOpenDropdown] = useState<string | null>(null)
  const [moreOpen, setMoreOpen] = useState<boolean>(false)
  const [history, setHistory] = useState<{ panel: string; topId: string; label: string }[]>([initialScreen])
  const [histIdx, setHistIdx] = useState<number>(0)
  const [ctxMap, setCtxMap] = useState<Record<string, string>>({
    player: 'player-1',
    staff: 'staff-1',
    competition: 'bundesliga',
    nation: 'germany',
  })
  const [screen, setScreen] = useState<NavScreenData | null>(null)
  const [loadingScreen, setLoadingScreen] = useState<boolean>(false)
  const [hoverTile, setHoverTile] = useState<NavTileItem | null>(null)
  const [selectedTile, setSelectedTile] = useState<NavTileItem | null>(null)
  const [editMode, setEditMode] = useState<boolean>(false)
  const [forceSchematic, setForceSchematic] = useState<boolean>(false)
  const [capturesDir, setCapturesDir] = useState<string>('')
  const [capturesOpen, setCapturesOpen] = useState<boolean>(false)
  const [tokens, setTokens] = useState<TokenChoice[]>([])
  const [literals, setLiterals] = useState<LiteralChoice[]>([])
  const [tintNodes, setTintNodes] = useState<{ name: string; classes: string[] }[]>([])
  const [tokenEmptyState, setTokenEmptyState] = useState<string>('')
  const [activeToken, setActiveToken] = useState<string>('')
  const [tokenTint, setTokenTint] = useState<string>('#2e8b57')
  const [tintTiles, setTintTiles] = useState<Record<string, boolean>>({})
  const [swapOpen, setSwapOpen] = useState<boolean>(false)
  const [allowedTiles, setAllowedTiles] = useState<{ element_id: string; project_added?: boolean }[]>([])
  const [swappedTile, setSwappedTile] = useState<Record<string, string>>({})
  const loadTimerRef = useRef<number>(0)

  const currentEntry = history[histIdx] || { panel: 'PortalScreen', topId: 'PortalSubtabs', label: 'Portal' }

  useEffect(() => {
    try {
      const savedProf = window.localStorage.getItem(LAST_PROFILE_KEY)
      if (savedProf && savedProf !== profile && GAME_VIEW_PROFILES.some((p) => p.value === savedProf)) {
        onProfileChange(savedProf)
      }
    } catch { /* ignore */ }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    try {
      window.localStorage.setItem(LAST_SCREEN_KEY, JSON.stringify(currentEntry))
      window.localStorage.setItem(LAST_PROFILE_KEY, profile)
    } catch { /* ignore */ }
  }, [currentEntry, profile])

  const loadTree = useCallback(async () => {
    try {
      const [t, c] = await Promise.all([
        rpc<NavTreeData>('nav.tree'),
        rpc<{ captures_dir: string }>('nav.captures_get'),
      ])
      setTree(t)
      setCapturesDir(c.captures_dir || t.captures_dir || '')
      setTreeErr('')
    } catch (e: any) {
      setTreeErr(String(e?.message || e))
    }
  }, [])

  useEffect(() => {
    loadTree()
  }, [loadTree])

  const activeTopEntry = useMemo(() => {
    if (!tree) return null
    if (activeTopId === 'Match') {
      return {
        id: 'Match',
        label: 'Match',
        panel: tree.match_section.items[0]?.panel || 'MatchScreen',
        items: tree.match_section.items,
      }
    }
    return tree.top_entries.find((t) => t.id === activeTopId) || tree.top_entries[0] || null
  }, [tree, activeTopId])

  const currentPanelMeta = useMemo(() => {
    if (!tree) return null
    for (const top of tree.top_entries) {
      if (top.panel === currentEntry.panel) return { context: top.context, status: top.status }
      for (const it of top.items) {
        if (it.panel === currentEntry.panel) return { context: it.context, status: it.status }
        for (const ch of it.children) {
          if (ch.panel === currentEntry.panel) return { context: ch.context, status: ch.status }
        }
      }
    }
    for (const m of tree.match_section.items) {
      if (m.panel === currentEntry.panel) return { context: m.context, status: m.status }
    }
    return null
  }, [tree, currentEntry.panel])

  const activeContextKind = currentPanelMeta?.context || 'none'
  const activeContextId = ctxMap[activeContextKind] || ''

  useEffect(() => {
    let live = true
    setLoadingScreen(true)
    loadTimerRef.current = performance.now()
    rpc<NavScreenData>('nav.screen', {
      panel: currentEntry.panel,
      profile,
      ctx_id: activeContextId || undefined,
    })
      .then((res) => {
        if (!live) return
        setScreen(res)
        setSelectedTile(res.tiles[0] || null)
        setHoverTile(null)
      })
      .catch((e) => {
        if (live) say(`Game view: ${String(e?.message || e)}`)
      })
      .finally(() => {
        if (live) setLoadingScreen(false)
      })
    return () => {
      live = false
    }
  }, [currentEntry.panel, profile, activeContextId, capturesDir, say])

  useEffect(() => {
    if (!selectedTile) {
      setTokens([])
      setLiterals([])
      return
    }
    let live = true
    rpc<{ tokens: TokenChoice[]; literals?: LiteralChoice[]; empty_state?: string }>('nav.tile_tokens', {
      panel: currentEntry.panel,
      element_id: selectedTile.element_id,
    })
      .then((res) => {
        if (!live) return
        setTokens(res.tokens || [])
        setLiterals(res.literals || [])
        setTokenEmptyState(res.empty_state || '')
        if (res.tokens?.length) {
          setActiveToken(res.tokens[0].name)
          setTintNodes(res.tokens[0].nodes || [])
          if (res.tokens[0].value.startsWith('#')) setTokenTint(res.tokens[0].value.slice(0, 7))
        } else {
          setTintNodes([])
        }
      })
      .catch(() => {
        if (live) {
          setTokens([])
          setLiterals([])
        }
      })
    return () => {
      live = false
    }
  }, [selectedTile, currentEntry.panel])

  const navigateTo = useCallback(
    (panel: string, topId: string, label: string) => {
      if (!panel) return
      setActiveTopId(topId)
      setOpenDropdown(null)
      setHistory((prev) => {
        const sliced = prev.slice(0, histIdx + 1)
        return [...sliced, { panel, topId, label }]
      })
      setHistIdx((i) => i + 1)
    },
    [histIdx]
  )

  const canBack = histIdx > 0
  const canForward = histIdx < history.length - 1

  const goBack = () => {
    if (!canBack) return
    const nextIdx = histIdx - 1
    setHistIdx(nextIdx)
    setActiveTopId(history[nextIdx].topId)
  }

  const goForward = () => {
    if (!canForward) return
    const nextIdx = histIdx + 1
    setHistIdx(nextIdx)
    setActiveTopId(history[nextIdx].topId)
  }

  const saveCapturesDir = async () => {
    try {
      const res = await rpc<{ captures_dir: string; captures?: number }>('nav.captures_set', { captures_dir: capturesDir })
      setCapturesDir(res.captures_dir)
      setCapturesOpen(false)
      await loadTree()
      say(res.captures_dir
        ? `Captures folder set: ${res.captures_dir} (${res.captures ?? 0} capture${res.captures === 1 ? '' : 's'} found)`
        : 'Captures folder cleared (using schematics/grid fallbacks).')
    } catch (e: any) {
      say(String(e?.message || e))
    }
  }

  const applyApproxTint = async (tokName: string, hex: string, nodes?: { name: string; classes: string[] }[]) => {
    setActiveToken(tokName)
    setTokenTint(hex)
    if (nodes) setTintNodes(nodes)
    try {
      const w = await rpc<{ screens?: string[]; areas?: string[] }>('where.token', { name: tokName })
      const hits = new Set((w.screens || []).concat(w.areas || []).map((s) => s.toLowerCase()))
      const next: Record<string, boolean> = {}
      for (const t of screen?.tiles || []) {
        const eid = t.element_id.toLowerCase()
        next[t.element_id] =
          selectedTile?.element_id === t.element_id ||
          Array.from(hits).some((h) => h.includes(eid) || eid.includes(h))
      }
      setTintTiles(next)
    } catch {
      if (selectedTile) setTintTiles({ [selectedTile.element_id]: true })
    }
  }

  const openSwapMenu = async () => {
    setSwapOpen((o) => !o)
    if (!screen?.composition) return
    try {
      const res = await rpc<{ allowed?: { element_id?: string; name?: string; project_added?: boolean }[] }>('playground.allowed_tiles', {
        composition: screen.composition,
        project: project || undefined,
      })
      const list = (res.allowed || []).map((a) => ({
        element_id: a.element_id || a.name || '',
        project_added: Boolean(a.project_added),
      }))
      setAllowedTiles(list.filter((x) => x.element_id))
    } catch {
      setAllowedTiles((screen.tiles || []).map((t) => ({ element_id: t.element_id })))
    }
  }

  const visibleTopMenus = useMemo(() => {
    if (!tree) return []
    const primary = tree.top_entries.filter((t) => t.primary && !t.hide_from_nav_bar)
    return primary.length ? primary : tree.top_entries.slice(0, 7)
  }, [tree])

  const contextOptions = tree?.sample_contexts?.[activeContextKind] || []

  return (
    <div className="gv-root" data-testid="game-view">
      {/* Game-like top navigation frame */}
      <header className="gv-topbar" data-testid="gv-topbar">
        <div className="gv-nav-hist">
          <button type="button" data-testid="gv-back" disabled={!canBack} onClick={goBack} title="Back">
            ←
          </button>
          <button type="button" data-testid="gv-forward" disabled={!canForward} onClick={goForward} title="Forward">
            →
          </button>
        </div>

        <nav className="gv-menus" aria-label="Game top navigation">
          {visibleTopMenus.map((top) => (
            <div key={top.id} className="gv-menu-wrap">
              <button
                type="button"
                data-testid={`gv-menu-${top.id}`}
                className={'gv-menu-btn' + (activeTopId === top.id ? ' on' : '')}
                onClick={() => {
                  if (top.panel) navigateTo(top.panel, top.id, top.label)
                  setOpenDropdown((d) => (d === top.id ? null : top.id))
                }}
              >
                {top.label} ▾
              </button>
              {openDropdown === top.id && top.items.length > 0 && (
                <div className="gv-dropdown" data-testid={`gv-dropdown-${top.id}`}>
                  {top.items.map((it, idx) => (
                    <div key={`${it.panel}-${idx}`} className="gv-dd-group">
                      <button
                        type="button"
                        className="gv-dd-item"
                        onClick={() => navigateTo(it.panel || top.panel, top.id, it.label)}
                      >
                        <span>{it.label}</span>
                        <span className="dim small">{it.status.measured ? 'measured' : it.status.rebuilt ? 'rebuilt' : 'grid'}</span>
                      </button>
                      {it.children.length > 0 && (
                        <div className="gv-dd-children">
                          {it.children.slice(0, 8).map((ch, cidx) => (
                            <button
                              key={`${ch.panel}-${cidx}`}
                              type="button"
                              className="gv-dd-child"
                              onClick={() => navigateTo(ch.panel || it.panel || top.panel, top.id, ch.label)}
                            >
                              {ch.label}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
          {tree && (
            <button
              type="button"
              data-testid="gv-menu-Match"
              className={'gv-menu-btn' + (activeTopId === 'Match' ? ' on' : '')}
              onClick={() => {
                const first = tree.match_section.items.find((m) => m.captured) || tree.match_section.items[0]
                if (first) navigateTo(first.panel, 'Match', 'Match')
              }}
            >
              Match ({tree.counts.match_captured ?? 0}/{tree.counts.match_section_items})
            </button>
          )}
          {tree?.more_screens && tree.more_screens.length > 0 && (
            <div className="gv-menu-wrap">
              <button
                type="button"
                data-testid="gv-more-screens-btn"
                className={'gv-menu-btn' + (moreOpen ? ' on' : '')}
                onClick={() => setMoreOpen((o) => !o)}
              >
                More screens ({tree.counts.in_more_screens ?? 0}) ▾
              </button>
              {moreOpen && (
                <div className="gv-dropdown" data-testid="gv-more-screens-menu">
                  {tree.more_screens.map((grp) => (
                    <div key={grp.area} className="gv-dd-group">
                      <div className="small dim">{grp.area} ({grp.items.length})</div>
                      {grp.items.map((it) => (
                        <button
                          key={it.panel}
                          type="button"
                          className="gv-dd-item"
                          onClick={() => {
                            setMoreOpen(false)
                            navigateTo(it.panel, activeTopId, it.label)
                          }}
                        >
                          <span>{it.label}</span>
                          <span className="dim small">{it.status.measured ? 'measured' : 'captured'}</span>
                        </button>
                      ))}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </nav>

        <div className="gv-topbar-right">
          <div className="gv-profiles" role="group" aria-label="Information Display size">
            {GAME_VIEW_PROFILES.map((p) => (
              <button
                key={p.value}
                type="button"
                data-testid={`gv-profile-${p.label}`}
                className={profile === p.value ? 'on' : ''}
                onClick={() => onProfileChange(p.value)}
              >
                {p.label}
              </button>
            ))}
          </div>

          <button type="button" data-testid="gv-captures-btn" onClick={() => setCapturesOpen((o) => !o)} title="Configure captures folder">
            Captures{capturesDir ? ' ✓' : ''}
          </button>

          <button
            type="button"
            data-testid="gv-view-mode-toggle"
            className={forceSchematic ? 'on' : ''}
            onClick={() => setForceSchematic((s) => !s)}
            title="Switch all tiles between captured cut-outs and Schematic view"
          >
            {forceSchematic ? 'Cut-outs' : 'Schematic'}
          </button>

          <button
            type="button"
            data-testid="gv-edit-toggle"
            className={editMode ? 'on' : ''}
            disabled={!screen?.composition}
            onClick={() => setEditMode((e) => !e)}
          >
            {editMode ? 'Done editing' : 'Edit'}
          </button>

          <div className="gv-continue-placeholder" data-testid="gv-continue-placeholder" title="Inert game date and Continue bar">
            <span className="dim small">24 Nov 2026</span>
            <button type="button" disabled>
              Continue
            </button>
          </div>
        </div>
      </header>

      {capturesOpen && (
        <div className="gv-captures-bar" data-testid="gv-captures-bar">
          <span>Captures folder (empty by default):</span>
          <input
            type="text"
            data-testid="gv-captures-input"
            value={capturesDir}
            onChange={(e) => setCapturesDir(e.target.value)}
            placeholder="Optional folder containing ALL1 PNG captures"
          />
          <button type="button" data-testid="gv-captures-save" onClick={saveCapturesDir}>
            Save
          </button>
          <button type="button" onClick={() => setCapturesOpen(false)}>
            Close
          </button>
        </div>
      )}

      {/* Subtab row + context picker + status badges */}
      <div className="gv-subbar">
        <div className="gv-subtabs" data-testid="gv-subtabs">
          {(activeTopEntry?.items || []).slice(0, 14).map((it: any, idx) => (
            <button
              key={`${it.panel}-${idx}`}
              type="button"
              className={currentEntry.panel === it.panel ? 'on' : ''}
              onClick={() => navigateTo(it.panel || activeTopEntry?.panel || '', activeTopEntry?.id || activeTopId, it.label)}
              title={activeTopId === 'Match' ? (it.captured ? 'Captured in ALL1 S2' : 'Not captured in ALL1 S2') : undefined}
            >
              {it.label}{activeTopId === 'Match' ? (it.captured ? ' ✓' : ' (not captured)') : ''}
            </button>
          ))}
        </div>

        <div className="gv-meta-badges">
          {contextOptions.length > 0 && (
            <label className="gv-ctx-picker" data-testid="gv-context-picker">
              <span className="dim small">{activeContextKind}:</span>
              <select
                value={activeContextId}
                onChange={(e) => setCtxMap((prev) => ({ ...prev, [activeContextKind]: e.target.value }))}
              >
                {contextOptions.map((opt) => (
                  <option key={opt.id} value={opt.id}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </label>
          )}

          <span className="gv-badge" data-testid="gv-level-badge">
            {forceSchematic ? 'schematic' : screen?.level === 'captured' ? 'captured' : screen?.level === 'schematic' ? 'schematic' : 'grid only'}
          </span>
          {screen && (
            <span className="gv-badge" data-testid="gv-confidence-badge">
              {screen.confidence} · {screen.build_label}
            </span>
          )}
          {screen?.elapsed_ms !== undefined && (
            <span className="dim small" data-testid="gv-perf-badge">
              {screen.elapsed_ms} ms{screen.cached ? ' (cached)' : ''}
            </span>
          )}
        </div>
      </div>

      {treeErr && <div className="warn small">{treeErr}</div>}

      {/* Main content area + Colours / Tile inspector side panel */}
      <div className="gv-body">
        <div className="gv-stage">
          {editMode && screen?.composition ? (
            <div className="gv-edit-wrap" data-testid="gv-edit-canvas">
              <div className="gv-edit-toolbar">
                <span>
                  Editing <b>{screen.composition}</b> · <span className="dim">content reflows in the game when resized</span>
                </span>
                <button type="button" data-testid="gv-swap-btn" onClick={openSwapMenu}>
                  Swap tile ▾
                </button>
              </div>
              {swapOpen && (
                <div className="gv-swap-menu" data-testid="gv-swap-menu">
                  <div className="small dim">Allowed tiles for {screen.composition}</div>
                  {allowedTiles.map((a) => (
                    <button
                      key={a.element_id}
                      type="button"
                      className="gv-swap-item"
                      onClick={() => {
                        if (selectedTile) {
                          setSwappedTile((prev) => ({ ...prev, [selectedTile.element_id]: a.element_id }))
                          say(`Staged swap ${selectedTile.element_id} -> ${a.element_id}${a.project_added ? ' (bundle build required)' : ''}`)
                        }
                        setSwapOpen(false)
                      }}
                    >
                      <span>{a.element_id}</span>
                      {a.project_added && <span className="gv-badge">bundle build required</span>}
                    </button>
                  ))}
                </div>
              )}
              <LayoutCanvas
                key={screen.composition}
                project={project}
                composition={screen.composition}
                profile={profile}
                expSlotEdits={expSlotEdits}
                onProfileChange={onProfileChange}
                onSelect={(tile) => {
                  if (tile?.element_id) {
                    const match = screen.tiles.find((t) => t.element_id === tile.element_id)
                    if (match) setSelectedTile(match)
                  }
                }}
                say={say}
              />
            </div>
          ) : (
            <div className="gv-frame-outer">
              <div className="gv-frame-16x9" data-testid="gv-canvas">
                {screen?.background_data_url && (
                  <img className="gv-bg-img" src={screen.background_data_url} alt={`${screen.panel} background`} />
                )}
                {!loadingScreen &&
                  (screen?.tiles || []).map((tile) => {
                    const [x, y, w, h] = tile.rect
                    const leftPct = (x / 2560) * 100
                    const topPct = (y / 1440) * 100
                    const widthPct = (w / 2560) * 100
                    const heightPct = (h / 1440) * 100
                    const useCutout = !forceSchematic && Boolean(tile.cutout_data_url)
                    const isSelected =
                      selectedTile?.cell_index === tile.cell_index && selectedTile?.element_id === tile.element_id
                    const hasTint = Boolean(tintTiles[tile.element_id])
                    const displayId = swappedTile[tile.element_id] || tile.element_id
                    return (
                      <div
                        key={`${tile.cell_index}-${tile.element_id}`}
                        data-testid={`gv-tile-${tile.element_id}`}
                        className={'gv-tile' + (isSelected ? ' selected' : '')}
                        style={{
                          left: `${leftPct}%`,
                          top: `${topPct}%`,
                          width: `${widthPct}%`,
                          height: `${heightPct}%`,
                        }}
                        onMouseEnter={() => setHoverTile(tile)}
                        onMouseLeave={() =>
                          setHoverTile((h0) =>
                            h0?.cell_index === tile.cell_index && h0?.element_id === tile.element_id ? null : h0
                          )
                        }
                        onClick={() => setSelectedTile(tile)}
                      >
                        {useCutout && tile.cutout_data_url ? (
                          <img className="gv-tile-img" src={tile.cutout_data_url} alt={displayId} />
                        ) : tile.schematic?.schematic_data_url ? (
                          <div className="gv-tile-schematic">
                            <img className="gv-tile-img" src={tile.schematic.schematic_data_url} alt={displayId} />
                            <div className="gv-tile-fallback">
                              <span className="gv-tile-name">{displayId} ({tile.grid[2]}×{tile.grid[3]})</span>
                              <span className="dim small">Schematic. The game fills in the content.</span>
                            </div>
                          </div>
                        ) : (
                          <div className="gv-tile-fallback">
                            <span className="gv-tile-name">{displayId} ({tile.grid[2]}×{tile.grid[3]})</span>
                            <span className="dim small">Schematic. The game fills in the content.</span>
                          </div>
                        )}
                        {hasTint && !tile.schematic?.schematic_data_url && tintNodes.length > 0 && (
                          <div
                            className="gv-tint-overlay"
                            data-testid="gv-approx-overlay"
                            style={{ backgroundColor: tokenTint }}
                            title={`approximate preview (${activeToken})`}
                          />
                        )}
                        {hasTint && tile.schematic?.schematic_data_url && (tile.schematic.nodes ?? []).filter((nd: SchematicNode) => tintNodes.some((tn) => (tn.name && tn.name === nd.name) || (tn.classes || []).some((c) => (nd.classes || []).includes(c)))).map((nd: SchematicNode, ni: number) => (
                          <div key={ni} className="gv-tint-overlay" style={{
                            left: `${(nd.x / 256) * 100}%`, top: `${(nd.y / 144) * 100}%`,
                            width: `${(nd.w / 256) * 100}%`, height: `${(nd.h / 144) * 100}%`,
                            backgroundColor: tokenTint, opacity: 0.55,
                          }} title={`tinted: ${nd.name} (${(nd.classes || []).join(' ')})`} />
                        ))}
                      </div>
                    )
                  })}
                {!loadingScreen && screen && screen.tiles.length === 0 && (
                  <div className="gv-empty-panel" data-testid="gv-not-captured">
                    <div>
                      <b>Not captured yet</b> — {screen.panel}
                    </div>
                    <div className="dim small">
                      Reason: {currentPanelMeta?.status.not_reached_reason || 'No tile composition linked for this panel.'}
                    </div>
                  </div>
                )}
              </div>
              {hoverTile && (
                <div className="gv-hover-bar" data-testid="gv-hover-info">
                  <b>{hoverTile.element_id}</b> · {hoverTile.composition} · {hoverTile.profile} · {hoverTile.confidence} ·{' '}
                  {hoverTile.capture_date ? `captured ${hoverTile.capture_date} · ` : ''}
                  {hoverTile.build_label}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Right side panel: Rebuilt toggle + Colours */}
        <aside className="gv-side" data-testid="gv-side-panel">
          <div className="gv-side-section">
            <div className="gv-side-title">Selected tile</div>
            {selectedTile ? (
              <>
                <div className="mono small">{swappedTile[selectedTile.element_id] || selectedTile.element_id}</div>
                <div className="dim small">
                  {selectedTile.composition} · {selectedTile.confidence}
                </div>
                <div className="dim small">Schematic. The game fills in the content.</div>
              </>
            ) : (
              <div className="dim small">Click a tile to inspect or colour it.</div>
            )}
          </div>

          <div className="gv-side-section">
            <div className="gv-side-title">Colours (approximate preview)</div>
            <div className="dim small" data-testid="gv-approx-label">
              approximate preview — open in styles editor for exact USS rules
            </div>
            <div className="gv-colour-controls">
              <input
                type="color"
                data-testid="gv-colour-picker"
                value={tokenTint}
                onChange={(e) => {
                  const hex = e.target.value
                  setTokenTint(hex)
                  if (activeToken) applyApproxTint(activeToken, hex)
                }}
              />
              <button
                type="button"
                data-testid="gv-open-styles"
                disabled={!activeToken}
                onClick={() => onOpenStylesEditor(activeToken, tokenTint)}
              >
                Open in styles editor
              </button>
            </div>
            <div className="gv-token-list">
              {tokens.length === 0 && tokenEmptyState && (
                <div className="dim small" data-testid="gv-token-empty">{tokenEmptyState}</div>
              )}
              {tokens.slice(0, 12).map((t) => (
                <button
                  key={t.name}
                  type="button"
                  className={'gv-token-row' + (activeToken === t.name ? ' on' : '')}
                  onClick={() => applyApproxTint(t.name, t.value.startsWith('#') ? t.value.slice(0, 7) : tokenTint, t.nodes)}
                >
                  <span className="gv-swatch" style={{ background: t.value || '#444' }} />
                  <span className="mono small">{t.name}</span>
                </button>
              ))}
              {literals.map((l) => (
                <button
                  key={l.hex}
                  type="button"
                  data-testid="gv-literal-row"
                  className={'gv-token-row' + (activeToken === l.hex ? ' on' : '')}
                  onClick={() => applyApproxTint(l.hex, l.hex.slice(0, 7), l.nodes)}
                >
                  <span className="gv-swatch" style={{ background: l.hex }} />
                  <span className="mono small">{l.hex}</span>
                </button>
              ))}
            </div>
          </div>
        </aside>
      </div>
    </div>
  )
}
