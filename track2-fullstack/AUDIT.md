# Audit:

## Issues:

### Bugs:
- On /animals, the next and previous buttons only move the slider by 1, rather than by a full page.

### Design Problems:
- There is no input validation on any of the POST or PUT endpoints. Animals can be added to non-existant paddocks.
- Paddocks are not listed with their ID.
- There is no UI method to add paddocks.
- There is no UI method to add animals.

### Other Concerns: Missing tests:
- GET /api/paddocks/{id} for an invalid ID
- POST /api/paddocks/
- GET /api/paddocks/{id}
- POST /api/animals
- PUT /api/animals/{id}
- DELETE /api/animals/{id}
- GET /api/animals/{id}/health-events

## Priority:
First priority should be given to implementing input validation on the POST and PUT endpoints. This will ensure that the data remains coherent and sensical.
Next, complete test coverage should be established to ensure complete functionality of the app.
Frontend methods for adding paddocks and adding and updating animals should be added at a lower priority.

The bug in the next and previous page buttons on /api/animals can be fixed later, as the bug does not impede app functionality.
