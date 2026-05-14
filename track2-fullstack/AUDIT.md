# Code Review Audit

## Issues Found

### Critical Bugs (Data Integrity)

**1. Pagination Offset Calculation Error** ([`routes/animals.js:11`](app/backend/routes/animals.js))  
The GET `/animals` endpoint passes `page` directly as the SQL OFFSET instead of `page * limit`. This breaks pagination—requesting page 2 with limit 10 returns records 2-12 instead of 11-20. Every page after the first returns incorrect data.

**2. Paddock Count Desynchronization** ([`routes/animals.js:65-71`](app/backend/routes/animals.js))  
When updating an animal's `paddock_id`, the code increments the new paddock's `animal_count` but never decrements the old paddock's count. After moving a single animal, paddock counts become permanently incorrect and diverge further with each move.

**3. Non-Atomic Database Operations** ([`routes/animals.js:33-41`](app/backend/routes/animals.js))  
POST `/animals` updates the paddock count before inserting the animal record. If the insert fails (e.g., duplicate `tag_number`), the count remains incorrectly incremented. Similar issues exist in PUT and DELETE operations.

### Medium Priority Issues

**4. N+1 Query Problem** ([`routes/animals.js:13-19`](app/backend/routes/animals.js))  
The animals list endpoint fetches all animals, then loops through each one to fetch its latest health event. For 50 animals, this executes 51 queries instead of 1-2. Performance degrades linearly with animal count.

**5. No Error Handling**  
The entire codebase lacks try/catch blocks. Database errors, constraint violations, or network issues crash the server rather than returning appropriate HTTP error responses.

**6. Missing Foreign Key Validation** ([`routes/animals.js:33`](app/backend/routes/animals.js))  
No validation that `paddock_id` exists before using it. While SQLite foreign key constraints may catch this, the error won't have a user-friendly message.

## What I'd Fix First

**Paddock count desynchronization** is the most critical issue. It causes permanent data corruption that compounds over time and cannot be automatically recovered. Every animal relocation makes the problem worse.

**Transaction safety** is second—it prevents cascading failures and ensures database consistency even when operations fail.

**Pagination** third, as it's a completely broken core feature affecting user experience immediately.

## What I'd Leave for Later

The **N+1 query problem** works correctly, just inefficiently. With <1000 animals it's not a bottleneck. It can be optimized with a LEFT JOIN or subquery when performance becomes an issue.

**Error handling** should be added but isn't causing immediate data corruption—it's more about production readiness than correctness.

I'd also defer refactoring to a full service/repository pattern. While it would improve maintainability, it's a large architectural change that doesn't fix immediate bugs.
