import { Monitor, Moon, Sun } from 'lucide-react'

import { cn } from '../../lib/utils'
import { useThemeStore, type ThemeMode } from '../../stores/theme-store'

const OPTIONS: { mode: ThemeMode; label: string; Icon: typeof Sun }[] = [
  { mode: 'light', label: 'Claro', Icon: Sun },
  { mode: 'dark', label: 'Escuro', Icon: Moon },
  { mode: 'system', label: 'Sistema', Icon: Monitor },
]

export function ThemeToggle() {
  const mode = useThemeStore((state) => state.mode)
  const setMode = useThemeStore((state) => state.setMode)

  return (
    <div className="inline-flex items-center gap-0.5 rounded-md border border-border bg-card p-0.5">
      {OPTIONS.map(({ mode: option, label, Icon }) => (
        <button
          key={option}
          type="button"
          onClick={() => setMode(option)}
          aria-label={`Tema ${label}`}
          aria-pressed={mode === option}
          title={label}
          className={cn(
            'grid h-7 w-7 place-items-center rounded transition-colors',
            mode === option
              ? 'bg-primary/15 text-primary'
              : 'text-muted-foreground hover:bg-accent hover:text-foreground',
          )}
        >
          <Icon className="h-3.5 w-3.5" aria-hidden />
        </button>
      ))}
    </div>
  )
}
