# Architectural Proposal: Replace `animal_count` with a Derived Count

## Problem

The `paddocks` table stores an `animal_count` column that must be manually incremented and decremented in application code every time an animal is created, deleted, or reassigned. This is a classic denormalisation pitfall:

- **It is redundant.** The true count can always be derived from `SELECT COUNT(*) FROM animals WHERE paddock_id = ?`.
- **It is fragile.** Any code path that touches an animal's `paddock_id` must remember to update the counter, with no database-level enforcement. The bug in `PUT /animals/:id` (missing decrement on paddock change) is a direct consequence.
- **It will silently drift.** If a future code path or a direct database write misses the update, the counter becomes wrong with no error raised.

---

## Proposed Solution

Remove `animal_count` from the `paddocks` table schema and replace it with a **database view** that computes the count on read.

### Step 1 — Remove the column from the schema

```sql
-- In db.js initDb(), replace:
animal_count INTEGER NOT NULL DEFAULT 0

-- With nothing (drop the column).
```

If a migration is needed on an existing database:
```sql
ALTER TABLE paddocks DROP COLUMN animal_count;
```

### Step 2 — Add a view

```sql
CREATE VIEW IF NOT EXISTS paddocks_with_count AS
SELECT
  p.id,
  p.name,
  p.capacity,
  COUNT(a.id) AS animal_count
FROM paddocks p
LEFT JOIN animals a ON a.paddock_id = p.id
GROUP BY p.id;
```

Add this to `initDb()` in `db.js`.

### Step 3 — Update routes to query the view

In `paddocks.js`:
```js
// Change:
db.prepare('SELECT * FROM paddocks').all()
// To:
db.prepare('SELECT * FROM paddocks_with_count').all()

// And:
db.prepare('SELECT * FROM paddocks WHERE id = ?').get(id)
// To:
db.prepare('SELECT * FROM paddocks_with_count WHERE id = ?').get(id)
```

### Step 4 — Remove all manual counter updates from `animals.js`

Delete all `UPDATE paddocks SET animal_count = animal_count ± 1` statements from:
- `POST /` (animal creation)
- `PUT /:id` (animal update)
- `DELETE /:id` (animal deletion)

### Step 5 — Remove `animal_count` from `seed.js`

The seed script also manually sets `animal_count`. Once the view is in place, these lines can be removed.

---

## Impact

| Area | Change |
|---|---|
| `db.js` | Add view definition; remove `animal_count` column |
| `routes/paddocks.js` | Query `paddocks_with_count` instead of `paddocks` |
| `routes/animals.js` | Remove ~6 lines of counter update code |
| `seed.js` | Remove `animal_count` manual updates |
| Tests | No changes needed — existing paddock tests still pass |
| Frontend | No changes — response shape is identical |

---

## Trade-offs

- **Performance**: A `COUNT` join runs on every paddock read. For a farm with thousands of animals and frequent reads this could be measurable, but for FarmTracker's scale it is negligible. If performance became a concern, a materialised view or a cache layer would be the next step — not a manual counter.
- **SQLite compatibility**: `CREATE VIEW` is supported in all SQLite versions. Node's built-in `node:sqlite` supports it without issue.
- **Migration**: Existing databases need `ALTER TABLE paddocks DROP COLUMN animal_count`. This is a one-time migration and can be run as part of `initDb()` with an `IF EXISTS` guard.
