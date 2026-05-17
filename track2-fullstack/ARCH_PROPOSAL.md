# Architectural Proposal: 3-Tier Architecture (Controller-Service-Repository)

## 1. Problem Identification: Lack of Separation of Concerns
The most significant architectural issue in the current `farmtracker` backend is that the Express route handlers (`routes/animals.js`, `routes/paddocks.js`) are tightly coupled with data access and business logic.

Currently, a single route handler acts as a monolith, doing three distinct jobs:
1. **HTTP Layer**: Receives HTTP requests, parses `req.body`, and issues HTTP status codes (200, 400, 404, 201).
2. **Business/Validation Logic**: Validates data types, regex patterns, and coordinates multi-step logical operations (e.g., updating paddock animal counts when moving an animal).
3. **Data Access Layer**: Executes raw `node:sqlite` commands (`db.prepare('SELECT...').run()`) directly within the routing callback.

### Why this is a problem:
- **Testability**: You cannot unit-test business logic or database operations without standing up an entire Express server and making mocked HTTP requests (as done in `api.test.js`). 
- **Reusability**: If we need to fetch an animal's weight or update a paddock count in a background job or a different context, we cannot reuse the code located inside the Express routes.
- **Maintainability**: If we decide to swap out `node:sqlite` for an ORM (like Prisma) or a different database (like PostgreSQL), we would have to touch every single route file.

## 2. Proposed Solution: The 3-Tier Architecture
We should refactor the backend to follow a strict 3-Tier Architecture by introducing **Controllers**, **Services**, and **Repositories**.

### Proposed Directory Structure
```text
app/backend/
├── db.js                 # Database connection singleton
├── controllers/          # NEW: HTTP layer (extracts req/res from routes)
│   ├── animalController.js
│   └── paddockController.js
├── services/             # NEW: Business logic layer
│   ├── animalService.js
│   └── paddockService.js
├── repositories/         # NEW: Data access layer
│   ├── animalRepository.js
│   └── paddockRepository.js
├── routes/               # Routing layer (wires endpoints to controllers)
│   ├── animals.js
│   └── paddocks.js
└── server.js
```

### Execution Steps
1. **Repositories**: Create `animalRepository.js` and `paddockRepository.js`. Move all raw SQL queries into exported functions (e.g., `getAnimalById(id)`, `updatePaddockCount(id, delta)`). *No business logic or HTTP logic goes here.*
2. **Services**: Create `animalService.js` and `paddockService.js`. These functions handle business rules. For example, `moveAnimalToPaddock(animalId, newPaddockId)` would validate the input, call `paddockRepository.updatePaddockCount` for the old and new paddocks, and call `animalRepository.updateAnimal`. *No SQL or HTTP logic goes here.*
3. **Controllers**: Create `animalController.js` and `paddockController.js`. These functions receive `(req, res, next)`, extract parameters from the request, pass them to the Service layer, and return the appropriate HTTP status code (`200 OK`, `400 Bad Request`) based on the Service's result or thrown errors.
4. **Routes**: The existing files in `routes/` will become extremely thin, simply mapping an endpoint like `router.post('/', animalController.createAnimal)`.

### Handling Database Transactions
Because complex business operations (like moving an animal between paddocks) involve multiple database writes, the Service layer must manage **Transaction Boundaries** to maintain data integrity.
- **Methodology**: The Service initiates a database transaction (e.g., `BEGIN TRANSACTION`). It then executes the required Repository methods. If all succeed, the Service issues a `COMMIT`. If any repository method throws an error, the Service catches it, issues a `ROLLBACK`, and propagates the error to the Controller.
- **Repository Modification**: To support this, Repository methods may need to accept an optional transaction context/connection object so they execute within the boundaries defined by the Service.

---

## 3. Impact on Testing

The most significant benefit of this architecture is how it fundamentally improves our testing capabilities.

### How tests will change to test each layer:

**1. Repository Tests (Unit Testing Data Logic)**
We can write isolated unit tests for the repositories. 
- **Method**: Call `animalRepository.createAnimal()` directly and assert that it returns the expected JavaScript object. 
- **Benefit**: Fast tests that verify database constraints and SQL syntax without any overhead.

**2. Service Tests (Unit Testing Business Logic)**
We can test our complex business rules in pure JavaScript by mocking the Repository layer.
- **Method**: Use a testing spy/mock (e.g., `jest.mock()`) to replace `animalRepository.js` and `paddockRepository.js`. 
- **Test Case**: Call `animalService.moveAnimalToPaddock()`. Assert that the service correctly triggered the repository to decrement the old paddock count and increment the new one.
- **Benefit**: Business rules are tested rapidly without requiring a real database connection.

**3. Controller Tests (Unit Testing HTTP Logic)**
We can test our HTTP handlers in isolation from business rules and databases by mocking the Service layer.
- **Method**: Mock `animalService.js`. Call `animalController.createAnimal(req, res)` with a fake `req` object and a spied `res` object.
- **Test Case**: If the service throws a `ValidationError`, assert that the controller calls `res.status(400)`. If successful, assert it calls `res.status(201)`.

**4. Integration Tests (End-to-End)**
Our existing `api.test.js` suite will remain intact as integration tests. Because the external contract of the API will not change during this refactor, all 31 existing tests should pass exactly as they are right now, serving as the ultimate verification that the refactor broke nothing.
