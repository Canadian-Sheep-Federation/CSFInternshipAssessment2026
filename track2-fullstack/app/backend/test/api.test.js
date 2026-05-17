const { after, before, test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), 'farmtracker-test-'));
process.env.FARMTRACKER_DB_PATH = path.join(tempDir, 'farmtracker.db');

const app = require('../server');
const { db } = require('../db');

let server;
let baseUrl;

before(async () => {
  seedTestData();
  server = await new Promise(resolve => {
    const instance = app.listen(0, '127.0.0.1', () => resolve(instance));
  });
  baseUrl = `http://127.0.0.1:${server.address().port}/api`;
});

after(async () => {
  if (server) {
    await new Promise(resolve => server.close(resolve));
  }
  db.close();
  fs.rmSync(tempDir, { recursive: true, force: true });
});

function seedTestData() {
  db.exec('DELETE FROM health_events; DELETE FROM animals; DELETE FROM paddocks;');

  const northId = db.prepare(
    'INSERT INTO paddocks (name, capacity, animal_count) VALUES (?, ?, 0)'
  ).run('North Paddock', 50).lastInsertRowid;

  const southId = db.prepare(
    'INSERT INTO paddocks (name, capacity, animal_count) VALUES (?, ?, 0)'
  ).run('South Paddock', 30).lastInsertRowid;

  const insertAnimal = db.prepare(
    'INSERT INTO animals (name, tag_number, breed, date_of_birth, paddock_id) VALUES (?, ?, ?, ?, ?)'
  );

  const bellaId = insertAnimal.run('Bella', 'TAG-001', 'Merino', '2021-03-14', northId).lastInsertRowid;
  insertAnimal.run('Daisy', 'TAG-002', 'Dorper', '2020-07-22', southId);

  db.prepare('UPDATE paddocks SET animal_count = animal_count + 1 WHERE id = ?').run(northId);
  db.prepare('UPDATE paddocks SET animal_count = animal_count + 1 WHERE id = ?').run(southId);

  db.prepare(
    'INSERT INTO health_events (animal_id, event_type, notes, date, vet_name) VALUES (?, ?, ?, ?, ?)'
  ).run(bellaId, 'vaccination', 'Routine vaccination', '2024-01-15', 'Dr. Walsh');
}

async function get(path) {
  const res = await fetch(baseUrl + path);
  return { status: res.status, body: await res.json() };
}

async function post(path, body) {
  const res = await fetch(baseUrl + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  return { status: res.status, body: await res.json() };
}

test('GET /api/paddocks returns an array', async () => {
  const { status, body } = await get('/paddocks');
  assert.equal(status, 200);
  assert.ok(Array.isArray(body));
});

test('GET /api/animals returns animals with latest_health_event field', async () => {
  const { status, body } = await get('/animals?page=0&limit=5');
  assert.equal(status, 200);
  assert.ok(Array.isArray(body));
  assert.ok(body.length > 0);
  assert.ok('latest_health_event' in body[0]);
});

test('GET /api/animals/:id returns a single animal', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await get(`/animals/${id}`);
  assert.equal(status, 200);
  assert.equal(body.id, id);
});

test('GET /api/animals/:id returns 404 for unknown id', async () => {
  const { status } = await get('/animals/999999');
  assert.equal(status, 404);
});

test('POST /api/animals/:id/health-events creates an event', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await post(`/animals/${id}/health-events`, {
    event_type: 'checkup',
    date: '2025-01-10',
    vet_name: 'Dr. Test',
  });
  assert.equal(status, 201);
  assert.equal(body.event_type, 'checkup');
  assert.equal(body.animal_id, id);
});

async function put(path, body) {
  const res = await fetch(baseUrl + path, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  return { status: res.status, body: await res.json() };
}

test('PUT /api/animals/:id updates animal fields', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await put(`/animals/${id}`, { name: 'Updated Name' });
  assert.equal(status, 200);
  assert.equal(body.id, id);
  assert.equal(body.name, 'Updated Name');
});

test('PUT /api/animals/:id returns 404 for unknown id', async () => {
  const { status } = await put('/animals/999999', { name: 'Ghost' });
  assert.equal(status, 404);
});

