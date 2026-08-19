import { ChevronLeft, ChevronRight } from 'lucide-react'

import { Button } from './button'

interface PaginationProps {
  page: number
  pageCount: number
  onPageChange: (page: number) => void
}

export function Pagination({ page, pageCount, onPageChange }: PaginationProps) {
  if (pageCount <= 1) return null

  return (
    <nav
      aria-label="Paginacao"
      className="flex items-center justify-between gap-3 px-5 py-3 text-xs text-muted-foreground"
    >
      <Button
        size="sm"
        variant="outline"
        disabled={page <= 1}
        onClick={() => onPageChange(page - 1)}
        aria-label="Pagina anterior"
      >
        <ChevronLeft className="h-3.5 w-3.5" aria-hidden />
        Anterior
      </Button>
      <span>
        Pagina {page} de {pageCount}
      </span>
      <Button
        size="sm"
        variant="outline"
        disabled={page >= pageCount}
        onClick={() => onPageChange(page + 1)}
        aria-label="Proxima pagina"
      >
        Proxima
        <ChevronRight className="h-3.5 w-3.5" aria-hidden />
      </Button>
    </nav>
  )
}
