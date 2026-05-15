/**
 * repositories/PaddockRepository.js
 *
 * Layer: Repository (data access)
 *
 * Owns all SQL that touches the paddocks table. Returns plain row objects;
 * no business logic lives here. Occupancy (animal_count) is always computed
 * from the animals table via a LEFT JOIN rather than read from a stored column,
 * so it is always accurate regardless of how animals are created or moved.
 *
 * Used by: PaddockService
 *
 * @typedef {{ id: number, name: string, capacity: number, animal_count: number }} Paddock
 */

class PaddockRepository {
  /** @param {import('node:sqlite').DatabaseSync} db */
  constructor(db) {
    this._db = db;

    this._stmtListWithOccupancy = db.prepare(`
      SELECT p.id, p.name, p.capacity,
             COUNT(a.id) AS animal_count
      FROM   paddocks p
      LEFT JOIN animals a ON a.paddock_id = p.id
      GROUP BY p.id
      ORDER BY p.name
    `);

    this._stmtFindById = db.prepare(`
      SELECT p.id, p.name, p.capacity,
             COUNT(a.id) AS animal_count
      FROM   paddocks p
      LEFT JOIN animals a ON a.paddock_id = p.id
      WHERE  p.id = ?
      GROUP BY p.id
    `);

    this._stmtInsert = db.prepare(
      'INSERT INTO paddocks (name, capacity) VALUES (?, ?)'
    );

    this._stmtFindByName = db.prepare(
      'SELECT id FROM paddocks WHERE name = ?'
    );
  }

  /** @returns {Paddock[]} */
  list() {
    return this._stmtListWithOccupancy.all();
  }

  /**
   * @param {number} id
   * @returns {Paddock | undefined}
   */
  findById(id) {
    return this._stmtFindById.get(id);
  }

  /**
   * @param {string} name
   * @returns {{ id: number } | undefined}
   */
  findByName(name) {
    return this._stmtFindByName.get(name);
  }

  /**
   * @param {string} name
   * @param {number} capacity
   * @returns {Paddock}
   */
  insert(name, capacity) {
    const result = this._stmtInsert.run(name, capacity);
    return this.findById(result.lastInsertRowid);
  }
}

module.exports = PaddockRepository;
