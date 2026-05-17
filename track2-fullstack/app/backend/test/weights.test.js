const test = require('node:test');
const assert = require('node:assert');
const request = require('node:http');

const app = require('../server'); 

function httpRequest(options, body) {
  return new Promise((resolve, reject) => {
    const req = request.request(options, (res) => {
      let data = '';

      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        resolve({
          statusCode: res.statusCode,
          body: data ? JSON.parse(data) : null
        });
      });
    });

    req.on('error', reject);

    if (body) {
      req.write(JSON.stringify(body));
    }

    req.end();
  });
}

test('POST /animals/:id/weights creates weight record', async () => {
  const res = await httpRequest({
    hostname: 'localhost',
    port: 3000,
    path: '/api/animals/1/weights',
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    }
  }, {
    weight_kg: 45.2,
    date: '2024-11-15',
    notes: 'test weight'
  });

  assert.equal(res.statusCode, 201);
  assert.ok(res.body.weight_kg);
});

test('POST /weights returns 422 for invalid weight', async () => {
  const res = await httpRequest({
    hostname: 'localhost',
    port: 3000,
    path: '/api/animals/1/weights',
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    }
  }, {
    weight_kg: -5,
    date: '2024-11-15'
  });

  assert.equal(res.statusCode, 422);
});

test('POST /weights returns 404 if animal does not exist', async () => {
  const res = await httpRequest({
    hostname: 'localhost',
    port: 3000,
    path: '/api/animals/999999/weights',
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    }
  }, {
    weight_kg: 50,
    date: '2024-11-15'
  });

  assert.equal(res.statusCode, 404);
});

test('GET /weights returns array ordered by date desc', async () => {
  const res = await httpRequest({
    hostname: 'localhost',
    port: 3000,
    path: '/api/animals/1/weights',
    method: 'GET'
  });

  assert.equal(res.statusCode, 200);
  assert.ok(Array.isArray(res.body));

  for (let i = 1; i < res.body.length; i++) {
    assert.ok(
      new Date(res.body[i - 1].date) >= new Date(res.body[i].date)
    );
  }
});