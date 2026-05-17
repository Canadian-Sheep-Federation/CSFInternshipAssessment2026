# Architecture Refactor Proposal — FarmTracker

## Primary Issue

Right now, the backend works fine, but the structure is a bit messy after having worked on it (and thus seen it more closely).

Most of the route files are doing everything simultaneously. They handle the request, run database queries, and also update paddock counts/validate data, rather than doing these things in a structured order.

This isn't horrible, but it does make it harder to scale or change without unintentional issues or excess work needing to be done.


## Why this is a problem

Presently, a lot of logic is repeated or mixed together in different routes. For example:

- Checking if an animal exists is repeated in multiple endpoints  
- Paddock updates are handled directly inside route handlers  
- Validation and database logic live in the same place  

This makes the code harder to read as it's added to, and harder to avoid bugs when making even minimal changes.


## What I would change

I would split the backend into a 3-layer structure:

routes --> services --> database


## What each part would do

### Routes
- Only deal with HTTP requests and responses
- Call functions from the service layer
- No database code inside routes

### Services
- Handle the actual “logic” of the app (such as creating animals, fetching necessary history, and updating counts)

### Database layer
- Only responsible for running SQL queries


## How I would approach this

I would rewrite everything in small-ish steps:

- Create a services folder
- Move animal-related logic into animalsService.js
- Update animal routes to use the service instead of raw DB calls
    - Repeat for paddocks and health events
- Gradually remove database logic from route files