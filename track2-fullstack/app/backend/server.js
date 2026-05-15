/**
 * server.js
 *
 * Entry point for the FarmTracker Express application.
 *
 * Architecture overview:
 *   Request -> routes/* -> controllers/* -> services/* -> repositories/* -> SQLite
 *                                                         (throws AppError)
 *   AppError -> errorHandler middleware -> JSON response
 *
 * Routes are mounted at /api/paddocks and /api/animals. The static frontend
 * is served from the adjacent frontend/ directory. Error handling is
 * centralised in middleware/errorHandler.js so controllers never need to
 * catch and translate errors themselves.
 */

const express = require('express');
const path = require('path');
const { initDb } = require('./db');
const errorHandler = require('./middleware/errorHandler');

// initDb must run before route modules are loaded because repositories
// prepare SQL statements against the live database in their constructors.
initDb();

const animalsRouter  = require('./routes/animals');
const paddocksRouter = require('./routes/paddocks');

const app  = express();
const PORT = process.env.PORT || 3000;

app.use(express.json());
app.use(express.static(path.join(__dirname, '../frontend')));

app.use('/api/animals',  animalsRouter);
app.use('/api/paddocks', paddocksRouter);

// Central error handler must be registered after all routes.
app.use(errorHandler);

function start(port = PORT) {
  const server = app.listen(port, () => {
    const address = server.address();
    const resolvedPort = address && typeof address === 'object' ? address.port : port;
    console.log(`FarmTracker running at http://localhost:${resolvedPort}`);
  });
  return server;
}

if (require.main === module) {
  start();
}

module.exports = app;
module.exports.start = start;
