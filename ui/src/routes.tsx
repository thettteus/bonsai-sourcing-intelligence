import { Navigate, type RouteObject } from 'react-router'
import { AppShell } from './AppShell.tsx'
import { NotFoundPage } from './pages/NotFoundPage.tsx'
import { PlaceholderPage } from './pages/PlaceholderPage.tsx'

// Placeholders are replaced by the real screens in later stages (docs/design.md).
export const routes: RouteObject[] = [
  {
    path: '/',
    element: <AppShell />,
    children: [
      { index: true, element: <Navigate to="/imports" replace /> },
      {
        path: 'imports',
        element: (
          <PlaceholderPage
            title="Imports"
            purpose="Upload supplier files, review column mappings and publish validated offers."
          />
        ),
      },
      {
        path: 'catalog',
        element: (
          <PlaceholderPage
            title="Catalog"
            purpose="Browse persisted products, suppliers and offers."
          />
        ),
      },
      {
        path: 'sourcing',
        element: (
          <PlaceholderPage
            title="Sourcing"
            purpose="Build a purchase request and compare sourcing recommendations."
          />
        ),
      },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]
