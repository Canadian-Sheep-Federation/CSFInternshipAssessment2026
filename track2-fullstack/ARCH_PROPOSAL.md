# Architectural Improvement Proposal

## Problem Statement

The current codebase has **no separation of concerns**: route handlers contain all business logic, directly execute database queries, and manage transactions inline. This creates several issues:

1. **Code duplication** - Database transaction patterns are repeated across multiple endpoints
2. **Testing difficulty** - Cannot unit test business logic without spinning up HTTP server and database
3. **Maintainability** - Business rules are scattered across route files
4. **Error handling** - Inconsistent error responses and no centralized error middleware
5. **Scalability** - Adding new features requires touching route handlers directly

## Proposed Solution: Service Layer Architecture

Introduce a **service layer** between routes and database to encapsulate business logic and provide transaction management.

### Target Architecture

```
┌─────────────────┐
│   HTTP Routes   │  ← Thin handlers: validation, HTTP concerns
└────────┬────────┘
         │
┌────────▼────────┐
│  Service Layer  │  ← Business logic, transactions, authorization
└────────┬────────┘
         │
┌────────▼────────┐
│  Repository     │  ← Data access, query builders
└────────┬────────┘
         │
┌────────▼────────┐
│    Database     │
└─────────────────┘
```

## Implementation Plan

### Phase 1: Create Repository Layer

Create `app/backend/repositories/` directory with classes for data access.

**Example: `repositories/AnimalRepository.js`**

```javascript
const { db } = require('../db');

class AnimalRepository {
  findById(id) {
    return db.prepare('SELECT * FROM animals WHERE id = ?').get(id);
  }

  findAll({ limit, offset }) {
    return db.prepare('SELECT * FROM animals LIMIT ? OFFSET ?').all(limit, offset);
  }

  create({ name, tag_number, breed, date_of_birth, paddock_id }) {
    const result = db.prepare(
      'INSERT INTO animals (name, tag_number, breed, date_of_birth, paddock_id) VALUES (?, ?, ?, ?, ?)'
    ).run(name, tag_number, breed ?? null, date_of_birth ?? null, paddock_id ?? null);
    return this.findById(result.lastInsertRowid);
  }

  update(id, updates) {
    db.prepare(`
      UPDATE animals 
      SET name = ?, tag_number = ?, breed = ?, date_of_birth = ?, paddock_id = ?
      WHERE id = ?
    `).run(updates.name, updates.tag_number, updates.breed, updates.date_of_birth, updates.paddock_id, id);
    return this.findById(id);
  }

  delete(id) {
    db.prepare('DELETE FROM animals WHERE id = ?').run(id);
  }
}

module.exports = new AnimalRepository();
```

**Similarly create:**
- `repositories/PaddockRepository.js`
- `repositories/HealthEventRepository.js`
- `repositories/WeightRepository.js`

### Phase 2: Create Service Layer

Create `app/backend/services/` with business logic classes.

**Example: `services/AnimalService.js`**

