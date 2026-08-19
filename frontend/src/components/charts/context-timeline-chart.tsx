import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import { formatPercent, formatTokens } from '../../lib/format'
import type { ContextPoint } from '../../types/api'
import { AXIS_STYLE, CHART_SERIES, GRID_COLOR, LINE_CURSOR } from './chart-theme'
import { ChartTooltipCard } from './chart-tooltip'

interface ContextTimelineChartProps {
  data: ContextPoint[]
  contextWindow: number
  height?: number
}

interface PointPayload {
  payload?: ContextPoint
}

function TooltipRenderer({ active, payload }: { active?: boolean; payload?: readonly PointPayload[] }) {
  const point = payload?.[0]?.payload
  if (!active || !point) return null
  return (
    <ChartTooltipCard
      title={`Chamada #${point.call_index}`}
      rows={[
        { label: 'Contexto', value: formatTokens(point.context_tokens), color: CHART_SERIES[1] },
        { label: 'Uso da janela', value: formatPercent(point.context_percent) },
        { label: 'Tokens novos', value: formatTokens(point.new_tokens) },
        { label: 'Modelo', value: point.model ?? '—' },
      ]}
    />
  )
}

export function ContextTimelineChart({
  data,
  contextWindow,
  height = 280,
}: ContextTimelineChartProps) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
        <defs>
          <linearGradient id="context-gradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={CHART_SERIES[1]} stopOpacity={0.35} />
            <stop offset="100%" stopColor={CHART_SERIES[1]} stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke={GRID_COLOR} vertical={false} />
        <XAxis
          dataKey="call_index"
          tick={AXIS_STYLE}
          stroke={GRID_COLOR}
          tickLine={false}
          minTickGap={20}
        />
        <YAxis
          tickFormatter={formatTokens}
          tick={AXIS_STYLE}
          stroke={GRID_COLOR}
          tickLine={false}
          width={56}
          domain={[0, Math.max(contextWindow * 0.1, ...data.map((item) => item.context_tokens))]}
        />
        <Tooltip content={TooltipRenderer} cursor={LINE_CURSOR} />
        <ReferenceLine
          y={contextWindow}
          stroke={CHART_SERIES[4]}
          strokeDasharray="4 4"
          label={{ value: 'janela', position: 'insideTopRight', fill: 'hsl(var(--muted-foreground))', fontSize: 10 }}
        />
        <Area
          type="monotone"
          dataKey="context_tokens"
          stroke={CHART_SERIES[1]}
          strokeWidth={2}
          fill="url(#context-gradient)"
        />
      </AreaChart>
    </ResponsiveContainer>
  )
}
