import { Link, useNavigate } from '@tanstack/react-router'
import {
  ArrowLeft,
  Brain,
  Clock,
  Coins,
  Cpu,
  Filter,
  GitBranch,
  HardDrive,
  Layers,
  PiggyBank,
  Search,
  Trash2,
  TriangleAlert,
  Wrench,
} from 'lucide-react'
import { useState } from 'react'

import { ContextTimelineChart } from '../components/charts/context-timeline-chart'
import { ToolRankingChart } from '../components/charts/tool-ranking-chart'
import { StatCard } from '../components/dashboard/stat-card'
import { Badge } from '../components/ui/badge'
import { Button } from '../components/ui/button'
import { Card } from '../components/ui/card'
import { ConfirmDialog } from '../components/ui/confirm-dialog'
import { EmptyState } from '../components/ui/empty-state'
import { Input } from '../components/ui/input'
import { Pagination } from '../components/ui/pagination'
import { ProgressBar } from '../components/ui/progress-bar'
import { Skeleton } from '../components/ui/skeleton'
import { useSelectedAccount } from '../hooks/use-accounts'
import {
  useDeleteSession,
  useDeleteTask,
  useTrash,
} from '../hooks/use-maintenance'
import { useSessionDetail } from '../hooks/use-usage'
import {
  formatBytes,
  formatCurrency,
  formatDateTime,
  formatDuration,
  formatInteger,
  formatPercent,
  formatTokens,
} from '../lib/format'

