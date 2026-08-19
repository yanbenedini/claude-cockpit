/** Hook de plugins: lista os plugins do Claude Code instalados na conta. */
import { useQuery } from '@tanstack/react-query'

import { fetchPlugins } from '../services/service-plugins'

export function usePlugins(accountId: string | undefined) {
  return useQuery({
    queryKey: ['plugins', accountId],
    queryFn: ({ signal }) => fetchPlugins(accountId as string, signal),
    enabled: Boolean(accountId),
    staleTime: 15_000,
  })
}
