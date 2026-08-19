import type { HTMLAttributes, ReactNode } from 'react'

import { cn } from '../../lib/utils'

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode
}

function CardRoot({ className, children, ...rest }: CardProps) {
  return (
    <div
      className={cn(
        'rounded-lg border border-border bg-card text-card-foreground shadow-sm',
        className,
      )}
      {...rest}
    >
      {children}
    </div>
  )
}

function CardHeader({ className, children, ...rest }: CardProps) {
  return (
    <div className={cn('flex flex-col gap-1 px-5 pt-5', className)} {...rest}>
      {children}
    </div>
  )
}

function CardTitle({ className, children, ...rest }: CardProps) {
  return (
    <h3 className={cn('text-sm font-semibold tracking-tight', className)} {...rest}>
      {children}
    </h3>
  )
}

function CardDescription({ className, children, ...rest }: CardProps) {
  return (
    <p className={cn('text-xs text-muted-foreground', className)} {...rest}>
      {children}
    </p>
  )
}

function CardContent({ className, children, ...rest }: CardProps) {
  return (
    <div className={cn('px-5 py-4', className)} {...rest}>
      {children}
    </div>
  )
}

function CardFooter({ className, children, ...rest }: CardProps) {
  return (
    <div className={cn('flex items-center gap-2 border-t border-border px-5 py-3', className)} {...rest}>
      {children}
    </div>
  )
}

export const Card = Object.assign(CardRoot, {
  Header: CardHeader,
  Title: CardTitle,
  Description: CardDescription,
  Content: CardContent,
  Footer: CardFooter,
})
