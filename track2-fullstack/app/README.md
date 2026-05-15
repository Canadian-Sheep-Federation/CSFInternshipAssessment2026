# FarmTracker

FarmTracker is a livestock record management application for tracking animals, paddock assignments, health events, and animal weight history.

This project was updated as part of an internship assessment involving:
- code auditing
- bug fixing
- feature implementation
- architectural review
- automated testing

---

## Features

### Paddocks
- Create paddocks with capacity limits
- Track current animal counts
- Prevent over-capacity assignments

### Animals
- Create, update, and delete animals
- Assign animals to paddocks
- Paginated animal listing
- View detailed animal information

### Health Events
- Record vaccinations, treatments, checkups, and injuries
- View health history per animal

### Weight Tracking
- Log animal weight measurements over time
- View historical weight records ordered by newest first
- Display latest recorded weight prominently
- Add optional notes for each measurement

---

## Requirements

- Node.js 22.5+  
  (Required because the application uses the built-in experimental `node:sqlite` module.)

---

## Setup

From the `backend` directory:

```bash
npm install
node seed.js
npm start