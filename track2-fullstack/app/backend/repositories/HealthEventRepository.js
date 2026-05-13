/**
 * repositories/HealthEventRepository.js
 *
 * Layer: Repository (data access)
 *
 * Owns all SQL that touches the health_events table. Results are always
 * ordered by date descending, then by id descending so that events on the
 * same date are consistently ordered.
 *
 * Used by: HealthEventService
 *
 * @typedef {{ id: number, animal_id: number, event_type: string,
 *             notes: string|null, date: string, vet_name: string|null }} HealthEvent
 */

class HealthEventRepository {
  /** @param {import('node:sqlite').DatabaseSync} db */
  constructor(db) {
    this._db = db;

    this._stmtListForAnimal = db.prepare(
      'SELECT * FROM health_events WHERE animal_id = ? ORDER BY date DESC, id DESC'
    );

    this._stmtInsert = db.prepare(
      'INSERT INTO health_events (animal_id, event_type, notes, date, vet_name) VALUES (?, ?, ?, ?, ?)'
    );

    this._stmtFindById = db.prepare(
      'SELECT * FROM health_events WHERE id = ?'
    );
  }

  /**
   * @param {number} animalId
   * @returns {HealthEvent[]}
   */
  listForAnimal(animalId) {
    return this._stmtListForAnimal.all(animalId);
  }

  /**
   * @param {number} animalId
   * @param {string} eventType
   * @param {string|null} notes
   * @param {string} date
   * @param {string|null} vetName
   * @returns {HealthEvent}
   */
  insert(animalId, eventType, notes, date, vetName) {
    const result = this._stmtInsert.run(animalId, eventType, notes, date, vetName);
    return this._stmtFindById.get(result.lastInsertRowid);
  }
}

module.exports = HealthEventRepository;