```javascript
const { db } = require('../db');
const animalRepo = require('../repositories/AnimalRepository');
const paddockRepo = require('../repositories/PaddockRepository');
const { transaction } = require('../utils/transaction');

class AnimalService {
  async createAnimal({ name, tag_number, breed, date_of_birth, paddock_id }) {
    // Validation
    if (!name || !tag_number) {
      throw new ValidationError('name and tag_number are required');
    }

    return transaction(() => {
      // Business logic: update paddock count if assigned
      if (paddock_id) {
        const paddock = paddockRepo.findById(paddock_id);
        if (!paddock) {
          throw new NotFoundError('Paddock not found');
        }
        paddockRepo.incrementAnimalCount(paddock_id);
      }

      return animalRepo.create({ name, tag_number, breed, date_of_birth, paddock_id });
    });
  }

  async updateAnimal(id, updates) {
    const animal = animalRepo.findById(id);
    if (!animal) {
      throw new NotFoundError('Animal not found');
    }

    const finalUpdates = {
      name: updates.name ?? animal.name,
      tag_number: updates.tag_number ?? animal.tag_number,
      breed: updates.breed ?? animal.breed,
      date_of_birth: updates.date_of_birth ?? animal.date_of_birth,
      paddock_id: 'paddock_id' in updates ? updates.paddock_id : animal.paddock_id,
    };

    return transaction(() => {
      // Business logic: handle paddock reassignment
      if (finalUpdates.paddock_id !== animal.paddock_id) {
        if (animal.paddock_id) {
          paddockRepo.decrementAnimalCount(animal.paddock_id);
        }
        if (finalUpdates.paddock_id) {
          paddockRepo.incrementAnimalCount(finalUpdates.paddock_id);
        }
      }

      return animalRepo.update(id, finalUpdates);
    });
  }

  async deleteAnimal(id) {
    const animal = animalRepo.findById(id);
    if (!animal) {
      throw new NotFoundError('Animal not found');
    }

    return transaction(() => {
      if (animal.paddock_id) {
        paddockRepo.decrementAnimalCount(animal.paddock_id);
      }
      animalRepo.delete(id);
    });
  }

  getAnimalWithLatestEvent(id) {
    const animal = animalRepo.findById(id);
    if (!animal) {
      throw new NotFoundError('Animal not found');
    }
    
    const latestEvent = healthEventRepo.findLatestByAnimalId(id);
    return { ...animal, latest_health_event: latestEvent ?? null };
  }
}

module.exports = new AnimalService();
```

### Phase 3: Create Transaction Utility

**File: `utils/transaction.js`**

```javascript
const { db } = require('../db');

/**
 * Execute a function within a database transaction.
 * Automatically commits on success, rolls back on error.
 */
function transaction(fn) {
  try {
    db.exec('BEGIN TRANSACTION');
    const result = fn();
    db.exec('COMMIT');
    return result;
  } catch (error) {
    db.exec('ROLLBACK');
    throw error;
  }
}

module.exports = { transaction };
```

### Phase 4: Create Custom Error Classes

**File: `utils/errors.js`**

```javascript
class ValidationError extends Error {
  constructor(message) {
    super(message);
    this.name = 'ValidationError';
    this.statusCode = 422;
  }
}

class NotFoundError extends Error {
  constructor(message) {
    super(message);
    this.name = 'NotFoundError';
    this.statusCode = 404;
  }
}

class DatabaseError extends Error {
  constructor(message) {
    super(message);
    this.name = 'DatabaseError';
    this.statusCode = 500;
  }
}

module.exports = { ValidationError, NotFoundError, DatabaseError };
```

### Phase 5: Create Error Handler Middleware

**File: `middleware/errorHandler.js`**

```javascript
function errorHandler(err, req, res, next) {
  // Log error for debugging
  console.error(`[${err.name}]`, err.message);
  
  // Custom errors with status codes
  if (err.statusCode) {
    return res.status(err.statusCode).json({ 
      error: err.message 
    });
  }

  // SQLite constraint violations
  if (err.code === 'SQLITE_CONSTRAINT_UNIQUE') {
    return res.status(409).json({ 
      error: 'Resource already exists' 
    });
  }

  if (err.code === 'SQLITE_CONSTRAINT_FOREIGNKEY') {
    return res.status(400).json({ 
      error: 'Invalid reference to related resource' 
    });
  }

  // Default to 500 for unexpected errors
  res.status(500).json({ 
    error: 'Internal server error',
    message: process.env.NODE_ENV === 'production' ? undefined : err.message
  });
}

module.exports = errorHandler;
```

### Phase 6: Refactor Routes to Use Services

**Example: Refactored `routes/animals.js`**

```javascript
const express = require('express');
const router = express.Router();
const animalService = require('../services/AnimalService');

router.post('/', async (req, res, next) => {
  try {
    const animal = await animalService.createAnimal(req.body);
    res.json(animal);
  } catch (error) {
    next(error);
  }
});

router.put('/:id', async (req, res, next) => {
  try {
    const animal = await animalService.updateAnimal(req.params.id, req.body);
    res.json(animal);
  } catch (error) {
    next(error);
  }
});

router.delete('/:id', async (req, res, next) => {
  try {
    await animalService.deleteAnimal(req.params.id);
    res.json({ message: 'deleted' });
  } catch (error) {
    next(error);
  }
});

module.exports = router;
```

