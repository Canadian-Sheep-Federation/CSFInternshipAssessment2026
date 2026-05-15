/**
 * services/WeightService.js
 *
 * Layer: Service (business logic)
 *
 * Sits between WeightController (HTTP parsing) and WeightRepository (SQL).
 * Owns invariants for weight records:
 *
 *   - The parent animal must exist (404 if not)
 *   - weight_kg must be a finite, strictly positive number (422 if not)
 *   - date must be a real YYYY-MM-DD calendar date (422 if not), not just a
 *     string that matches the pattern. February 31 must be rejected so that
 *     descending date ordering remains meaningful
 *   - notes is optional
 *
 * Used by: WeightController
 * Depends on: WeightRepository, AnimalRepository, AppError subclasses
 */

const { BadRequest, NotFound, UnprocessableEntity } = require('../errors/AppError');

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

/**
 * Returns true only when the string is a real YYYY-MM-DD calendar date.
 * @param {string} value
 * @returns {boolean}
 */
function isValidISODate(value) {
  if (!ISO_DATE.test(value)) return false;
  const d = new Date(value + 'T00:00:00Z');
  return !isNaN(d.getTime()) && d.toISOString().startsWith(value);
}

class WeightService {
  /**
   * @param {import('../repositories/WeightRepository')} weightRepo
   * @param {import('../repositories/AnimalRepository')} animalRepo
   */
  constructor(weightRepo, animalRepo) {
    this._weights = weightRepo;
    this._animals = animalRepo;
  }

  /**
   * @param {number} animalId
   * @returns {import('../repositories/WeightRepository').WeightRecord[]}
   */
  listForAnimal(animalId) {
    if (!this._animals.findById(animalId)) {
      throw new NotFound(`Animal ${animalId} not found.`);
    }
    return this._weights.listForAnimal(animalId);
  }

  /**
   * @param {number} animalId
   * @param {object} fields
   * @returns {import('../repositories/WeightRepository').WeightRecord}
   */
  create(animalId, { weight_kg, date, notes }) {
    if (!this._animals.findById(animalId)) {
      throw new NotFound(`Animal ${animalId} not found.`);
    }
    if (weight_kg === undefined || weight_kg === null) {
      throw new UnprocessableEntity('weight_kg is required.');
    }
    const w = Number(weight_kg);
    if (!Number.isFinite(w) || w <= 0) {
      throw new UnprocessableEntity('weight_kg must be a positive number.');
    }
    if (!date) {
      throw new BadRequest('date is required.');
    }
    if (!isValidISODate(date)) {
      throw new UnprocessableEntity('date must be a valid YYYY-MM-DD calendar date.');
    }
    return this._weights.insert(animalId, w, date, notes ?? null);
  }
}

module.exports = WeightService;
