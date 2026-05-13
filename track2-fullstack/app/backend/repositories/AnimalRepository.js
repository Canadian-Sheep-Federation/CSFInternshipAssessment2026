/**
 * repositories/AnimalRepository.js
 *
 * Layer: Repository (data access)
 *
 * Owns all SQL that touches the animals table. The paginated list query
 * joins the latest health event per animal in a single statement so the
 * route never triggers N+1 queries.
 *
 * Pagination uses OFFSET = page * limit (zero-indexed pages) so that page 0
 * returns rows 1..limit, page 1 returns rows limit+1..2*limit, and so on.
 *
 * Used by: AnimalService
 *
 * @typedef {{
 *   id: number, name: string, tag_number: string, breed: string|null,
 *   date_of_birth: string|null, paddock_id: number|null,
 *   paddock_name: string|null
 * }} Animal
 *
 * @typedef {{ id: number, animal_id: number, event_type: string,
 *             notes: string|null, date: string, vet_name: string|null }} HealthEvent
 */

class AnimalRepository {
  /** @param {import('node:sqlite').DatabaseSync} db */
  constructor(db) {
    this._db = db;

    // Single-query list: joins paddock name and latest health event per animal.
    // The subquery selects the most recent event row per animal_id by ranking
    // on date DESC, id DESC, so ties in date resolve deterministically.
    this._stmtList = db.prepare(`
      SELECT a.id, a.name, a.tag_number, a.breed, a.date_of_birth,
             a.paddock_id, p.name AS paddock_name,
             he.id     AS he_id,
             he.event_type, he.notes AS he_notes,
             he.date   AS he_date, he.vet_name
      FROM   animals a
      LEFT JOIN paddocks p ON p.id = a.paddock_id
      LEFT JOIN (
        SELECT h.*
        FROM   health_events h
        INNER JOIN (
          SELECT animal_id, MAX(date || printf('%010d', id)) AS rank_key
          FROM   health_events
          GROUP BY animal_id
        ) latest ON latest.animal_id = h.animal_id
                 AND (h.date || printf('%010d', h.id)) = latest.rank_key
      ) he ON he.animal_id = a.id
      ORDER BY a.id
      LIMIT ? OFFSET ?
    `);

    this._stmtFindById = db.prepare(`
      SELECT a.*, p.name AS paddock_name
      FROM   animals a
      LEFT JOIN paddocks p ON p.id = a.paddock_id
      WHERE  a.id = ?
    `);

    this._stmtFindByTag = db.prepare(
      'SELECT id FROM animals WHERE tag_number = ?'
    );

    this._stmtInsert = db.prepare(
      'INSERT INTO animals (name, tag_number, breed, date_of_birth, paddock_id) VALUES (?, ?, ?, ?, ?)'
    );

    this._stmtUpdate = db.prepare(`
      UPDATE animals
      SET name = ?, tag_number = ?, breed = ?, date_of_birth = ?, paddock_id = ?
      WHERE id = ?
    `);

    this._stmtDelete = db.prepare('DELETE FROM animals WHERE id = ?');
  }

  /**
   * Returns a page of animals with their latest health event inlined.
   * @param {number} page  Zero-indexed page number.
   * @param {number} limit Maximum rows per page.
   * @returns {object[]}
   */
  list(page, limit) {
    const rows = this._stmtList.all(limit, page * limit);
    return rows.map(row => {
      const latestHealthEvent = row.he_id
        ? { id: row.he_id, animal_id: row.id, event_type: row.event_type,
            notes: row.he_notes, date: row.he_date, vet_name: row.vet_name }
        : null;
      return {
        id: row.id, name: row.name, tag_number: row.tag_number,
        breed: row.breed, date_of_birth: row.date_of_birth,
        paddock_id: row.paddock_id, paddock_name: row.paddock_name,
        latest_health_event: latestHealthEvent,
      };
    });
  }

  /**
   * @param {number} id
   * @returns {Animal | undefined}
   */
  findById(id) {
    return this._stmtFindById.get(id);
  }

  /**
   * @param {string} tagNumber
   * @returns {{ id: number } | undefined}
   */
  findByTag(tagNumber) {
    return this._stmtFindByTag.get(tagNumber);
  }

  /**
   * @param {string} name
   * @param {string} tagNumber
   * @param {string|null} breed
   * @param {string|null} dateOfBirth
   * @param {number|null} paddockId
   * @returns {Animal}
   */
  insert(name, tagNumber, breed, dateOfBirth, paddockId) {
    const result = this._stmtInsert.run(name, tagNumber, breed, dateOfBirth, paddockId);
    return this.findById(result.lastInsertRowid);
  }

  /**
   * @param {number} id
   * @param {string} name
   * @param {string} tagNumber
   * @param {string|null} breed
   * @param {string|null} dateOfBirth
   * @param {number|null} paddockId
   * @returns {Animal}
   */
  update(id, name, tagNumber, breed, dateOfBirth, paddockId) {
    this._stmtUpdate.run(name, tagNumber, breed, dateOfBirth, paddockId, id);
    return this.findById(id);
  }

  /**
   * @param {number} id
   */
  delete(id) {
    this._stmtDelete.run(id);
  }
}

module.exports = AnimalRepository;