**Update `server.js` to use error middleware:**

```javascript
// ... existing middleware ...
app.use('/api/animals', animalsRouter);
app.use('/api/paddocks', paddocksRouter);

// Error handler must be last
app.use(require('./middleware/errorHandler'));
```

## Benefits

### 1. **Testability**
Services can be unit tested without HTTP layer:

```javascript
const animalService = require('../services/AnimalService');

test('createAnimal increments paddock count', () => {
  const animal = animalService.createAnimal({
    name: 'Test',
    tag_number: 'TAG-999',
    paddock_id: 1
  });
  
  const paddock = paddockRepo.findById(1);
  assert.equal(paddock.animal_count, originalCount + 1);
});
```

### 2. **Reusability**
Business logic can be reused across different interfaces (HTTP, CLI, scheduled jobs):

```javascript
// In a CLI script
const animalService = require('./services/AnimalService');
const animals = await animalService.bulkImport(csvData);
```

### 3. **Consistency**
All database operations use transactions automatically. No risk of forgotten transaction wrappers.

### 4. **Error Handling**
Centralized error middleware provides consistent error responses:
- 422 for validation errors
- 404 for not found
- 409 for conflicts
- 500 for unexpected errors

### 5. **Maintainability**
Routes become thin controllers focused solely on HTTP concerns. Business logic lives in one place.

## Migration Strategy

### Option 1: Gradual Refactor
1. Keep existing route handlers working
2. Create service layer alongside
3. Add new features using services
4. Gradually refactor old endpoints
5. Remove inline logic once all routes use services

**Pros:** Low risk, incremental progress  
**Cons:** Mixed patterns during transition, longer timeline

### Option 2: Big Bang Refactor
1. Create all services/repositories first
2. Refactor all routes in one PR
3. Update all tests

**Pros:** Clean cut, consistent patterns immediately  
**Cons:** Higher risk, larger PR, potential for bugs

**Recommendation:** Use **Option 1** for production systems where stability is critical. Use **Option 2** for early-stage projects or when timeline allows dedicated refactoring sprint.

## Estimated Effort

- **Phase 1** (Repositories): 2-3 days
- **Phase 2** (Services): 3-4 days  
- **Phase 3-4** (Utils): 1 day
- **Phase 5** (Error Middleware): 0.5 days
- **Phase 6** (Refactor Routes): 2-3 days
- **Testing & Documentation**: 1-2 days

**Total:** 10-14 days for complete implementation

## Trade-offs

### Adds Complexity
More files, more layers. Team must understand the architecture. Over-engineering for very simple CRUD apps.

**Mitigation:** Good documentation, clear examples, pair programming during transition.

### Boilerplate
More code to write for simple operations.

**Mitigation:** Create code templates/generators. Worth it for medium+ sized projects.

### Learning Curve
Developers must learn new patterns.

**Mitigation:** Team training session, documented examples, code review guidance.

## Alternative Approaches Considered

### 1. Keep Current Direct DB Access
**Why not:** Works for tiny projects but doesn't scale. Already seeing transaction bugs and code duplication.

### 2. Use an ORM (Sequelize, TypeORM, Prisma)
**Why not:** Adds heavy dependency. Current project uses raw SQL intentionally for simplicity and control. ORM would be overkill for this scale.

### 3. Functional Approach (Transaction Wrappers Only)
**Why not:** Solves transaction problem but doesn't address code duplication or testability. Service layer provides more comprehensive benefits.

## Success Metrics

After implementation, we should see:
- **Code coverage** increases (services are easier to test)
- **Bug rate** decreases (transaction safety, consistent error handling)
- **Development velocity** increases (reusable components, less duplication)
- **Onboarding time** decreases (clear separation of concerns, easier to understand)

## Conclusion

The service layer architecture is the most appropriate next step for this codebase. It addresses the **most significant architectural issue** (lack of separation of concerns and transaction safety) while maintaining the current tech stack and avoiding over-engineering.

The implementation is straightforward, can be done incrementally, and provides immediate value through improved testability, consistency, and maintainability.

**Recommended timeline:** 2-3 weeks for full implementation with thorough testing.
