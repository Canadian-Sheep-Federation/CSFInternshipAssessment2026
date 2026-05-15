# FarmTracker

A livestock record management application for tracking animals, paddock assignments, health events, and weight history.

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

## Running Tests

The test suite starts its own server and a temporary SQLite database — it does not touch your local `farmtracker.db`:

```bash
cd app/backend
npm test
```

## Project Structure

```
app/
├── backend/
│   ├── server.js          # Express app entry point
│   ├── db.js              # Database connection and schema
│   ├── routes/
│   │   ├── animals.js     # Animal, health-event, and weight endpoints
│   │   └── paddocks.js    # Paddock endpoints
│   ├── test/
│   │   └── api.test.js    # Integration tests
│   ├── seed.js            # Seed script (run once after install)
│   └── package.json
└── frontend/
    ├── index.html         # Paddocks overview
    ├── animals.html       # Animal list with pagination
    ├── animal-detail.html # Animal detail, health events, and weight history
    ├── app.js             # Shared fetch utilities
    └── styles.css
```

## API Reference

| Method | Path | Description |
|--------|------|-------------|
| GET | /api/paddocks | List all paddocks |
| POST | /api/paddocks | Create a paddock |
| GET | /api/paddocks/:id | Get a paddock |
| GET | /api/animals | List animals (`page`, `limit` query params) |
| POST | /api/animals | Create an animal |
| GET | /api/animals/:id | Get an animal |
| PUT | /api/animals/:id | Update an animal |
| DELETE | /api/animals/:id | Delete an animal |
| GET | /api/animals/:id/health-events | List health events |
| POST | /api/animals/:id/health-events | Log a health event |
| GET | /api/animals/:id/weights | List weight history (date descending) |
| POST | /api/animals/:id/weights | Log a weight measurement |

### Weight measurement body

```json
{
  "weight_kg": 45.2,
  "date": "2024-11-15",
  "notes": "Post-shearing weigh-in"
}
```

`weight_kg` must be a positive number. Returns 422 if missing or non-positive, 404 if the animal does not exist.
