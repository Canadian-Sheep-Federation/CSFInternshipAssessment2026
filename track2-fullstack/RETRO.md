# Retrospective

## Trade-offs

The biggest call was implementing the `animal_count` architectural fix rather than just writing a proposal. The change was self-contained so it made sense to just do it — but it added scope I hadn't originally planned for. If the fix had touched more of the system I would have written the proposal instead and moved on.

For the XSS fix I used `createElement` and `textContent` rather than pulling in a sanitizer library. It's a bit more code but avoids adding a new dependency to a small app, which felt like the right call here.

The transaction on animal creation ended up using manual `BEGIN`/`COMMIT`/`ROLLBACK` because the app uses Node's built-in `node:sqlite` module, which doesn't have the same transaction helper as better-sqlite3. The two APIs look similar at first glance but they're not the same — worth knowing before starting.

## What I'd Do Next

Capacity enforcement is the most obvious gap. The paddocks have a capacity field but nothing actually stops you from assigning more animals than it can hold. Adding that check to the create and update animal routes would be a quick win.

Frontend error handling is also thin — most pages fail silently if an API call errors. Adding proper feedback across the board would make the app much easier to use.

## What I Left Alone

The seed data generates health events with months 1–9 only, missing October through December. It's a minor bug in a dev-only script and doesn't affect any real functionality, so I left it alone.