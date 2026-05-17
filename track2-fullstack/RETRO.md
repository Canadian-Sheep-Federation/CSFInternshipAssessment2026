# Retrospective

## Trade-offs Made
The most significant trade-off was handling the XSS vulnerability (Audit Item 12). Instead of migrating the frontend to a framework (like React or Vue) or adding a templating engine (like Handlebars) to handle data binding safely, I implemented a global, manual `esc()` HTML-escaping utility in `app.js`. This traded long-term maintainability for speed and simplicity, keeping the project dependency-free and avoiding the introduction of a complex build step.

Similarly, we retained the synchronous `node:sqlite` implementation. While using an ORM (like Prisma) or an async driver would have been more robust, sticking with the raw SQLite implementation allowed us to rapidly build the Weight Tracking feature without over-engineering the assessment.

Finally, we kept the `animal_count` field on the `paddocks` table as a denormalized counter rather than converting it to a dynamic `COUNT(*)` query. While a counter provides faster read performance, it inherently trades off data integrity, as it requires manual increment/decrement logic during every animal movement (which was the root cause of Audit Item #2). A normalized approach would guarantee consistency at the cost of slightly slower reads.

## What I Would Do Differently With More Time
1. **Migrate to React**: If I had more time, I would switch the frontend from vanilla HTML/JS to React. This would fundamentally deal with the XSS issue (as React handles escaping by default), allow us to use states to easily manage things like disabling buttons during async requests, enable us to create reusable components to make the frontend much more DRY, and drastically increase scalability for future features.
2. **Implement the API Split**: I would execute the `ARCH_PROPOSAL.md` plan to decouple the raw SQL data access from the Express HTTP route handlers, drastically improving the testability of the backend.
3. **Add Security Authentication**: Currently, anyone can `POST` to the API. I would implement a JWT or session-based authentication system.
4. **Frontend Testing**: While the backend has excellent test coverage, the frontend relies entirely on manual verification. I would add a UI testing suite (e.g., Playwright or Cypress).
5. **Complete Missing CRUD Operations**: If I had more time, I would implement the UI for creating/updating paddocks and deleting health events. Due to time constraints, I deliberately prioritized critical bugs (like XSS) and the requested Weight Tracking feature over these interfaces. However, I *did* prioritize building the UI for adding animals. While not strictly essential for building the Weight Tracking feature itself, the ability to add animals is the absolute baseline expectation for an application that claims to be a "livestock record management tool." Without it, the core identity of the app is missing.

## Deliberately Left Alone
I deliberately left the raw `innerHTML` string interpolations (now wrapped in `esc()`) and vanilla CSS alone rather than rewriting the frontend. The project's core brief emphasized fixing critical bugs, closing security holes, and implementing the `TODO.md` feature. Completely overhauling the frontend stack to use modern frameworks would have been out-of-scope and risked introducing massive regressions in an otherwise functional lightweight application.
