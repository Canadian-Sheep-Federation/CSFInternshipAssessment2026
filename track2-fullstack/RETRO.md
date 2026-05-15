# Retrospective

## Trade-offs Made

**Keeping `animal_count` as a denormalised column.** The correct long-term fix is to replace it with a `COUNT(*)` subquery or a database view, but that requires a migration and changes to every query that reads paddock data. Given the scope of this assessment I fixed the immediate bug (missing decrement on reassignment) and documented the architectural issue in `ARCH_PROPOSAL.md` rather than introducing a schema migration mid-assessment.

**Single `animals.js` route file for both health events and weights.** The file is getting long. A cleaner split would be `routes/health-events.js` and `routes/weights.js` mounted under the animal router. I left it consolidated to keep the diff readable and avoid over-engineering a small codebase.

**No try/catch on database calls.** Adding error handling to every route handler is the right thing to do, but doing it properly means deciding on a consistent error response shape and a centralised error middleware — a bigger change than a one-liner per route. I flagged it in the audit and left it for a follow-up pass.

## What I'd Do Differently With More Time

- Replace `animal_count` with a live `COUNT(*)` subquery and drop the manual maintenance entirely.
- Add a global Express error handler so unhandled DB exceptions return clean JSON instead of a 500 stack trace.
- Add frontend error display — right now a failed fetch leaves the page stuck on "Loading…".
- Add an integration test for the pagination fix specifically (page 2 returning different animals than page 1).

## What I Deliberately Left Alone

The frontend HTML/CSS structure. The UI works and the styles are consistent. Refactoring the inline scripts into separate JS modules would be a nice improvement but is out of scope for this assessment and would make the diff harder to review.
