import { Building2, FolderPlus, Pencil, Trash2, User } from 'lucide-react'
import { useState } from 'react'

import { Badge } from '../components/ui/badge'
import { Button } from '../components/ui/button'
import { Card } from '../components/ui/card'
import { Input } from '../components/ui/input'
import { Skeleton } from '../components/ui/skeleton'
import {
  useAccounts,
  useCreateAccount,
  useDeleteAccount,
  useRenameAccount,
} from '../hooks/use-accounts'
import { useAccountStore } from '../stores/account-store'

export function SettingsPage() {
  const { data: accounts, isLoading } = useAccounts()
  const createAccount = useCreateAccount()
  const renameAccount = useRenameAccount()
  const deleteAccount = useDeleteAccount()
  const selectAccount = useAccountStore((state) => state.selectAccount)

  const [dataDir, setDataDir] = useState('')
  const [label, setLabel] = useState('')
  const [editing, setEditing] = useState<string | null>(null)
  const [editLabel, setEditLabel] = useState('')

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault()
    if (!dataDir.trim()) return
    createAccount.mutate(
      { dataDir: dataDir.trim(), label: label.trim() || undefined },
      {
        onSuccess: () => {
          setDataDir('')
          setLabel('')
        },
      },
    )
  }

  return (
    <div className="space-y-6">
      <header className="space-y-1">
        <h1 className="text-xl font-semibold tracking-tight">Contas</h1>
        <p className="text-sm text-muted-foreground">
          Cada conta e um diretorio de dados do Claude Code. O dashboard le os transcripts em
          <code className="mx-1 rounded bg-muted px-1 py-0.5 text-xs">projects/</code>e a identidade
          em <code className="rounded bg-muted px-1 py-0.5 text-xs">.claude.json</code>.
        </p>
      </header>

      <Card>
        <Card.Header>
          <Card.Title>Conectar conta</Card.Title>
          <Card.Description>
            Informe o caminho do diretorio de dados. Exemplos: <code>~/.claude</code>,
            <code className="ml-1">/mnt/backup/maquina-antiga/.claude</code>
          </Card.Description>
        </Card.Header>
        <Card.Content>
          <form onSubmit={handleSubmit} className="flex flex-wrap items-end gap-3">
            <label className="min-w-[18rem] flex-1 space-y-1.5">
              <span className="text-xs font-medium text-muted-foreground">Diretorio de dados</span>
              <Input
                value={dataDir}
                onChange={(event) => setDataDir(event.target.value)}
                placeholder="~/.claude"
                required
              />
            </label>
            <label className="min-w-[12rem] space-y-1.5">
              <span className="text-xs font-medium text-muted-foreground">Rotulo (opcional)</span>
              <Input
                value={label}
                onChange={(event) => setLabel(event.target.value)}
                placeholder="Conta pessoal"
              />
            </label>
            <Button type="submit" variant="primary" disabled={createAccount.isPending}>
              <FolderPlus className="h-4 w-4" aria-hidden />
              {createAccount.isPending ? 'Conectando...' : 'Conectar'}
            </Button>
          </form>
        </Card.Content>
      </Card>

      <Card>
        <Card.Header>
          <Card.Title>Contas conectadas</Card.Title>
          <Card.Description>
            Contas detectadas automaticamente nao podem ser removidas -- elas vem da configuracao
            local do Claude Code.
          </Card.Description>
        </Card.Header>
        <Card.Content className="space-y-3">
          {isLoading ? (
            <>
              <Skeleton className="h-20" />
              <Skeleton className="h-20" />
            </>
          ) : (accounts ?? []).length === 0 ? (
            <p className="text-sm text-muted-foreground">Nenhuma conta conectada ainda.</p>
          ) : (
            (accounts ?? []).map((account) => (
              <div
                key={account.id}
                className="flex flex-wrap items-start justify-between gap-3 rounded-lg border border-border p-4"
              >
                <div className="flex min-w-0 gap-3">
                  <span className="grid h-9 w-9 shrink-0 place-items-center rounded-md bg-primary/10 text-primary">
                    {account.organization_uuid ? (
                      <Building2 className="h-4 w-4" aria-hidden />
                    ) : (
                      <User className="h-4 w-4" aria-hidden />
                    )}
                  </span>
                  <div className="min-w-0 space-y-1">
                    {editing === account.id ? (
                      <form
                        className="flex items-center gap-2"
                        onSubmit={(event) => {
                          event.preventDefault()
                          renameAccount.mutate(
                            { accountId: account.id, label: editLabel },
                            { onSuccess: () => setEditing(null) },
                          )
                        }}
                      >
                        <Input
                          value={editLabel}
                          onChange={(event) => setEditLabel(event.target.value)}
                          className="h-8 w-48"
                          autoFocus
                        />
                        <Button size="sm" variant="primary" type="submit">
                          Salvar
                        </Button>
                        <Button size="sm" variant="ghost" type="button" onClick={() => setEditing(null)}>
                          Cancelar
                        </Button>
                      </form>
                    ) : (
                      <p className="truncate text-sm font-semibold">{account.label}</p>
                    )}
                    <p className="truncate text-xs text-muted-foreground">
                      {account.email ?? 'sem email na configuracao'}
                    </p>
                    <p className="truncate font-mono text-[11px] text-muted-foreground">
                      {account.data_dir}
                    </p>
                    <div className="flex flex-wrap gap-1.5 pt-0.5">
                      {account.is_auto_detected ? <Badge tone="primary">detectada</Badge> : null}
                      {account.seat_tier ? <Badge>{account.seat_tier}</Badge> : null}
                      {account.billing_type ? <Badge>{account.billing_type}</Badge> : null}
                      {account.available ? null : <Badge tone="danger">indisponivel</Badge>}
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-1.5">
                  <Button size="sm" variant="ghost" onClick={() => selectAccount(account.id)}>
                    Selecionar
                  </Button>
                  <Button
                    size="icon"
                    variant="ghost"
                    aria-label="Renomear"
                    onClick={() => {
                      setEditing(account.id)
                      setEditLabel(account.label)
                    }}
                  >
                    <Pencil className="h-3.5 w-3.5" aria-hidden />
                  </Button>
                  {account.is_auto_detected ? null : (
                    <Button
                      size="icon"
                      variant="ghost"
                      aria-label="Desconectar"
                      onClick={() => deleteAccount.mutate(account.id)}
                      disabled={deleteAccount.isPending}
                    >
                      <Trash2 className="h-3.5 w-3.5 text-destructive" aria-hidden />
                    </Button>
                  )}
                </div>
              </div>
            ))
          )}
        </Card.Content>
      </Card>
    </div>
  )
}
