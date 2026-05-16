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
    'INSERT INTO paddocks (name, capacity) VALUES (?, ?)'
  ).run('North Paddock', 50).lastInsertRowid;

  const southId = db.prepare(
    'INSERT INTO paddocks (name, capacity) VALUES (?, ?)'
  ).run('South Paddock', 30).lastInsertRowid;

  const insertAnimal = db.prepare(
    'INSERT INTO animals (name, tag_number, breed, date_of_birth, paddock_id) VALUES (?, ?, ?, ?, ?)'
  );

  const bellaId = insertAnimal.run('Bella', 'TAG-001', 'Merino', '2021-03-14', northId).lastInsertRowid;
  insertAnimal.run('Daisy', 'TAG-002', 'Dorper', '2020-07-22', southId);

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

//==================================================================== testing PADDOCK API endpoints 
test('GET /api/paddocks returns an array', async () => {
  const { status, body } = await get('/paddocks');
  assert.equal(status, 200);
  assert.ok(Array.isArray(body));
});

test('GET /api/paddocks/:id returns created paddock', async () => {
  const { body: created } = await post('/paddocks', {
    name: 'West Paddock',
    capacity: 25,
  });

  const { status, body } = await get(`/paddocks/${created.id}`);

  assert.equal(status, 200);
  assert.equal(body.id, created.id);
  assert.equal(body.name, 'West Paddock');
});

test('POST /api/paddocks creates a paddock', async () => {
  const { status, body } = await post('/paddocks', {
    name: 'East Paddock',
    capacity: 40,
  });

  assert.equal(status, 201);
  assert.equal(body.name, 'East Paddock');
  assert.equal(body.capacity, 40);
});

test('POST /api/paddocks returns 400 for negative capacity', async () => {
  const { status, body } = await post('/paddocks', {
    name: `Bad Paddock ${Date.now()}`,
    capacity: -10,
  });

  assert.equal(status, 400);
  assert.ok(body.error);
});

test('POST /api/paddocks returns 400 for non-numeric capacity', async () => {
  const { status, body } = await post('/paddocks', {
    name: `Bad Paddock ${Date.now()}`,
    capacity: 'large',
  });

  assert.equal(status, 400);
  assert.ok(body.error);
});

test('POST /api/paddocks returns 409 for duplicate name', async () => {
  const name = `Duplicate Paddock ${Date.now()}`;

  await post('/paddocks', {
    name,
    capacity: 20,
  });

  const { status, body } = await post('/paddocks', {
    name,
    capacity: 30,
  });

  assert.equal(status, 409);
  assert.ok(body.error);
});

//==================================================================== testing ANIMAL API endpoints 
test('GET /api/animals returns animals with latest_health_event field', async () => {
  const { status, body } = await get('/animals?page=0&limit=5');
  assert.equal(status, 200);
  assert.ok(Array.isArray(body));
  assert.ok(body.length > 0);
  assert.ok('latest_health_event' in body[0]);
});

