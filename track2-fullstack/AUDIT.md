# FarmTracker — Code Audit

_Written before touching any code._

---

## What I Found

**Pagination is broken** (`routes/animals.js:11`). The query passes `page` as the OFFSET directly instead of `page * limit`. So with a limit of 5, page 2 starts at row 2 instead of row 10. The UI can never correctly page past the first few results.

**Paddock animal count doesn't update correctly on reassignment** (`routes/animals.js:65–71`). When you move an animal to a new paddock via PUT, the new paddock's count goes up — but the old paddock's count never goes down. Every move silently inflates the numbers. Interestingly, the DELETE handler gets this right, which makes the gap in PUT stand out.

**No transaction on animal creation** (`routes/animals.js:33–41`). The paddock count is incremented before the animal is actually inserted. If the insert fails (e.g. duplicate tag number), the count is already wrong and there's no rollback.

**XSS via innerHTML** (`animals.html:63–64`, `animal-detail.html:57–64`). Animal fields like `name` and `tag_number` are dropped straight into `innerHTML` using template literals. If any of that data contains HTML, it renders — and if it contains a script, it runs.

**POST /animals returns 200 instead of 201** (`routes/animals.js:44`). Small thing, but the health events endpoint returns 201 correctly, so this is just inconsistent.

**Design issue: `animal_count` is a manually maintained counter.** Nothing enforces it stays in sync with reality, and capacity is stored on paddocks but never actually checked before assigning an animal, so the field doesn't do anything.

**Paddock ID shown instead of name** (`animals.html`, `animal-detail.html`). Both the animal list and the detail page display the raw paddock ID integer rather than the paddock name. A user has no way of knowing which paddock an animal belongs to without cross-referencing the paddocks page.

**No way to reassign an animal's paddock from the UI.** The `PUT /animals/:id` endpoint supports changing the paddock, but the frontend never exposes it. The only way to move an animal is through the API directly.

---

## What I'd Fix First

The pagination bug and animal count bug both corrupt data silently — I'd start there. XSS is next since it's a security issue even in an internal tool. The transaction fix and 201 status are trivial to do alongside.

The `animal_count` denormalization is the biggest design issue but the safest to defer — it works in the happy path, and addressing it properly is a bigger refactor worth its own discussion.