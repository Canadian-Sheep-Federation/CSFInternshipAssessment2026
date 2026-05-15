# Code Review Audit

Written before any code changes.

## Issues Found

### Bugs

**1. Pagination uses offset as page number, not byte offset**
`GET /animals` accepts `page` and `limit`, but the SQL query passes `page` directly as the `OFFSET`. So `page=1&limit=5` skips only 1 row instead of 5. The offset should be `page * limit`. This means the pagination UI on `animals.html` is broken — "Page 2" shows almost the same animals as "Page 1".

**2. `animal_count` is not decremented on paddock reassignment**
`PUT /animals/:id` increments the new paddock's `animal_count` when a paddock changes, but never decrements the old paddock's count. Over time, paddock counts drift above their true values. The `DELETE` handler does decrement correctly, so the pattern is inconsistent.

**3. `POST /animals` returns 200 instead of 201**
The create endpoint responds with `res.json(animal)` (200 OK) rather than `res.status(201).json(animal)`. The health-events POST correctly returns 201; animals should match.

**4. `initDb` is called at module load time in `server.js`, not inside `start()`**
`initDb()` runs when `server.js` is `require()`d, before the test suite has had a chance to set `FARMTRACKER_DB_PATH`. The test file works around this by setting the env var before requiring the module, but it's fragile — any future test that imports the module without setting the env var first will corrupt the real database.

**5. No input validation on `capacity` in `POST /paddocks`**
`capacity` is checked for truthiness (`if (!name || !capacity)`), so `capacity: 0` is rejected (arguably correct), but `capacity: -5` or `capacity: "abc"` are accepted and written to the database.

### Design / Quality Concerns

**6. `animal_count` is a derived, denormalised value with no enforcement**
The count is maintained manually across three separate code paths (create, update, delete). There is no database constraint or trigger to keep it consistent. A `COUNT(*)` subquery or a view would be more reliable.

**7. No error handling for database exceptions**
None of the route handlers wrap DB calls in try/catch. A constraint violation (e.g. duplicate `tag_number`) returns an unhandled 500 with a raw Node.js stack trace instead of a clean 409 or 422.

**8. Frontend silently swallows errors**
`app.js` throws on non-OK responses, but none of the inline `<script>` blocks catch those errors. A failed API call leaves the page stuck on "Loading…" with no user-visible message.

**9. `farmtracker.db`, `farmtracker.db-shm`, and `farmtracker.db-wal` are committed to the repo**
Database files should be in `.gitignore`. Committing them means every `git pull` can overwrite local data, and the repo grows with every WAL checkpoint.

---

## Priority Order

**Fix first:**
- Pagination offset bug (#1) — directly broken user-facing feature
- `animal_count` not decremented on reassignment (#2) — silent data corruption
- POST /animals status code (#3) — incorrect HTTP semantics, easy one-liner

**Fix next:**
- `initDb` timing (#4) — fragile test setup that will bite future contributors
- Capacity validation (#5) — bad data can enter the system silently

**Leave for later / propose architecturally:**
- Denormalised `animal_count` (#6) — correct fix requires a schema change or migration strategy; worth a proposal
- Missing try/catch (#7) — important but low risk in a single-user dev tool; address as part of a broader error-handling pass
- Frontend error display (#8) — UX improvement, not a correctness issue
- DB files in git (#9) — add to `.gitignore` and remove from tracking
