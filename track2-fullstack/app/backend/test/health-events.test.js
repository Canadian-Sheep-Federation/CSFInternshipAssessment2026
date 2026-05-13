/**
 * test/health-events.test.js
 *
 * Integration tests for the /api/animals/:id/health-events endpoints.
 *
 * Covers: list (returns array ordered by date desc), create (201, required
 * fields, unknown animal 404).
 */

const { after, before, test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');

const { setupTempDb, seedTestData, get, post } = require('./helpers');

const tempDir = setupTempDb();

const app = require('../server');
const { db } = require('../db');

let server;
let baseUrl;
let ids;

before(async () => {
  ids = seedTestData(db);
  server = await new Promise(resolve => {
    const instance = app.listen(0, '127.0.0.1', () => resolve(instance));
  });
  baseUrl = `http://127.0.0.1:${server.address().port}/api`;
});

after(async () => {
  if (server) await new Promise(resolve => server.close(resolve));
  db.close();
  fs.rmSync(tempDir, { recursive: true, force: true });
});

test('GET /api/animals/:id/health-events returns events ordered by date desc', async () => {
  // Add a second event to Bella so ordering is testable
  await post(baseUrl, `/animals/${ids.bellaId}/health-events`, {
    event_type: 'checkup', date: '2024-06-01', vet_name: 'Dr. Test',
  });

  const { status, body } = await get(baseUrl, `/animals/${ids.bellaId}/health-events`);
  assert.equal(status, 200);
  assert.ok(Array.isArray(body));
  assert.ok(body.length >= 2);
  // Dates should be descending
  for (let i = 0; i < body.length - 1; i++) {
    assert.ok(body[i].date >= body[i + 1].date, 'events should be newest first');
  }
});

test('GET /api/animals/:id/health-events returns 404 for unknown animal', async () => {
  const { status } = await get(baseUrl, '/animals/999999/health-events');
  assert.equal(status, 404);
});

test('POST /api/animals/:id/health-events creates an event and returns 201', async () => {
  const { status, body } = await post(baseUrl, `/animals/${ids.bellaId}/health-events`, {
    event_type: 'vaccination',
    date: '2025-03-10',
    vet_name: 'Dr. Walsh',
    notes: 'Annual booster',
  });
  assert.equal(status, 201);
  assert.equal(body.event_type, 'vaccination');
  assert.equal(body.animal_id, ids.bellaId);
});

test('POST /api/animals/:id/health-events returns 400 when event_type is missing', async () => {
  const { status } = await post(baseUrl, `/animals/${ids.bellaId}/health-events`, {
    date: '2025-01-01',
  });
  assert.equal(status, 400);
});

test('POST /api/animals/:id/health-events returns 400 when date is missing', async () => {
  const { status } = await post(baseUrl, `/animals/${ids.bellaId}/health-events`, {
    event_type: 'checkup',
  });
  assert.equal(status, 400);
});

test('POST /api/animals/:id/health-events returns 404 for unknown animal', async () => {
  const { status } = await post(baseUrl, '/animals/999999/health-events', {
    event_type: 'checkup', date: '2025-01-01',
  });
  assert.equal(status, 404);
});
