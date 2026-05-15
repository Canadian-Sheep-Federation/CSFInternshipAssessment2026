/**
 * js/pages/animal-detail.js
 *
 * Page logic for animal-detail.html.
 *
 * Responsibilities:
 *   1. Load and render the animal's identifying fields (name, tag, breed,
 *      date of birth, paddock name).
 *   2. Load and render the animal's health event history (date-descending).
 *   3. Handle the "Log Health Event" form.
 *   4. Load and render the animal's weight history (date-descending),
 *      including a prominently displayed "Latest weight" line.
 *   5. Handle the "Log Weight" form.
 *
 * All dynamic values are inserted via textContent or explicit DOM node
 * construction. No API-controlled string is interpolated into innerHTML.
 * API errors are displayed inline in the relevant section.
 */

import { api, ApiError } from '../api.js';
import { el, td, tr, renderError, renderEmpty, formatDate } from '../dom.js';

const params   = new URLSearchParams(window.location.search);
const animalId = params.get('id');

// --- Animal detail ---

const detailDiv     = document.getElementById('animal-detail');
const healthSection = document.getElementById('health-section');
const weightSection = document.getElementById('weight-section');

async function loadAnimal() {
  try {
    /** @type {import('../types.js').Animal} */
    const animal = await api.get(`/animals/${animalId}`);

    document.title = `${animal.name} - FarmTracker`;

    detailDiv.textContent = '';

    const header = el('div', { cls: 'animal-header' });
    const h2 = el('h2');
    const nameSpan = el('span', { text: animal.name });
    const tagSpan  = el('span', { cls: 'tag', text: animal.tag_number });
    h2.appendChild(nameSpan);
    h2.appendChild(tagSpan);
    header.appendChild(h2);

    const dl = document.createElement('dl');
    appendDt(dl, 'Breed',        animal.breed);
    appendDt(dl, 'Date of Birth', formatDate(animal.date_of_birth));
    appendDt(dl, 'Paddock',       animal.paddock_name ?? (animal.paddock_id ? String(animal.paddock_id) : 'Unassigned'));

    detailDiv.appendChild(header);
    detailDiv.appendChild(dl);

    healthSection.style.display = 'block';
    weightSection.style.display = 'block';

    await Promise.all([loadEvents(), loadWeights()]);
  } catch (err) {
    renderError(detailDiv, `Could not load animal: ${err.message}`);
  }
}

/** @param {HTMLElement} dl @param {string} label @param {string|null} value */
function appendDt(dl, label, value) {
  const dt = el('dt', { text: label });
  const dd = el('dd', { text: value || '-' });
  dl.appendChild(dt);
  dl.appendChild(dd);
}

// --- Health events ---

const eventsBody     = document.getElementById('events-body');
const eventForm      = document.getElementById('event-form');
const eventFormError = document.getElementById('event-form-error');

async function loadEvents() {
  try {
    /** @type {import('../types.js').HealthEvent[]} */
    const events = await api.get(`/animals/${animalId}/health-events`);

    eventsBody.textContent = '';

    if (!events.length) {
      renderEmpty(eventsBody, 4, 'No events recorded.');
      return;
    }

    events.forEach(e => {
      eventsBody.appendChild(tr([
        formatDate(e.date), e.event_type, e.vet_name, e.notes,
      ]));
    });
  } catch (err) {
    renderError(eventsBody, `Could not load health events: ${err.message}`);
  }
}

eventForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  eventFormError.textContent = '';
  const data = Object.fromEntries(new FormData(e.target));
  try {
    await api.post(`/animals/${animalId}/health-events`, data);
    e.target.reset();
    await loadEvents();
  } catch (err) {
    eventFormError.textContent = err instanceof ApiError ? err.message : 'An unexpected error occurred.';
  }
});

// --- Weights ---

const latestWeightEl  = document.getElementById('latest-weight');
const weightsBody     = document.getElementById('weights-body');
const weightForm      = document.getElementById('weight-form');
const weightFormError = document.getElementById('weight-form-error');

async function loadWeights() {
  try {
    /** @type {import('../types.js').WeightRecord[]} */
    const weights = await api.get(`/animals/${animalId}/weights`);

    latestWeightEl.textContent = '';
    weightsBody.textContent = '';

    if (!weights.length) {
      latestWeightEl.textContent = 'No weight recorded yet.';
      renderEmpty(weightsBody, 3, 'No weight records.');
      return;
    }

    const latest = weights[0];
    latestWeightEl.textContent = `Latest: ${latest.weight_kg} kg on ${formatDate(latest.date)}`;

    weights.forEach(w => {
      weightsBody.appendChild(tr([formatDate(w.date), `${w.weight_kg} kg`, w.notes]));
    });
  } catch (err) {
    renderError(latestWeightEl, `Could not load weights: ${err.message}`);
  }
}

weightForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  weightFormError.textContent = '';
  const raw = Object.fromEntries(new FormData(e.target));
  const data = { ...raw, weight_kg: parseFloat(raw.weight_kg) };
  try {
    await api.post(`/animals/${animalId}/weights`, data);
    e.target.reset();
    await loadWeights();
  } catch (err) {
    weightFormError.textContent = err instanceof ApiError ? err.message : 'An unexpected error occurred.';
  }
});

loadAnimal();
