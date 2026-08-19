import { Link, useRouterState } from '@tanstack/react-router'
import {
  Coins,
  LayoutDashboard,
  ListTree,
  Puzzle,
  Settings2,
  Trash2,
} from 'lucide-react'
import type { ReactNode } from 'react'

import { useTrash } from '../../hooks/use-maintenance'
import { cn } from '../../lib/utils'
import { AccountSwitcher } from './account-switcher'
import { ThemeToggle } from './theme-toggle'

const NAV_ITEMS = [
  { to: '/', label: 'Visao geral', Icon: LayoutDashboard },
  { to: '/sessions', label: 'Sessoes', Icon: ListTree },
  { to: '/pricing', label: 'Precos', Icon: Coins },
  { to: '/plugins', label: 'Plugins', Icon: Puzzle },
  { to: '/trash', label: 'Lixeira', Icon: Trash2 },
  { to: '/settings', label: 'Contas', Icon: Settings2 },
] as const

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = useRouterState({
    select: (state) => state.location.pathname,
  })
  const { data: trash } = useTrash()
  const trashCount = trash?.items.length ?? 0

  return (
    <div className="min-h-screen bg-background">
      <div className="mx-auto flex max-w-[1600px]">
        <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col gap-6 border-r border-border px-4 py-5 lg:flex">
          <div className="flex items-center gap-2 px-1">
            <span className="grid h-8 w-8 place-items-center rounded-lg bg-primary text-sm font-bold text-primary-foreground">
              C
            </span>
            <div className="leading-tight">
              <p className="text-sm font-semibold">Claude Cockpit</p>
              <p className="text-[11px] text-muted-foreground">
                Uso e custo estimado
              </p>
            </div>
          </div>

          <AccountSwitcher />

          <nav className="flex flex-col gap-1">
            {NAV_ITEMS.map(({ to, label, Icon }) => {
              const active =
                to === '/' ? pathname === '/' : pathname.startsWith(to)
              return (
                <Link
                  key={to}
                  to={to}
                  className={cn(
                    'flex items-center gap-2.5 rounded-md px-3 py-2 text-sm transition-colors',
                    active
                      ? 'bg-primary/10 font-medium text-primary'
                      : 'text-muted-foreground hover:bg-accent hover:text-foreground',
                  )}
                >
                  <Icon className="h-4 w-4" aria-hidden />
                  {label}
                  {to === '/trash' && trashCount > 0 ? (
                    <span className="ml-auto rounded-full bg-primary/15 px-1.5 py-0.5 text-[10px] font-semibold text-primary">
                      {trashCount}
                    </span>
                  ) : null}
                </Link>
              )
            })}
          </nav>

          <div className="mt-auto space-y-3 px-1">
            <ThemeToggle />
            <p className="text-[10px] leading-relaxed text-muted-foreground">
              Custos em USD sao estimativa a preco de API. Assinaturas Pro, Max
              e Team nao sao cobradas por token.
            </p>
          </div>
        </aside>

        <main className="min-w-0 flex-1">
          <header className="sticky top-0 z-10 border-b border-border bg-background/85 backdrop-blur lg:hidden">
            <div className="flex items-center gap-3 px-4 py-3">
              <span className="grid h-8 w-8 place-items-center rounded-lg bg-primary text-sm font-bold text-primary-foreground">
                C
              </span>
              <div className="min-w-0 flex-1">
                <AccountSwitcher />
              </div>
              <ThemeToggle />
            </div>
            <nav className="flex gap-1 overflow-x-auto px-4 pb-2">
              {NAV_ITEMS.map(({ to, label, Icon }) => {
                const active =
                  to === '/' ? pathname === '/' : pathname.startsWith(to)
                return (
                  <Link
                    key={to}
                    to={to}
                    className={cn(
                      'flex shrink-0 items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs transition-colors',
                      active
                        ? 'bg-primary/10 font-medium text-primary'
                        : 'text-muted-foreground hover:bg-accent',
                    )}
                  >
                    <Icon className="h-3.5 w-3.5" aria-hidden />
                    {label}
                    {to === '/trash' && trashCount > 0 ? (
                      <span className="rounded-full bg-primary/15 px-1 text-[10px] font-semibold text-primary">
                        {trashCount}
                      </span>
                    ) : null}
                  </Link>
                )
              })}
            </nav>
          </header>

          <div className="px-4 py-6 lg:px-8 lg:py-8">{children}</div>
        </main>
      </div>
    </div>
  )
}
