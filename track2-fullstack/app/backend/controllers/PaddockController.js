/**
 * controllers/PaddockController.js
 *
 * Layer: Controller (HTTP adapter)
 *
 * Parses Express requests and formats responses for the paddocks resource.
 * Does not contain business logic. Every decision is delegated to
 * PaddockService. Errors thrown by the service propagate to errorHandler
 * via the asyncHandler wrapper on each route.
 *
 * Used by: routes/paddocks.js
 * Depends on: PaddockService
 */

class PaddockController {
  /** @param {import('../services/PaddockService')} paddockService */
  constructor(paddockService) {
    this._service = paddockService;
    this.list    = this.list.bind(this);
    this.findById = this.findById.bind(this);
    this.create  = this.create.bind(this);
  }

  /** GET /api/paddocks */
  list(req, res) {
    res.json(this._service.list());
  }

  /** GET /api/paddocks/:id */
  findById(req, res) {
    res.json(this._service.findById(Number(req.params.id)));
  }

  /** POST /api/paddocks */
  create(req, res) {
    const { name, capacity } = req.body;
    const paddock = this._service.create(name, capacity);
    res.status(201).json(paddock);
  }
}

module.exports = PaddockController;
