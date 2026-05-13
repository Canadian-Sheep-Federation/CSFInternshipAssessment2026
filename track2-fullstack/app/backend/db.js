/**
 * db.js
 *
 * Layer: Infrastructure
 *
 * Opens the SQLite database connection, enforces WAL mode and foreign keys,
 * and defines the schema. A lightweight runMigrations() handles schema
 * evolution without a full migration framework.
 *
 * Architecture note: this module exports a single shared DatabaseSync
 * instance. All repositories receive it via constructor injection so tests
 * can supply a temporary in-memory or temp-file database without touching
 * the module-level instance.
 *
 * Migration history:
 *   v0 -> v1: Remove stored paddocks.animal_count. Occupancy is now derived
 *             at query time via a LEFT JOIN in PaddockRepository so it is
 *             always accurate. The stored column was the root cause of all
 *             paddock count drift bugs.
 */

const { DatabaseSync } = require('node:sqlite');
const path = require('path');

const dbPath = process.env.FARMTRACKER_DB_PATH || path.join(__dirname, 'farmtracker.db');
const db = new DatabaseSync(dbPath);

db.exec('PRAGMA journal_mode = WAL');
db.exec('PRAGMA foreign_keys = ON');

function initDb() {
  db.exec(`
    CREATE TABLE IF NOT EXISTS paddocks (
      id       INTEGER PRIMARY KEY AUTOINCREMENT,
      name     TEXT    NOT NULL UNIQUE,
      capacity INTEGER NOT NULL
    );

    CREATE TABLE IF NOT EXISTS animals (
      id            INTEGER PRIMARY KEY AUTOINCREMENT,
      name          TEXT    NOT NULL,
      tag_number    TEXT    NOT NULL UNIQUE,
      breed         TEXT,
      date_of_birth TEXT,
      paddock_id    INTEGER REFERENCES paddocks(id)
    );

    CREATE TABLE IF NOT EXISTS health_events (
      id         INTEGER PRIMARY KEY AUTOINCREMENT,
      animal_id  INTEGER NOT NULL REFERENCES animals(id) ON DELETE CASCADE,
      event_type TEXT    NOT NULL,
      notes      TEXT,
      date       TEXT    NOT NULL,
      vet_name   TEXT
    );

    CREATE TABLE IF NOT EXISTS weights (
      id         INTEGER PRIMARY KEY AUTOINCREMENT,
      animal_id  INTEGER NOT NULL REFERENCES animals(id) ON DELETE CASCADE,
      weight_kg  REAL    NOT NULL CHECK(weight_kg > 0),
      date       TEXT    NOT NULL,
      notes      TEXT
    );
  `);

  runMigrations();
}

/**
 * Applies idempotent schema migrations. Each migration checks whether it is
 * needed before running so it is safe to call on every startup.
 */
function runMigrations() {
  // v0 -> v1: drop the stored animal_count column from paddocks if it still
  // exists. SQLite does not support DROP COLUMN on older versions, so we use
  // the table-rebuild approach only when the column is actually present.
  const columns = db.prepare("PRAGMA table_info(paddocks)").all();
  const hasAnimalCount = columns.some(c => c.name === 'animal_count');

  if (hasAnimalCount) {
    // Rebuild paddocks without the animal_count column. Foreign keys are
    // disabled temporarily because SQLite's table rebuild would otherwise
    // fail on the existing animals.paddock_id references during the rename.
    db.exec('PRAGMA foreign_keys = OFF');
    db.exec(`
      BEGIN;
      CREATE TABLE paddocks_new (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        name     TEXT    NOT NULL UNIQUE,
        capacity INTEGER NOT NULL
      );
      INSERT INTO paddocks_new (id, name, capacity)
        SELECT id, name, capacity FROM paddocks;
      DROP TABLE paddocks;
      ALTER TABLE paddocks_new RENAME TO paddocks;
      COMMIT;
    `);
    db.exec('PRAGMA foreign_keys = ON');
  }
}

module.exports = { db, initDb };
