# Code Review Audit — FarmTracker

## Backend Bugs

### Bug 1 — Paddock count drift on animal reassignment (Critical)
**File:** `backend/routes/animals.js`, `PUT /:id` (lines 65–71)

When an animal is moved to a new paddock, the code increments `animal_count` on the destination paddock but never decrements it on the source paddock. Over time this corrupts every paddock counter, making capacity enforcement meaningless. A single transaction wrapping both the decrement and increment is the fix.

### Bug 2 — N+1 query on animal listing (High)
**File:** `backend/routes/animals.js`, `GET /` (lines 13–21)

For every animal returned, the handler fires a separate `SELECT` against `health_events`. On a dataset with 100 animals this means 101 database round-trips for one HTTP request. The fix is a single query using a correlated subquery or a LEFT JOIN with row-number partitioning.

### Bug 3 — Pagination parameter used as raw OFFSET (Medium)
**File:** `backend/routes/animals.js`, `GET /` (lines 6–11)

The query parameter is named `page` but is passed directly as the SQL `OFFSET` value instead of being multiplied by `limit`. Requesting `page=2&limit=10` skips only 2 rows, not 20. The fix is `OFFSET page * limit`.

### Bug 4 — POST /animals returns 200 instead of 201 (Low)
**File:** `backend/routes/animals.js`, `POST /` (line 44)

The creation endpoint responds with the default 200 status rather than the correct 201 Created. REST conventions and the existing `POST /paddocks` and `POST /health-events` handlers all return 201.

---

## Frontend Bugs

### Bug 5 — XSS via innerHTML interpolation (High)
**Files:** `frontend/animals.html`, `frontend/animal-detail.html`

All API data (animal name, tag number, breed, notes, etc.) is interpolated directly into template literal strings that are assigned to `innerHTML`. If any field contains `<script>alert(1)</script>` or an `<img onerror=...>` payload, the browser will execute it. The fix is to either use `textContent` assignments or sanitize values before insertion (e.g., a small `escapeHtml()` helper).

### Bug 6 — No error handling on page load (Medium)
**Files:** `frontend/animals.html` (line 83), `frontend/animal-detail.html` (line 94)

`loadAnimals()` and `load()` are called as bare async functions with no `.catch()` or `try/catch`. If the API is down or returns an error, the promise rejects silently and the user is stuck on the "Loading…" spinner with no feedback. Each top-level call should catch errors and render a human-readable message.

### Bug 7 — Form submit swallows API errors silently (Medium)
**File:** `frontend/animal-detail.html` (line 86)

The `event-form` submit handler calls `await api.post(...)` but does not catch rejections. If the API returns 400 or 500, the error is silently swallowed — the form resets and the user has no idea the submission failed. A try/catch should display the error message.

### Bug 8 — Missing guard when `?id=` is absent from URL (Low)
**File:** `frontend/animal-detail.html` (line 50)

`params.get('id')` returns `null` when no query param is present. The subsequent `api.get('/animals/null')` hits the server with a literal "null" ID, gets a 404, and (because there's no error handling per Bug 6) leaves the page broken silently.

### Bug 9 — Paddock column shows raw ID instead of name (Low)
**Files:** `frontend/animals.html` (line 66), `frontend/animal-detail.html` (line 63)

Both pages display `paddock_id` (an integer foreign key) rather than the paddock's human-readable name. The API could be updated to JOIN the paddock name, or the frontend could resolve the name via a separate `GET /api/paddocks/:id` call.

---

### Design Issue — Capacity never enforced (Deferred)
The `paddocks` table stores a `capacity` field, but no endpoint checks whether `animal_count >= capacity` before adding or reassigning an animal. This silently allows overfilling a paddock. Enforcement belongs in the `POST /animals` and `PUT /animals/:id` handlers, but I am deferring it because it requires a product decision on how to surface the error (hard reject vs. warning).

---

## Prioritization Rationale

Fixes are ordered by impact: data integrity first, then security, then correctness, then protocol compliance.

**Fix immediately:**
1. **Bug 1 — Paddock count drift** — silently corrupts persistent state on every animal move; all downstream capacity reads are wrong
2. **Bug 5 — XSS via innerHTML** — any malicious value stored in the DB can execute arbitrary JS in every visitor's browser
3. **Bug 2 — N+1 query** — latent performance hazard; scales linearly with animal count and will degrade the listing page in production
4. **Bug 3 — Pagination offset** — every page beyond the first returns the wrong records; broken for any user who pages through the list
6. **Bug 6 — Silent load errors** — users see a frozen spinner with no feedback when the API is unavailable
7. **Bug 7 — Silent form errors** — users cannot tell whether a health event was saved successfully

**Fix as low-effort cleanup (trivial, do alongside other work):**
5. **Bug 4 — POST /animals returns 200** — REST protocol violation; one-line fix
8. **Bug 8 — Missing `?id=` guard** — edge-case crash on direct URL navigation; straightforward null check
9. **Bug 9 — Paddock ID instead of name** — poor UX; requires either a JOIN on the backend or an extra fetch on the frontend

**Deferred to proposal:**
- **Capacity enforcement** — the `capacity` field exists but is never checked before adding animals to a paddock. Deferring because it requires a product decision: should the API hard-reject over-capacity assignments, or just warn? Documented in the architectural proposal.
