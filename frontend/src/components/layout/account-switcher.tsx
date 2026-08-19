import { Building2, Check, ChevronDown, CircleAlert, User } from 'lucide-react'
import { useState } from 'react'

import { useAccounts, useSelectedAccount } from '../../hooks/use-accounts'
import { cn } from '../../lib/utils'
import { useAccountStore } from '../../stores/account-store'
import { Skeleton } from '../ui/skeleton'

/** Troca de conta: cada conta e um diretorio de dados do Claude Code. */
export function AccountSwitcher() {
  const { data: accounts, isLoading } = useAccounts()
  const { account: selected } = useSelectedAccount()
  const selectAccount = useAccountStore((state) => state.selectAccount)
  const [open, setOpen] = useState(false)

  if (isLoading) return <Skeleton className="h-10 w-56" />
  if (!accounts || accounts.length === 0) {
    return (
      <div className="flex items-center gap-2 rounded-md border border-dashed border-border px-3 py-2 text-xs text-muted-foreground">
        <CircleAlert className="h-3.5 w-3.5" aria-hidden />
        Nenhuma conta conectada
      </div>
    )
  }

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        aria-haspopup="listbox"
        aria-expanded={open}
        className="flex w-full items-center gap-2.5 rounded-md border border-border bg-card px-3 py-2 text-left transition-colors hover:bg-accent"
      >
        <span className="grid h-7 w-7 shrink-0 place-items-center rounded-md bg-primary/10 text-primary">
          {selected?.organization_uuid ? (
            <Building2 className="h-3.5 w-3.5" aria-hidden />
          ) : (
            <User className="h-3.5 w-3.5" aria-hidden />
          )}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-sm font-medium">{selected?.label}</span>
          <span className="block truncate text-[11px] text-muted-foreground">
            {selected?.email ?? selected?.data_dir}
          </span>
        </span>
        <ChevronDown className="h-4 w-4 shrink-0 text-muted-foreground" aria-hidden />
      </button>

      {open ? (
        <>
          <div
            className="fixed inset-0 z-10"
            onClick={() => setOpen(false)}
            aria-hidden
          />
          <ul
            role="listbox"
            className="absolute z-20 mt-1 w-full overflow-hidden rounded-md border border-border bg-popover p-1 shadow-lg"
          >
            {accounts.map((account) => (
              <li key={account.id}>
                <button
                  type="button"
                  role="option"
                  aria-selected={account.id === selected?.id}
                  onClick={() => {
                    selectAccount(account.id)
                    setOpen(false)
                  }}
                  className={cn(
                    'flex w-full items-center gap-2 rounded px-2 py-1.5 text-left text-sm transition-colors hover:bg-accent',
                    !account.available && 'opacity-60',
                  )}
                >
                  <span className="min-w-0 flex-1">
                    <span className="block truncate">{account.label}</span>
                    <span className="block truncate text-[11px] text-muted-foreground">
                      {account.available ? (account.email ?? account.data_dir) : 'indisponivel'}
                    </span>
                  </span>
                  {account.id === selected?.id ? (
                    <Check className="h-3.5 w-3.5 text-primary" aria-hidden />
                  ) : null}
                </button>
              </li>
            ))}
          </ul>
        </>
      ) : null}
    </div>
  )
}
