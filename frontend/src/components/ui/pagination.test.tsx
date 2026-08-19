import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import { Pagination } from './pagination'

describe('Pagination', () => {
  it('nao renderiza nada quando so ha uma pagina', () => {
    const { container } = render(
      <Pagination page={1} pageCount={1} onPageChange={vi.fn()} />,
    )
    expect(container).toBeEmptyDOMElement()
  })

  it('mostra pagina atual e total', () => {
    render(<Pagination page={2} pageCount={5} onPageChange={vi.fn()} />)
    expect(screen.getByText('Pagina 2 de 5')).toBeInTheDocument()
  })

  it('desabilita anterior na primeira pagina', () => {
    render(<Pagination page={1} pageCount={3} onPageChange={vi.fn()} />)
    expect(
      screen.getByRole('button', { name: /Pagina anterior/ }),
    ).toBeDisabled()
    expect(
      screen.getByRole('button', { name: /Proxima pagina/ }),
    ).not.toBeDisabled()
  })

  it('desabilita proxima na ultima pagina', () => {
    render(<Pagination page={3} pageCount={3} onPageChange={vi.fn()} />)
    expect(
      screen.getByRole('button', { name: /Proxima pagina/ }),
    ).toBeDisabled()
    expect(
      screen.getByRole('button', { name: /Pagina anterior/ }),
    ).not.toBeDisabled()
  })

  it('chama onPageChange com pagina seguinte/anterior', async () => {
    const onPageChange = vi.fn()
    render(<Pagination page={2} pageCount={3} onPageChange={onPageChange} />)
    await userEvent.click(
      screen.getByRole('button', { name: /Proxima pagina/ }),
    )
    expect(onPageChange).toHaveBeenCalledWith(3)
    await userEvent.click(
      screen.getByRole('button', { name: /Pagina anterior/ }),
    )
    expect(onPageChange).toHaveBeenCalledWith(1)
  })
})
