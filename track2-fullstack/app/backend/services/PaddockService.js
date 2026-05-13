/**
 * services/PaddockService.js
 *
 * Layer: Service (business logic)
 *
 * Sits between PaddockController (HTTP parsing) and PaddockRepository (SQL).
 * Owns invariants that concern the paddocks table:
 *
 *   - name must be non-empty
 *   - capacity must be a positive integer
 *   - name must be unique (returns Conflict if already taken)
 *
 * Occupancy is always computed from the animals table (via the repository's
 * LEFT JOIN query) so this service never reads or writes a stored
 * animal_count column.
 *
 * Used by: PaddockController
 * Depends on: PaddockRepository, AppError subclasses
 */

const { BadRequest, NotFound, Conflict, UnprocessableEntity } = require('../errors/AppError');

class PaddockService {
  /** @param {import('../repositories/PaddockRepository')} paddockRepo */
  constructor(paddockRepo) {
    this._repo = paddockRepo;
  }

  /** @returns {import('../repositories/PaddockRepository').Paddock[]} */
  list() {
    return this._repo.list();
  }

  /**
   * @param {number} id
   * @returns {import('../repositories/PaddockRepository').Paddock}
   */
  findById(id) {
    const paddock = this._repo.findById(id);
    if (!paddock) throw new NotFound(`Paddock ${id} not found.`);
    return paddock;
  }

  /**
   * Creates a new paddock after validating name and capacity.
   * @param {unknown} name
   * @param {unknown} capacity
   * @returns {import('../repositories/PaddockRepository').Paddock}
   */
  create(name, capacity) {
    if (!name || typeof name !== 'string' || !name.trim()) {
      throw new BadRequest('name is required and must be a non-empty string.');
    }
    const cap = Number(capacity);
    if (!Number.isInteger(cap) || cap < 1) {
      throw new UnprocessableEntity('capacity must be a positive integer.');
    }
    if (this._repo.findByName(name.trim())) {
      throw new Conflict(`A paddock named "${name.trim()}" already exists.`);
    }
    return this._repo.insert(name.trim(), cap);
  }
}

module.exports = PaddockService;
