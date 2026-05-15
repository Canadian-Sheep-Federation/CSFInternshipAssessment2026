## Feature: Weight Tracking

### Summary
Added weight tracking for individual animals so farmers can monitor animal growth and health over time.

### Backend
Added a new `weights` table with `animal_id`, `weight_kg`, `date`, and optional `notes`.

Added two API endpoints:

- `POST /api/animals/:id/weights`
- `GET /api/animals/:id/weights`

### Validation
The API returns:
- `201` when a weight record is created
- `404` when the animal does not exist
- `422` when `weight_kg` is missing or non-positive

### Frontend
Updated the animal detail page with a Weight History section that shows:
- the latest weight prominently
- all previous weight records
- a form to log new weight measurements