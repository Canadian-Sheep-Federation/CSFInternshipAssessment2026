const express = require('express');
const path = require('path');
const { initDb } = require('./db');
const animalsRouter = require('./routes/animals');
const paddocksRouter = require('./routes/paddocks');

const app = express();
const PORT = process.env.PORT || 3000;

app.use(express.json());
app.use(express.static(path.join(__dirname, '../frontend')));

app.use((req, res, next) => {
  console.log(`${req.method} ${req.url}`);
  next();
});

app.use('/api/animals', animalsRouter);
app.use('/api/paddocks', paddocksRouter);

try {
  initDb();
  console.log("Database initialized successfully");
} catch (err) {
  console.error("Database failed to initialize:", err);
}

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

app.use((err, req, res, next) => {
  console.error(err.stack);
  res.status(500).json({
    error: "Internal Server Error"
  });
});

module.exports = app;
module.exports.start = start;
