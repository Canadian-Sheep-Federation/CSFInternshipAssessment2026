/**
 * test/helpers.js
 *
 * Shared test infrastructure for FarmTracker integration tests.
 *
 * Each test file sets FARMTRACKER_DB_PATH to a unique temporary file before
 * requiring server.js and db.js, so every test suite gets an isolated
 * database. This module provides:
 *
 *   - seedTestData(db): inserts a minimal, predictable dataset
 *   - get(baseUrl, path) / post(baseUrl, path, body): typed fetch wrappers
 *     that return { status, body } objects for easy assertion
 *
 * Temporary directories are cleaned up in each test file's `after` hook.
 */

const fs   = require('node:fs');
const os   = require('node:os');
const path = require('node:path');

/**
 * Creates a fresh temporary directory for a test database and sets the
 * FARMTRACKER_DB_PATH environment variable. Must be called before requiring
 * server.js or db.js in the same process.
 * @returns {string} tempDir path for cleanup in `after`
 */
function setupTempDb() {
  const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), 'farmtracker-test-'));
  process.env.FARMTRACKER_DB_PATH = path.join(tempDir, 'farmtracker.db');
  return tempDir;
}

/**
 * Inserts a minimal, predictable dataset. Always wipes all tables first so
 * the function is idempotent.
 *
 * Returns the inserted IDs so tests can reference known animals.
 * @param {import('node:sqlite').DatabaseSync} db
 */
function seedTestData(db) {
  db.exec('DELETE FROM weights; DELETE FROM health_events; DELETE FROM animals; DELETE FROM paddocks;');

  const northId = db.prepare(
    'INSERT INTO paddocks (name, capacity) VALUES (?, ?)'
  ).run('North Paddock', 50).lastInsertRowid;

  const southId = db.prepare(
    'INSERT INTO paddocks (name, capacity) VALUES (?, ?)'
  ).run('South Paddock', 2).lastInsertRowid;

  const insertAnimal = db.prepare(
    'INSERT INTO animals (name, tag_number, breed, date_of_birth, paddock_id) VALUES (?, ?, ?, ?, ?)'
  );

  const bellaId = insertAnimal.run('Bella', 'TAG-001', 'Merino', '2021-03-14', northId).lastInsertRowid;
  const daisyId = insertAnimal.run('Daisy', 'TAG-002', 'Dorper', '2020-07-22', southId).lastInsertRowid;

  db.prepare(
    'INSERT INTO health_events (animal_id, event_type, notes, date, vet_name) VALUES (?, ?, ?, ?, ?)'
  ).run(bellaId, 'vaccination', 'Routine vaccination', '2024-01-15', 'Dr. Walsh');

  return { northId, southId, bellaId, daisyId };
}

/**
 * @param {string} baseUrl
 * @param {string} path
 * @returns {Promise<{ status: number, body: unknown }>}
 */
async function get(baseUrl, path) {
  const res = await fetch(baseUrl + path);
  return { status: res.status, body: await res.json() };
}

/**
 * @param {string} baseUrl
 * @param {string} path
 * @param {object} body
 * @returns {Promise<{ status: number, body: unknown }>}
 */
async function post(baseUrl, path, body) {
  const res = await fetch(baseUrl + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  return { status: res.status, body: await res.json() };
}

/**
 * @param {string} baseUrl
 * @param {string} path
 * @param {object} body
 * @returns {Promise<{ status: number, body: unknown }>}
 */
async function put(baseUrl, path, body) {
  const res = await fetch(baseUrl + path, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  return { status: res.status, body: await res.json() };
}

module.exports = { setupTempDb, seedTestData, get, post, put };
