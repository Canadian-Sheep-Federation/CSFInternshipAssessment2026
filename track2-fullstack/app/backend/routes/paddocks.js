const express = require('express');
const router = express.Router();
const { db } = require('../db');

function isValidId(id) {
  return Number.isInteger(Number(id)) && Number(id) > 0;
}

router.get('/', (req, res) => {
  const paddocks = db.prepare('SELECT * FROM paddocks').all();
  res.json(paddocks);
});

router.post('/', (req, res) => {
  const { name, capacity } = req.body;
  if (typeof name !== 'string' || !name.trim() || !Number.isInteger(Number(capacity)) || Number(capacity) <= 0) {
  return res.status(400).json({error: 'Valid name and positive capacity are required'});
}
  const result = db.prepare(
    'INSERT INTO paddocks (name, capacity) VALUES (?, ?)'
  ).run(name, capacity);
  const paddock = db.prepare('SELECT * FROM paddocks WHERE id = ?').get(result.lastInsertRowid);
  res.status(201).json(paddock);
});

router.get('/:id', (req, res) => {
  if (!isValidId(req.params.id)) {
    return res.status(400).json({ error: 'Invalid ID' });
  }

  const animal = db.prepare(
    'SELECT * FROM animals WHERE id = ?'
  ).get(req.params.id);

  if (!animal) {
    return res.status(404).json({ error: 'Animal not found' });
  }

  res.json(animal);
});

module.exports = router;
