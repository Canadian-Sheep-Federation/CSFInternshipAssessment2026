/**
 * test/weights.test.js
 *
 * Integration tests for the /api/animals/:id/weights endpoints.
 *
 * Covers all acceptance criteria from TODO.md:
 *   - POST creates a record and returns 201
 *   - POST returns 422 if weight_kg is missing or non-positive
 *   - POST returns 404 if the animal does not exist
 *   - POST returns 422 for invalid or non-calendar dates
 *   - GET returns all records ordered by date descending
 *   - GET returns [] for an animal with no weights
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

// --- Happy path ---

test('POST /api/animals/:id/weights creates a record and returns 201', async () => {
  const { status, body } = await post(baseUrl, `/animals/${ids.bellaId}/weights`, {
    weight_kg: 62.5,
    date: '2024-11-01',
    notes: 'Post-shearing weigh-in',
  });
  assert.equal(status, 201);
  assert.equal(body.weight_kg, 62.5);
  assert.equal(body.date, '2024-11-01');
  assert.equal(body.notes, 'Post-shearing weigh-in');
  assert.equal(body.animal_id, ids.bellaId);
  assert.ok(body.id);
});

test('POST /api/animals/:id/weights works without notes', async () => {
  const { status, body } = await post(baseUrl, `/animals/${ids.bellaId}/weights`, {
    weight_kg: 58.0,
    date: '2024-08-15',
  });
  assert.equal(status, 201);
  assert.equal(body.notes, null);
});

// --- Ordering ---

test('GET /api/animals/:id/weights returns records ordered by date descending', async () => {
  // Bella already has two weights from above; add a third with an older date
  await post(baseUrl, `/animals/${ids.bellaId}/weights`, {
    weight_kg: 55.0, date: '2024-01-10',
  });

  const { status, body } = await get(baseUrl, `/animals/${ids.bellaId}/weights`);
  assert.equal(status, 200);
  assert.ok(Array.isArray(body));
  assert.ok(body.length >= 3);
  for (let i = 0; i < body.length - 1; i++) {
    assert.ok(body[i].date >= body[i + 1].date, 'records should be newest first');
  }
});

test('GET /api/animals/:id/weights returns empty array when no weights exist', async () => {
  // Daisy has no weights in the seed data
  const { status, body } = await get(baseUrl, `/animals/${ids.daisyId}/weights`);
  assert.equal(status, 200);
  assert.deepEqual(body, []);
});

// --- Validation: 404 ---

test('POST /api/animals/:id/weights returns 404 for unknown animal', async () => {
  const { status, body } = await post(baseUrl, '/animals/999999/weights', {
    weight_kg: 50.0, date: '2024-06-01',
  });
  assert.equal(status, 404);
  assert.ok(body.error);
});

test('GET /api/animals/:id/weights returns 404 for unknown animal', async () => {
  const { status } = await get(baseUrl, '/animals/999999/weights');
  assert.equal(status, 404);
});

// --- Validation: 422 ---

test('POST /api/animals/:id/weights returns 422 when weight_kg is missing', async () => {
  const { status, body } = await post(baseUrl, `/animals/${ids.bellaId}/weights`, {
    date: '2024-06-01',
  });
  assert.equal(status, 422);
  assert.ok(body.error);
});

test('POST /api/animals/:id/weights returns 422 for zero weight_kg', async () => {
  const { status } = await post(baseUrl, `/animals/${ids.bellaId}/weights`, {
    weight_kg: 0, date: '2024-06-01',
  });
  assert.equal(status, 422);
});

test('POST /api/animals/:id/weights returns 422 for negative weight_kg', async () => {
  const { status } = await post(baseUrl, `/animals/${ids.bellaId}/weights`, {
    weight_kg: -10, date: '2024-06-01',
  });
  assert.equal(status, 422);
});

test('POST /api/animals/:id/weights returns 422 for non-numeric weight_kg', async () => {
  const { status } = await post(baseUrl, `/animals/${ids.bellaId}/weights`, {
    weight_kg: 'heavy', date: '2024-06-01',
  });
  assert.equal(status, 422);
});

// --- Validation: date ---

test('POST /api/animals/:id/weights returns 422 for non-ISO date', async () => {
  const { status } = await post(baseUrl, `/animals/${ids.bellaId}/weights`, {
    weight_kg: 60.0, date: '15/11/2024',
  });
  assert.equal(status, 422);
});

test('POST /api/animals/:id/weights returns 422 for invalid calendar date', async () => {
  const { status } = await post(baseUrl, `/animals/${ids.bellaId}/weights`, {
    weight_kg: 60.0, date: '2024-02-31',
  });
  assert.equal(status, 422);
});

test('POST /api/animals/:id/weights returns 400 when date is missing', async () => {
  const { status } = await post(baseUrl, `/animals/${ids.bellaId}/weights`, {
    weight_kg: 60.0,
  });
  assert.equal(status, 400);
});
