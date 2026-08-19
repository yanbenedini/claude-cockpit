/** Hooks de manutencao: exclusao e lixeira. */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import { HttpError } from '../lib/http/http-client'
import { formatBytes } from '../lib/format'
import {
  deleteSession,
  deleteTask,
  fetchTrash,
  purgeTrash,
  purgeTrashItem,
  restoreTrashItem,
} from '../services/service-maintenance'

const TRASH_KEY = ['trash'] as const

function describe(error: unknown): string {
  if (error instanceof HttpError) return error.message
  return 'Erro inesperado'
}

export function useTrash() {
  return useQuery({
    queryKey: TRASH_KEY,
    queryFn: ({ signal }) => fetchTrash(signal),
    staleTime: 5_000,
  })
}

/**
 * Invalida tudo que depende dos transcripts em disco.
 *
 * Quando a sessao deixa de existir, o cache dela e descartado em vez de
 * revalidado -- refetch de sessao excluida so renderia 404 no console.
 */
function useRefreshUsage() {
  const queryClient = useQueryClient()
  return async ({ sessionGone = false }: { sessionGone?: boolean } = {}) => {
    if (sessionGone) {
      queryClient.removeQueries({ queryKey: ['session'] })
    }
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ['sessions'] }),
      queryClient.invalidateQueries({ queryKey: ['overview'] }),
      queryClient.invalidateQueries({ queryKey: TRASH_KEY }),
      sessionGone
        ? Promise.resolve()
        : queryClient.invalidateQueries({ queryKey: ['session'] }),
    ])
  }
}

export function useDeleteSession() {
  const refresh = useRefreshUsage()
  return useMutation({
    mutationFn: deleteSession,
    onSuccess: async (outcome) => {
      await refresh({ sessionGone: true })
      toast.success(
        outcome.moved_to_trash
          ? `Sessao movida para a lixeira · ${formatBytes(outcome.bytes_freed)} recuperaveis`
          : `Sessao excluida definitivamente · ${formatBytes(outcome.bytes_freed)} liberados`,
      )
    },
    onError: (error) => toast.error(describe(error)),
  })
}

export function useDeleteTask() {
  const refresh = useRefreshUsage()
  return useMutation({
    mutationFn: deleteTask,
    onSuccess: async (outcome) => {
      await refresh()
      toast.success(`Task removida · ${formatBytes(outcome.bytes_freed)} liberados`, {
        description: outcome.resume_broken
          ? 'Backup do transcript na lixeira. O claude --resume desta sessao pode nao funcionar.'
          : undefined,
      })
    },
    onError: (error) => toast.error(describe(error)),
  })
}

export function useRestoreTrashItem() {
  const refresh = useRefreshUsage()
  return useMutation({
    mutationFn: restoreTrashItem,
    onSuccess: async (item) => {
      await refresh({ sessionGone: true })
      toast.success(`Sessao ${item.session_id.slice(0, 8)} restaurada`)
    },
    onError: (error) => toast.error(describe(error)),
  })
}

export function usePurgeTrashItem() {
  const refresh = useRefreshUsage()
  return useMutation({
    mutationFn: purgeTrashItem,
    onSuccess: async (result) => {
      await refresh({ sessionGone: true })
      toast.success(`${formatBytes(result.bytes_freed)} liberados`)
    },
    onError: (error) => toast.error(describe(error)),
  })
}

export function usePurgeTrash() {
  const refresh = useRefreshUsage()
  return useMutation({
    mutationFn: purgeTrash,
    onSuccess: async (result) => {
      await refresh({ sessionGone: true })
      toast.success(`Lixeira esvaziada · ${formatBytes(result.bytes_freed)} liberados`)
    },
    onError: (error) => toast.error(describe(error)),
  })
}
