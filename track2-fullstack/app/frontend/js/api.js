/**
 * js/api.js
 *
 * Typed fetch wrapper for the FarmTracker API.
 *
 * All requests go through this module so that error handling is
 * consistent across every page. On a non-2xx response, an ApiError is
 * thrown with both the HTTP status and the parsed response body so that
 * page modules can display a specific message rather than a generic one.
 *
 * Usage:
 *   import { api } from '../api.js';
 *   const animals = await api.get('/animals?page=0&limit=10');
 */

const BASE = '/api';

export class ApiError extends Error {
  /**
   * @param {number} status
   * @param {string} message
   * @param {unknown} body
   */
  constructor(status, message, body) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.body = body;
  }
}

async function request(method, path, body) {
  const options = {
    method,
    headers: body !== undefined ? { 'Content-Type': 'application/json' } : {},
  };
  if (body !== undefined) {
    options.body = JSON.stringify(body);
  }

  const res = await fetch(BASE + path, options);
  const data = await res.json().catch(() => ({}));

  if (!res.ok) {
    const message = (data && data.error) ? data.error : `HTTP ${res.status}`;
    throw new ApiError(res.status, message, data);
  }

  return data;
}

export const api = {
  /** @param {string} path @returns {Promise<unknown>} */
  get:    (path)        => request('GET',    path),
  /** @param {string} path @param {object} body @returns {Promise<unknown>} */
  post:   (path, body)  => request('POST',   path, body),
  /** @param {string} path @param {object} body @returns {Promise<unknown>} */
  put:    (path, body)  => request('PUT',    path, body),
  /** @param {string} path @returns {Promise<unknown>} */
  delete: (path)        => request('DELETE', path),
};
