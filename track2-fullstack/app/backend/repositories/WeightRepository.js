/**
 * repositories/WeightRepository.js
 *
 * Layer: Repository (data access)
 *
 * Owns all SQL that touches the weights table. Weight records are always
 * returned ordered by date descending then by id descending so that the most
 * recent measurement appears first, and entries on the same date are ordered
 * consistently.
 *
 * Used by: WeightService
 *
 * @typedef {{ id: number, animal_id: number, weight_kg: number,
 *             date: string, notes: string|null }} WeightRecord
 */

class WeightRepository {
  /** @param {import('node:sqlite').DatabaseSync} db */
  constructor(db) {
    this._db = db;

    this._stmtListForAnimal = db.prepare(
      'SELECT * FROM weights WHERE animal_id = ? ORDER BY date DESC, id DESC'
    );

    this._stmtInsert = db.prepare(
      'INSERT INTO weights (animal_id, weight_kg, date, notes) VALUES (?, ?, ?, ?)'
    );

    this._stmtFindById = db.prepare(
      'SELECT * FROM weights WHERE id = ?'
    );
  }

  /**
   * @param {number} animalId
   * @returns {WeightRecord[]}
   */
  listForAnimal(animalId) {
    return this._stmtListForAnimal.all(animalId);
  }

  /**
   * @param {number} animalId
   * @param {number} weightKg
   * @param {string} date
   * @param {string|null} notes
   * @returns {WeightRecord}
   */
  insert(animalId, weightKg, date, notes) {
    const result = this._stmtInsert.run(animalId, weightKg, date, notes);
    return this._stmtFindById.get(result.lastInsertRowid);
  }
}

module.exports = WeightRepository;
