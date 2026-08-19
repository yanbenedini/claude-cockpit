import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import { ConfirmDialog } from './confirm-dialog'

function setup(overrides: Partial<Parameters<typeof ConfirmDialog>[0]> = {}) {
  const onConfirm = vi.fn()
  const onCancel = vi.fn()
  render(
    <ConfirmDialog
      open
      title="Excluir esta sessao?"
      description="O transcript sai do disco."
      warning="Nao ha como recuperar depois de esvaziar a lixeira."
      confirmLabel="Mover para a lixeira"
      onConfirm={onConfirm}
      onCancel={onCancel}
      {...overrides}
    />,
  )
  return { onConfirm, onCancel }
}

describe('ConfirmDialog', () => {
  it('nao renderiza nada quando fechado', () => {
    setup({ open: false })
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('mostra titulo, descricao e aviso', () => {
    setup()
    expect(screen.getByRole('dialog')).toHaveAttribute('aria-modal', 'true')
    expect(screen.getByText('Excluir esta sessao?')).toBeInTheDocument()
    expect(screen.getByText('O transcript sai do disco.')).toBeInTheDocument()
    expect(
      screen.getByText('Nao ha como recuperar depois de esvaziar a lixeira.'),
    ).toBeInTheDocument()
  })

  it('foca o cancelar para nao confirmar sem querer', () => {
    setup()
    expect(screen.getByRole('button', { name: 'Cancelar' })).toHaveFocus()
  })

  it('dispara onConfirm no botao de confirmacao', async () => {
    const { onConfirm } = setup()
    await userEvent.click(screen.getByRole('button', { name: 'Mover para a lixeira' }))
    expect(onConfirm).toHaveBeenCalledTimes(1)
  })

  it('dispara onCancel no Esc', async () => {
    const { onCancel } = setup()
    await userEvent.keyboard('{Escape}')
    expect(onCancel).toHaveBeenCalled()
  })

  it('bloqueia os botoes enquanto executa', () => {
    setup({ busy: true })
    expect(screen.getByRole('button', { name: 'Executando...' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Cancelar' })).toBeDisabled()
  })

  it('renderiza acao extra quando informada', () => {
    setup({ extraAction: <button type="button">Excluir definitivamente</button> })
    expect(
      screen.getByRole('button', { name: 'Excluir definitivamente' }),
    ).toBeInTheDocument()
  })
})
