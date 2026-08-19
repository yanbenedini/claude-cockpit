import type { ReactNode } from 'react'

import { TOOLTIP_STYLE } from './chart-theme'

interface TooltipRow {
  label: string
  value: string
  color?: string
}

export function ChartTooltipCard({
  title,
  rows,
  children,
}: {
  title: string
  rows: TooltipRow[]
  children?: ReactNode
}) {
  return (
    <div style={TOOLTIP_STYLE} className="min-w-[10rem] px-3 py-2">
      <p className="mb-1.5 text-xs font-semibold">{title}</p>
      <div className="space-y-1">
        {rows.map((row) => (
          <div key={row.label} className="flex items-center justify-between gap-4 text-xs">
            <span className="flex items-center gap-1.5 text-muted-foreground">
              {row.color ? (
                <span
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: row.color }}
                  aria-hidden
                />
              ) : null}
              {row.label}
            </span>
            <span className="numeric font-medium">{row.value}</span>
          </div>
        ))}
      </div>
      {children}
    </div>
  )
}
