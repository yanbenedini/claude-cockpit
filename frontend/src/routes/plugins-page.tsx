import { Link } from '@tanstack/react-router'
import { ExternalLink, ListTree, Puzzle, TriangleAlert } from 'lucide-react'

import { Badge } from '../components/ui/badge'
import { Button } from '../components/ui/button'
import { EmptyState } from '../components/ui/empty-state'
import { Skeleton } from '../components/ui/skeleton'
import { useSelectedAccount } from '../hooks/use-accounts'
import { usePlugins } from '../hooks/use-plugins'
import { formatDateTime, formatInteger } from '../lib/format'

export function PluginsPage() {
  const { account } = useSelectedAccount()
  const { data, isLoading, error } = usePlugins(account?.id)

  if (!account) {
    return (
      <EmptyState
        icon={<Puzzle className="h-8 w-8" />}
        title="Nenhuma conta conectada"
        description="Conecte uma conta para listar os plugins instalados."
        action={
          <Link to="/settings">
            <Button variant="primary">Conectar conta</Button>
          </Link>
        }
      />
    )
  }

  const plugins = data ?? []

  return (
    <div className="space-y-5">
      <header className="space-y-1">
        <h1 className="text-xl font-semibold tracking-tight">Plugins</h1>
        <p className="text-sm text-muted-foreground">
          {data
            ? `${formatInteger(plugins.length)} plugins instalados em ${account.label}`
            : 'Carregando...'}
        </p>
      </header>

      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 3 }, (_, index) => (
            <Skeleton key={index} className="h-24" />
          ))}
        </div>
      ) : error ? (
        <EmptyState
          icon={<TriangleAlert className="h-8 w-8" />}
          title="Erro ao carregar plugins"
          description={error instanceof Error ? error.message : undefined}
        />
      ) : plugins.length === 0 ? (
        <EmptyState
          icon={<ListTree className="h-8 w-8" />}
          title="Nenhum plugin instalado"
          description="Instale plugins pelo Claude Code para ve-los aqui."
        />
      ) : (
        <ul className="space-y-3">
          {plugins.map((plugin) => (
            <li
              key={plugin.key}
              className="rounded-lg border border-border bg-card p-4"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="flex items-center gap-2 text-sm font-semibold">
                    {plugin.name}
                    <span className="font-mono text-xs font-normal text-muted-foreground">
                      v{plugin.version}
                    </span>
                  </p>
                  <p className="text-xs text-muted-foreground">
                    {plugin.marketplace}
                    {plugin.marketplace_repo
                      ? ` · ${plugin.marketplace_repo}`
                      : ''}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  <Badge tone={plugin.enabled ? 'success' : 'neutral'}>
                    {plugin.enabled ? 'habilitado' : 'desabilitado'}
                  </Badge>
                  <Badge>{plugin.scope}</Badge>
                </div>
              </div>

              {plugin.description ? (
                <p className="mt-2 text-sm text-muted-foreground">
                  {plugin.description}
                </p>
              ) : null}

              <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-muted-foreground">
                {plugin.author ? <span>por {plugin.author}</span> : null}
                {plugin.installed_at ? (
                  <span>
                    instalado em {formatDateTime(plugin.installed_at)}
                  </span>
                ) : null}
                {plugin.last_updated ? (
                  <span>
                    atualizado em {formatDateTime(plugin.last_updated)}
                  </span>
                ) : null}
                {plugin.homepage ? (
                  <a
                    href={plugin.homepage}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 text-primary hover:underline"
                  >
                    <ExternalLink className="h-3 w-3" aria-hidden />
                    homepage
                  </a>
                ) : null}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
