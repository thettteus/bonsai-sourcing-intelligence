import { Link } from 'react-router'

export function NotFoundPage() {
  return (
    <section aria-labelledby="page-title">
      <title>Page not found · Bonsai</title>
      <h1 id="page-title">Page not found</h1>
      <p className="muted">There is no page at this address.</p>
      <p>
        <Link to="/imports">Go to Imports</Link>
      </p>
    </section>
  )
}
