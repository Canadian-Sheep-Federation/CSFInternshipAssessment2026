/**
 * services/AnimalService.js
 *
 * Layer: Service (business logic)
 *
 * Sits between AnimalController (HTTP parsing) and AnimalRepository (SQL).
 * Owns invariants that span more than one table:
 *
 *   - name and tag_number are required on create
 *   - tag_number must be unique across the entire herd (returns Conflict)
 *   - paddock_id, when provided, must reference an existing paddock (NotFound)
 *   - assigning an animal to a paddock must not exceed its capacity (UnprocessableEntity)
 *   - pagination inputs must be non-negative integers within sensible bounds
 *
 * Paddock occupancy is read via PaddockRepository so it reflects the live
 * animal count rather than a potentially stale stored column.
 *
 * Used by: AnimalController
 * Depends on: AnimalRepository, PaddockRepository, AppError subclasses
 */

const { BadRequest, NotFound, Conflict, UnprocessableEntity } = require('../errors/AppError');

const MAX_LIMIT = 100;

class AnimalService {
  /**
   * @param {import('../repositories/AnimalRepository')} animalRepo
   * @param {import('../repositories/PaddockRepository')} paddockRepo
   */
  constructor(animalRepo, paddockRepo) {
    this._animals = animalRepo;
    this._paddocks = paddockRepo;
  }

  /**
   * Returns a validated, paginated list of animals with latest health events.
   * @param {unknown} rawPage
   * @param {unknown} rawLimit
   */
  list(rawPage, rawLimit) {
    const page = parseInt(rawPage, 10);
    const limit = parseInt(rawLimit, 10);

    if (!Number.isFinite(page) || page < 0) {
      throw new BadRequest('page must be a non-negative integer.');
    }
    if (!Number.isFinite(limit) || limit < 1 || limit > MAX_LIMIT) {
      throw new BadRequest(`limit must be an integer between 1 and ${MAX_LIMIT}.`);
    }

    return this._animals.list(page, limit);
  }

  /**
   * @param {number} id
   * @returns {import('../repositories/AnimalRepository').Animal}
   */
  findById(id) {
    const animal = this._animals.findById(id);
    if (!animal) throw new NotFound(`Animal ${id} not found.`);
    return animal;
  }

  /**
   * Creates an animal after validating all inputs and paddock constraints.
   * @param {object} fields
   * @returns {import('../repositories/AnimalRepository').Animal}
   */
  create({ name, tag_number, breed, date_of_birth, paddock_id }) {
    if (!name || !tag_number) {
      throw new BadRequest('name and tag_number are required.');
    }
    if (this._animals.findByTag(tag_number)) {
      throw new Conflict(`Tag number "${tag_number}" is already assigned to another animal.`);
    }
    const resolvedPaddockId = paddock_id != null ? Number(paddock_id) : null;
    if (resolvedPaddockId !== null) {
      this._assertPaddockCapacity(resolvedPaddockId, null);
    }
    return this._animals.insert(
      name, tag_number, breed ?? null, date_of_birth ?? null, resolvedPaddockId
    );
  }

  /**
   * Updates an animal. When paddock_id changes the new paddock's capacity is
   * checked. tag_number uniqueness is enforced against all other animals.
   * @param {number} id
   * @param {object} fields
   * @returns {import('../repositories/AnimalRepository').Animal}
   */
  update(id, { name, tag_number, breed, date_of_birth, paddock_id }) {
    const existing = this._animals.findById(id);
    if (!existing) throw new NotFound(`Animal ${id} not found.`);

    const updates = {
      name:          name          ?? existing.name,
      tag_number:    tag_number    ?? existing.tag_number,
      breed:         breed         ?? existing.breed,
      date_of_birth: date_of_birth ?? existing.date_of_birth,
      paddock_id:    'paddock_id' in arguments[1]
                       ? (paddock_id != null ? Number(paddock_id) : null)
                       : existing.paddock_id,
    };

    if (updates.tag_number !== existing.tag_number) {
      const clash = this._animals.findByTag(updates.tag_number);
      if (clash && clash.id !== id) {
        throw new Conflict(`Tag number "${updates.tag_number}" is already assigned to another animal.`);
      }
    }

    if (updates.paddock_id !== existing.paddock_id && updates.paddock_id !== null) {
      this._assertPaddockCapacity(updates.paddock_id, id);
    }

    return this._animals.update(
      id, updates.name, updates.tag_number, updates.breed,
      updates.date_of_birth, updates.paddock_id
    );
  }

  /**
   * @param {number} id
   */
  delete(id) {
    const animal = this._animals.findById(id);
    if (!animal) throw new NotFound(`Animal ${id} not found.`);
    this._animals.delete(id);
  }

  /**
   * Throws UnprocessableEntity if the paddock is full or NotFound if it does
   * not exist. When excludeAnimalId is provided the check pretends that animal
   * is not in the paddock (needed for moves where the animal is already counted).
   * @param {number} paddockId
   * @param {number|null} excludeAnimalId
   */
  _assertPaddockCapacity(paddockId, excludeAnimalId) {
    const paddock = this._paddocks.findById(paddockId);
    if (!paddock) throw new NotFound(`Paddock ${paddockId} not found.`);

    // When the animal is being moved, it is still counted in animal_count of
    // the old paddock but we are checking the new paddock, so no adjustment
    // is needed. If the animal's current paddock_id is already the target
    // paddock, the count would include it and we'd false-reject; exclude it.
    const currentAnimal = excludeAnimalId ? this._animals.findById(excludeAnimalId) : null;
    const adjustment = (currentAnimal && currentAnimal.paddock_id === paddockId) ? -1 : 0;

    if (paddock.animal_count + adjustment >= paddock.capacity) {
      throw new UnprocessableEntity(
        `Paddock "${paddock.name}" is at capacity (${paddock.capacity}).`
      );
    }
  }
}

module.exports = AnimalService;
