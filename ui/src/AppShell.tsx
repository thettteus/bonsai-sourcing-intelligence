import { NavLink, Outlet } from 'react-router'

const destinations = [
  { to: '/imports', label: 'Imports' },
  { to: '/catalog', label: 'Catalog' },
  { to: '/sourcing', label: 'Sourcing' },
]

export function AppShell() {
  return (
    <>
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <header className="app-header">
        <span className="wordmark">bonsai.</span>
        <nav className="app-nav" aria-label="Primary">
          <ul>
            {destinations.map((destination) => (
              <li key={destination.to}>
                <NavLink to={destination.to}>{destination.label}</NavLink>
              </li>
            ))}
          </ul>
        </nav>
      </header>
      <main id="main" tabIndex={-1}>
        <Outlet />
      </main>
    </>
  )
}
