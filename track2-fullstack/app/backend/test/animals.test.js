/**
 * test/animals.test.js
 *
 * Integration tests for the /api/animals endpoints.
 *
 * Covers: list pagination (offset correctness, input validation), create
 * (201, duplicate tag 409, capacity enforcement 422), update (tag conflict,
 * paddock capacity), delete, and 404 for unknown animals.
 */

const { after, before, test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');

const { setupTempDb, seedTestData, get, post, put } = require('./helpers');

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

// --- List and pagination ---

test('GET /api/animals returns animals with latest_health_event', async () => {
  const { status, body } = await get(baseUrl, '/animals?page=0&limit=5');
  assert.equal(status, 200);
  assert.ok(Array.isArray(body));
  assert.ok(body.length > 0);
  assert.ok('latest_health_event' in body[0]);
});

test('GET /api/animals includes paddock_name', async () => {
  const { body } = await get(baseUrl, '/animals?page=0&limit=5');
  const withPaddock = body.find(a => a.paddock_id !== null);
  assert.ok(withPaddock, 'at least one animal should be in a paddock');
  assert.ok(withPaddock.paddock_name, 'paddock_name should be populated');
});

test('GET /api/animals pagination offset is correct', async () => {
  // Insert enough animals to span multiple pages
  for (let i = 1; i <= 5; i++) {
    db.prepare(
      'INSERT INTO animals (name, tag_number) VALUES (?, ?)'
    ).run(`Extra${i}`, `EXTRA-00${i}`);
  }

  const { body: page0 } = await get(baseUrl, '/animals?page=0&limit=2');
  const { body: page1 } = await get(baseUrl, '/animals?page=1&limit=2');

  assert.equal(page0.length, 2);
  assert.equal(page1.length, 2);
  // Pages must not overlap
  const page0Ids = page0.map(a => a.id);
  const page1Ids = page1.map(a => a.id);
  assert.ok(!page0Ids.some(id => page1Ids.includes(id)), 'pages must not overlap');
});

test('GET /api/animals returns 400 for negative page', async () => {
  const { status } = await get(baseUrl, '/animals?page=-1');
  assert.equal(status, 400);
});

test('GET /api/animals returns 400 for non-integer page', async () => {
  const { status } = await get(baseUrl, '/animals?page=abc');
  assert.equal(status, 400);
});

test('GET /api/animals returns 400 for zero limit', async () => {
  const { status } = await get(baseUrl, '/animals?limit=0');
  assert.equal(status, 400);
});

// --- Single animal ---

test('GET /api/animals/:id returns a single animal', async () => {
  const { status, body } = await get(baseUrl, `/animals/${ids.bellaId}`);
  assert.equal(status, 200);
  assert.equal(body.id, ids.bellaId);
  assert.equal(body.name, 'Bella');
});

test('GET /api/animals/:id returns 404 for unknown id', async () => {
  const { status } = await get(baseUrl, '/animals/999999');
  assert.equal(status, 404);
});

// --- Create ---

test('POST /api/animals returns 201 on success', async () => {
  const { status, body } = await post(baseUrl, '/animals', {
    name: 'Clover', tag_number: 'TAG-C01',
  });
  assert.equal(status, 201);
  assert.equal(body.name, 'Clover');
  assert.ok(body.id);
});

test('POST /api/animals returns 409 for duplicate tag', async () => {
  const { status, body } = await post(baseUrl, '/animals', {
    name: 'Clone', tag_number: 'TAG-001',
  });
  assert.equal(status, 409);
  assert.ok(body.error);
});

test('POST /api/animals returns 400 when name is missing', async () => {
  const { status } = await post(baseUrl, '/animals', { tag_number: 'TAG-X99' });
  assert.equal(status, 400);
});

test('POST /api/animals returns 404 for non-existent paddock', async () => {
  const { status } = await post(baseUrl, '/animals', {
    name: 'Ghost', tag_number: 'TAG-G01', paddock_id: 999999,
  });
  assert.equal(status, 404);
});

test('POST /api/animals returns 422 when paddock is at capacity', async () => {
  // South Paddock has capacity 2 and already contains Daisy (1 animal)
  // Add one more to fill it
  await post(baseUrl, '/animals', {
    name: 'Filler', tag_number: 'TAG-F01', paddock_id: ids.southId,
  });
  // Now it's full; adding another should fail
  const { status } = await post(baseUrl, '/animals', {
    name: 'OverFull', tag_number: 'TAG-F02', paddock_id: ids.southId,
  });
  assert.equal(status, 422);
});

// --- Update ---

test('PUT /api/animals/:id updates the animal', async () => {
  const { status, body } = await put(baseUrl, `/animals/${ids.bellaId}`, {
    name: 'Bella Updated',
  });
  assert.equal(status, 200);
  assert.equal(body.name, 'Bella Updated');
});

test('PUT /api/animals/:id returns 409 for duplicate tag', async () => {
  const { status } = await put(baseUrl, `/animals/${ids.bellaId}`, {
    tag_number: 'TAG-002',
  });
  assert.equal(status, 409);
});

test('PUT /api/animals/:id returns 404 for unknown animal', async () => {
  const { status } = await put(baseUrl, '/animals/999999', { name: 'Ghost' });
  assert.equal(status, 404);
});

// --- Delete ---

test('DELETE /api/animals/:id removes the animal', async () => {
  const { status: createStatus, body: created } = await post(baseUrl, '/animals', {
    name: 'ToDelete', tag_number: 'TAG-DEL1',
  });
  assert.equal(createStatus, 201);

  const delRes = await fetch(`${baseUrl}/animals/${created.id}`, { method: 'DELETE' });
  assert.equal(delRes.status, 200);

  const { status } = await get(baseUrl, `/animals/${created.id}`);
  assert.equal(status, 404);
});
