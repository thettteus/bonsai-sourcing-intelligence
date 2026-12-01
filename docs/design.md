# Bonsai — product & interaction design

## Philosophy

**Sophisticated engineering. Effortless experience.**

The user is a sourcing specialist, not a data engineer. Every screen should answer what happened, what needs attention and what can be done next. The importer and the scenario workspace are product features, not technical demos. The visual finish is part of the MVP. Prefer a few complete interactions over many unfinished screens. Use plain business language; expose technical lineage only when requested.

## Visual direction

- Clean B2B workspace in the restrained style of Linear, Attio and Stripe. Light neutral canvas, near-black text, restrained botanical green as the primary accent, subtle borders, modest radii, no heavy shadows or decorative gradients.
- System sans-serif, consistent 4/8px spacing rhythm, tabular numbers for quantities and costs. Compact but breathable tables. One clear primary action per screen. Use semantic warning/error states with text, not color alone.
- Three top-level destinations: **Imports / Catalog / Sourcing**. Desktop first, responsive for narrower widths. Preserve keyboard focus, accessible names, visible focus rings and reduced-motion preferences. No dashboard home screen, authentication, onboarding carousel or bespoke component library.
- Loading states preserve layout and existing valid results; never flash fake totals or blank the entire page. Use short, subtle transitions only when they help comprehension. Empty states have one clear next action. Errors say what the user can do, not just what failed.

## Imports

A short progressive flow in a single workspace, not a long setup wizard.

1. **Drop a file.** Large drop target, file picker fallback, accepted types and size limit. Infer the likely entity and supplier context, but let the user confirm; no silent cross-supplier changes.
2. **Review mapping.** Show detected columns beside suggested target fields, a few actual sampled values, and editable mapping selectors. Automatically propose obvious aliases; distinguish ambiguous matches and missing required fields. Do not force a user to remap known fields. Allow a source column to be ignored. Show required field errors inline.
3. **Review data.** Compact summary: ready, warnings, rejected. Default to exceptions; toggle to all rows. Present raw and normalized values where useful. Edit mapping/context and revalidate. Row-level correction is optional V1 polish; explicitly excluding invalid rows is sufficient for the core. Prevent accidental loss of invalid rows: confirm exclusions and display counts. Preview does not publish.
4. **Import.** Explicit confirmation for the validated revision. Show actual state until complete. Display imported/updated/rejected counts, provenance and a link to catalog filtered to this import. Cancel and failed import leave the previously published catalog intact.

Example copy (not hardcoded data): `248 rows detected`, `245 ready · 3 need review`, `Map “Available qty” to Stock units`, `3 rows excluded — view reasons`. Use real returned counts. Keep details about Bronze/Silver/Gold in an expandable import summary, not a mandatory step.

## Catalog

- Tabs: Products, Suppliers, Offers. Use a table rather than a card grid for dense operational data. Search and basic relevant filters, actual persisted rows, stable row keys and helpful empty states.
- Product: botanical name, cultivar/container size, SKU, total available stock and eligible offer count; detail reveals individual suppliers, price, stock and observation date. Clearly distinguish lowest unit price from the cost of a whole order.
- Supplier: name, fixed freight and lead time; detail reveals offers. Offer: product, supplier, unit price, stock, observed date, import provenance. Technical snapshot version is secondary metadata.
- Imported data must survive reloads and container restarts. A catalog table is not a static preview or fixture. Supplier/product seed data is permitted; fully implement offer import first.

## Sourcing

Desktop layout: order inputs and scenario controls on the left; recommendation and cost breakdown on the right. Narrow view stacks input then result. Default to a small seeded request but support editing real catalog products and quantities.

```text
bonsai.      Imports      Catalog      Sourcing
--------------------------------------------------------
Purchase request            Sourcing recommendation
Product     Qty             Landed cost   Savings vs baseline
[Maple]     [20]            $520          $80 / 13.3%
[Juniper]   [20]            [cost comparison bars]
+ Add product               Supplier B · 40 units
Deadline [ 5 days ]         Products $420 · Freight $100
Scenario                    Why this recommendation?
Supplier A freight [---]    Consolidation avoids one freight.
Supplier B freight [---]    [Allocation by supplier / SKU]
[Reset]  [Optimize]         [Snapshot version · Status · Time]
```

The numbers above are a **hand-worked illustration**, never a UI fallback or benchmark. For 20 units of each plant, A prices are $10/$12, B prices $11/$10, both freight $100 and sufficient eligible stock. Cheapest-unit baseline costs $600; buying both from B costs $520. All runtime figures must come from the API.

- Start with quantity and deadline controls plus a freight slider for one or two selected suppliers. Freight overrides are per quote only, not edits to stored supplier data. Keep overrides visible and resettable. Baseline uses exactly the same inputs and constraints.
- First optimize action computes a quote. Subsequent scenario adjustments trigger debounced requests (roughly 250–400ms as a starting point); update on valid responses only. Show `Recalculating…` and mark previous results stale until the matching response returns. Handle out-of-order responses. Do not promise instant solver response; measure actual latency. Avoid issuing every pointer movement as a request.
- Results: status, acquisition cost, savings against feasible baseline, number of suppliers used, grouped allocation with subtotals and freight, comparison bars and a short deterministic explanation based on actual numbers. Show feasible/not proven optimal distinctly from optimal. If a feasible baseline is cheaper, make it clear. No fake savings, no misleading profit claim: profit requires sale price and additional cost assumptions, outside V1.
- Infeasible: identify missing SKU quantities and available stock under the current deadline. Timeout without incumbent: no allocation, clear retry action. Failed request: show prior result explicitly labeled stale if retained.

## Demo quality gate

The demo should require little explanation: drag a file, correct a mapping, import, browse the persisted data, optimize an order, move one slider and see supplier/cost changes, make the order infeasible, reset. Never hide errors or substitute static charts. Check keyboard use, loading/error/cancel states, legibility at 1280px and narrow widths, and genuine data after reload. Cut secondary features before sacrificing this vertical slice.
