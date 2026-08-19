import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'

import { Card } from '../ui/card'
import { cn } from '../../lib/utils'

interface StatCardProps {
  label: string
  value: string
  hint?: string
  icon?: LucideIcon
  tone?: 'default' | 'primary' | 'success' | 'warning'
  footer?: ReactNode
}

const toneRing: Record<NonNullable<StatCardProps['tone']>, string> = {
  default: 'bg-muted text-muted-foreground',
  primary: 'bg-primary/10 text-primary',
  success: 'bg-success/10 text-success',
  warning: 'bg-warning/10 text-warning',
}

export function StatCard({ label, value, hint, icon: Icon, tone = 'default', footer }: StatCardProps) {
  return (
    <Card className="animate-fade-in">
      <Card.Content className="flex flex-col gap-3">
        <div className="flex items-start justify-between gap-3">
          <div className="space-y-1">
            <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
              {label}
            </p>
            <p className="numeric text-2xl font-semibold leading-tight">{value}</p>
          </div>
          {Icon ? (
            <span className={cn('grid h-9 w-9 place-items-center rounded-md', toneRing[tone])}>
              <Icon className="h-4 w-4" aria-hidden />
            </span>
          ) : null}
        </div>
        {hint ? <p className="text-xs text-muted-foreground">{hint}</p> : null}
        {footer}
      </Card.Content>
    </Card>
  )
}
