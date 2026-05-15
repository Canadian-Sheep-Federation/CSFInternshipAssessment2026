/**
 * routes/paddocks.js
 *
 * Layer: Routing
 *
 * Wires the /api/paddocks endpoints to PaddockController handlers.
 * This file contains no logic. It is a pure Express Router that maps
 * HTTP methods and paths to the controller, wrapping each handler with
 * asyncHandler so errors reach the central errorHandler middleware.
 *
 * Mounted at: /api/paddocks (see server.js)
 *
 * Dependencies are constructed here and injected into the controller so the
 * controller and service remain testable without Express.
 */

const { Router } = require('express');
const { db } = require('../db');
const asyncHandler = require('../middleware/asyncHandler');

const PaddockRepository = require('../repositories/PaddockRepository');
const PaddockService    = require('../services/PaddockService');
const PaddockController = require('../controllers/PaddockController');

const repo       = new PaddockRepository(db);
const service    = new PaddockService(repo);
const controller = new PaddockController(service);

const router = Router();

router.get('/',    asyncHandler(controller.list));
router.post('/',   asyncHandler(controller.create));
router.get('/:id', asyncHandler(controller.findById));

module.exports = router;
