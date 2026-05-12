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

async function put(path, body) {
  const res = await fetch(baseUrl + path, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  return { status: res.status, body: await res.json() };
}

async function deleteREST(path, body) {
  const res = await fetch(baseUrl + path, {
    method: 'DELETE',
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

test('GET /api/paddocks/:id returns a single paddock', async () => {
  const id = 2;
  const { status, body } = await get(`/paddocks/${id}`);
  assert.equal(status, 200);
  assert.equal(body.id, id);
});

test('GET /api/paddocks/:id for an invalid ID returns 404', async () => {
  const id = 9999999;
  const { status, body } = await get(`/paddocks/${id}`);
  assert.equal(status, 404);
  
});

test('POST /api/paddocks creates a paddock', async () => {
  const name = "Hospital Pen";
  const capacity = 50;
  const { status, body } = await post('/paddocks', {
    name: name,
    capacity: capacity,
  });
  assert.equal(status, 201);
});

test('GET /api/animals returns animals with latest_health_event field', async () => {
  const { status, body } = await get('/animals?page=0&limit=5');
  assert.equal(status, 200);
  assert.ok(Array.isArray(body));
  assert.ok(body.length > 0);
  assert.ok('latest_health_event' in body[0]);
});

test('POST /animals creates an animal', async () => {
  const { status, body } = await post('/animals', {
    name: "Shania",
    tag_number: "TAG-007",
    breed: "Marimo",
    date_of_birth: '2022-09-07',
    paddock_id: 1,
  });
  assert.equal(status, 200);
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

test('PUT /api/animals/:id updates an animal', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1')
  const id = animals[0].id;
  const { status, body } = await put(`/animals/${id}`, {
    name: "Twain",
    tag_number: "TAG-001",
    breed: "Merino",
    date_of_birth: '2022-09-07',
    paddock_id: 1,
  });
  assert.equal(status, 200);
  assert.equal(body.id, id);
});

test('PUT /api/animals/:id does not update an animal for an invalid id', async () => {
  const { status, body } = await put(`/animals/99999`, {
    name: "Twain",
    tag_number: "TAG-001",
    breed: "Merino",
    date_of_birth: '2022-09-07',
    paddock_id: 1,
  });
  assert.equal(status, 404);
});

test('DELETE /api/animals/{id} deletes an animal', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await deleteREST(`/animals/${id}`);
  assert.equal(status, 200);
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

test('POST /api/animals/:id/weights creates a weight record', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await post(`/animals/${id}/weights`, {
    weight_kg: 45.2,
    date: "2024-11-15",
    notes: "Post-shearing weigh-in",
  });
  assert.equal(status, 201);
});

test('GET /api/animals/:id/weights returns an array', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await get(`/animals/${id}/weights`);
  assert.equal(status, 200);
  assert.ok(Array.isArray(body));
});

test('POST /api/animals/:id/weights returns 422 for a negative weight', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await post(`/animals/${id}/weights`, {
    weight_kg: -45.2,
    date: "2024-11-16",
    notes: "Post-shearing weigh-in",
  });
  assert.equal(status, 422);
});

test('POST /api/animals/:id/weights returns 422 for a missing weight', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await post(`/animals/${id}/weights`, {
    date: "2024-11-16",
    notes: "Post-shearing weigh-in",
  });
  assert.equal(status, 422);
});

test('POST /api/animals/:id/weights returns 404 if the animal does not exist', async () => {
  const { status, body } = await post(`/animals/99999/weights`, {
    weight_kg: 45.2,
    date: "2024-11-16",
    notes: "Post-shearing weigh-in",
  });
  assert.equal(status, 404);
});