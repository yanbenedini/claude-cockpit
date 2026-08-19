/** Service de plugins: leitura dos plugins do Claude Code instalados na conta. */
import { getJson } from '../lib/http/http-client'
import { pluginListSchema, type Plugin } from '../types/api'

export function fetchPlugins(
  accountId: string,
  signal?: AbortSignal,
): Promise<Plugin[]> {
  return getJson(`/v1/accounts/${accountId}/plugins`, pluginListSchema, {
    signal,
  })
}
