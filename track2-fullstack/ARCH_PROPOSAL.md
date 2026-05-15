# Architecture Proposal

The main architectural issue (stored paddock occupancy) has been fixed in this PR by dropping `animal_count` and computing it from the animals table. This document covers the two things I would tackle next.

For context, the backend is split into four layers. Repositories own all SQL and talk directly to SQLite. Services own business rules and validation, calling repositories to read and write data. Controllers parse HTTP requests and call services. Routes wire controllers to Express. This separation is what makes the proposals below practical: each one targets a single layer without rippling through the rest of the codebase.

## Numbered SQL migrations

Right now schema changes happen inside `runMigrations()` in `db.js` as ad-hoc checks. It works, but there is no history of what has run, no guarantee that future changes stay idempotent, and no rollback path if something goes wrong.

The fix is a `schema_migrations` table and a `migrations/` folder of numbered SQL files:

```
migrations/
  001_initial_schema.sql
  002_add_weights_table.sql
  003_remove_animal_count.sql
```

On startup the app reads which filenames are already recorded in `schema_migrations`, runs the ones that are not, and records them. Each runs inside a transaction so a failure rolls back cleanly. This is about 80 lines of code with no new dependencies, and it makes the migration history visible in git.

## Centralised request validation

Validation is currently scattered across services as hand-written `if` checks. Each service reinvents the same patterns: is this a number, is it positive, is this a real calendar date. The checks work but they are not consistent and easy to miss when adding a new field.

A small `validate(schema, body)` helper that takes a plain descriptor like `{ weight_kg: { type: 'number', min: 0 }, date: { type: 'isoDate' } }` would centralise this. It returns either the validated value or a list of errors. No new dependencies. Every endpoint's expected shape becomes readable in one place.

If the project moves to TypeScript, swapping this for zod is a clean upgrade that adds static type inference for free.
