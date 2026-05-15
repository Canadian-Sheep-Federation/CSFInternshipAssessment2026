/**
 * middleware/errorHandler.js
 *
 * Layer: Middleware
 *
 * Central Express error-handling middleware. Registered last in server.js so
 * it catches everything forwarded via next(err) or thrown inside an
 * asyncHandler-wrapped route.
 *
 * Behaviour:
 *   - AppError subclasses (BadRequest, NotFound, Conflict, UnprocessableEntity)
 *     are mapped to their defined HTTP status code with a JSON { error } body.
 *   - SQLite UNIQUE constraint violations that were not caught by service-layer
 *     validation are mapped to 409 as a safety net.
 *   - All other errors are logged and returned as 500 Internal Server Error.
 *     The raw error message is not exposed in production to avoid leaking
 *     internal details.
 */

const { AppError } = require('../errors/AppError');

/**
 * @param {Error} err
 * @param {import('express').Request} req
 * @param {import('express').Response} res
 * @param {import('express').NextFunction} _next
 */
function errorHandler(err, req, res, _next) {
  if (err instanceof AppError) {
    return res.status(err.status).json({ error: err.message });
  }

  // SQLite UNIQUE constraint that slipped past service validation
  if (err.code === 'ERR_SQLITE_ERROR' && err.message && err.message.includes('UNIQUE constraint failed')) {
    return res.status(409).json({ error: 'A record with that value already exists.' });
  }

  console.error('[FarmTracker]', err);
  return res.status(500).json({ error: 'Internal server error.' });
}

module.exports = errorHandler;
