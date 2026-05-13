# Code Audit

## What I found

The most serious problem is `paddocks.animal_count`. It is a stored copy of something the database already knows: how many animals have `paddock_id` pointing at a given paddock. Keeping two copies in sync is fragile, and the code already got it wrong. Moving an animal to a new paddock increments the new paddock's count but never decrements the old one. Left alone this drifts forever and makes capacity checks meaningless.

The second thing I noticed is pagination. `GET /api/animals` passes the raw page number as the SQL `OFFSET`. Page 2 with a limit of 10 skips 2 rows instead of 20. Every page after the first shows the wrong data.

A few other things stood out:

- Creating or moving an animal accepts any `paddock_id` without checking whether that paddock exists or has room. A full paddock silently gets an extra animal.
- `POST /api/animals` returns 200 instead of 201, and a duplicate tag number crashes with a 500 instead of a 409.
- The animal list runs one extra query per row to fetch the latest health event. With a large herd this adds up.
- The frontend builds table rows by interpolating API values directly into `innerHTML`. A paddock name containing `<script>` would execute in the browser.
- The paddock column in the animal list shows a raw integer ID, not a name.
- When an API call fails, every page just throws and leaves the user staring at "Loading...".

## What I fixed first

The `animal_count` column, because every other capacity-related fix would be built on unreliable data if I left it. I dropped the column and derived occupancy with a JOIN instead. Then I fixed pagination, validation, status codes, the N+1 query, and the frontend rendering in that order.

## What I left for later

Auth, multi-tenancy, and a proper database migration system. None of these are required by the brief and adding them without a real spec would be guesswork.
