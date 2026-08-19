/** Conta selecionada no dashboard, persistida entre recargas. */
import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface AccountState {
  selectedAccountId: string | null
  selectAccount: (accountId: string | null) => void
}

export const useAccountStore = create<AccountState>()(
  persist(
    (set) => ({
      selectedAccountId: null,
      selectAccount: (accountId) => set({ selectedAccountId: accountId }),
    }),
    { name: 'cockpit-account' },
  ),
)
