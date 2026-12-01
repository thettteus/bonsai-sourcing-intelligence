# Bonsai — Sourcing Intelligence

**Sophisticated engineering. Effortless experience.**

Bonsai is an experimental procurement decision-support application that transforms fragmented supplier catalogs into validated data and explainable sourcing recommendations. It combines intelligent data import, a Medallion pipeline, mathematical optimization and a simple interactive workspace. All suppliers and data are fictional.

## Architecture

```mermaid
flowchart LR
    browser["Browser<br/>React app"]

    subgraph app["app container"]
        api["api<br/>routes, quote orchestration"]
        imports["imports<br/>file reading, column mapping"]
        catalog["catalog<br/>queries, snapshot loading"]
        solver["solver<br/>CP-SAT, baseline, verifier"]
        pipeline["pipeline<br/>bronze, silver, gold, publish"]
        db["db<br/>tables, migrations"]
    end

    pg[("PostgreSQL<br/>container")]
    files[("artifacts volume<br/>uploads, Parquet snapshots")]

    browser -- HTTP --> api
    api --> imports
    api --> catalog
    api --> solver
    imports --> pipeline
    pipeline --> db
    pipeline --> files
    catalog --> db
    catalog --> files
    db --> pg
```

Modules are Python packages under `src/bonsai/`; arrows mean "calls". All of them share
`domain` (entities and business rules). `solver` has no I/O: `api` loads a snapshot through
`catalog` and passes it in. The upload-to-quote data flow is in
[docs/spec.md](docs/spec.md#3-stack-and-boundaries).

## Project documents

- [AGENTS.md](AGENTS.md) — coding agent instructions, review gates and human-owned implementation.
- [docs/spec.md](docs/spec.md) — product, domain, data pipeline, optimizer, API and acceptance criteria.
- [docs/design.md](docs/design.md) — UX philosophy, three screens and interaction requirements.
- [docs/implementation-plan.md](docs/implementation-plan.md) — staged plan, ownership per stage and demo script.
- [docs/adr/](docs/adr/) — architecture decision records, written as decisions are made.

## Development workflow

Spec and design first, then staged implementation with review gates. Claude Code is used
for scaffolding, tooling, parsers, UI and test harness, in small reviewed slices.
Domain rules, the optimization model, solver verification and quote orchestration are
human-owned; see [AGENTS.md](AGENTS.md).

## Status

Planning stage; no application code yet.
