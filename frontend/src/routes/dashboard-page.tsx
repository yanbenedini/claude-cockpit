import { Link } from '@tanstack/react-router'
import {
  Activity,
  Blocks,
  CalendarClock,
  Coins,
  Cpu,
  DatabaseZap,
  Gauge,
  Layers,
  PiggyBank,
  TriangleAlert,
} from 'lucide-react'
import { useState } from 'react'

import { ActivityHeatmap } from '../components/charts/activity-heatmap'
import { CHART_SERIES } from '../components/charts/chart-theme'
import { DailyUsageChart, type DailyMetric } from '../components/charts/daily-usage-chart'
import { ModelShareChart } from '../components/charts/model-share-chart'
import { ToolRankingChart } from '../components/charts/tool-ranking-chart'
import { StatCard } from '../components/dashboard/stat-card'
import { Badge } from '../components/ui/badge'
import { Button } from '../components/ui/button'
import { Card } from '../components/ui/card'
import { EmptyState } from '../components/ui/empty-state'
import { ProgressBar } from '../components/ui/progress-bar'
import { Skeleton } from '../components/ui/skeleton'
import { useSelectedAccount } from '../hooks/use-accounts'
import { useOverview } from '../hooks/use-usage'
import {
  formatCurrency,
  formatDateTime,
  formatDuration,
  formatInteger,
  formatPercent,
  formatRelative,
  formatTokens,
  shortenPath,
} from '../lib/format'

const METRIC_OPTIONS: { value: DailyMetric; label: string }[] = [
  { value: 'new_tokens', label: 'Tokens' },
  { value: 'cost_usd', label: 'Custo' },
  { value: 'api_calls', label: 'Chamadas' },
  { value: 'tasks', label: 'Tasks' },
]

