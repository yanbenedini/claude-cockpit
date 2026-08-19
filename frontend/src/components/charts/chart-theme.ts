/** Tokens de cor lidos do CSS para os graficos acompanharem o tema. */
export const CHART_SERIES = [
  'hsl(var(--chart-1))',
  'hsl(var(--chart-2))',
  'hsl(var(--chart-3))',
  'hsl(var(--chart-4))',
  'hsl(var(--chart-5))',
] as const

export const AXIS_STYLE = {
  fontSize: 11,
  fill: 'hsl(var(--muted-foreground))',
} as const

export const GRID_COLOR = 'hsl(var(--border))'

/*
 * O cursor padrao do Recharts e um cinza claro fixo (#ccc), que no tema escuro
 * vira um bloco quase branco atras da barra. Estes tokens acompanham o tema.
 */
export const BAR_CURSOR = {
  fill: 'hsl(var(--foreground))',
  fillOpacity: 0.06,
} as const

export const LINE_CURSOR = {
  stroke: 'hsl(var(--muted-foreground))',
  strokeWidth: 1,
  strokeDasharray: '3 3',
} as const

export const TOOLTIP_STYLE = {
  backgroundColor: 'hsl(var(--popover))',
  border: '1px solid hsl(var(--border))',
  borderRadius: '0.5rem',
  color: 'hsl(var(--popover-foreground))',
  fontSize: '12px',
  boxShadow: '0 8px 24px -12px rgb(0 0 0 / 0.25)',
} as const
