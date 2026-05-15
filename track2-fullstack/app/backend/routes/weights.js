const express = require('express');
const router = express.Router();
const { db } = require('../db');

// GET /api/animals/:id/weights — list weight history ordered by date desc
router.get('/:id/weights', (req, res) => {
  const animal = db.prepare('SELECT id FROM animals WHERE id = ?').get(req.params.id);
  if (!animal) return res.status(404).json({ error: 'Animal not found' });

  const weights = db.prepare(
    'SELECT * FROM animal_weights WHERE animal_id = ? ORDER BY date DESC'
  ).all(req.params.id);

  res.json(weights);
});

// POST /api/animals/:id/weights — log a new weight measurement
router.post('/:id/weights', (req, res) => {
  const animal = db.prepare('SELECT id FROM animals WHERE id = ?').get(req.params.id);
  if (!animal) return res.status(404).json({ error: 'Animal not found' });

  const { weight_kg, date, notes } = req.body;

  if (weight_kg === undefined || weight_kg === null) {
    return res.status(422).json({ error: 'weight_kg is required' });
  }
  if (typeof weight_kg !== 'number' || weight_kg <= 0) {
    return res.status(422).json({ error: 'weight_kg must be a positive number' });
  }
  if (!date) {
    return res.status(422).json({ error: 'date is required' });
  }

  const result = db.prepare(
    'INSERT INTO animal_weights (animal_id, weight_kg, date, notes) VALUES (?, ?, ?, ?)'
  ).run(req.params.id, weight_kg, date, notes ?? null);

  const record = db.prepare('SELECT * FROM animal_weights WHERE id = ?').get(result.lastInsertRowid);
  res.status(201).json(record);
});

module.exports = router;
