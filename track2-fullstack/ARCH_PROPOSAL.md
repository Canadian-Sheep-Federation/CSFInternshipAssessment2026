# Architecture Proposal

## Biggest issue

The biggest issue right now is that the route handlers do too much. For example, the animal routes handle request validation, database queries, response formatting, and some business rules all in the same file. That is okay for a small project, but it gets harder to change safely as more features get added.

## Proposed direction

I would gradually separate the backend into three layers:

- Routes/controllers: handle Express requests and responses.
- Services: handle app rules, validation, and feature logic.
- Data access: handle SQL queries and database details.

For example, the animal weight routes could become:

- `routes/animals.js` keeps `GET /:id/weights` and `POST /:id/weights`, but only reads input and sends responses.
- `services/weights.js` checks that the animal exists, validates `weight_kg`, and decides what status should happen.
- `data/weights.js` contains SQL like inserting a weight row and listing weights by animal.
- `data/animals.js` contains shared queries like finding an animal by id.

That would make the route files smaller and make the logic easier to test without always going through HTTP.

## How to do it safely

I would not refactor everything at once. I would start with one feature, probably weight tracking, because it is small and new. After that works and tests still pass, I would move health events in the same style. Then I would do the main animal and paddock routes.

Each step should keep the API behavior the same and include tests before moving to the next piece. That way the project gets cleaner without turning the refactor into a big risky rewrite.
