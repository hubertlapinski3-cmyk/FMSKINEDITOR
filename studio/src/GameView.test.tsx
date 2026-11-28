// @vitest-environment jsdom
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import GameView from './GameView'
import * as engine from './engine'

vi.mock('./LayoutCanvas', () => ({
  default: ({ composition, profile }: { composition: string; profile?: string }) => (
    <div data-testid="mock-layout-canvas">
      LayoutCanvas:{composition}:{profile}
    </div>
  ),
}))

const mockTree = {
  top_entries: [
    {
      id: 'PortalSubtabs',
      label: 'Portal',
      panel: 'PortalScreen',
      guid: 'g-portal',
      context: 'none',
      composition_set: 'PortalSet',
      compositions_by_profile: { '2560x1440 fullscreen, Small, Larger': 'PortalComp-Large' },
      status: { captured_profiles: ['Small'], measured: true, measured_profiles: ['Small'], rebuilt: true, not_reached_reason: null, build_label: '27.1.0 (carried over to 27.1.1)' },
      primary: true,
      hide_from_nav_bar: false,
      items: [
        {
          label: 'Calendar',
          panel: 'CalendarTool',
          guid: 'g-cal',
          context: 'none',
          composition_set: 'CalSet',
          compositions_by_profile: {},
          status: { captured_profiles: [], measured: false, measured_profiles: [], rebuilt: false, not_reached_reason: null, build_label: '27.1.0 (carried over to 27.1.1)' },
          children: [],
        },
      ],
    },
    {
      id: 'SquadSubtabs',
      label: 'Squad',
      panel: 'SquadScreen',
      guid: 'g-squad',
      context: 'club',
      composition_set: 'SquadTileCompositionSet',
      compositions_by_profile: { '2560x1440 fullscreen, Small, Larger': 'SquadComposition-Large' },
      status: { captured_profiles: ['Small'], measured: true, measured_profiles: ['Small'], rebuilt: true, not_reached_reason: null, build_label: '27.1.0 (carried over to 27.1.1)' },
      primary: true,
      hide_from_nav_bar: false,
      items: [],
    },
  ],
  match_section: { id: 'Match', label: 'Match', items: [{ label: 'LiveMatch', panel: 'FullScreenTeamSelection', guid: 'g-m', context: 'match', composition_set: '', compositions_by_profile: {}, status: { captured_profiles: [], measured: false, measured_profiles: [], rebuilt: false, not_reached_reason: 'only in match', build_label: '27.1.0 (carried over to 27.1.1)' }, children: [], captured: false }] },
  more_screens: [{ area: 'Squad', items: [{ label: 'PlayerCard', panel: 'PlayerCard', guid: 'g-pc', context: 'player', composition_set: '', compositions_by_profile: {}, status: { captured_profiles: ['Small'], measured: true, measured_profiles: ['Small'], rebuilt: true, not_reached_reason: null, build_label: '27.1.0 (carried over to 27.1.1)' }, children: [] }] }],
  counts: { top_entries: 2, primary_top_entries: 2, dropdown_and_subtab_items: 1, linked_to_compositions: 2, match_section_items: 1, match_captured: 0, in_more_screens: 1, not_reached_total: 0 },
  not_reached_by_reason: {},
  captures_dir: '',
  build_label: '27.1.0 (carried over to 27.1.1)',
  sample_contexts: { player: [{ id: 'player-1', label: 'Player 1' }] },
}

