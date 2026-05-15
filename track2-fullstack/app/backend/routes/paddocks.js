const express = require('express');
const router = express.Router();
const { db } = require('../db');

router.get('/', (req, res) => {
  const paddocks = db.prepare('SELECT * FROM paddocks').all();
  res.json(paddocks);
});

router.post('/', (req, res) => {
  const { name, capacity } = req.body;
  const parsedCapacity = Number(capacity);

  if (!name || !Number.isInteger(parsedCapacity) || parsedCapacity <= 0) {
    return res.status(400).json({ error: 'name and a positive integer capacity are required' });
  }

  try {
    const result = db.prepare(
      'INSERT INTO paddocks (name, capacity) VALUES (?, ?)'
    ).run(name, parsedCapacity);

    const paddock = db.prepare('SELECT * FROM paddocks WHERE id = ?').get(result.lastInsertRowid);
    res.status(201).json(paddock);
  } catch (err) {
    if (err.code === 'ERR_SQLITE_CONSTRAINT_UNIQUE') {
      return res.status(409).json({ error: 'Paddock name already exists' });
    }
    throw err;
  }
});

module.exports = router;
