# FarmTracker

A livestock record management application for tracking animals, paddock assignments, health events, and weight measurements.

## Requirements

- Node.js 22.5+ (uses built-in `node:sqlite`)

## Setup

```bash
cd app/backend
npm install
node seed.js
npm start
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

## Running tests

The test suite starts its own server and temporary SQLite database:

```bash
cd app/backend
npm test
```

## Architecture

Requests flow through four layers:

```
Request -> routes/ -> controllers/ -> services/ -> repositories/ -> SQLite
                                         |
                               throws AppError subclass
                                         |
                             errorHandler middleware -> JSON response
```

Routes wire Express to controllers and wrap each handler with `asyncHandler` so thrown errors reach the central error handler automatically.

Controllers parse HTTP requests (query params, body, route params) and format responses. No business logic lives here.

Services own all business invariants: field validation, uniqueness checks, capacity enforcement, and cross-table constraints. They throw typed `AppError` subclasses that the error handler maps to HTTP status codes.

Repositories own all SQL. They receive the database connection via constructor injection so tests can supply an isolated temporary database without touching the module-level instance.

## Project structure

```
app/
├── backend/
│   ├── server.js                   # Express entry point and middleware wiring
│   ├── db.js                       # SQLite connection, schema, migrations
│   ├── errors/
│   │   └── AppError.js             # Typed error hierarchy (400/404/409/422)
│   ├── middleware/
│   │   ├── asyncHandler.js         # Wraps async handlers for error forwarding
│   │   └── errorHandler.js         # Central error-to-HTTP-response mapping
│   ├── repositories/
│   │   ├── PaddockRepository.js    # Paddock SQL; computes occupancy via JOIN
│   │   ├── AnimalRepository.js     # Animal SQL; single-query list with latest event
│   │   ├── HealthEventRepository.js
│   │   └── WeightRepository.js
│   ├── services/
│   │   ├── PaddockService.js       # Name uniqueness, capacity validation
│   │   ├── AnimalService.js        # Tag uniqueness, paddock assignment, pagination
│   │   ├── HealthEventService.js
│   │   └── WeightService.js        # Weight and date validation
│   ├── controllers/
│   │   ├── PaddockController.js
│   │   ├── AnimalController.js
│   │   ├── HealthEventController.js
│   │   └── WeightController.js
│   ├── routes/
│   │   ├── paddocks.js
│   │   └── animals.js              # Also mounts health-events and weights sub-routes
│   ├── test/
│   │   ├── helpers.js              # Shared temp-db setup and typed fetch wrappers
│   │   ├── paddocks.test.js
│   │   ├── animals.test.js
│   │   ├── health-events.test.js
│   │   └── weights.test.js
│   ├── seed.js
│   └── package.json
└── frontend/
    ├── index.html                  # Paddocks overview
    ├── animals.html                # Animal list with pagination
    ├── animal-detail.html          # Animal detail, health events, weight history
    ├── styles.css
    └── js/
        ├── api.js                  # Fetch wrapper; throws ApiError on non-2xx
        ├── dom.js                  # Safe DOM helpers (el, td, tr, renderError)
        ├── types.js                # JSDoc type definitions
        └── pages/
            ├── paddocks.js
            ├── animals.js
            └── animal-detail.js
```

## API reference

| Method | Path | Description |
|--------|------|-------------|
| GET    | /api/paddocks | List paddocks with live occupancy |
| POST   | /api/paddocks | Create a paddock |
| GET    | /api/paddocks/:id | Get a paddock |
| GET    | /api/animals | List animals (`page`, `limit` query params; zero-indexed) |
| POST   | /api/animals | Create an animal |
| GET    | /api/animals/:id | Get an animal |
| PUT    | /api/animals/:id | Update an animal |
| DELETE | /api/animals/:id | Delete an animal |
| GET    | /api/animals/:id/health-events | List health events (date desc) |
| POST   | /api/animals/:id/health-events | Log a health event |
| GET    | /api/animals/:id/weights | List weight records (date desc) |
| POST   | /api/animals/:id/weights | Log a weight measurement |

### POST /api/animals/:id/weights

Request body:

```json
{
  "weight_kg": 62.5,
  "date": "2024-11-15",
  "notes": "Post-shearing weigh-in"
}
```

- `weight_kg`: required, positive number (422 if missing or non-positive)
- `date`: required, YYYY-MM-DD calendar date (422 if invalid or non-existent date)
- `notes`: optional string
- Returns 201 with the created record
- Returns 404 if the animal does not exist

## Error responses

All errors return JSON with an `error` field:

```json
{ "error": "Human-readable message." }
```

| Status | Meaning |
|--------|---------|
| 400 | Missing required field |
| 404 | Resource not found |
| 409 | Unique constraint conflict (duplicate name or tag) |
| 422 | Semantically invalid input (non-positive capacity, full paddock, bad date) |
| 500 | Unexpected server error |
