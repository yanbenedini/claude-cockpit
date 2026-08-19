/** Hooks de uso: visao geral, listagem de sessoes, detalhe e precos. */
import { useQuery } from '@tanstack/react-query'

import {
  fetchOverview,
  fetchPricing,
  fetchSessionDetail,
  fetchSessions,
} from '../services/service-usage'

export function useOverview(accountId: string | undefined) {
  return useQuery({
    queryKey: ['overview', accountId],
    queryFn: ({ signal }) => fetchOverview(accountId as string, signal),
    enabled: Boolean(accountId),
    staleTime: 15_000,
  })
}

export function useSessions(input: {
  accountId: string | undefined
  search?: string
  project?: string
}) {
  return useQuery({
    queryKey: ['sessions', input.accountId, input.search ?? '', input.project ?? ''],
    queryFn: ({ signal }) =>
      fetchSessions(
        { accountId: input.accountId as string, search: input.search, project: input.project },
        signal,
      ),
    enabled: Boolean(input.accountId),
    staleTime: 15_000,
  })
}

export function useSessionDetail(accountId: string | undefined, sessionId: string) {
  return useQuery({
    queryKey: ['session', accountId, sessionId],
    queryFn: ({ signal }) =>
      fetchSessionDetail({ accountId: accountId as string, sessionId }, signal),
    enabled: Boolean(accountId) && sessionId.length > 0,
  })
}

export function usePricing() {
  return useQuery({
    queryKey: ['pricing'],
    queryFn: ({ signal }) => fetchPricing(signal),
    staleTime: 3_600_000,
  })
}