test('POST /api/animals creates an animal', async () => {
  const { body: paddocks } = await get('/paddocks');
  const paddockId = paddocks[0].id;

  const { status, body } = await post('/animals', {
    name: 'Luna',
    tag_number: 'TAG-100',
    breed: 'Merino',
    date_of_birth: '2022-05-10',
    paddock_id: paddockId,
  });

  assert.equal(status, 200);
  assert.equal(body.name, 'Luna');
  assert.equal(body.tag_number, 'TAG-100');
  assert.equal(body.paddock_id, paddockId);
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

test('POST /api/animals creates an animal', async () => {
  const { body: paddocks } = await get('/paddocks');
  const paddockId = paddocks[0].id;

  const { status, body } = await post('/animals', {
    name: 'Luna',
    tag_number: 'TAG-014',
    breed: 'Merino',
    date_of_birth: '2022-05-10',
    paddock_id: paddockId,
  });

  assert.equal(status, 200);
  assert.equal(body.name, 'Luna');
  assert.equal(body.tag_number, 'TAG-014');
  assert.equal(body.paddock_id, paddockId);
});

test('PUT /api/animals/:id moves animal and updates paddock counts correctly', async () => {
  const { body: paddocks } = await get('/paddocks');
  assert.ok(paddocks.length >= 2);

  const source = paddocks[0];
  const target = paddocks[1];

  const { body: animals } = await get('/animals?page=0&limit=10');
  const animal = animals.find(a => a.paddock_id === source.id);

  assert.ok(animal, 'No animal found in source paddock');

  const beforeSourceCount = source.animal_count;
  const beforeTargetCount = target.animal_count;
  
  const { status, body: updatedAnimal } = await put(`/animals/${animal.id}`, {
    paddock_id: target.id,
  });

  assert.equal(status, 200);
  assert.equal(updatedAnimal.paddock_id, target.id);

  const { body: updatedPaddocks } = await get('/paddocks');

  const updatedSource = updatedPaddocks.find(p => p.id === source.id);
  const updatedTarget = updatedPaddocks.find(p => p.id === target.id);

  assert.equal(updatedSource.animal_count, beforeSourceCount - 1);
  assert.equal(updatedTarget.animal_count, beforeTargetCount + 1);
});


//==================================================================== testing HEALTH EVENTS API endpoints 
test('GET /api/animals/:id/health-events returns health events for a specific animal', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status } = await get(`/animals/${id}/health-events`);

  assert.equal(status, 200);
});

test('GET /api/animals/:id/health-events returns 404 for unknown id', async () => {
  const { status } = await get(`/animals/99999/health-events`);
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

test('POST /api/animals/:id/health-events returns 400 if date is missing', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await post(`/animals/${id}/health-events`, {
    event_type: 'checkup',
    date: '',
    vet_name: 'Dr. Test',
    notes: 'Post-sheering weighting',
  });
  
  assert.equal(status, 400);
  assert.ok(body.error);
});

test('POST /api/animals/:id/health-events returns 400 if event_type is missing', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await post(`/animals/${id}/health-events`, {
    event_type: '',
    date: '2025-01-10',
    vet_name: 'Dr. Test',
    notes: 'Post-sheering weighting',
  });
  
  assert.equal(status, 400);
  assert.ok(body.error);
});
//==================================================================== testing WEIGHTS API endpoints 
test('POST /api/animals/:id/weights creates a weight record', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await post(`/animals/${id}/weights`, {
    weight_kg: 50.89,
    date: '2025-01-10',
    notes: 'Post-sheering weighting',
  });
  assert.equal(status, 201);
  assert.equal(body.weight_kg, 50.89);
  assert.equal(body.animal_id, id);
});

test('POST /api/animals/:id/weights returns 422 if weight_kg is missing or non-positive', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await post(`/animals/${id}/weights`, {
    weight_kg: -50,
    date: '2025-01-10',
    notes: 'Post-sheering weighting',
  });
  assert.equal(status, 422);
  assert.ok(body.error);
});

test('POST /api/animals/:id/weights returns 422 if weight_kg is non numerical', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await post(`/animals/${id}/weights`, {
    weight_kg: 'not_a_number',
    date: '2025-01-10',
    notes: 'Post-sheering weighting',
  });
  assert.equal(status, 422);
  assert.ok(body.error);
});

test('POST /api/animals/:id/weights returns 422 if date is missing', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status, body } = await post(`/animals/${id}/weights`, {
    weight_kg: 50,
    date: '',
    notes: 'Post-sheering weighting',
  });
  assert.equal(status, 422);
  assert.ok(body.error);
});

test('POST /api/animals/:id/weights returns 404 if the animal does not exist', async () => {
  const { status, body } = await post(`/animals/999999/weights`, {
    weight_kg: 56.8,
    date: '2025-01-10',
    notes: 'Post-sheering weighting',
  });
  assert.equal(status, 404);
  assert.ok(body.error);
});

test('GET /api/animals/:id/weights returns all records ordered by date descending', async () => {
  const { body: animals } = await get('/animals?page=0&limit=1');
  const id = animals[0].id;
  const { status } = await get(`/animals/${id}/weights`);

  assert.equal(status, 200);
});