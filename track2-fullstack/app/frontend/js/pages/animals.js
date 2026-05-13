/**
 * js/pages/animals.js
 *
 * Page logic for animals.html (animal list with pagination).
 *
 * Fetches a paginated list of animals and renders them in a table.
 * Each row shows the tag number, name, breed, paddock name (not the raw
 * ID), the latest health event, and a link to the animal detail page.
 *
 * All dynamic values are inserted via textContent so no API-controlled
 * string can inject HTML into the page.
 *
 * API errors are displayed inline rather than leaving the page stuck
 * on "Loading...".
 */

import { api } from '../api.js';
import { el, td, renderError, renderEmpty, formatDate } from '../dom.js';

const tbody   = document.getElementById('animals-body');
const pageInfo = document.getElementById('page-info');
const prevBtn  = document.getElementById('prev-btn');
const nextBtn  = document.getElementById('next-btn');

const LIMIT = 5;
let currentPage = 0;

async function loadAnimals() {
  try {
    /** @type {import('../types.js').Animal[]} */
    const animals = await api.get(`/animals?page=${currentPage}&limit=${LIMIT}`);

    tbody.textContent = '';

    if (!animals.length) {
      renderEmpty(tbody, 6, 'No animals found.');
      nextBtn.disabled = true;
      return;
    }

    animals.forEach(a => {
      const row = document.createElement('tr');

      const latestEvent = a.latest_health_event
        ? `${a.latest_health_event.event_type} (${formatDate(a.latest_health_event.date)})`
        : null;

      const viewLink = el('a', { href: `animal-detail.html?id=${a.id}`, text: 'View' });
      const viewCell = document.createElement('td');
      viewCell.appendChild(viewLink);

      row.appendChild(td(a.tag_number));
      row.appendChild(td(a.name));
      row.appendChild(td(a.breed));
      row.appendChild(td(a.paddock_name ?? (a.paddock_id ? String(a.paddock_id) : null)));
      row.appendChild(td(latestEvent));
      row.appendChild(viewCell);

      tbody.appendChild(row);
    });

    pageInfo.textContent = `Page ${currentPage + 1}`;
    prevBtn.disabled = currentPage === 0;
    nextBtn.disabled = animals.length < LIMIT;
  } catch (err) {
    renderError(tbody, `Could not load animals: ${err.message}`);
  }
}

function changePage(dir) {
  currentPage = Math.max(0, currentPage + dir);
  loadAnimals();
}

prevBtn.addEventListener('click', () => changePage(-1));
nextBtn.addEventListener('click', () => changePage(1));

loadAnimals();
