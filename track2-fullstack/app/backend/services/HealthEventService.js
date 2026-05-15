/**
 * services/HealthEventService.js
 *
 * Layer: Service (business logic)
 *
 * Sits between HealthEventController (HTTP parsing) and
 * HealthEventRepository (SQL). Owns invariants for health events:
 *
 *   - The parent animal must exist (404 if not)
 *   - event_type and date are required (400 if missing)
 *
 * Used by: HealthEventController
 * Depends on: HealthEventRepository, AnimalRepository, AppError subclasses
 */

const { BadRequest, NotFound } = require('../errors/AppError');

class HealthEventService {
  /**
   * @param {import('../repositories/HealthEventRepository')} healthEventRepo
   * @param {import('../repositories/AnimalRepository')} animalRepo
   */
  constructor(healthEventRepo, animalRepo) {
    this._events = healthEventRepo;
    this._animals = animalRepo;
  }

  /**
   * @param {number} animalId
   * @returns {import('../repositories/HealthEventRepository').HealthEvent[]}
   */
  listForAnimal(animalId) {
    if (!this._animals.findById(animalId)) {
      throw new NotFound(`Animal ${animalId} not found.`);
    }
    return this._events.listForAnimal(animalId);
  }

  /**
   * @param {number} animalId
   * @param {object} fields
   * @returns {import('../repositories/HealthEventRepository').HealthEvent}
   */
  create(animalId, { event_type, notes, date, vet_name }) {
    if (!this._animals.findById(animalId)) {
      throw new NotFound(`Animal ${animalId} not found.`);
    }
    if (!event_type || !date) {
      throw new BadRequest('event_type and date are required.');
    }
    return this._events.insert(
      animalId, event_type, notes ?? null, date, vet_name ?? null
    );
  }
}

module.exports = HealthEventService;
