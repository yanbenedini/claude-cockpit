import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import { formatCurrency, formatDayLabel, formatInteger, formatTokens } from '../../lib/format'
import type { DailyPoint } from '../../types/api'
import { AXIS_STYLE, BAR_CURSOR, CHART_SERIES, GRID_COLOR, LINE_CURSOR } from './chart-theme'
import { ChartTooltipCard } from './chart-tooltip'

export type DailyMetric = 'new_tokens' | 'cost_usd' | 'api_calls' | 'tasks'

interface DailyUsageChartProps {
  data: DailyPoint[]
  metric: DailyMetric
  variant?: 'area' | 'bar' | 'line'
  height?: number
}

const METRIC_LABEL: Record<DailyMetric, string> = {
  new_tokens: 'Tokens novos',
  cost_usd: 'Custo estimado',
  api_calls: 'Chamadas de API',
  tasks: 'Tasks',
}

function formatMetric(metric: DailyMetric, value: number): string {
  if (metric === 'cost_usd') return formatCurrency(value, 4)
  if (metric === 'new_tokens') return formatTokens(value)
  return formatInteger(value)
}

interface PayloadEntry {
  value?: number | string | readonly (number | string)[]
}

function firstNumber(value: PayloadEntry['value']): number {
  if (typeof value === 'number') return value
  if (typeof value === 'string') return Number.parseFloat(value) || 0
  if (Array.isArray(value)) return firstNumber(value[0])
  return 0
}

function renderTooltip(metric: DailyMetric) {
  return function TooltipRenderer(props: {
    active?: boolean
    label?: string | number
    payload?: readonly PayloadEntry[]
  }) {
    const { active, label, payload } = props
    if (!active || !payload?.length) return null
    const value = firstNumber(payload[0]?.value)
    return (
      <ChartTooltipCard
        title={formatDayLabel(String(label ?? ''))}
        rows={[
          {
            label: METRIC_LABEL[metric],
            value: formatMetric(metric, value),
            color: CHART_SERIES[0],
          },
        ]}
      />
    )
  }
}

export function DailyUsageChart({
  data,
  metric,
  variant = 'area',
  height = 260,
}: DailyUsageChartProps) {
  const axisFormatter = (value: number) =>
    metric === 'cost_usd' ? formatCurrency(value, 2) : formatTokens(value)

  const common = (
    <>
      <CartesianGrid strokeDasharray="3 3" stroke={GRID_COLOR} vertical={false} />
      <XAxis
        dataKey="day"
        tickFormatter={formatDayLabel}
        tick={AXIS_STYLE}
        stroke={GRID_COLOR}
        tickLine={false}
        minTickGap={16}
      />
      <YAxis
        tickFormatter={axisFormatter}
        tick={AXIS_STYLE}
        stroke={GRID_COLOR}
        tickLine={false}
        width={56}
      />
      <Tooltip
        content={renderTooltip(metric)}
        cursor={variant === 'bar' ? BAR_CURSOR : LINE_CURSOR}
      />
    </>
  )

  return (
    <ResponsiveContainer width="100%" height={height}>
      {variant === 'bar' ? (
        <BarChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          {common}
          <Bar dataKey={metric} fill={CHART_SERIES[0]} radius={[4, 4, 0, 0]} maxBarSize={48} />
        </BarChart>
      ) : variant === 'line' ? (
        <LineChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          {common}
          <Line
            type="monotone"
            dataKey={metric}
            stroke={CHART_SERIES[0]}
            strokeWidth={2}
            dot={false}
          />
        </LineChart>
      ) : (
        <AreaChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <defs>
            <linearGradient id="daily-gradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={CHART_SERIES[0]} stopOpacity={0.35} />
              <stop offset="100%" stopColor={CHART_SERIES[0]} stopOpacity={0.02} />
            </linearGradient>
          </defs>
          {common}
          <Area
            type="monotone"
            dataKey={metric}
            stroke={CHART_SERIES[0]}
            strokeWidth={2}
            fill="url(#daily-gradient)"
          />
        </AreaChart>
      )}
    </ResponsiveContainer>
  )
}
