import { TriangleAlert, X } from 'lucide-react'
import { useEffect, useId, useRef, type ReactNode } from 'react'

import { cn } from '../../lib/utils'
import { Button } from './button'

interface ConfirmDialogProps {
  open: boolean
  title: string
  description: ReactNode
  confirmLabel: string
  cancelLabel?: string
  tone?: 'default' | 'danger'
  busy?: boolean
  warning?: ReactNode
  extraAction?: ReactNode
  onConfirm: () => void
  onCancel: () => void
}

/** Confirmacao modal para acoes destrutivas. Foca o cancelar e fecha no Esc. */
export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel,
  cancelLabel = 'Cancelar',
  tone = 'danger',
  busy = false,
  warning,
  extraAction,
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  const titleId = useId()
  const cancelRef = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (!open) return
    cancelRef.current?.focus()
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onCancel()
    }
    document.addEventListener('keydown', handleKey)
    return () => document.removeEventListener('keydown', handleKey)
  }, [open, onCancel])

  if (!open) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <button
        type="button"
        aria-label="Fechar"
        className="absolute inset-0 cursor-default bg-background/70 backdrop-blur-sm"
        onClick={onCancel}
      />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="relative z-10 w-full max-w-md animate-fade-in rounded-lg border border-border bg-card shadow-xl"
      >
        <div className="flex items-start gap-3 px-5 pt-5">
          <span
            className={cn(
              'grid h-9 w-9 shrink-0 place-items-center rounded-md',
              tone === 'danger' ? 'bg-destructive/10 text-destructive' : 'bg-muted',
            )}
          >
            <TriangleAlert className="h-4 w-4" aria-hidden />
          </span>
          <div className="min-w-0 flex-1 space-y-1">
            <h2 id={titleId} className="text-sm font-semibold">
              {title}
            </h2>
            <div className="text-xs leading-relaxed text-muted-foreground">{description}</div>
          </div>
          <Button size="icon" variant="ghost" onClick={onCancel} aria-label="Fechar">
            <X className="h-4 w-4" aria-hidden />
          </Button>
        </div>

        {warning ? (
          <div className="mx-5 mt-4 rounded-md border border-warning/40 bg-warning/10 px-3 py-2 text-xs text-foreground/80">
            {warning}
          </div>
        ) : null}

        <div className="mt-5 flex flex-wrap items-center justify-end gap-2 border-t border-border px-5 py-3">
          {extraAction}
          <Button ref={cancelRef} variant="ghost" onClick={onCancel} disabled={busy}>
            {cancelLabel}
          </Button>
          <Button
            variant={tone === 'danger' ? 'destructive' : 'primary'}
            onClick={onConfirm}
            disabled={busy}
          >
            {busy ? 'Executando...' : confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  )
}
