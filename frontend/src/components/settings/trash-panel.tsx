import { Info, RotateCcw, Trash2 } from 'lucide-react'
import { useState } from 'react'

import {
  usePurgeTrash,
  usePurgeTrashItem,
  useRestoreTrashItem,
  useTrash,
} from '../../hooks/use-maintenance'
import { formatBytes, formatDateTime, formatInteger } from '../../lib/format'
import { Badge } from '../ui/badge'
import { Button } from '../ui/button'
import { Card } from '../ui/card'
import { ConfirmDialog } from '../ui/confirm-dialog'
import { Skeleton } from '../ui/skeleton'

const REASON_LABEL: Record<string, string> = {
  session_deleted: 'sessao excluida',
  task_deleted: 'backup antes de excluir task',
}

/** Lixeira: restaurar ou apagar de vez o que foi excluido. */
export function TrashPanel() {
  const { data, isLoading } = useTrash()
  const restore = useRestoreTrashItem()
  const purgeItem = usePurgeTrashItem()
  const purgeAll = usePurgeTrash()
  const [confirmPurgeAll, setConfirmPurgeAll] = useState(false)

  if (isLoading) return <Skeleton className="h-40" />

  const items = data?.items ?? []

  return (
    <Card>
      <Card.Header className="flex-row items-start justify-between gap-3">
        <div>
          <Card.Title>Lixeira</Card.Title>
          <Card.Description>
            {items.length === 0
              ? 'Nada excluido no momento'
              : `${formatInteger(items.length)} itens · ${formatBytes(data?.total_bytes ?? 0)} ocupados`}
          </Card.Description>
        </div>
        {items.length > 0 ? (
          <Button
            size="sm"
            variant="outline"
            className="text-destructive"
            onClick={() => setConfirmPurgeAll(true)}
          >
            <Trash2 className="h-3.5 w-3.5" aria-hidden />
            Esvaziar
          </Button>
        ) : null}
      </Card.Header>

      <Card.Content className="space-y-3">
        {data?.delete_enabled ? null : (
          <div className="flex items-start gap-2.5 rounded-md border border-primary/30 bg-primary/5 px-3 py-2">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" aria-hidden />
            <p className="text-xs text-muted-foreground">
              Exclusao desativada. Para habilitar, defina{' '}
              <code className="rounded bg-muted px-1">COCKPIT_ALLOW_DELETE=true</code> e monte o
              diretorio de dados com permissao de escrita.
            </p>
          </div>
        )}

        {items.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Sessoes excluidas ficam aqui ate voce esvaziar a lixeira.
          </p>
        ) : (
          <ul className="space-y-2">
            {items.map((item) => (
              <li
                key={item.trash_id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-border px-4 py-3"
              >
                <div className="min-w-0">
                  <p className="truncate font-mono text-xs">{item.session_id}</p>
                  <p className="mt-0.5 text-[11px] text-muted-foreground">
                    {formatDateTime(item.deleted_at)} · {formatBytes(item.size_bytes)}
                  </p>
                  <div className="mt-1 flex flex-wrap gap-1.5">
                    <Badge>{REASON_LABEL[item.reason] ?? item.reason}</Badge>
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  <Button
                    size="sm"
                    variant="secondary"
                    disabled={restore.isPending}
                    onClick={() => restore.mutate(item.trash_id)}
                  >
                    <RotateCcw className="h-3.5 w-3.5" aria-hidden />
                    Restaurar
                  </Button>
                  <Button
                    size="icon"
                    variant="ghost"
                    aria-label={`Apagar definitivamente ${item.session_id}`}
                    disabled={purgeItem.isPending}
                    onClick={() => purgeItem.mutate(item.trash_id)}
                  >
                    <Trash2 className="h-3.5 w-3.5 text-destructive" aria-hidden />
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card.Content>

      <ConfirmDialog
        open={confirmPurgeAll}
        title="Esvaziar a lixeira?"
        description={`${formatInteger(items.length)} transcripts serao apagados do disco, liberando ${formatBytes(data?.total_bytes ?? 0)}.`}
        warning="Esta acao nao tem volta: nao havera mais como restaurar essas sessoes."
        confirmLabel="Esvaziar lixeira"
        busy={purgeAll.isPending}
        onCancel={() => setConfirmPurgeAll(false)}
        onConfirm={() => purgeAll.mutate(undefined, { onSuccess: () => setConfirmPurgeAll(false) })}
      />
    </Card>
  )
}
