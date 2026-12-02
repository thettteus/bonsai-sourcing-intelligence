import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { describe, expect, it } from 'vitest'
import { routes } from './routes.tsx'

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(<RouterProvider router={router} />)
  return router
}

function primaryNav() {
  return within(screen.getByRole('navigation', { name: 'Primary' }))
}

describe('app shell', () => {
  it('shows the three destinations in the primary navigation', () => {
    renderAt('/imports')

    const labels = primaryNav()
      .getAllByRole('link')
      .map((link) => link.textContent)
    expect(labels).toEqual(['Imports', 'Catalog', 'Sourcing'])
  })

  it('redirects the root path to Imports', () => {
    const router = renderAt('/')

    expect(router.state.location.pathname).toBe('/imports')
    expect(screen.getByRole('heading', { level: 1, name: 'Imports' })).toBeInTheDocument()
  })

  it.each([
    ['/imports', 'Imports'],
    ['/catalog', 'Catalog'],
    ['/sourcing', 'Sourcing'],
  ])('opens %s directly and marks it as the current page', (path, label) => {
    renderAt(path)

    expect(screen.getByRole('heading', { level: 1, name: label })).toBeInTheDocument()
    expect(primaryNav().getByRole('link', { name: label })).toHaveAttribute('aria-current', 'page')
  })

  it('navigates between destinations and moves the current marker', async () => {
    const user = userEvent.setup()
    const router = renderAt('/imports')

    await user.click(primaryNav().getByRole('link', { name: 'Catalog' }))

    expect(router.state.location.pathname).toBe('/catalog')
    expect(screen.getByRole('heading', { level: 1, name: 'Catalog' })).toBeInTheDocument()
    expect(primaryNav().getByRole('link', { name: 'Catalog' })).toHaveAttribute(
      'aria-current',
      'page',
    )
    expect(primaryNav().getByRole('link', { name: 'Imports' })).not.toHaveAttribute(
      'aria-current',
    )
  })

  it('labels unbuilt screens as not built instead of showing fake content', () => {
    renderAt('/sourcing')

    expect(screen.getByText('Not built yet.')).toBeInTheDocument()
  })

  it('sets the document title for the current destination', async () => {
    renderAt('/catalog')

    await waitFor(() => expect(document.title).toBe('Catalog · Bonsai'))
  })

  it('shows a not found page with a way back for unknown paths', async () => {
    const user = userEvent.setup()
    const router = renderAt('/does-not-exist')

    expect(screen.getByRole('heading', { level: 1, name: 'Page not found' })).toBeInTheDocument()

    await user.click(screen.getByRole('link', { name: 'Go to Imports' }))
    expect(router.state.location.pathname).toBe('/imports')
  })

  it('offers a skip link to the main content', () => {
    renderAt('/imports')

    expect(screen.getByRole('link', { name: 'Skip to content' })).toHaveAttribute('href', '#main')
    expect(screen.getByRole('main')).toHaveAttribute('id', 'main')
  })
})
