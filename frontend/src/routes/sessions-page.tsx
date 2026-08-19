import { Link } from '@tanstack/react-router'
import {
  Filter,
  HardDrive,
  ListTree,
  Search,
  Trash2,
  TriangleAlert,
} from 'lucide-react'
import { useMemo, useState } from 'react'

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
import { useDeleteSession, useTrash } from '../hooks/use-maintenance'
import { useSessions } from '../hooks/use-usage'
import {
  formatBytes,
  formatCurrency,
  formatDateTime,
  formatDuration,
  formatInteger,
  formatPercent,
  formatTokens,
  shortenPath,
} from '../lib/format'
import type { SessionSummary } from '../types/api'
import { cn } from '../lib/utils'

type SortKey = 'recent' | 'tokens' | 'cost' | 'context'

const SESSIONS_PER_PAGE = 10

const SORTS: { value: SortKey; label: string }[] = [
  { value: 'recent', label: 'Recentes' },
  { value: 'tokens', label: 'Tokens' },
  { value: 'cost', label: 'Custo' },
  { value: 'context', label: 'Pico de contexto' },
]

export function SessionsPage() {
  const { account } = useSelectedAccount()
  const [search, setSearch] = useState('')
  const [project, setProject] = useState<string | undefined>(undefined)
  const [sort, setSort] = useState<SortKey>('recent')
  const [page, setPage] = useState(1)
  const [pending, setPending] = useState<SessionSummary | null>(null)
  const { data, isLoading, error } = useSessions({
    accountId: account?.id,
    search: search || undefined,
    project,
  })
  const { data: trash } = useTrash()
  const deleteSession = useDeleteSession()
  const deleteEnabled = trash?.delete_enabled ?? false

  const confirmDelete = (hard: boolean) => {
    if (!account || !pending) return
    deleteSession.mutate(
      { accountId: account.id, sessionId: pending.session_id, hard },
      { onSuccess: () => setPending(null) },
    )
  }

  const projects = useMemo(() => {
    const unique = new Set((data ?? []).map((item) => item.project_path))
    return Array.from(unique).sort()
  }, [data])

  const sorted = useMemo(() => {
    const list = [...(data ?? [])]
    if (sort === 'tokens')
      return list.sort((a, b) => b.new_tokens - a.new_tokens)
    if (sort === 'cost') return list.sort((a, b) => b.cost_usd - a.cost_usd)
    if (sort === 'context')
      return list.sort(
        (a, b) => b.peak_context_percent - a.peak_context_percent,
      )
    return list
  }, [data, sort])

  const pageCount = Math.max(1, Math.ceil(sorted.length / SESSIONS_PER_PAGE))
  const currentPage = Math.min(page, pageCount)
  const paged = sorted.slice(
    (currentPage - 1) * SESSIONS_PER_PAGE,
    currentPage * SESSIONS_PER_PAGE,
  )

  if (!account) {
    return (
      <EmptyState
        icon={<ListTree className="h-8 w-8" />}
        title="Nenhuma conta conectada"
        description="Conecte uma conta para listar sessoes."
        action={
          <Link to="/settings">
            <Button variant="primary">Conectar conta</Button>
          </Link>
        }
      />
    )
  }

  return (
    <div className="space-y-5">
      <header className="space-y-1">
        <h1 className="text-xl font-semibold tracking-tight">Sessoes</h1>
        <p className="text-sm text-muted-foreground">
          {data
            ? `${formatInteger(data.length)} sessoes em ${account.label} · ${formatBytes(
                data.reduce((total, item) => total + item.size_bytes, 0),
              )} em disco`
            : 'Carregando...'}
        </p>
        {trash && !deleteEnabled ? (
          <p className="text-xs text-muted-foreground">
            Exclusao de sessoes desativada.{' '}
            <Link to="/settings" className="text-primary hover:underline">
              Como habilitar
            </Link>
          </p>
        ) : null}
      </header>

      <Card>
        <Card.Content className="flex flex-wrap items-center gap-3">
          <div className="relative min-w-[16rem] flex-1">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted-foreground"
              aria-hidden
            />
            <Input
              value={search}
              onChange={(event) => {
                setSearch(event.target.value)
                setPage(1)
              }}
              placeholder="Buscar por titulo, prompt, projeto ou id"
              className="pl-9"
              aria-label="Buscar sessoes"
            />
          </div>

          <div className="flex items-center gap-1.5">
            <Filter className="h-3.5 w-3.5 text-muted-foreground" aria-hidden />
            <select
              value={project ?? ''}
              onChange={(event) => {
                setProject(event.target.value || undefined)
                setPage(1)
              }}
              aria-label="Filtrar por projeto"
              className="h-9 rounded-md border border-input bg-background px-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <option value="">Todos os projetos</option>
              {projects.map((item) => (
                <option key={item} value={item}>
                  {shortenPath(item, 2)}
                </option>
              ))}
            </select>
          </div>

          <div className="flex gap-1 rounded-md border border-border p-0.5">
            {SORTS.map((option) => (
              <Button
                key={option.value}
                size="sm"
                variant={sort === option.value ? 'primary' : 'ghost'}
                onClick={() => {
                  setSort(option.value)
                  setPage(1)
                }}
              >
                {option.label}
              </Button>
            ))}
          </div>
        </Card.Content>
      </Card>

      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 5 }, (_, index) => (
            <Skeleton key={index} className="h-24" />
          ))}
        </div>
      ) : error ? (
        <EmptyState
          icon={<TriangleAlert className="h-8 w-8" />}
          title="Erro ao carregar sessoes"
          description={error instanceof Error ? error.message : undefined}
        />
      ) : sorted.length === 0 ? (
        <EmptyState
          icon={<ListTree className="h-8 w-8" />}
          title="Nenhuma sessao encontrada"
          description="Ajuste a busca ou o filtro de projeto."
        />
      ) : (
        <>
          <ul className="space-y-3">
            {paged.map((session) => (
              <li key={session.session_id}>
                <Link
                  to="/sessions/$sessionId"
                  params={{ sessionId: session.session_id }}
                  className="block rounded-lg border border-border bg-card p-4 transition-colors hover:border-primary/40 hover:bg-accent/40"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-semibold">
                        {session.title ??
                          `Sessao ${session.session_id.slice(0, 8)}`}
                      </p>
                      <p className="truncate text-xs text-muted-foreground">
                        {session.project_path}
                      </p>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <Badge>
                        <HardDrive className="h-3 w-3" aria-hidden />
                        {formatBytes(session.size_bytes)}
                      </Badge>
                      {session.models.map((model) => (
                        <Badge key={model} tone="primary">
                          {model.replace('claude-', '')}
                        </Badge>
                      ))}
                      {session.git_branches.slice(0, 1).map((branch) => (
                        <Badge key={branch}>{branch}</Badge>
                      ))}
                      {session.has_unknown_pricing ? (
                        <Badge tone="warning">preco aproximado</Badge>
                      ) : null}
                      {deleteEnabled ? (
                        <Button
                          size="sm"
                          variant="outline"
                          className="border-destructive/40 text-destructive hover:bg-destructive/10"
                          aria-label={`Excluir sessao ${session.title ?? session.session_id}`}
                          onClick={(event) => {
                            event.preventDefault()
                            event.stopPropagation()
                            setPending(session)
                          }}
                        >
                          <Trash2 className="h-3.5 w-3.5" aria-hidden />
                          Excluir
                        </Button>
                      ) : null}
                    </div>
                  </div>

                  <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
                    <Metric
                      label="Tokens"
                      value={formatTokens(session.new_tokens)}
                    />
                    <Metric
                      label="Custo"
                      value={formatCurrency(session.cost_usd)}
                    />
                    <Metric
                      label="Tasks"
                      value={formatInteger(session.tasks)}
                    />
                    <Metric
                      label="Chamadas"
                      value={formatInteger(session.api_calls)}
                    />
                    <Metric
                      label="Duracao"
                      value={formatDuration(session.duration_seconds)}
                    />
                    <Metric
                      label="Inicio"
                      value={formatDateTime(session.started_at)}
                      small
                    />
                  </div>

                  <div className="mt-3 space-y-1">
                    <div className="flex items-center justify-between text-[11px] text-muted-foreground">
                      <span>
                        Pico de contexto{' '}
                        {formatTokens(session.peak_context_tokens)} de{' '}
                        {formatTokens(session.context_window)}
                      </span>
                      <span className="numeric">
                        {formatPercent(session.peak_context_percent)}
                      </span>
                    </div>
                    <ProgressBar
                      value={session.peak_context_percent}
                      tone={
                        session.peak_context_percent >= 90
                          ? 'danger'
                          : session.peak_context_percent >= 70
                            ? 'warning'
                            : 'primary'
                      }
                    />
                  </div>
                </Link>
              </li>
            ))}
          </ul>
          <Pagination
            page={currentPage}
            pageCount={pageCount}
            onPageChange={setPage}
          />
        </>
      )}

      <ConfirmDialog
        open={pending !== null}
        title="Excluir esta sessao?"
        description={
          <>
            <strong className="text-foreground">
              {pending?.title ?? pending?.session_id.slice(0, 8)}
            </strong>{' '}
            sera removida do disco. Sao {formatBytes(pending?.size_bytes ?? 0)}{' '}
            em {formatInteger(pending?.tasks ?? 0)} tasks. Por padrao o
            transcript vai para a lixeira e pode ser restaurado.
          </>
        }
        warning="Excluir apaga o historico real da conversa. Depois de esvaziar a lixeira, nao ha como recuperar."
        confirmLabel="Mover para a lixeira"
        busy={deleteSession.isPending}
        onCancel={() => setPending(null)}
        onConfirm={() => confirmDelete(false)}
        extraAction={
          <Button
            variant="outline"
            className="mr-auto text-destructive"
            disabled={deleteSession.isPending}
            onClick={() => confirmDelete(true)}
          >
            Excluir definitivamente
          </Button>
        }
      />
    </div>
  )
}

function Metric({
  label,
  value,
  small,
}: {
  label: string
  value: string
  small?: boolean
}) {
  return (
    <div>
      <p className="text-[10px] uppercase tracking-wide text-muted-foreground">
        {label}
      </p>
      <p className={cn('numeric font-medium', small ? 'text-xs' : 'text-sm')}>
        {value}
      </p>
    </div>
  )
}
