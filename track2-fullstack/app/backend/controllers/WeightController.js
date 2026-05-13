/**
 * controllers/WeightController.js
 *
 * Layer: Controller (HTTP adapter)
 *
 * Parses Express requests and formats responses for weight records nested
 * under an animal (/api/animals/:id/weights). Does not contain business
 * logic; everything is delegated to WeightService.
 *
 * Used by: routes/animals.js
 * Depends on: WeightService
 */

class WeightController {
  /** @param {import('../services/WeightService')} weightService */
  constructor(weightService) {
    this._service = weightService;
    this.list   = this.list.bind(this);
    this.create = this.create.bind(this);
  }

  /** GET /api/animals/:id/weights */
  list(req, res) {
    res.json(this._service.listForAnimal(Number(req.params.id)));
  }

  /** POST /api/animals/:id/weights */
  create(req, res) {
    const record = this._service.create(Number(req.params.id), req.body);
    res.status(201).json(record);
  }
}

module.exports = WeightController;
