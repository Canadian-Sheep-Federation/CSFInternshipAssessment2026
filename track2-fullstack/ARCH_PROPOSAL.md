# Architectural Proposal — Service Layer Extraction

## Problem

All business logic in FarmTracker lives directly inside Express route handlers. A handler like `PUT /animals/:id` does four things at once: parse the HTTP request, validate input, execute database transactions, and serialize the HTTP response. This makes the code hard to test in isolation (every test must spin up an HTTP server), hard to reuse (no animal logic can be called without an HTTP context), and hard to reason about as the codebase grows.

The most visible symptom is the paddock count drift bug: the transaction that decrements the source paddock and increments the destination paddock is buried inside a route handler instead of being an explicit, named operation. A service layer would have made that logic impossible to skip.

## Proposed Solution — Service Layer

Introduce a `services/` directory alongside `routes/`. Each service module owns the business logic for one entity. Route handlers become thin: they parse the request, call the service, and serialize the response.

### Directory structure after the change

```
backend/
├── db.js
├── server.js
├── routes/
│   ├── animals.js      ← HTTP only: parse → call service → respond
│   ├── paddocks.js
│   └── weights.js
└── services/
    ├── animals.js      ← all animal business logic + DB access
    ├── paddocks.js
    └── weights.js
```

### Example — `services/animals.js`

```js
const { db } = require('../db');

function listAnimals({ page = 0, limit = 10 }) {
  const rows = db.prepare(`
    SELECT a.*, p.name AS paddock_name,
      json_object('id', h.id, 'event_type', h.event_type, 'date', h.date,
                  'vet_name', h.vet_name, 'notes', h.notes) AS latest_health_event
    FROM animals a
    LEFT JOIN paddocks p ON p.id = a.paddock_id
    LEFT JOIN health_events h ON h.id = (
      SELECT id FROM health_events WHERE animal_id = a.id ORDER BY date DESC LIMIT 1
    )
    LIMIT ? OFFSET ?
  `).all(limit, page * limit);

  return rows.map(r => ({
    ...r,
    latest_health_event: r.latest_health_event ? JSON.parse(r.latest_health_event) : null,
  }));
}

function getAnimal(id) {
  const animal = db.prepare(`
    SELECT a.*, p.name AS paddock_name
    FROM animals a LEFT JOIN paddocks p ON p.id = a.paddock_id
    WHERE a.id = ?
  `).get(id);
  if (!animal) return null;
  return animal;
}

function reassignPaddock(animal, newPaddockId) {
  db.transaction(() => {
    if (animal.paddock_id) {
      db.prepare('UPDATE paddocks SET animal_count = animal_count - 1 WHERE id = ?').run(animal.paddock_id);
    }
    if (newPaddockId) {
      db.prepare('UPDATE paddocks SET animal_count = animal_count + 1 WHERE id = ?').run(newPaddockId);
    }
  })();
}

module.exports = { listAnimals, getAnimal, reassignPaddock };
```

### Example — `routes/animals.js` after the change (PUT handler)

```js
const { getAnimal, reassignPaddock } = require('../services/animals');

router.put('/:id', (req, res) => {
  const animal = getAnimal(req.params.id);
  if (!animal) return res.status(404).json({ error: 'Animal not found' });

  const updates = { /* same merge logic */ };

  if (updates.paddock_id !== animal.paddock_id) {
    reassignPaddock(animal, updates.paddock_id);
  }

  db.prepare('UPDATE animals SET ... WHERE id = ?').run(...);
  res.json(getAnimal(req.params.id));
});
```

## Benefits

**Testability** — Service functions can be unit-tested by calling them directly with a test database, no HTTP server required. The existing `node:test` suite would run faster and test more cases.

**Reusability** — `reassignPaddock` can be called from any context (a future CLI tool, a batch import script, another route) without duplicating the transaction logic.

**Clarity** — Route handlers shrink to ~10 lines. The file that contains `reassignPaddock` is the single authoritative place for "what does moving an animal mean?"

**Capacity enforcement** — The deferred capacity check can be added once to `services/animals.js` and will automatically apply to every code path that reassigns animals.

## Migration Strategy

1. Create `services/animals.js` with functions extracted from `routes/animals.js` one endpoint at a time.
2. Replace the inline logic in the route handler with the service call.
3. Run `npm test` after each extraction — no test should change.
4. Repeat for `paddocks` and `weights`.

The migration is safe to do incrementally; routes and services can coexist during the transition. No database schema changes required.

## What This Proposal Does Not Cover

- **ORM adoption** (Drizzle, Prisma): would bring type safety and migrations, but is out of scope for a codebase this size. Revisit if the schema grows beyond ~10 tables.
- **Dependency injection**: passing `db` as a parameter to service functions instead of requiring it directly would make unit testing even easier (no temp file needed). Worth considering once the service layer exists.
