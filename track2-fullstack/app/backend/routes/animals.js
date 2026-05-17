const express = require('express');
const router = express.Router();
const { db } = require('../db');

const DATE_REGEX = /^\d{4}-\d{2}-\d{2}$/;
const TAG_REGEX = /^[A-Z0-9\-]+$/i;

router.get('/', (req, res) => {
  const page = parseInt(req.query.page) || 0;
  const limit = parseInt(req.query.limit) || 10;

  const animals = db.prepare(
    `SELECT a.*, p.name AS paddock_name
     FROM animals a
     LEFT JOIN paddocks p ON p.id = a.paddock_id
     LIMIT ? OFFSET ?`
  ).all(limit, page * limit);

  const result = animals.map(animal => {
    const latestEvent = db.prepare(`
      SELECT * FROM health_events
      WHERE animal_id = ?
      ORDER BY date DESC
      LIMIT 1
    `).get(animal.id);
    return { ...animal, latest_health_event: latestEvent ?? null };
  });

  res.json(result);
});

router.post('/', (req, res) => {
  const { name, tag_number, breed, date_of_birth, paddock_id } = req.body;

  if (!name || !tag_number) {
    return res.status(400).json({ error: 'name and tag_number are required' });
  }

  if (!TAG_REGEX.test(tag_number)) {
    return res.status(400).json({ error: 'Invalid tag_number format' });
  }
  if (date_of_birth && !DATE_REGEX.test(date_of_birth)) {
    return res.status(400).json({ error: 'Invalid date_of_birth format (YYYY-MM-DD expected)' });
  }

  if (paddock_id) {
    db.prepare(
      'UPDATE paddocks SET animal_count = animal_count + 1 WHERE id = ?'
    ).run(paddock_id);
  }

  const result = db.prepare(
    'INSERT INTO animals (name, tag_number, breed, date_of_birth, paddock_id) VALUES (?, ?, ?, ?, ?)'
  ).run(name, tag_number, breed ?? null, date_of_birth ?? null, paddock_id ?? null);

  const animal = db.prepare('SELECT * FROM animals WHERE id = ?').get(result.lastInsertRowid);
  res.status(201).json(animal);
});

router.get('/by-tag/:tag_number', (req, res) => {
  const animal = db.prepare(`
    SELECT a.*, p.name AS paddock_name
    FROM animals a
    LEFT JOIN paddocks p ON p.id = a.paddock_id
    WHERE a.tag_number = ?
  `).get(req.params.tag_number);
  if (!animal) return res.status(404).json({ error: 'Animal not found' });
  res.json(animal);
});

router.get('/:id', (req, res) => {
  const animal = db.prepare(`
    SELECT a.*, p.name AS paddock_name
    FROM animals a
    LEFT JOIN paddocks p ON p.id = a.paddock_id
    WHERE a.id = ?
  `).get(req.params.id);
  if (!animal) return res.status(404).json({ error: 'Animal not found' });
  res.json(animal);
});

router.put('/:id', (req, res) => {
  const animal = db.prepare('SELECT * FROM animals WHERE id = ?').get(req.params.id);
  if (!animal) return res.status(404).json({ error: 'Animal not found' });

  const updates = {
    name:          req.body.name          ?? animal.name,
    tag_number:    req.body.tag_number    ?? animal.tag_number,
    breed:         req.body.breed         ?? animal.breed,
    date_of_birth: req.body.date_of_birth ?? animal.date_of_birth,
    paddock_id:    'paddock_id' in req.body ? req.body.paddock_id : animal.paddock_id,
  };

  if (!TAG_REGEX.test(updates.tag_number)) {
    return res.status(400).json({ error: 'Invalid tag_number format' });
  }
  if (updates.date_of_birth && !DATE_REGEX.test(updates.date_of_birth)) {
    return res.status(400).json({ error: 'Invalid date_of_birth format (YYYY-MM-DD expected)' });
  }

  if (updates.paddock_id !== animal.paddock_id) {
    if (animal.paddock_id) {
      db.prepare(
        'UPDATE paddocks SET animal_count = animal_count - 1 WHERE id = ?'
      ).run(animal.paddock_id);
    }
    if (updates.paddock_id) {
      db.prepare(
        'UPDATE paddocks SET animal_count = animal_count + 1 WHERE id = ?'
      ).run(updates.paddock_id);
    }
  }

  db.prepare(`
    UPDATE animals
    SET name = ?, tag_number = ?, breed = ?, date_of_birth = ?, paddock_id = ?
    WHERE id = ?
  `).run(updates.name, updates.tag_number, updates.breed, updates.date_of_birth, updates.paddock_id, req.params.id);

  const updated = db.prepare('SELECT * FROM animals WHERE id = ?').get(req.params.id);
  res.json(updated);
});

