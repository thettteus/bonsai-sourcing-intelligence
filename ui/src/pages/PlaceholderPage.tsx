type PlaceholderPageProps = {
  title: string
  purpose: string
}

export function PlaceholderPage({ title, purpose }: PlaceholderPageProps) {
  return (
    <section aria-labelledby="page-title">
      <title>{`${title} · Bonsai`}</title>
      <h1 id="page-title">{title}</h1>
      <p className="muted">{purpose}</p>
      <p className="muted">Not built yet.</p>
    </section>
  )
}
