# ARCH_PROPOSAL.md

## Architectural Improvement Proposal

### Problem

The largest architectural issue in the current FarmTracker codebase is that the route files are handling too many responsibilities at once.

For example, `routes/animals.js` currently manages:

- HTTP request handling
- validation
- business rules
- paddock assignment logic
- paddock capacity enforcement
- paddock count synchronization
- direct SQL queries
- response formatting

This creates tight coupling between routing logic and business logic. As the application grows, the route files will become increasingly difficult to maintain and test safely.

This issue already contributed to bugs found during the audit process, particularly around inconsistent `animal_count` updates when moving animals between paddocks.

---

## Proposed Solution

I would introduce a small service layer to centralize animal and paddock business logic.

Suggested structure:

```text
backend/
├── routes/
│   ├── animals.js
│   └── paddocks.js
├── services/
│   ├── animalService.js
│   └── paddockService.js
├── db.js

With the above proposed architecture, the route files would become thin controllers responsible only for:

reading request data
calling service methods
returning HTTP responses

The service layer would contain reusable business logic.