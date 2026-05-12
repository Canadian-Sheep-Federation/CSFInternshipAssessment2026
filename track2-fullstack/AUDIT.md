# Code Review Audit — FarmTracker

## Issues Found

### Bug 1 — Pagination offset is calculated incorrectly (High)

**File:** `backend/routes/animals.js`, `GET /`

The `page` query parameter is used directly as the SQL `OFFSET` value instead of `page * limit`. Page 1 skips 1 row instead of 5, page 2 skips 2 rows instead of 10, and so on. Every page after the first returns the wrong animals.

### Bug 2 — `animal_count` not decremented when animal changes paddock (High)

**File:** `backend/routes/animals.js`, `PUT /:id`

When an animal is moved to a different paddock, the new paddock's `animal_count` is incremented but the old paddock's count is never decremented. Repeated reassignments cause paddock counts to grow without bound and become permanently incorrect.

### Bug 3 — `POST /api/animals` returns HTTP 200 instead of 201 (Low)

**File:** `backend/routes/animals.js`, `POST /`

The response for a successful animal creation uses `res.json(animal)` which defaults to 200. REST convention (and the existing `POST /api/paddocks` handler) returns 201 Created for resource creation.

### Bug 4 — XSS via unsanitised `innerHTML` (Medium)

**Files:** `frontend/animal-detail.html`, `frontend/animals.html`

Animal fields (`name`, `tag_number`, `breed`, etc.) are interpolated directly into `innerHTML` strings. If any field contains `<script>` or event-handler markup, it executes in the browser. All dynamic text inserted into the DOM should use `textContent` assignment or be HTML-escaped first.

### Architectural Issue — `animal_count` is a manually maintained counter (High)

The `paddocks` table stores `animal_count` as a denormalised integer that must be manually incremented and decremented in application code. As Bug 2 demonstrates, this is fragile: any code path that creates, deletes, or reassigns an animal must remember to update the counter, and there is no database-level guarantee of consistency. The correct approach is to derive the count from the `animals` table on read (via a `COUNT` query or a view), or to enforce it with a database trigger.

---

## Priority Order

1. **Bug 2 (animal_count decrement)** — Silent data corruption; paddock capacity checks become meaningless.
2. **Bug 1 (pagination)** — Functional breakage affecting every page beyond the first.
3. **Bug 4 (XSS)** — Security issue; exploitable if any field accepts free-form text.
4. **Architectural issue (animal_count)** — Root cause of Bug 2; addressed separately in `ARCH_PROPOSAL.md`.
5. **Bug 3 (status code)** — Minor protocol violation; low user impact but easy to fix.

## What I Would Leave for Later

The frontend currently shows `paddock_id` (a raw integer) instead of the paddock name. This is a UX issue but not a correctness bug, and fixing it requires either a join on the backend or an extra API call on the frontend. Given the scope of this assessment I have noted it but not prioritised it above the correctness and security fixes.
