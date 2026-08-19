/** Services de conta: falam com o HTTP Client, nunca importam React. */
import { getJson, remove, sendJson } from '../lib/http/http-client'
import { accountListSchema, accountSchema, type Account } from '../types/api'

export function fetchAccounts(signal?: AbortSignal): Promise<Account[]> {
  return getJson('/v1/accounts', accountListSchema, { signal })
}

export function createAccount(input: { dataDir: string; label?: string }): Promise<Account> {
  return sendJson('/v1/accounts', accountSchema, {
    method: 'POST',
    body: { data_dir: input.dataDir, label: input.label ?? null },
  })
}

export function renameAccount(input: { accountId: string; label: string }): Promise<Account> {
  return sendJson(`/v1/accounts/${input.accountId}`, accountSchema, {
    method: 'PATCH',
    body: { label: input.label },
  })
}

export function deleteAccount(accountId: string): Promise<void> {
  return remove(`/v1/accounts/${accountId}`)
}
