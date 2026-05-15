# Retrospective

## What I Did and Why

The first thing I did before touching any code was read the entire codebase — routes, schema, frontend, and tests — and write the audit. That order mattered: fixing bugs without understanding the system first is how you introduce new ones. The paddock count drift was the clearest example of this; it only became obvious once I traced the full lifecycle of an animal move across both the route handler and the database.

For the N+1 fix I chose a correlated subquery over a CTE because SQLite handles it well at this data size and it keeps the query self-contained inside the existing handler. With a service layer (see `ARCH_PROPOSAL.md`) I would have extracted it into a named function from the start.

For the XSS fix I wrote a small `escapeHtml()` utility in `app.js` rather than pulling in a sanitization library. The tradeoff is intentional: the app has no build step and no package manager on the frontend, so adding a dependency would require either a CDN tag or a bundler. The five-character replacements cover every injection vector present in this data model.

## What I Would Do Differently With More Time

I would implement the service layer from `ARCH_PROPOSAL.md` rather than just proposing it. Having `reassignPaddock` as a named, tested function would have made the paddock count fix a one-liner in the route handler instead of an embedded transaction block.

I would also add input validation middleware — a single `validate(schema)` function wrapping `joi` or `zod` — so that every endpoint enforces types and ranges declaratively instead of with ad-hoc `if` checks scattered across handlers.

## Intentionally Deferred Decisions

**Capacity enforcement**: requires a product decision (hard reject vs. warning) before writing code. Documented in `AUDIT.md`.

**Dependency injection for `db`**: passing the database connection as a parameter to service functions would make unit tests simpler (no temp files), but it adds boilerplate before the service layer even exists. Do this in the same pass as the service layer migration.

**Cursor-based pagination**: the current `page * limit` offset approach is correct but degrades on large tables. Keyset pagination (using the last seen `id` as a cursor) would be the right replacement once the animal count grows beyond a few thousand rows.
