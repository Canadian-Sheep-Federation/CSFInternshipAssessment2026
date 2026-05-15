# Code Review Audit

## Issues Identified

1. **Data Corruption Bug (`animal_count`)**: In `PUT /api/animals/:id`, when an animal is moved to a new paddock, the `animal_count` of the *new* paddock is incremented, but the `animal_count` of the *old* paddock is never decremented. This will inevitably lead to inflated animal counts and corrupted paddock data.
2. **N+1 Query Architecture Problem**: In `GET /api/animals`, the application fetches a list of animals and then iterates over them, executing a separate database query to find the `latest_health_event` for each individual animal. This N+1 query pattern will cause severe performance degradation as the database grows.
3. **Missing Business Logic Validation**: Paddock `capacity` is defined in the database schema, but there are no checks enforcing it when creating or updating animals. Users can overload paddocks beyond their capacity.
4. **Poor Error Handling**: The application lacks `try/catch` blocks for SQLite operations. A unique constraint violation (like a duplicate `tag_number`) will cause an unhandled promise rejection and return a generic 500 error instead of a helpful 400 Bad Request to the frontend.

## What I Would Fix First and Why

1. **The `animal_count` bug**: Data integrity is the most critical aspect of a record management system. Corrupted paddock counts undermine trust in the entire application, so fixing the logic in `PUT /animals/:id` is the absolute highest priority.
2. **The N+1 query problem**: I would address this immediately after the bug fix by rewriting the SQLite query to use a `LEFT JOIN` or a subquery to fetch the latest health event in a single database round-trip.

## What I Would Leave for Later

I would leave **Paddock capacity validation** and **Global Error Handling** for a later sprint. While preventing overcapacity paddocks and returning graceful API errors are important UX improvements, they don't corrupt existing data or crash the database under load like the first two issues. They can be safely deferred until the core data integrity and performance flaws are resolved.
