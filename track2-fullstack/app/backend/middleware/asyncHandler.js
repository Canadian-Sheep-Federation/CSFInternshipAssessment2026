/**
 * middleware/asyncHandler.js
 *
 * Layer: Middleware
 *
 * Wraps an async Express route handler so that any thrown error (whether an
 * AppError subclass or an unexpected exception) is forwarded to the next
 * error-handling middleware automatically.
 *
 * Without this wrapper every controller method would need its own try/catch
 * block. With it, controllers can throw freely and the errorHandler takes
 * care of the HTTP response.
 *
 * Usage:
 *   router.get('/', asyncHandler(controller.list));
 */

/**
 * @param {(req: import('express').Request, res: import('express').Response) => Promise<void>} fn
 * @returns {import('express').RequestHandler}
 */
function asyncHandler(fn) {
  return (req, res, next) => {
    Promise.resolve(fn(req, res)).catch(next);
  };
}

module.exports = asyncHandler;