export function DashboardPage() {
  const { account, isLoading: loadingAccount } = useSelectedAccount()
  const { data, isLoading, error } = useOverview(account?.id)
  const [metric, setMetric] = useState<DailyMetric>('new_tokens')

  if (loadingAccount || (account && isLoading)) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-9 w-64" />
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 8 }, (_, index) => (
            <Skeleton key={index} className="h-28" />
          ))}
        </div>
        <Skeleton className="h-72" />
      </div>
    )
  }

  if (!account) {
    return (
      <EmptyState
        icon={<Layers className="h-8 w-8" />}
        title="Nenhuma conta conectada"
        description="Conecte um diretorio de dados do Claude Code (por exemplo ~/.claude) para ver o uso."
        action={
          <Link to="/settings">
            <Button variant="primary">Conectar conta</Button>
          </Link>
        }
      />
    )
  }

  if (error) {
    return (
      <EmptyState
        icon={<TriangleAlert className="h-8 w-8" />}
        title="Nao foi possivel carregar o uso"
        description={error instanceof Error ? error.message : 'Erro desconhecido'}
      />
    )
  }

  if (!data || data.sessions === 0) {
    return (
      <EmptyState
        icon={<Layers className="h-8 w-8" />}
        title="Sem sessoes nesta conta"
        description={`Nenhum transcript encontrado em ${account.data_dir}/projects.`}
      />
    )
  }

  const savingsPercent =
    data.full_price_usd > 0 ? (data.cache_savings_usd / data.full_price_usd) * 100 : 0

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Visao geral</h1>
          <p className="text-sm text-muted-foreground">
            {account.label}
            {account.email ? ` · ${account.email}` : ''}
            {account.seat_tier ? ` · ${account.seat_tier}` : ''}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          <Badge tone="neutral">
            <CalendarClock className="h-3 w-3" aria-hidden />
            {data.active_days} dias ativos
          </Badge>
          <Badge tone="neutral">ultima atividade {formatRelative(data.last_activity)}</Badge>
        </div>
      </header>

      {data.unknown_pricing_models.length > 0 ? (
        <Card className="border-warning/40 bg-warning/5">
          <Card.Content className="flex items-start gap-3 py-3">
            <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0 text-warning" aria-hidden />
            <p className="text-xs text-muted-foreground">
              Modelos sem preco no catalogo ({data.unknown_pricing_models.join(', ')}) usam tarifa
              de referencia. O custo desses modelos e aproximado.
            </p>
          </Card.Content>
        </Card>
      ) : null}

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Tokens gastos"
          value={formatTokens(data.usage.new_tokens)}
          hint={`${formatInteger(data.usage.new_tokens)} tokens novos (sem releitura de cache)`}
          icon={Cpu}
          tone="primary"
        />
        <StatCard
          label="Custo estimado (API)"
          value={formatCurrency(data.cost.total_usd)}
          hint="Quanto custaria pagando credito de API"
          icon={Coins}
          tone="warning"
        />
        <StatCard
          label="Economia do cache"
          value={formatCurrency(data.cache_savings_usd)}
          hint={`${formatPercent(savingsPercent)} abaixo do preco cheio (${formatCurrency(data.full_price_usd)})`}
          icon={PiggyBank}
          tone="success"
        />
        <StatCard
          label="Sessoes"
          value={formatInteger(data.sessions)}
          hint={`${formatInteger(data.tasks)} tasks · ${formatInteger(data.api_calls)} chamadas`}
          icon={Layers}
        />
        <StatCard
          label="Tokens processados"
          value={formatTokens(data.usage.processed_tokens)}
          hint={`${formatPercent(data.cache_read_ratio * 100)} do prompt veio do cache`}
          icon={DatabaseZap}
          footer={<ProgressBar value={data.cache_read_ratio * 100} tone="success" />}
        />
        <StatCard
          label="Media por task"
          value={formatTokens(data.avg_tokens_per_task)}
          hint={`${formatCurrency(data.avg_cost_per_task, 4)} por task em media`}
          icon={Gauge}
        />
        <StatCard
          label="Tempo de sessao"
          value={formatDuration(data.total_duration_seconds)}
          hint={`Primeira atividade em ${formatDateTime(data.first_activity)}`}
          icon={Activity}
        />
        <StatCard
          label="Projetos"
          value={formatInteger(data.projects)}
          hint={`Raciocinio: ${formatTokens(data.usage.thinking_tokens)} tokens de thinking`}
          icon={Blocks}
        />
      </section>

      <Card>
        <Card.Header className="flex-row items-center justify-between gap-3">
          <div>
            <Card.Title>Consumo por dia</Card.Title>
            <Card.Description>
              Serie continua entre a primeira e a ultima atividade da conta
            </Card.Description>
          </div>
          <div className="flex gap-1 rounded-md border border-border p-0.5">
            {METRIC_OPTIONS.map((option) => (
              <Button
                key={option.value}
                size="sm"
                variant={metric === option.value ? 'primary' : 'ghost'}
                onClick={() => setMetric(option.value)}
              >
                {option.label}
              </Button>
            ))}
          </div>
        </Card.Header>
        <Card.Content>
          <DailyUsageChart data={data.daily} metric={metric} variant={metric === 'cost_usd' ? 'bar' : 'area'} />
        </Card.Content>
      </Card>

      <section className="grid gap-4 lg:grid-cols-3">
        <Card>
          <Card.Header>
            <Card.Title>Custo por modelo</Card.Title>
            <Card.Description>Participacao no custo estimado</Card.Description>
          </Card.Header>
          <Card.Content className="space-y-3">
            <ModelShareChart data={data.by_model} />
            <ul className="space-y-2">
              {data.by_model.map((model, index) => (
                <li key={model.model} className="flex items-center gap-2 text-xs">
                  <span
                    className="h-2.5 w-2.5 shrink-0 rounded-full"
                    style={{ backgroundColor: CHART_SERIES[index % CHART_SERIES.length] }}
                    aria-hidden
                  />
                  <span className="min-w-0 flex-1 truncate font-medium">{model.display_name}</span>
                  <span className="numeric text-muted-foreground">
                    {formatTokens(model.new_tokens)}
                  </span>
                  <span className="numeric w-16 text-right font-medium">
                    {formatCurrency(model.cost_usd)}
                  </span>
                </li>
              ))}
            </ul>
          </Card.Content>
        </Card>

        <Card>
          <Card.Header>
            <Card.Title>Ferramentas mais usadas</Card.Title>
            <Card.Description>Chamadas de tool por nome</Card.Description>
          </Card.Header>
          <Card.Content>
            {data.by_tool.length > 0 ? (
              <ToolRankingChart data={data.by_tool.slice(0, 10)} />
            ) : (
              <p className="text-xs text-muted-foreground">Nenhuma ferramenta registrada.</p>
            )}
          </Card.Content>
        </Card>

        <Card>
          <Card.Header>
            <Card.Title>Composicao dos tokens</Card.Title>
            <Card.Description>Onde o consumo esta concentrado</Card.Description>
          </Card.Header>
          <Card.Content className="space-y-3">
            <TokenBreakdownRow
              label="Input novo"
              value={data.usage.input_tokens}
              total={data.usage.processed_tokens}
              cost={data.cost.input_usd}
            />
            <TokenBreakdownRow
              label="Escrita de cache"
              value={data.usage.cache_write_tokens}
              total={data.usage.processed_tokens}
              cost={data.cost.cache_write_usd}
            />
            <TokenBreakdownRow
              label="Leitura de cache"
              value={data.usage.cache_read_tokens}
              total={data.usage.processed_tokens}
              cost={data.cost.cache_read_usd}
            />
            <TokenBreakdownRow
              label="Output"
              value={data.usage.output_tokens}
              total={data.usage.processed_tokens}
              cost={data.cost.output_usd}
            />
            <div className="border-t border-border pt-3 text-xs text-muted-foreground">
              Cache 1h: {formatTokens(data.usage.cache_write_1h_tokens)} · cache 5m:{' '}
              {formatTokens(data.usage.cache_write_5m_tokens)}
            </div>
          </Card.Content>
        </Card>
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <Card>
          <Card.Header>
            <Card.Title>Atividade por horario</Card.Title>
            <Card.Description>Chamadas de API por dia da semana e hora</Card.Description>
          </Card.Header>
          <Card.Content>
            <ActivityHeatmap data={data.heatmap} />
          </Card.Content>
        </Card>

        <Card>
          <Card.Header>
            <Card.Title>Projetos</Card.Title>
            <Card.Description>Consumo por diretorio de trabalho</Card.Description>
          </Card.Header>
          <Card.Content className="space-y-3">
            {data.by_project.map((project) => {
              const share =
                data.usage.new_tokens > 0 ? (project.new_tokens / data.usage.new_tokens) * 100 : 0
              return (
                <div key={project.project_path} className="space-y-1.5">
                  <div className="flex items-baseline justify-between gap-2 text-xs">
                    <span className="truncate font-medium" title={project.project_path}>
                      {shortenPath(project.project_path, 3)}
                    </span>
                    <span className="numeric shrink-0 text-muted-foreground">
                      {formatTokens(project.new_tokens)} · {formatCurrency(project.cost_usd)}
                    </span>
                  </div>
                  <ProgressBar value={share} />
                  <p className="text-[11px] text-muted-foreground">
                    {formatInteger(project.sessions)} sessoes ·{' '}
                    {formatInteger(project.api_calls)} chamadas · ultima{' '}
                    {formatRelative(project.last_activity)}
                  </p>
                </div>
              )
            })}
          </Card.Content>
        </Card>
      </section>

      <Card>
        <Card.Header>
          <Card.Title>Sessoes que mais consumiram</Card.Title>
          <Card.Description>Top 10 por tokens novos</Card.Description>
        </Card.Header>
        <Card.Content className="overflow-x-auto p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-left text-xs text-muted-foreground">
                <th className="px-5 py-2 font-medium">Sessao</th>
                <th className="px-3 py-2 text-right font-medium">Tokens</th>
                <th className="px-3 py-2 text-right font-medium">Custo</th>
                <th className="px-3 py-2 text-right font-medium">Tasks</th>
                <th className="px-3 py-2 text-right font-medium">Pico ctx</th>
                <th className="px-5 py-2 text-right font-medium">Quando</th>
              </tr>
            </thead>
            <tbody>
              {data.top_sessions.map((session) => (
                <tr key={session.session_id} className="border-b border-border/60 last:border-0">
                  <td className="max-w-[22rem] px-5 py-2.5">
                    <Link
                      to="/sessions/$sessionId"
                      params={{ sessionId: session.session_id }}
                      className="block truncate font-medium text-primary hover:underline"
                    >
                      {session.title ?? session.session_id.slice(0, 8)}
                    </Link>
                    <span className="block truncate text-[11px] text-muted-foreground">
                      {shortenPath(session.project_path, 2)}
                    </span>
                  </td>
                  <td className="numeric px-3 py-2.5 text-right">
                    {formatTokens(session.new_tokens)}
                  </td>
                  <td className="numeric px-3 py-2.5 text-right">
                    {formatCurrency(session.cost_usd)}
                  </td>
                  <td className="numeric px-3 py-2.5 text-right">{session.tasks}</td>
                  <td className="numeric px-3 py-2.5 text-right">
                    {formatPercent(session.peak_context_percent)}
                  </td>
                  <td className="px-5 py-2.5 text-right text-xs text-muted-foreground">
                    {formatRelative(session.ended_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card.Content>
      </Card>
    </div>
  )
}

function TokenBreakdownRow({
  label,
  value,
  total,
  cost,
}: {
  label: string
  value: number
  total: number
  cost: number
}) {
  const share = total > 0 ? (value / total) * 100 : 0
  return (
    <div className="space-y-1.5">
      <div className="flex items-baseline justify-between gap-2 text-xs">
        <span className="font-medium">{label}</span>
        <span className="numeric text-muted-foreground">
          {formatTokens(value)} · {formatCurrency(cost)}
        </span>
      </div>
      <ProgressBar value={share} tone={label === 'Leitura de cache' ? 'success' : 'primary'} />
    </div>
  )
}
