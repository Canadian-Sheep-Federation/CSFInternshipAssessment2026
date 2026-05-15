# Architectural Proposal: Remove Denormalised `animal_count`

## Problem

`paddocks.animal_count` is a manually maintained counter that is incremented and decremented across three separate code paths: `POST /animals`, `PUT /animals/:id`, and `DELETE /animals/:id`. There is no database constraint enforcing its accuracy. The bug fixed in this PR (missing decrement on paddock reassignment) is a direct consequence of this design — any future code path that moves or removes animals must remember to update the counter, or it silently drifts.

## Proposed Fix

Remove `animal_count` from the `paddocks` table entirely and derive it on read using a `COUNT(*)` subquery.

### Schema change

```sql
-- Remove the column (SQLite requires recreating the table)
CREATE TABLE paddocks_new (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  name     TEXT    NOT NULL UNIQUE,
  capacity INTEGER NOT NULL
);

INSERT INTO paddocks_new SELECT id, name, capacity FROM paddocks;
DROP TABLE paddocks;
ALTER TABLE paddocks_new RENAME TO paddocks;
```

### Query change

Replace every `SELECT * FROM paddocks` with:

```sql
SELECT
  p.id,
  p.name,
  p.capacity,
  COUNT(a.id) AS animal_count
FROM paddocks p
LEFT JOIN animals a ON a.paddock_id = p.id
GROUP BY p.id;
```

This can be wrapped in a view so existing code needs minimal changes:

```sql
CREATE VIEW paddock_summary AS
SELECT
  p.id,
  p.name,
  p.capacity,
  COUNT(a.id) AS animal_count
FROM paddocks p
LEFT JOIN animals a ON a.paddock_id = p.id
GROUP BY p.id;
```

Then `db.prepare('SELECT * FROM paddock_summary').all()` replaces the current paddocks query with no other changes needed.

### What to delete

- The `animal_count` column from the `paddocks` table.
- All `UPDATE paddocks SET animal_count = animal_count ± 1` statements in `routes/animals.js` (three locations).
- The manual `animal_count` increment in `seed.js`.

### Migration strategy

1. Run the table recreation script as a one-time migration on startup (check if `animal_count` column exists; if so, migrate).
2. Or add a `migrations/` directory with numbered SQL files and a simple runner that tracks which have been applied in a `_migrations` table.

### Why this is the right fix

The counter approach requires every future developer to remember to update it. The view approach makes `animal_count` impossible to get wrong — it is always computed from the source of truth.
