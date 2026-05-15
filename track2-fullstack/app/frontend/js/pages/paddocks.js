/**
 * js/pages/paddocks.js
 *
 * Page logic for index.html (paddocks overview).
 *
 * Fetches all paddocks and renders each as a card showing the paddock name,
 * live occupancy, and a capacity bar. Occupancy is derived server-side via
 * a JOIN so the count is always accurate.
 *
 * Errors from the API are displayed inline rather than leaving the page
 * stuck on "Loading...".
 */

import { api } from '../api.js';
import { el, renderError } from '../dom.js';

const grid = document.getElementById('paddocks-grid');

async function loadPaddocks() {
  try {
    /** @type {import('../types.js').Paddock[]} */
    const paddocks = await api.get('/paddocks');

    grid.textContent = '';

    if (!paddocks.length) {
      grid.appendChild(el('p', { cls: 'empty', text: 'No paddocks found.' }));
      return;
    }

    paddocks.forEach(p => {
      const pct = Math.min(100, Math.round((p.animal_count / p.capacity) * 100));

      const card = el('div', { cls: 'card' });

      const title = el('h3', { text: p.name });

      const stat = el('p', { cls: 'stat', text: `${p.animal_count} / ${p.capacity} animals` });

      const barOuter = el('div', { cls: 'capacity-bar' });
      const barFill  = el('div', { cls: 'capacity-fill' });
      barFill.style.width = `${pct}%`;
      barOuter.appendChild(barFill);

      card.appendChild(title);
      card.appendChild(stat);
      card.appendChild(barOuter);
      grid.appendChild(card);
    });
  } catch (err) {
    renderError(grid, `Could not load paddocks: ${err.message}`);
  }
}

loadPaddocks();