test('PUT /api/animals/:id moving paddock updates both paddock counts', async () => {
  // Get both paddocks
  const { body: paddocks } = await get('/paddocks');
  const north = paddocks.find(p => p.name === 'North Paddock');
  const south = paddocks.find(p => p.name === 'South Paddock');

  // Get Bella (she starts in North Paddock)
  const { body: animals } = await get('/animals?page=0&limit=5');
  const bella = animals.find(a => a.tag_number === 'TAG-001');

  const northCountBefore = north.animal_count;
  const southCountBefore = south.animal_count;

  // Move Bella from North to South
  await put(`/animals/${bella.id}`, { paddock_id: south.id });

  const { body: updatedPaddocks } = await get('/paddocks');
  const northAfter = updatedPaddocks.find(p => p.name === 'North Paddock');
  const southAfter = updatedPaddocks.find(p => p.name === 'South Paddock');

  assert.equal(northAfter.animal_count, northCountBefore - 1, 'old paddock should be decremented');
  assert.equal(southAfter.animal_count, southCountBefore + 1, 'new paddock should be incremented');
});

test('GET /api/animals returns paddock_name instead of raw paddock_id', async () => {
  const { status, body } = await get('/animals?page=0&limit=5');
  assert.equal(status, 200);
  const bella = body.find(a => a.tag_number === 'TAG-001');
  assert.ok(bella, 'Bella should be in the response');
  assert.ok('paddock_name' in bella, 'paddock_name field should be present');
  assert.equal(bella.paddock_name, 'South Paddock', 'paddock_name should match the current paddock name (moved in previous test)');
});

async function del(path) {
  const res = await fetch(baseUrl + path, { method: 'DELETE' });
  return { status: res.status, body: await res.json() };
}

test('POST /api/paddocks returns 400 for missing name or capacity', async () => {
  const { status, body } = await post('/paddocks', { name: 'New Paddock' });
  assert.equal(status, 400);
  assert.equal(body.error, 'name and capacity are required');
});

test('GET /api/paddocks/:id returns 404 for unknown id', async () => {
  const { status } = await get('/paddocks/999999');
  assert.equal(status, 404);
});

test('POST /api/animals returns 400 for missing name or tag_number', async () => {
  const { status, body } = await post('/animals', { name: 'Bob' });
  assert.equal(status, 400);
  assert.equal(body.error, 'name and tag_number are required');
});

test('DELETE /api/animals/:id returns 404 for unknown id', async () => {
  const { status, body } = await del('/animals/999999');
  assert.equal(status, 404);
  assert.equal(body.error, 'Animal not found');
});

test('GET /api/animals/:id/health-events returns 404 for unknown id', async () => {
  const { status } = await get('/animals/999999/health-events');
  assert.equal(status, 404);
});

test('POST /api/animals/:id/health-events returns 404 for unknown id', async () => {
  const { status } = await post('/animals/999999/health-events', { event_type: 'checkup', date: '2024-01-01' });
  assert.equal(status, 404);
});

test('POST /api/animals/:id/health-events returns 400 for missing event_type or date', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await post(`/animals/${id}/health-events`, { event_type: 'checkup' });
  assert.equal(status, 400);
  assert.equal(body.error, 'event_type and date are required');
});

test('GET /api/animals/by-tag/:tag_number returns an animal', async () => {
  const { status, body } = await get('/animals/by-tag/TAG-001');
  assert.equal(status, 200);
  assert.equal(body.tag_number, 'TAG-001');
  assert.ok('paddock_name' in body);
});

test('GET /api/animals/by-tag/:tag_number returns 404 for unknown tag', async () => {
  const { status } = await get('/animals/by-tag/UNKNOWN-999');
  assert.equal(status, 404);
});

test('POST /api/animals returns 400 for invalid tag_number format', async () => {
  const { status, body } = await post('/animals', { name: 'Bob', tag_number: 'BAD TAG!' });
  assert.equal(status, 400);
  assert.equal(body.error, 'Invalid tag_number format');
});

test('PUT /api/animals/:id returns 400 for invalid tag_number format', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await put(`/animals/${id}`, { tag_number: 'BAD TAG!' });
  assert.equal(status, 400);
  assert.equal(body.error, 'Invalid tag_number format');
});

test('POST /api/animals returns 400 for invalid date_of_birth format', async () => {
  const { status, body } = await post('/animals', { name: 'Bob', tag_number: 'TAG-BOB', date_of_birth: '01-01-2024' });
  assert.equal(status, 400);
  assert.equal(body.error, 'Invalid date_of_birth format (YYYY-MM-DD expected)');
});

test('PUT /api/animals/:id returns 400 for invalid date_of_birth format', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await put(`/animals/${id}`, { date_of_birth: '01-01-2024' });
  assert.equal(status, 400);
  assert.equal(body.error, 'Invalid date_of_birth format (YYYY-MM-DD expected)');
});

