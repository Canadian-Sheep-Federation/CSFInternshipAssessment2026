# Retrospective

## Trade-offs Made
I decided to stick with the existing stack (Node.js/Express, raw SQLite, and vanilla HTML/JS) rather than migrating to a more modern framework like React or a robust ORM like Prisma. Given the 5-7 day window, rewriting the application would introduce unnecessary risk and scope creep. By keeping the existing architecture, I was able to rapidly address the core bugs and ship the weight tracking feature while maintaining a small codebase footprint.

## What I Would Do Differently With More Time
If I had more time, I would focus heavily on resilience and UX:
1. **Validation Middleware**: I would implement a validation library (like `zod` or `Joi`) on all incoming requests. Currently, the backend validation is sparse.
2. **Global Error Handling**: I would add an Express error handler to catch SQLite constraint violations (such as duplicate tag numbers) and return graceful 400 Bad Request messages rather than letting the server throw a 500.
3. **Paddock Management**: I would build out the UI and API for deleting paddocks, ensuring we either cascade deletes or restrict deletions if animals are still assigned.

## What I Deliberately Left Alone
I deliberately chose not to implement paddock capacity validation when moving or creating animals. While I identified it as a design flaw in my Audit, adding it would require additional database reads to check current capacity against the limit before every `INSERT` or `UPDATE`. I left it alone to keep this pull request tightly scoped to the most critical data corruption bug and the requested feature.
