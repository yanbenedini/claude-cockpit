import { Info } from 'lucide-react'

import { TrashPanel } from '../components/settings/trash-panel'
import { Card } from '../components/ui/card'

/** Pagina dedicada da lixeira, acessivel direto pelo menu. */
export function TrashPage() {
  return (
    <div className="space-y-6">
      <header className="space-y-1">
        <h1 className="text-xl font-semibold tracking-tight">Lixeira</h1>
        <p className="text-sm text-muted-foreground">
          Sessoes excluidas e backups de transcript ficam aqui ate voce esvaziar.
        </p>
      </header>

      <Card className="border-primary/30 bg-primary/5">
        <Card.Content className="flex items-start gap-3 py-3">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden />
          <p className="text-xs text-muted-foreground">
            <strong className="text-foreground">Restaurar</strong> devolve o transcript ao caminho
            original e a sessao volta a aparecer nas listagens. Apagar um item ou esvaziar a lixeira
            nao tem volta.
          </p>
        </Card.Content>
      </Card>

      <TrashPanel />
    </div>
  )
}
