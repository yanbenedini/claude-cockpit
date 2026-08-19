import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import type { Overview } from '../types/api'

vi.mock('@tanstack/react-router', () => ({
  Link: ({ children }: { children: ReactNode }) => <a href="#">{children}</a>,
  useRouterState: () => '/',
}))

const overview: Overview = {
  account_id: 'acc-1',
  usage: {
    input_tokens: 1_000,
    output_tokens: 50_000,
    cache_write_tokens: 900_000,
    cache_write_5m_tokens: 100_000,
    cache_write_1h_tokens: 800_000,
    cache_read_tokens: 52_000_000,
    thinking_tokens: 12_000,
    new_tokens: 951_000,
    total_input_tokens: 52_901_000,
    processed_tokens: 52_951_000,
  },
  cost: {
    input_usd: 0.005,
    output_usd: 0.75,
    cache_write_usd: 8.2,
    cache_read_usd: 14.6,
    total_usd: 23.55,
  },
  full_price_usd: 157.07,
  cache_savings_usd: 133.52,
  cache_read_ratio: 0.986,
  sessions: 3,
  api_calls: 389,
  tasks: 26,
  projects: 2,
  active_days: 3,
  first_activity: '2026-08-16T10:00:00+00:00',
  last_activity: '2026-08-18T15:00:00+00:00',
  total_duration_seconds: 7_200,
  avg_tokens_per_task: 37_568,
  avg_tokens_per_session: 325_611,
  avg_cost_per_task: 0.9,
  daily: [
    { day: '2026-08-16', new_tokens: 100_000, cache_read_tokens: 1_000, cost_usd: 3, api_calls: 40, sessions: 1, tasks: 5 },
    { day: '2026-08-17', new_tokens: 300_000, cache_read_tokens: 2_000, cost_usd: 8, api_calls: 120, sessions: 1, tasks: 9 },
    { day: '2026-08-18', new_tokens: 551_000, cache_read_tokens: 3_000, cost_usd: 12.55, api_calls: 229, sessions: 1, tasks: 12 },
  ],
  by_model: [
    { model: 'claude-sonnet-5', display_name: 'Sonnet 5', api_calls: 304, new_tokens: 700_000, output_tokens: 30_000, cost_usd: 13.92, pricing_known: true },
    { model: 'claude-opus-5', display_name: 'Opus 5', api_calls: 85, new_tokens: 251_000, output_tokens: 20_000, cost_usd: 9.63, pricing_known: true },
  ],
  by_project: [
    { project_path: '/home/ubuntu', sessions: 2, new_tokens: 800_000, cost_usd: 20, api_calls: 300, last_activity: '2026-08-18T15:00:00+00:00' },
    { project_path: '/home/ubuntu/myfiles/app', sessions: 1, new_tokens: 151_000, cost_usd: 3.55, api_calls: 89, last_activity: '2026-08-17T15:00:00+00:00' },
  ],
  by_tool: [
    { tool: 'Edit', calls: 55 },
    { tool: 'Bash', calls: 33 },
  ],
  by_effort: [{ tool: 'high', calls: 389 }],
  heatmap: [{ weekday: 1, hour: 14, api_calls: 120, new_tokens: 400_000 }],
  top_sessions: [
    {
      session_id: 'sess-abc123',
      title: 'Statusline mais bonita',
      project_path: '/home/ubuntu',
      size_bytes: 733_334,
      started_at: '2026-08-18T12:00:00+00:00',
      ended_at: '2026-08-18T15:00:00+00:00',
      duration_seconds: 10_800,
      new_tokens: 500_000,
      cache_read_tokens: 20_000_000,
      processed_tokens: 20_500_000,
      cost_usd: 12.5,
      cache_savings_usd: 80,
      api_calls: 200,
      tasks: 13,
      peak_context_tokens: 280_578,
      peak_context_percent: 28.1,
      context_window: 1_000_000,
      models: ['claude-sonnet-5'],
      top_tools: [{ tool: 'Edit', calls: 30 }],
      git_branches: [],
      has_unknown_pricing: false,
    },
  ],
  unknown_pricing_models: [],
}

vi.mock('../hooks/use-accounts', () => ({
  useSelectedAccount: () => ({
    account: {
      id: 'acc-1',
      label: 'Yan Moura',
      data_dir: '/home/ubuntu/.claude',
      email: 'ymoura@ccmtecnologia.com.br',
      display_name: 'Yan Moura',
      organization_uuid: 'org',
      seat_tier: 'team_standard',
      billing_type: 'stripe_subscription',
      is_auto_detected: true,
      available: true,
    },
    isLoading: false,
  }),
  useAccounts: () => ({ data: [], isLoading: false }),
}))

const overviewState = { data: overview as Overview | undefined, isLoading: false, error: null as unknown }

vi.mock('../hooks/use-usage', () => ({
  useOverview: () => overviewState,
}))

const { DashboardPage } = await import('./dashboard-page')

function renderPage() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={queryClient}>
      <DashboardPage />
    </QueryClientProvider>,
  )
}

afterEach(() => {
  overviewState.data = overview
  overviewState.error = null
})

describe('DashboardPage', () => {
  it('mostra os cartoes principais com os valores formatados', async () => {
    renderPage()

    await waitFor(() => expect(screen.getByText('Visao geral')).toBeInTheDocument())
    expect(screen.getByText('Tokens gastos')).toBeInTheDocument()
    expect(screen.getByText('951.0k')).toBeInTheDocument()
    expect(screen.getByText('$23.55')).toBeInTheDocument()
    expect(screen.getByText('$133.52')).toBeInTheDocument()
  })

  it('lista modelos, projetos e sessoes de maior consumo', async () => {
    renderPage()

    await waitFor(() => expect(screen.getByText('Sonnet 5')).toBeInTheDocument())
    expect(screen.getByText('Opus 5')).toBeInTheDocument()
    expect(screen.getByText('Statusline mais bonita')).toBeInTheDocument()
    expect(screen.getByText('.../ubuntu/myfiles/app')).toBeInTheDocument()
  })

  it('identifica a conta no cabecalho', async () => {
    renderPage()
    await waitFor(() =>
      expect(
        screen.getByText(/Yan Moura · ymoura@ccmtecnologia.com.br · team_standard/),
      ).toBeInTheDocument(),
    )
  })

  it('avisa quando existe modelo sem preco conhecido', async () => {
    overviewState.data = { ...overview, unknown_pricing_models: ['claude-zeta-9'] }
    renderPage()
    await waitFor(() =>
      expect(screen.getByText(/claude-zeta-9/)).toBeInTheDocument(),
    )
  })

  it('mostra estado vazio quando a conta nao tem sessoes', async () => {
    overviewState.data = { ...overview, sessions: 0 }
    renderPage()
    await waitFor(() => expect(screen.getByText('Sem sessoes nesta conta')).toBeInTheDocument())
  })
})
