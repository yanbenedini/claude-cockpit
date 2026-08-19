import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { formatInteger } from '../../lib/format'
import type { ToolStat } from '../../types/api'
import { AXIS_STYLE, BAR_CURSOR, CHART_SERIES, GRID_COLOR } from './chart-theme'
import { ChartTooltipCard } from './chart-tooltip'

interface StatPayload {
  payload?: ToolStat
}

function TooltipRenderer({ active, payload }: { active?: boolean; payload?: readonly StatPayload[] }) {
  const stat = payload?.[0]?.payload
  if (!active || !stat) return null
  return (
    <ChartTooltipCard
      title={stat.tool}
      rows={[{ label: 'Chamadas', value: formatInteger(stat.calls), color: CHART_SERIES[2] }]}
    />
  )
}

export function ToolRankingChart({ data, height = 260 }: { data: ToolStat[]; height?: number }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} layout="vertical" margin={{ top: 4, right: 12, bottom: 0, left: 4 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID_COLOR} horizontal={false} />
        <XAxis
          type="number"
          tick={AXIS_STYLE}
          stroke={GRID_COLOR}
          tickLine={false}
          tickFormatter={formatInteger}
        />
        <YAxis
          type="category"
          dataKey="tool"
          tick={AXIS_STYLE}
          stroke={GRID_COLOR}
          tickLine={false}
          width={104}
        />
        <Tooltip content={TooltipRenderer} cursor={BAR_CURSOR} />
        <Bar dataKey="calls" fill={CHART_SERIES[2]} radius={[0, 4, 4, 0]} maxBarSize={18} />
      </BarChart>
    </ResponsiveContainer>
  )
}
