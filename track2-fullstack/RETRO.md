# Retrospective

## What I chose to do

I wanted to challenge myself by using agents throughout this assessment. I've used them here and there before, but I wanted to explore how far they can go when directed with intention on a real problem. This submission was built almost entirely through agent-driven sessions where I focused on judgment and direction rather than writing every line myself.

Beyond that, rather than patching the ten issues one by one inside the existing flat route files, I introduced a layered structure: repositories own SQL, services own business rules, controllers own HTTP formatting. The bugs I fixed are inseparable from this. Once you separate concerns, the right place to validate a pagination parameter or enforce a capacity limit becomes obvious. Patching individual functions would have left the same structural conditions that caused the bugs in the first place.

The `animal_count` fix was the most impactful change. Dropping the column and computing occupancy with a JOIN means there is no longer anything to keep in sync. That class of drift bug cannot happen again.

## Trade-offs

I kept the stack exactly as it was: Node, Express, node:sqlite, plain HTML with ES modules. I considered switching the frontend to React but the added tooling would make the submission harder to run cold and harder to review. The module structure I ended up with is clean enough for the scope of this app.

I fixed all ten audit findings instead of deferring some. That meant more time on correctness than on the weight feature itself, but the feature is more trustworthy for sitting on a solid base.

## What I left alone intentionally

No authentication, no multi-tenancy. The brief does not mention either and speculating on a design would be wasted effort.

No formal migration tooling. The current `runMigrations()` is sufficient for a schema this small. When it gets unwieldy, `ARCH_PROPOSAL.md` describes the next step.

No browser-level end-to-end tests. The integration tests cover all acceptance criteria. Playwright coverage of the weight form interaction is the obvious next step there.
