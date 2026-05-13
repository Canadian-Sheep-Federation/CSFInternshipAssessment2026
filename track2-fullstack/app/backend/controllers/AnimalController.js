/**
 * controllers/AnimalController.js
 *
 * Layer: Controller (HTTP adapter)
 *
 * Parses Express requests and formats responses for the animals resource.
 * Does not contain business logic. Every decision is delegated to
 * AnimalService. Errors thrown by the service propagate to errorHandler
 * via the asyncHandler wrapper on each route.
 *
 * Default pagination: page=0, limit=10 when not supplied by the caller.
 *
 * Used by: routes/animals.js
 * Depends on: AnimalService
 */

class AnimalController {
  /** @param {import('../services/AnimalService')} animalService */
  constructor(animalService) {
    this._service = animalService;
    this.list     = this.list.bind(this);
    this.findById = this.findById.bind(this);
    this.create   = this.create.bind(this);
    this.update   = this.update.bind(this);
    this.delete   = this.delete.bind(this);
  }

  /** GET /api/animals */
  list(req, res) {
    const page  = req.query.page  ?? '0';
    const limit = req.query.limit ?? '10';
    res.json(this._service.list(page, limit));
  }

  /** GET /api/animals/:id */
  findById(req, res) {
    res.json(this._service.findById(Number(req.params.id)));
  }

  /** POST /api/animals */
  create(req, res) {
    const animal = this._service.create(req.body);
    res.status(201).json(animal);
  }

  /** PUT /api/animals/:id */
  update(req, res) {
    const animal = this._service.update(Number(req.params.id), req.body);
    res.json(animal);
  }

  /** DELETE /api/animals/:id */
  delete(req, res) {
    this._service.delete(Number(req.params.id));
    res.json({ deleted: true });
  }
}

module.exports = AnimalController;
