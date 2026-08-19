import { render, screen } from '@testing-library/react'
import { Cpu } from 'lucide-react'
import { describe, expect, it } from 'vitest'

import { ProgressBar } from '../ui/progress-bar'
import { StatCard } from './stat-card'

describe('StatCard', () => {
  it('mostra rotulo, valor e dica', () => {
    render(<StatCard label="Tokens gastos" value="976.8k" hint="sem releitura de cache" icon={Cpu} />)

    expect(screen.getByText('Tokens gastos')).toBeInTheDocument()
    expect(screen.getByText('976.8k')).toBeInTheDocument()
    expect(screen.getByText('sem releitura de cache')).toBeInTheDocument()
  })

  it('renderiza conteudo de rodape quando informado', () => {
    render(<StatCard label="Cache" value="98.6%" footer={<ProgressBar value={98.6} />} />)

    const bar = screen.getByRole('progressbar')
    expect(bar).toHaveAttribute('aria-valuenow', '99')
  })
})

describe('ProgressBar', () => {
  it('limita o valor entre 0 e 100', () => {
    const { rerender } = render(<ProgressBar value={-20} />)
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '0')

    rerender(<ProgressBar value={180} />)
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '100')
  })
})
