/**
 * errors/AppError.js
 *
 * Layer: Error definitions (shared across all layers)
 *
 * Defines the application error hierarchy. Every intentional failure in a
 * service or repository should throw one of these instead of a plain Error.
 * The errorHandler middleware maps each subclass to its HTTP status code so
 * controllers never have to catch and translate errors themselves.
 *
 * Hierarchy:
 *   AppError
 *     BadRequest          400  malformed input (missing required field, wrong type)
 *     NotFound            404  requested resource does not exist
 *     Conflict            409  unique constraint violation (duplicate name/tag)
 *     UnprocessableEntity 422  syntactically valid but semantically wrong
 *                              (e.g. negative weight, capacity exceeded)
 */

class AppError extends Error {
  /** @param {string} message @param {number} status */
  constructor(message, status) {
    super(message);
    this.name = this.constructor.name;
    this.status = status;
  }
}

class BadRequest extends AppError {
  /** @param {string} message */
  constructor(message) { super(message, 400); }
}

class NotFound extends AppError {
  /** @param {string} message */
  constructor(message) { super(message, 404); }
}

class Conflict extends AppError {
  /** @param {string} message */
  constructor(message) { super(message, 409); }
}

class UnprocessableEntity extends AppError {
  /** @param {string} message */
  constructor(message) { super(message, 422); }
}

module.exports = { AppError, BadRequest, NotFound, Conflict, UnprocessableEntity };
