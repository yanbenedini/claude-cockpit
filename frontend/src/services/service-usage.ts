/** Services de uso: visao geral, sessoes, detalhe e tabela de precos. */
import { getJson } from '../lib/http/http-client'
import {
  overviewSchema,
  pricingSchema,
  sessionDetailSchema,
  sessionListSchema,
  type Overview,
  type Pricing,
  type SessionDetail,
  type SessionSummary,
} from '../types/api'

export function fetchOverview(accountId: string, signal?: AbortSignal): Promise<Overview> {
  return getJson(`/v1/accounts/${accountId}/overview`, overviewSchema, { signal })
}

export function fetchSessions(
  input: { accountId: string; search?: string; project?: string; limit?: number },
  signal?: AbortSignal,
): Promise<SessionSummary[]> {
  return getJson(`/v1/accounts/${input.accountId}/sessions`, sessionListSchema, {
    signal,
    query: { search: input.search, project: input.project, limit: input.limit },
  })
}

export function fetchSessionDetail(
  input: { accountId: string; sessionId: string },
  signal?: AbortSignal,
): Promise<SessionDetail> {
  return getJson(
    `/v1/accounts/${input.accountId}/sessions/${input.sessionId}`,
    sessionDetailSchema,
    { signal },
  )
}

export function fetchPricing(signal?: AbortSignal): Promise<Pricing> {
  return getJson('/v1/pricing', pricingSchema, { signal })
}
