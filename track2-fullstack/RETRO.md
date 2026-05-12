# Retrospective

## Trade-offs Made

**`animal_count` — proposal vs. implementation.** The cleanest fix for the denormalised counter is to replace it with a database view (see `ARCH_PROPOSAL.md`). I chose to write a proposal rather than implement it because the change requires a schema migration on existing databases, touches multiple files, and carries some risk of breaking the seed script or existing tests in subtle ways. Given the time budget, documenting the approach precisely enough for another developer to execute felt more valuable than a rushed migration.

**XSS mitigation via string escaping.** I added a small inline `esc()` helper to each HTML file rather than introducing a dependency (e.g. DOMPurify). For a tiny app with no user-supplied HTML content this is sufficient, but in a richer editor context a proper sanitisation library would be the right call.

**Threshold-based weight validation.** `weight_kg` is validated as a positive number at the API boundary. I did not add a realistic upper bound (e.g. `weight_kg <= 2000`) because the brief did not specify one and the right limit depends on the species being tracked.

## What I Would Do Differently With More Time

Implement the `animal_count` architectural fix rather than just proposing it, including a proper migration script and integration tests that verify count consistency across create/update/delete operations. I would also add paddock-name resolution to the frontend so users see "North Paddock" instead of a raw ID.

## Deliberately Left Alone

The frontend shows `paddock_id` (an integer) instead of the paddock name. This is a UX issue that requires either a backend join or an extra API call per animal on the frontend. It is not a correctness or security problem, and fixing it was out of scope given the priority of the correctness bugs and the weight feature.