test('POST /api/animals/:id/health-events returns 400 for invalid date format', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await post(`/animals/${id}/health-events`, { event_type: 'checkup', date: '01-01-2024' });
  assert.equal(status, 400);
  assert.equal(body.error, 'Invalid date format (YYYY-MM-DD expected)');
});

test('DELETE /api/animals/:id deletes the animal and updates paddock count', async () => {
  // First, create a new animal in South Paddock to delete
  const { body: paddocks } = await get('/paddocks');
  const south = paddocks.find(p => p.name === 'South Paddock');
  const southCountBefore = south.animal_count;

  const { status: postStatus, body: newAnimal } = await post('/animals', {
    name: 'To Be Deleted',
    tag_number: 'TAG-DEL',
    paddock_id: south.id
  });
  assert.equal(postStatus, 201);

  // Now delete it
  const { status: delStatus } = await del(`/animals/${newAnimal.id}`);
  assert.equal(delStatus, 200);

  // Verify it's gone
  const { status: getStatus } = await get(`/animals/${newAnimal.id}`);
  assert.equal(getStatus, 404);

  // Verify paddock count went back down (incremented by POST, decremented by DELETE, should equal southCountBefore)
  const { body: updatedPaddocks } = await get('/paddocks');
  const southAfter = updatedPaddocks.find(p => p.name === 'South Paddock');
  assert.equal(southAfter.animal_count, southCountBefore, 'paddock count should be decremented after deletion');
});

test('POST /api/paddocks returns 400 for negative capacity', async () => {
  const { status, body } = await post('/paddocks', { name: 'Negative Paddock', capacity: -5 });
  assert.equal(status, 400);
  assert.equal(body.error, 'capacity must be a non-negative number');
});

test('POST /api/paddocks allows capacity of 0', async () => {
  const { status, body } = await post('/paddocks', { name: 'Zero Paddock', capacity: 0 });
  assert.equal(status, 201);
  assert.equal(body.name, 'Zero Paddock');
  assert.equal(body.capacity, 0);
});

test('POST /api/animals/:id/weights creates a weight record', async () => {
  const { body: animals } = await get('/animals');
  const animal = animals[0];
  const { status, body } = await post(`/animals/${animal.id}/weights`, {
    weight_kg: 50.5,
    date: '2024-11-15',
    notes: 'Healthy'
  });
  assert.equal(status, 201);
  assert.equal(body.weight_kg, 50.5);
  assert.equal(body.date, '2024-11-15');
});

test('POST /api/animals/:id/weights returns 422 for missing or invalid weight', async () => {
  const { body: animals } = await get('/animals');
  const animal = animals[0];
  
  let res = await post(`/animals/${animal.id}/weights`, { date: '2024-11-15' });
  assert.equal(res.status, 422);
  
  res = await post(`/animals/${animal.id}/weights`, { weight_kg: -5, date: '2024-11-15' });
  assert.equal(res.status, 422);

  res = await post(`/animals/${animal.id}/weights`, { weight_kg: 0, date: '2024-11-15' });
  assert.equal(res.status, 422);
});

test('POST /api/animals/:id/weights returns 404 for unknown animal', async () => {
  const { status } = await post('/animals/99999/weights', {
    weight_kg: 50,
    date: '2024-11-15'
  });
  assert.equal(status, 404);
});

test('GET /api/animals/:id/weights returns weights ordered by date descending', async () => {
  const { body: animals } = await get('/animals');
  const animal = animals[0];
  
  // Insert a couple of weights out of order chronologically
  await post(`/animals/${animal.id}/weights`, { weight_kg: 40, date: '2024-01-01' });
  await post(`/animals/${animal.id}/weights`, { weight_kg: 50, date: '2024-12-01' });
  await post(`/animals/${animal.id}/weights`, { weight_kg: 45, date: '2024-06-01' });

  const { status, body } = await get(`/animals/${animal.id}/weights`);
  assert.equal(status, 200);
  assert.equal(Array.isArray(body), true);
  
  // Find the weights we just inserted to check ordering
  const w1 = body.find(w => w.date === '2024-12-01');
  const w2 = body.find(w => w.date === '2024-06-01');
  const w3 = body.find(w => w.date === '2024-01-01');
  
  assert.ok(w1);
  assert.ok(w2);
  assert.ok(w3);
  
  // Check index order to verify DESC sorting
  assert.ok(body.indexOf(w1) < body.indexOf(w2));
  assert.ok(body.indexOf(w2) < body.indexOf(w3));
});

test('GET /api/animals/:id/weights returns 404 for unknown animal', async () => {
  const { status } = await get('/animals/99999/weights');
  assert.equal(status, 404);
});