export function SessionDetailPage({ sessionId }: { sessionId: string }) {
  const navigate = useNavigate()
  const { account } = useSelectedAccount()
  const { data, isLoading, error } = useSessionDetail(account?.id, sessionId)
  const { data: trash } = useTrash()
  const deleteSession = useDeleteSession()
  const deleteTask = useDeleteTask()
  const deleteEnabled = trash?.delete_enabled ?? false

  const [sessionDialog, setSessionDialog] = useState(false)
  const [taskDialog, setTaskDialog] = useState<number | null>(null)
  const [taskSearch, setTaskSearch] = useState('')
  const [taskModel, setTaskModel] = useState<string | undefined>(undefined)
  const [taskPage, setTaskPage] = useState(1)
  const TASKS_PER_PAGE = 10

  const removeSession = (hard: boolean) => {
    if (!account) return
    deleteSession.mutate(
      { accountId: account.id, sessionId, hard },
      {
        onSuccess: () => {
          setSessionDialog(false)
          void navigate({ to: '/sessions' })
        },
      },
    )
  }

  const removeTask = () => {
    if (!account || taskDialog === null) return
    deleteTask.mutate(
      { accountId: account.id, sessionId, taskIndex: taskDialog },
      { onSuccess: () => setTaskDialog(null) },
    )
  }

  if (isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-72" />
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }, (_, index) => (
            <Skeleton key={index} className="h-28" />
          ))}
        </div>
        <Skeleton className="h-80" />
      </div>
    )
  }

  if (error || !data) {
    return (
      <EmptyState
        icon={<TriangleAlert className="h-8 w-8" />}
        title="Sessao nao encontrada"
        description={error instanceof Error ? error.message : undefined}
        action={
          <Link to="/sessions">
            <Button variant="primary">Voltar para sessoes</Button>
          </Link>
        }
      />
    )
  }

  const tasksWithCalls = data.tasks.filter((task) => task.api_calls > 0)
  const maxTaskTokens = Math.max(
    1,
    ...tasksWithCalls.map((task) => task.usage.new_tokens),
  )

  const taskModels = Array.from(
    new Set(
      tasksWithCalls.flatMap((task) =>
        task.models_used.map((model) => model.tool),
      ),
    ),
  ).sort()

  const filteredTasks = tasksWithCalls.filter((task) => {
    const matchesSearch =
      taskSearch.trim().length === 0 ||
      task.prompt_preview
        .toLowerCase()
        .includes(taskSearch.trim().toLowerCase())
    const matchesModel =
      !taskModel || task.models_used.some((model) => model.tool === taskModel)
    return matchesSearch && matchesModel
  })

  const taskPageCount = Math.max(
    1,
    Math.ceil(filteredTasks.length / TASKS_PER_PAGE),
  )
  const currentTaskPage = Math.min(taskPage, taskPageCount)
  const pagedTasks = filteredTasks.slice(
    (currentTaskPage - 1) * TASKS_PER_PAGE,
    currentTaskPage * TASKS_PER_PAGE,
  )

  return (
    <div className="space-y-6">
      <div className="space-y-3">
        <Link
          to="/sessions"
          className="inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
          Sessoes
        </Link>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <h1 className="text-xl font-semibold tracking-tight">
              {data.title ?? `Sessao ${data.session_id.slice(0, 8)}`}
            </h1>
            <p
              className="truncate text-sm text-muted-foreground"
              title={data.working_dirs.join('\n')}
            >
              {data.project_path}
              {data.working_dirs.length > 1 ? (
                <span className="ml-1.5 text-xs">
                  (+{data.working_dirs.length - 1} diretorios visitados)
                </span>
              ) : null}
            </p>
            <p className="mt-1 font-mono text-[11px] text-muted-foreground">
              {data.session_id}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-1.5">
            {data.models_used.map((model) => (
              <Badge key={model.tool} tone="primary">
                {model.tool.replace('claude-', '')} · {model.calls}
              </Badge>
            ))}
            {data.efforts_used.map((effort) => (
              <Badge key={effort.tool}>effort {effort.tool}</Badge>
            ))}
            {data.git_branches.map((branch) => (
              <Badge key={branch}>
                <GitBranch className="h-3 w-3" aria-hidden />
                {branch}
              </Badge>
            ))}
            <Badge>
              <HardDrive className="h-3 w-3" aria-hidden />
              {formatBytes(data.size_bytes)}
            </Badge>
            {deleteEnabled ? (
              <Button
                size="sm"
                variant="outline"
                className="border-destructive/40 text-destructive hover:bg-destructive/10"
                onClick={() => setSessionDialog(true)}
              >
                <Trash2 className="h-3.5 w-3.5" aria-hidden />
                Excluir sessao
              </Button>
            ) : null}
          </div>
        </div>
      </div>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Tokens gastos"
          value={formatTokens(data.usage.new_tokens)}
          hint={`${formatInteger(data.usage.new_tokens)} tokens novos`}
          icon={Cpu}
          tone="primary"
        />
        <StatCard
          label="Custo estimado"
          value={formatCurrency(data.cost.total_usd)}
          hint={`Preco cheio seria ${formatCurrency(data.full_price_usd)}`}
          icon={Coins}
          tone="warning"
        />
        <StatCard
          label="Economia do cache"
          value={formatCurrency(data.cache_savings_usd)}
          hint={`${formatTokens(data.usage.cache_read_tokens)} tokens lidos do cache`}
          icon={PiggyBank}
          tone="success"
        />
        <StatCard
          label="Duracao"
          value={formatDuration(data.duration_seconds)}
          hint={`${formatDateTime(data.started_at)} ate ${formatDateTime(data.ended_at)}`}
          icon={Clock}
        />
      </section>

      <Card>
        <Card.Header>
          <Card.Title>Janela de contexto ao longo da sessao</Card.Title>
          <Card.Description>
            Pico de {formatTokens(data.peak_context_tokens)} (
            {formatPercent(data.peak_context_percent)}) em uma janela de{' '}
            {formatTokens(data.context_window)} tokens
          </Card.Description>
        </Card.Header>
        <Card.Content className="space-y-3">
          <ContextTimelineChart
            data={data.context_timeline}
            contextWindow={data.context_window}
          />
          <ProgressBar
            value={data.peak_context_percent}
            tone={
              data.peak_context_percent >= 90
                ? 'danger'
                : data.peak_context_percent >= 70
                  ? 'warning'
                  : 'primary'
            }
          />
        </Card.Content>
      </Card>

      <section className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <Card.Header>
            <Card.Title>Tasks da sessao</Card.Title>
            <Card.Description>
              Cada task soma todas as chamadas de API entre dois prompts seus
            </Card.Description>
          </Card.Header>
          <Card.Content className="space-y-0 p-0">
            <div className="flex flex-wrap items-center gap-3 border-b border-border px-5 py-3">
              <div className="relative min-w-[14rem] flex-1">
                <Search
                  className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground"
                  aria-hidden
                />
                <Input
                  value={taskSearch}
                  onChange={(event) => {
                    setTaskSearch(event.target.value)
                    setTaskPage(1)
                  }}
                  placeholder="Buscar por prompt"
                  className="pl-9"
                  aria-label="Buscar tasks"
                />
              </div>
              {taskModels.length > 0 ? (
                <div className="flex items-center gap-1.5">
                  <Filter
                    className="h-3.5 w-3.5 text-muted-foreground"
                    aria-hidden
                  />
                  <select
                    value={taskModel ?? ''}
                    onChange={(event) => {
                      setTaskModel(event.target.value || undefined)
                      setTaskPage(1)
                    }}
                    aria-label="Filtrar por modelo"
                    className="h-9 rounded-md border border-input bg-background px-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  >
                    <option value="">Todos os modelos</option>
                    {taskModels.map((model) => (
                      <option key={model} value={model}>
                        {model.replace('claude-', '')}
                      </option>
                    ))}
                  </select>
                </div>
              ) : null}
            </div>
            {filteredTasks.length === 0 ? (
              <p className="px-5 py-6 text-center text-sm text-muted-foreground">
                Nenhuma task encontrada para esse filtro.
              </p>
            ) : (
              <ul className="divide-y divide-border">
                {pagedTasks.map((task) => (
                  <li key={task.index} className="space-y-2 px-5 py-3.5">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="flex items-center gap-2 text-xs text-muted-foreground">
                          <span className="grid h-5 w-5 place-items-center rounded bg-muted text-[10px] font-semibold">
                            {task.index}
                          </span>
                          {formatDateTime(task.started_at)} ·{' '}
                          {formatDuration(task.duration_seconds)} ·{' '}
                          {task.api_calls}x API · {formatBytes(task.size_bytes)}
                          {task.models_used.length > 0 ? (
                            <>
                              {' · '}
                              <span className="text-foreground/70">
                                {task.models_used
                                  .map((model) =>
                                    task.models_used.length > 1
                                      ? `${model.tool.replace('claude-', '')} ${model.calls}x`
                                      : model.tool.replace('claude-', ''),
                                  )
                                  .join(' + ')}
                              </span>
                            </>
                          ) : null}
                        </p>
                        <p className="mt-1 line-clamp-2 text-sm">
                          {task.prompt_preview || '—'}
                        </p>
                      </div>
                      <div className="flex shrink-0 items-start gap-1">
                        <div className="text-right">
                          <p className="numeric text-sm font-semibold">
                            {formatTokens(task.usage.new_tokens)}
                          </p>
                          <p className="numeric text-[11px] text-muted-foreground">
                            {formatCurrency(task.cost.total_usd, 4)}
                          </p>
                        </div>
                        {deleteEnabled ? (
                          <Button
                            size="sm"
                            variant="outline"
                            className="border-destructive/40 text-destructive hover:bg-destructive/10"
                            aria-label={`Excluir task ${task.index}`}
                            title="Excluir esta task e liberar espaco"
                            onClick={() => setTaskDialog(task.index)}
                          >
                            <Trash2 className="h-3.5 w-3.5" aria-hidden />
                            Excluir
                          </Button>
                        ) : null}
                      </div>
                    </div>
                    <ProgressBar
                      value={(task.usage.new_tokens / maxTaskTokens) * 100}
                    />
                    {task.tools_used.length > 0 ? (
                      <div className="flex flex-wrap gap-1">
                        {task.tools_used.map((tool) => (
                          <Badge key={tool.tool}>
                            {tool.tool} {tool.calls}
                          </Badge>
                        ))}
                      </div>
                    ) : null}
                  </li>
                ))}
              </ul>
            )}
            <Pagination
              page={currentTaskPage}
              pageCount={taskPageCount}
              onPageChange={setTaskPage}
            />
          </Card.Content>
        </Card>

        <div className="space-y-4">
          <Card>
            <Card.Header>
              <Card.Title>Composicao</Card.Title>
            </Card.Header>
            <Card.Content className="space-y-2.5 text-xs">
              <Row
                label="Input novo"
                value={formatTokens(data.usage.input_tokens)}
              />
              <Row
                label="Escrita de cache"
                value={formatTokens(data.usage.cache_write_tokens)}
              />
              <Row
                label="  · TTL 1h"
                value={formatTokens(data.usage.cache_write_1h_tokens)}
                muted
              />
              <Row
                label="  · TTL 5m"
                value={formatTokens(data.usage.cache_write_5m_tokens)}
                muted
              />
              <Row
                label="Leitura de cache"
                value={formatTokens(data.usage.cache_read_tokens)}
              />
              <Row
                label="Output"
                value={formatTokens(data.usage.output_tokens)}
              />
              <Row
                label="Thinking"
                value={formatTokens(data.usage.thinking_tokens)}
                icon={<Brain className="h-3 w-3" aria-hidden />}
              />
              <div className="space-y-2.5 border-t border-border pt-2.5">
                <Row
                  label="Processado total"
                  value={formatTokens(data.usage.processed_tokens)}
                />
                <Row
                  label="Transcript em disco"
                  value={formatBytes(data.size_bytes)}
                  icon={<HardDrive className="h-3 w-3" aria-hidden />}
                />
              </div>
            </Card.Content>
          </Card>

          <Card>
            <Card.Header>
              <Card.Title>Metadados</Card.Title>
            </Card.Header>
            <Card.Content className="space-y-2.5 text-xs">
              <Row
                label="Prompts seus"
                value={formatInteger(data.user_prompts)}
                icon={<Layers className="h-3 w-3" aria-hidden />}
              />
              <Row
                label="Chamadas de API"
                value={formatInteger(data.api_calls)}
              />
              <Row
                label="Chamadas de subagente"
                value={formatInteger(data.sidechain_calls)}
              />
              <Row
                label="Versoes do CLI"
                value={data.cli_versions.join(', ') || '—'}
              />
              <Row
                label="Diretorios visitados"
                value={formatInteger(data.working_dirs.length)}
              />
            </Card.Content>
          </Card>

          {data.tools_used.length > 0 ? (
            <Card>
              <Card.Header>
                <Card.Title>
                  <span className="inline-flex items-center gap-1.5">
                    <Wrench className="h-3.5 w-3.5" aria-hidden />
                    Ferramentas
                  </span>
                </Card.Title>
              </Card.Header>
              <Card.Content>
                <ToolRankingChart
                  data={data.tools_used.slice(0, 8)}
                  height={200}
                />
              </Card.Content>
            </Card>
          ) : null}
        </div>
      </section>

      <ConfirmDialog
        open={sessionDialog}
        title="Excluir esta sessao?"
        description={
          <>
            <strong className="text-foreground">
              {data.title ?? data.session_id.slice(0, 8)}
            </strong>{' '}
            sera removida do disco: {formatBytes(data.size_bytes)} em{' '}
            {formatInteger(tasksWithCalls.length)} tasks. Por padrao vai para a
            lixeira e pode ser restaurada.
          </>
        }
        warning="Excluir apaga o historico real da conversa. Depois de esvaziar a lixeira, nao ha como recuperar."
        confirmLabel="Mover para a lixeira"
        busy={deleteSession.isPending}
        onCancel={() => setSessionDialog(false)}
        onConfirm={() => removeSession(false)}
        extraAction={
          <Button
            variant="outline"
            className="mr-auto text-destructive"
            disabled={deleteSession.isPending}
            onClick={() => removeSession(true)}
          >
            Excluir definitivamente
          </Button>
        }
      />

      <ConfirmDialog
        open={taskDialog !== null}
        title={`Excluir a task ${taskDialog ?? ''}?`}
        description={
          <>
            As linhas dessa task saem do transcript, liberando{' '}
            <strong className="text-foreground">
              {formatBytes(
                data.tasks.find((task) => task.index === taskDialog)
                  ?.size_bytes ?? 0,
              )}
            </strong>
            . Uma copia integral do arquivo vai para a lixeira antes da
            alteracao, entao a sessao inteira pode ser restaurada.
          </>
        }
        warning="Reescrever o meio do transcript rompe a cadeia de mensagens: o claude --resume desta sessao pode deixar de funcionar."
        confirmLabel="Excluir task"
        busy={deleteTask.isPending}
        onCancel={() => setTaskDialog(null)}
        onConfirm={removeTask}
      />
    </div>
  )
}

function Row({
  label,
  value,
  muted,
  icon,
}: {
  label: string
  value: string
  muted?: boolean
  icon?: React.ReactNode
}) {
  return (
    <div className="flex items-center justify-between gap-3">
      <span
        className={
          muted
            ? 'flex items-center gap-1.5 text-muted-foreground'
            : 'flex items-center gap-1.5'
        }
      >
        {icon}
        {label}
      </span>
      <span className="numeric font-medium">{value}</span>
    </div>
  )
}
