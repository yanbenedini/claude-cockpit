import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'

import { formatCurrency, formatInteger, formatTokens } from '../../lib/format'
import type { ModelStat } from '../../types/api'
import { CHART_SERIES } from './chart-theme'
import { ChartTooltipCard } from './chart-tooltip'

interface ModelShareChartProps {
  data: ModelStat[]
  height?: number
}

interface SlicePayload {
  payload?: ModelStat
}

function TooltipRenderer({ active, payload }: { active?: boolean; payload?: readonly SlicePayload[] }) {
  const stat = payload?.[0]?.payload
  if (!active || !stat) return null
  return (
    <ChartTooltipCard
      title={stat.display_name}
      rows={[
        { label: 'Custo estimado', value: formatCurrency(stat.cost_usd) },
        { label: 'Tokens novos', value: formatTokens(stat.new_tokens) },
        { label: 'Chamadas', value: formatInteger(stat.api_calls) },
      ]}
    />
  )
}

export function ModelShareChart({ data, height = 220 }: ModelShareChartProps) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <PieChart>
        <Pie
          data={data}
          dataKey="cost_usd"
          nameKey="display_name"
          innerRadius="58%"
          outerRadius="82%"
          paddingAngle={2}
          stroke="none"
        >
          {data.map((entry, index) => (
            <Cell key={entry.model} fill={CHART_SERIES[index % CHART_SERIES.length]} />
          ))}
        </Pie>
        <Tooltip content={TooltipRenderer} />
      </PieChart>
    </ResponsiveContainer>
  )
}
