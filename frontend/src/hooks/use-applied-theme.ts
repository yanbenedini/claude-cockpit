/** Sincroniza o tema escolhido com o atributo data-theme do documento. */
import { useEffect, useState } from 'react'

import { resolveTheme, useThemeStore } from '../stores/theme-store'

export function useAppliedTheme(): 'light' | 'dark' {
  const mode = useThemeStore((state) => state.mode)
  const [applied, setApplied] = useState(() => resolveTheme(mode))

  useEffect(() => {
    setApplied(resolveTheme(mode))
    if (mode !== 'system') return
    const media = window.matchMedia('(prefers-color-scheme: dark)')
    const handleChange = () => setApplied(resolveTheme('system'))
    media.addEventListener('change', handleChange)
    return () => media.removeEventListener('change', handleChange)
  }, [mode])

  useEffect(() => {
    document.documentElement.dataset.theme = applied
    document.documentElement.style.colorScheme = applied
  }, [applied])

  return applied
}