router.delete('/:id', (req, res) => {
  const animal = db.prepare('SELECT * FROM animals WHERE id = ?').get(req.params.id);
  if (!animal) return res.status(404).json({ error: 'Animal not found' });

  if (animal.paddock_id) {
    db.prepare(
      'UPDATE paddocks SET animal_count = animal_count - 1 WHERE id = ?'
    ).run(animal.paddock_id);
  }

  db.prepare('DELETE FROM animals WHERE id = ?').run(req.params.id);
  res.json({ message: 'deleted' });
});

router.get('/:id/health-events', (req, res) => {
  const animal = db.prepare('SELECT * FROM animals WHERE id = ?').get(req.params.id);
  if (!animal) return res.status(404).json({ error: 'Animal not found' });

  const events = db.prepare(
    'SELECT * FROM health_events WHERE animal_id = ? ORDER BY date DESC'
  ).all(req.params.id);
  res.json(events);
});

router.post('/:id/health-events', (req, res) => {
  const animal = db.prepare('SELECT * FROM animals WHERE id = ?').get(req.params.id);
  if (!animal) return res.status(404).json({ error: 'Animal not found' });

  const { event_type, notes, date, vet_name } = req.body;
  if (!event_type || !date) {
    return res.status(400).json({ error: 'event_type and date are required' });
  }

  if (!DATE_REGEX.test(date)) {
    return res.status(400).json({ error: 'Invalid date format (YYYY-MM-DD expected)' });
  }

  const result = db.prepare(
    'INSERT INTO health_events (animal_id, event_type, notes, date, vet_name) VALUES (?, ?, ?, ?, ?)'
  ).run(req.params.id, event_type, notes ?? null, date, vet_name ?? null);

  const event = db.prepare('SELECT * FROM health_events WHERE id = ?').get(result.lastInsertRowid);
  res.status(201).json(event);
});

router.post('/:id/weights', (req, res) => {
  const animal = db.prepare('SELECT * FROM animals WHERE id = ?').get(req.params.id);
  if (!animal) return res.status(404).json({ error: 'Animal not found' });

  const { weight_kg, date, notes } = req.body;
  
  if (weight_kg === undefined || weight_kg === null || typeof weight_kg !== 'number' || weight_kg <= 0) {
    return res.status(422).json({ error: 'weight_kg must be a positive number' });
  }
  
  if (!date || !DATE_REGEX.test(date)) {
    return res.status(400).json({ error: 'Invalid date format (YYYY-MM-DD expected)' });
  }

  const result = db.prepare(
    'INSERT INTO animal_weights (animal_id, weight_kg, date, notes) VALUES (?, ?, ?, ?)'
  ).run(req.params.id, weight_kg, date, notes ?? null);

  const weight = db.prepare('SELECT * FROM animal_weights WHERE id = ?').get(result.lastInsertRowid);
  res.status(201).json(weight);
});

router.get('/:id/weights', (req, res) => {
  const animal = db.prepare('SELECT * FROM animals WHERE id = ?').get(req.params.id);
  if (!animal) return res.status(404).json({ error: 'Animal not found' });

  const weights = db.prepare(
    'SELECT * FROM animal_weights WHERE animal_id = ? ORDER BY date DESC'
  ).all(req.params.id);
  res.json(weights);
});

module.exports = router;