describe('GameView', () => {
  beforeEach(() => {
    vi.restoreAllMocks()
    vi.spyOn(engine, 'rpc').mockImplementation(async (method: string, params?: any) => {
      if (method === 'nav.tree') return mockTree as any
      if (method === 'nav.captures_get') return { captures_dir: '' } as any
      if (method === 'nav.screen') {
        return {
          panel: params.panel,
          profile: params.profile,
          level: 'schematic',
          composition: params.panel === 'SquadScreen' ? 'SquadComposition-Large' : 'PortalComp-Large',
          composition_set: 'Set',
          content_rect: [15.6, 85.9, 2468.8, 1319.3],
          grid: [30, 16],
          confidence: 'measured',
          source_kind: 'measured',
          build_label: '27.1.0 (carried over to 27.1.1)',
          capture_date: '',
          tiles: [
            { cell_index: 0, element_id: 'FirstTeamOverview', composition: 'SquadComposition-Large', profile: params.profile, grid: [0, 0, 16, 9], rect: [15.6, 85.9, 1316.7, 742.1], source_kind: 'measured', confidence: 'measured', build_label: '27.1.0 (carried over to 27.1.1)' },
          ],
          elapsed_ms: 4.2,
        } as any
      }
      if (method === 'nav.tile_tokens') return { tokens: [{ name: '--cr-c-400', value: '#2e8b57', reach: 12, nodes: [{ name: 'root', classes: [] }] }] } as any
      if (method === 'where.token') return { screens: ['FirstTeamOverview'], areas: [] } as any
      if (method === 'playground.allowed_tiles') return { allowed: [{ element_id: 'Tactics', project_added: false }, { element_id: 'CustomCard', project_added: true }] } as any
      return {} as any
    })
  })

  it('supports navigation, back/forward, profile switch, edit mode, swap menu, and approximate colour overlay', async () => {
    const onProfileChange = vi.fn()
    const onOpenStylesEditor = vi.fn()
    render(
      <GameView
        project="demo"
        profile="2560x1440 fullscreen, Small, Larger"
        expSlotEdits={false}
        onProfileChange={onProfileChange}
        onOpenStylesEditor={onOpenStylesEditor}
        say={() => {}}
      />
    )

    await waitFor(() => expect(screen.getByTestId('gv-menu-SquadSubtabs')).toBeTruthy())
    expect(screen.getByTestId('gv-approx-label').textContent).toContain('approximate preview')

    // Navigate to Squad, then Back and Forward
    fireEvent.click(screen.getByTestId('gv-menu-SquadSubtabs'))
    await waitFor(() => expect((screen.getByTestId('gv-back') as HTMLButtonElement).disabled).toBe(false))
    fireEvent.click(screen.getByTestId('gv-back'))
    expect((screen.getByTestId('gv-forward') as HTMLButtonElement).disabled).toBe(false)
    fireEvent.click(screen.getByTestId('gv-forward'))

    // Profile switch
    fireEvent.click(screen.getByTestId('gv-profile-Medium'))
    expect(onProfileChange).toHaveBeenCalledWith('2560x1440 fullscreen, Medium, Larger')

    // Approximate colour overlay
    await waitFor(() => expect(screen.getByText('--cr-c-400')).toBeTruthy())
    fireEvent.click(screen.getByText('--cr-c-400'))
    await waitFor(() => expect(screen.getByTestId('gv-approx-overlay')).toBeTruthy())

    // Edit mode + swap menu with "bundle build required"
    fireEvent.click(screen.getByTestId('gv-edit-toggle'))
    await waitFor(() => expect(screen.getByTestId('mock-layout-canvas')).toBeTruthy())
    fireEvent.click(screen.getByTestId('gv-swap-btn'))
    await waitFor(() => expect(screen.getByText('bundle build required')).toBeTruthy())

    // Single toggle switches all tiles between cut-outs and Schematic
    fireEvent.click(screen.getByTestId('gv-view-mode-toggle'))
    expect(screen.getByTestId('gv-level-badge').textContent).toBe('schematic')
    expect(screen.getAllByText('Schematic. The game fills in the content.').length).toBeGreaterThan(0)

    // More screens & Match gap indicator + localStorage persistence
    fireEvent.click(screen.getByTestId('gv-more-screens-btn'))
    await waitFor(() => expect(screen.getByTestId('gv-more-screens-menu')).toBeTruthy())
    expect(localStorage.getItem('fm27.gameView.lastScreen')).toContain('SquadScreen')
  })
})
