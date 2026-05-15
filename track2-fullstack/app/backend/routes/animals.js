/**
 * routes/animals.js
 *
 * Layer: Routing
 *
 * Wires the /api/animals endpoints to their respective controllers.
 * This file contains no logic. It maps HTTP methods and paths to handlers,
 * wrapping each with asyncHandler so errors reach the central errorHandler.
 *
 * Routes mounted here:
 *   GET    /api/animals
 *   POST   /api/animals
 *   GET    /api/animals/:id
 *   PUT    /api/animals/:id
 *   DELETE /api/animals/:id
 *   GET    /api/animals/:id/health-events
 *   POST   /api/animals/:id/health-events
 *   GET    /api/animals/:id/weights
 *   POST   /api/animals/:id/weights
 *
 * Mounted at: /api/animals (see server.js)
 *
 * Dependencies are constructed here and injected into controllers so the
 * controllers and services remain testable without Express.
 */

const { Router } = require('express');
const { db } = require('../db');
const asyncHandler = require('../middleware/asyncHandler');

const PaddockRepository     = require('../repositories/PaddockRepository');
const AnimalRepository      = require('../repositories/AnimalRepository');
const HealthEventRepository = require('../repositories/HealthEventRepository');
const WeightRepository      = require('../repositories/WeightRepository');

const AnimalService      = require('../services/AnimalService');
const HealthEventService = require('../services/HealthEventService');
const WeightService      = require('../services/WeightService');

const AnimalController      = require('../controllers/AnimalController');
const HealthEventController = require('../controllers/HealthEventController');
const WeightController      = require('../controllers/WeightController');

const paddockRepo     = new PaddockRepository(db);
const animalRepo      = new AnimalRepository(db);
const healthEventRepo = new HealthEventRepository(db);
const weightRepo      = new WeightRepository(db);

const animalService      = new AnimalService(animalRepo, paddockRepo);
const healthEventService = new HealthEventService(healthEventRepo, animalRepo);
const weightService      = new WeightService(weightRepo, animalRepo);

const animalController      = new AnimalController(animalService);
const healthEventController = new HealthEventController(healthEventService);
const weightController      = new WeightController(weightService);

const router = Router();

router.get('/',    asyncHandler(animalController.list));
router.post('/',   asyncHandler(animalController.create));
router.get('/:id', asyncHandler(animalController.findById));
router.put('/:id', asyncHandler(animalController.update));
router.delete('/:id', asyncHandler(animalController.delete));

router.get('/:id/health-events',  asyncHandler(healthEventController.list));
router.post('/:id/health-events', asyncHandler(healthEventController.create));

router.get('/:id/weights',  asyncHandler(weightController.list));
router.post('/:id/weights', asyncHandler(weightController.create));

module.exports = router;
