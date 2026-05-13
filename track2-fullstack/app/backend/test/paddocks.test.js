/**
 * test/paddocks.test.js
 *
 * Integration tests for the /api/paddocks endpoints.
 *
 * Tests run against a real SQLite database in a temporary directory so they
 * exercise the full stack (routes -> controller -> service -> repository ->
 * SQLite) without touching the development database.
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

before(async () => {
  seedTestData(db);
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

test('GET /api/paddocks returns an array with live occupancy', async () => {
  const { status, body } = await get(baseUrl, '/paddocks');
  assert.equal(status, 200);
  assert.ok(Array.isArray(body));
  // Both seeded paddocks should appear
  assert.ok(body.length >= 2);
  // Each paddock should carry a computed animal_count
  for (const p of body) {
    assert.ok('animal_count' in p, 'paddock should have animal_count');
    assert.ok(typeof p.animal_count === 'number');
  }
});

test('GET /api/paddocks occupancy reflects actual animals', async () => {
  const { body: paddocks } = await get(baseUrl, '/paddocks');
  const north = paddocks.find(p => p.name === 'North Paddock');
  assert.ok(north, 'North Paddock should exist');
  // seedTestData puts one animal in North Paddock
  assert.equal(north.animal_count, 1);
});

test('POST /api/paddocks creates a paddock and returns 201', async () => {
  const { status, body } = await post(baseUrl, '/paddocks', { name: 'West Field', capacity: 20 });
  assert.equal(status, 201);
  assert.equal(body.name, 'West Field');
  assert.equal(body.capacity, 20);
  assert.ok(body.id);
});

test('POST /api/paddocks returns 409 for duplicate name', async () => {
  await post(baseUrl, '/paddocks', { name: 'Duplicate Pen', capacity: 5 });
  const { status, body } = await post(baseUrl, '/paddocks', { name: 'Duplicate Pen', capacity: 10 });
  assert.equal(status, 409);
  assert.ok(body.error);
});

test('POST /api/paddocks returns 422 for non-positive capacity', async () => {
  const { status, body } = await post(baseUrl, '/paddocks', { name: 'Bad Pen', capacity: 0 });
  assert.equal(status, 422);
  assert.ok(body.error);
});

test('POST /api/paddocks returns 422 for negative capacity', async () => {
  const { status } = await post(baseUrl, '/paddocks', { name: 'Negative Pen', capacity: -5 });
  assert.equal(status, 422);
});

test('POST /api/paddocks returns 400 for missing name', async () => {
  const { status } = await post(baseUrl, '/paddocks', { capacity: 10 });
  assert.equal(status, 400);
});

test('GET /api/paddocks/:id returns a single paddock', async () => {
  const { body: paddocks } = await get(baseUrl, '/paddocks');
  const id = paddocks[0].id;
  const { status, body } = await get(baseUrl, `/paddocks/${id}`);
  assert.equal(status, 200);
  assert.equal(body.id, id);
});

test('GET /api/paddocks/:id returns 404 for unknown id', async () => {
  const { status } = await get(baseUrl, '/paddocks/999999');
  assert.equal(status, 404);
});
