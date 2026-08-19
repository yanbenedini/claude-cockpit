/** Hooks de conta -- unica porta da UI para os services de conta. */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import {
  createAccount,
  deleteAccount,
  fetchAccounts,
  renameAccount,
} from '../services/service-accounts'
import { HttpError } from '../lib/http/http-client'
import { useAccountStore } from '../stores/account-store'
import type { Account } from '../types/api'

const ACCOUNTS_KEY = ['accounts'] as const

export function useAccounts() {
  return useQuery({
    queryKey: ACCOUNTS_KEY,
    queryFn: ({ signal }) => fetchAccounts(signal),
    staleTime: 30_000,
  })
}

/** Conta ativa: a escolhida pelo usuario ou a primeira disponivel. */
export function useSelectedAccount(): { account: Account | undefined; isLoading: boolean } {
  const { data, isLoading } = useAccounts()
  const selectedAccountId = useAccountStore((state) => state.selectedAccountId)
  if (!data || data.length === 0) return { account: undefined, isLoading }
  const chosen = data.find((item) => item.id === selectedAccountId)
  return { account: chosen ?? data[0], isLoading }
}

function describe(error: unknown): string {
  if (error instanceof HttpError) return error.message
  return 'Erro inesperado'
}

export function useCreateAccount() {
  const queryClient = useQueryClient()
  const selectAccount = useAccountStore((state) => state.selectAccount)
  return useMutation({
    mutationFn: createAccount,
    onSuccess: async (account) => {
      await queryClient.invalidateQueries({ queryKey: ACCOUNTS_KEY })
      selectAccount(account.id)
      toast.success(`Conta "${account.label}" conectada`)
    },
    onError: (error) => toast.error(describe(error)),
  })
}

export function useRenameAccount() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: renameAccount,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ACCOUNTS_KEY })
      toast.success('Nome atualizado')
    },
    onError: (error) => toast.error(describe(error)),
  })
}

export function useDeleteAccount() {
  const queryClient = useQueryClient()
  const selectAccount = useAccountStore((state) => state.selectAccount)
  return useMutation({
    mutationFn: deleteAccount,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ACCOUNTS_KEY })
      selectAccount(null)
      toast.success('Conta desconectada')
    },
    onError: (error) => toast.error(describe(error)),
  })
}
