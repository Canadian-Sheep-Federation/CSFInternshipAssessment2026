/**
 * controllers/HealthEventController.js
 *
 * Layer: Controller (HTTP adapter)
 *
 * Parses Express requests and formats responses for health events nested
 * under an animal (/api/animals/:id/health-events). Does not contain
 * business logic; everything is delegated to HealthEventService.
 *
 * Used by: routes/animals.js
 * Depends on: HealthEventService
 */

class HealthEventController {
  /** @param {import('../services/HealthEventService')} healthEventService */
  constructor(healthEventService) {
    this._service = healthEventService;
    this.list   = this.list.bind(this);
    this.create = this.create.bind(this);
  }

  /** GET /api/animals/:id/health-events */
  list(req, res) {
    res.json(this._service.listForAnimal(Number(req.params.id)));
  }

  /** POST /api/animals/:id/health-events */
  create(req, res) {
    const event = this._service.create(Number(req.params.id), req.body);
    res.status(201).json(event);
  }
}

module.exports = HealthEventController;
