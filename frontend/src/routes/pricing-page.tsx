import { Info } from 'lucide-react'

import { Card } from '../components/ui/card'
import { Skeleton } from '../components/ui/skeleton'
import { usePricing } from '../hooks/use-usage'
import { formatCurrency, formatTokens } from '../lib/format'

export function PricingPage() {
  const { data, isLoading } = usePricing()

  return (
    <div className="space-y-6">
      <header className="space-y-1">
        <h1 className="text-xl font-semibold tracking-tight">Tabela de precos</h1>
        <p className="text-sm text-muted-foreground">
          Tarifas de primeira parte da API Anthropic usadas nas estimativas do dashboard.
        </p>
      </header>

      <Card className="border-primary/30 bg-primary/5">
        <Card.Content className="flex items-start gap-3 py-3">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden />
          <p className="text-xs text-muted-foreground">
            Assinaturas Pro, Max e Team nao cobram por token. Os valores em USD mostrados no
            dashboard respondem a pergunta "quanto isso teria custado em credito de API", nunca ao
            que foi efetivamente faturado.
          </p>
        </Card.Content>
      </Card>

      {isLoading || !data ? (
        <Skeleton className="h-64" />
      ) : (
        <>
          <Card>
            <Card.Header>
              <Card.Title>Multiplicadores de cache</Card.Title>
              <Card.Description>Aplicados sobre o preco de input do modelo</Card.Description>
            </Card.Header>
            <Card.Content className="grid gap-4 sm:grid-cols-3">
              <Multiplier label="Leitura de cache" value={data.cache_read_multiplier} hint="historico reenviado" />
              <Multiplier label="Escrita TTL 5min" value={data.cache_write_5m_multiplier} hint="padrao" />
              <Multiplier label="Escrita TTL 1h" value={data.cache_write_1h_multiplier} hint="cache longo" />
            </Card.Content>
          </Card>

          <Card>
            <Card.Header>
              <Card.Title>Modelos</Card.Title>
              <Card.Description>Preco por milhao de tokens em {data.reference_date}</Card.Description>
            </Card.Header>
            <Card.Content className="overflow-x-auto p-0">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-xs text-muted-foreground">
                    <th className="px-5 py-2 font-medium">Modelo</th>
                    <th className="px-3 py-2 font-medium">ID</th>
                    <th className="px-3 py-2 text-right font-medium">Input / MTok</th>
                    <th className="px-3 py-2 text-right font-medium">Output / MTok</th>
                    <th className="px-5 py-2 text-right font-medium">Janela</th>
                  </tr>
                </thead>
                <tbody>
                  {data.models.map((model) => (
                    <tr key={model.model} className="border-b border-border/60 last:border-0">
                      <td className="px-5 py-2.5 font-medium">{model.display_name}</td>
                      <td className="px-3 py-2.5 font-mono text-xs text-muted-foreground">
                        {model.model}
                      </td>
                      <td className="numeric px-3 py-2.5 text-right">
                        {formatCurrency(model.input_per_mtok)}
                      </td>
                      <td className="numeric px-3 py-2.5 text-right">
                        {formatCurrency(model.output_per_mtok)}
                      </td>
                      <td className="numeric px-5 py-2.5 text-right text-muted-foreground">
                        {formatTokens(model.context_window)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card.Content>
          </Card>
        </>
      )}
    </div>
  )
}

function Multiplier({ label, value, hint }: { label: string; value: number; hint: string }) {
  return (
    <div className="rounded-lg border border-border p-4">
      <p className="text-xs uppercase tracking-wide text-muted-foreground">{label}</p>
      <p className="numeric mt-1 text-2xl font-semibold">{value}x</p>
      <p className="text-[11px] text-muted-foreground">{hint}</p>
    </div>
  )
}
