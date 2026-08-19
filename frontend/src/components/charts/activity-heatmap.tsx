import { useMemo } from 'react'

import { formatInteger, formatTokens } from '../../lib/format'
import { cn } from '../../lib/utils'
import type { HeatmapCell } from '../../types/api'

const WEEKDAYS = ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sab', 'Dom'] as const
const HOURS = Array.from({ length: 24 }, (_, hour) => hour)

interface ActivityHeatmapProps {
  data: HeatmapCell[]
}

/** Mapa de atividade dia da semana x hora, com intensidade por chamadas. */
export function ActivityHeatmap({ data }: ActivityHeatmapProps) {
  const { lookup, peak } = useMemo(() => {
    const map = new Map<string, HeatmapCell>()
    let max = 0
    for (const cell of data) {
      map.set(`${cell.weekday}-${cell.hour}`, cell)
      if (cell.api_calls > max) max = cell.api_calls
    }
    return { lookup: map, peak: max }
  }, [data])

  if (data.length === 0) {
    return <p className="text-xs text-muted-foreground">Sem atividade registrada ainda.</p>
  }

  return (
    <div className="overflow-x-auto">
      <div className="min-w-[32rem] space-y-1">
        <div className="flex gap-1 pl-9">
          {HOURS.map((hour) => (
            <span
              key={hour}
              className="w-4 text-center text-[9px] tabular-nums text-muted-foreground"
            >
              {hour % 3 === 0 ? hour : ''}
            </span>
          ))}
        </div>
        {WEEKDAYS.map((label, weekday) => (
          <div key={label} className="flex items-center gap-1">
            <span className="w-8 text-[10px] text-muted-foreground">{label}</span>
            {HOURS.map((hour) => {
              const cell = lookup.get(`${weekday}-${hour}`)
              const intensity = cell && peak > 0 ? cell.api_calls / peak : 0
              return (
                <span
                  key={hour}
                  className={cn(
                    'h-4 w-4 rounded-[3px] border border-border/40 transition-transform hover:scale-125',
                    intensity === 0 && 'bg-muted/60',
                  )}
                  style={
                    intensity > 0
                      ? { backgroundColor: `hsl(var(--chart-1) / ${0.2 + intensity * 0.8})` }
                      : undefined
                  }
                  title={
                    cell
                      ? `${label} ${hour}h — ${formatInteger(cell.api_calls)} chamadas, ${formatTokens(cell.new_tokens)} tokens`
                      : `${label} ${hour}h — sem atividade`
                  }
                />
              )
            })}
          </div>
        ))}
      </div>
      {/* Legenda fora da area rolavel para nao ser cortada em telas estreitas. */}
      <div className="mt-2 flex items-center gap-1.5 text-[10px] text-muted-foreground">
        <span>menos</span>
        {[0.2, 0.4, 0.6, 0.8, 1].map((step) => (
          <span
            key={step}
            className="h-3 w-3 rounded-[3px]"
            style={{ backgroundColor: `hsl(var(--chart-1) / ${step})` }}
          />
        ))}
        <span>mais</span>
      </div>
    </div>
  )
}
