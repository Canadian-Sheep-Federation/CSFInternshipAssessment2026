const express = require('express');
const router = express.Router();
const { db } = require('../db');

router.get('/', (req, res) => {
  const paddocks = db.prepare(`
    SELECT
      p.id,
      p.name,
      p.capacity,
      COUNT(a.id) AS animal_count
    FROM paddocks p
    LEFT JOIN animals a ON a.paddock_id = p.id
    GROUP BY p.id
    ORDER BY p.id ASC
`).all();
  res.json(paddocks);
});

router.post('/', (req, res) => {
  const { name, capacity } = req.body;

  //convert capacity to number for validation
  const parsedCapacity = Number(capacity);

  if (!name || !name.trim() || capacity === undefined || capacity === null || capacity === '') {
    return res.status(400).json({ error: 'name and capacity are required' });
  }

  if (!Number.isInteger(parsedCapacity) || parsedCapacity < 0) {
    return res.status(400).json({
      error: 'capacity must be a non-negative integer'
    });
  }

  try {
    const result = db.prepare(
      'INSERT INTO paddocks (name, capacity) VALUES (?, ?)'
    ).run(name, capacity);

    const paddock = db.prepare(
      'SELECT * FROM paddocks WHERE id = ?'
    ).get(result.lastInsertRowid);

    res.status(201).json(paddock);

  } catch (err) {
    if (err.code === 'ERR_SQLITE_ERROR' && err.message.includes('UNIQUE constraint failed: paddocks.name')) {
      return res.status(409).json({ error: 'Paddock name already exists' });
    }

    // fallback
    res.status(500).json({ error: 'Internal server error' });
  }
});

router.get('/:id', (req, res) => {
  const paddock = db.prepare(`
    SELECT
      p.id,
      p.name,
      p.capacity,
      COUNT(a.id) AS animal_count
    FROM paddocks p
    LEFT JOIN animals a ON a.paddock_id = p.id
    WHERE p.id = ?
    ORDER BY p.id ASC
`).get(req.params.id);
  if (!paddock) return res.status(404).json({ error: 'Paddock not found' });
  res.json(paddock);
});

router.delete('/:id', (req, res) => {
  const id = Number(req.params.id);

  if (!Number.isInteger(id) || id <= 0) {
    return res.status(400).json({ error: 'Invalid paddock id' });
  }

  const paddock = db.prepare(
    'SELECT * FROM paddocks WHERE id = ?'
  ).get(id);

  if (!paddock) {
    return res.status(404).json({ error: 'Paddock not found' });
  }

  const assignedAnimals = db.prepare(
    'SELECT COUNT(*) AS count FROM animals WHERE paddock_id = ?'
  ).get(id);

  if (assignedAnimals.count > 0) {
    return res.status(409).json({
      error: 'Cannot delete paddock with animals assigned'
    });
  }

  db.prepare('DELETE FROM paddocks WHERE id = ?').run(id);

  res.json({ message: 'Paddock deleted' });
});

module.exports = router;
