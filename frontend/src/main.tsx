import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { RouterProvider } from '@tanstack/react-router'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { Toaster } from 'sonner'

import { useAppliedTheme } from './hooks/use-applied-theme'
import { router } from './router'
import './index.css'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false },
  },
})

function App() {
  const theme = useAppliedTheme()
  return (
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
      <Toaster theme={theme} position="bottom-right" richColors />
    </QueryClientProvider>
  )
}

const container = document.getElementById('root')
if (!container) throw new Error('Elemento #root nao encontrado')

createRoot(container).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
