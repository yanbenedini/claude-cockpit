/** Rotas do app (TanStack Router, definidas em codigo). */
import {
  createRootRoute,
  createRoute,
  createRouter,
  Outlet,
} from '@tanstack/react-router'

import { AppShell } from './components/layout/app-shell'
import { DashboardPage } from './routes/dashboard-page'
import { PluginsPage } from './routes/plugins-page'
import { PricingPage } from './routes/pricing-page'
import { SessionDetailPage } from './routes/session-detail-page'
import { SessionsPage } from './routes/sessions-page'
import { SettingsPage } from './routes/settings-page'
import { TrashPage } from './routes/trash-page'

const rootRoute = createRootRoute({
  component: () => (
    <AppShell>
      <Outlet />
    </AppShell>
  ),
})

const indexRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/',
  component: DashboardPage,
})

const sessionsRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/sessions',
  component: SessionsPage,
})

const sessionDetailRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/sessions/$sessionId',
  component: function SessionDetailRouteComponent() {
    const { sessionId } = sessionDetailRoute.useParams()
    return <SessionDetailPage sessionId={sessionId} />
  },
})

const pricingRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/pricing',
  component: PricingPage,
})

const pluginsRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/plugins',
  component: PluginsPage,
})

const trashRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/trash',
  component: TrashPage,
})

const settingsRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/settings',
  component: SettingsPage,
})

const routeTree = rootRoute.addChildren([
  indexRoute,
  sessionsRoute,
  sessionDetailRoute,
  pricingRoute,
  pluginsRoute,
  trashRoute,
  settingsRoute,
])

export const router = createRouter({ routeTree })

declare module '@tanstack/react-router' {
  interface Register {
    router: typeof router
  }
}
