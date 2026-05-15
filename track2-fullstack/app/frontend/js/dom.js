/**
 * js/dom.js
 *
 * DOM utility helpers used by every page module.
 *
 * All dynamic content is inserted via textContent or explicit DOM node
 * creation. Never via innerHTML interpolation of API-returned values.
 * This eliminates the cross-site scripting vector present in the original
 * frontend where animal names, tag numbers, and notes were interpolated
 * directly into HTML strings.
 *
 * Usage:
 *   import { el, renderError, renderEmpty } from '../dom.js';
 */

/**
 * Creates a DOM element with optional tag, class, and text content.
 * @param {string} tag  HTML tag name
 * @param {object} [opts]
 * @param {string} [opts.cls]   className
 * @param {string} [opts.text]  textContent
 * @param {string} [opts.href]  href (for <a> elements)
 * @returns {HTMLElement}
 */
export function el(tag, opts = {}) {
  const node = document.createElement(tag);
  if (opts.cls)  node.className   = opts.cls;
  if (opts.text !== undefined) node.textContent = opts.text;
  if (opts.href) node.href        = opts.href;
  return node;
}

/**
 * Creates a <td> element with textContent set safely.
 * @param {string|number|null|undefined} value
 * @param {string} [fallback='-']
 * @returns {HTMLTableCellElement}
 */
export function td(value, fallback = '-') {
  const cell = document.createElement('td');
  cell.textContent = (value !== null && value !== undefined && value !== '') ? String(value) : fallback;
  return cell;
}

/**
 * Creates a <tr> from an array of cell values.
 * @param {Array<string|number|null|undefined>} cells
 * @returns {HTMLTableRowElement}
 */
export function tr(cells) {
  const row = document.createElement('tr');
  cells.forEach(c => row.appendChild(td(c)));
  return row;
}

/**
 * Renders an error message into a container element.
 * Clears previous content first.
 * @param {HTMLElement} container
 * @param {string} message
 */
export function renderError(container, message) {
  container.textContent = '';
  const p = el('p', { cls: 'error-msg', text: message });
  container.appendChild(p);
}

/**
 * Renders a "no records" message as a full-width table row.
 * @param {HTMLTableSectionElement} tbody
 * @param {number} colspan
 * @param {string} [message='No records found.']
 */
export function renderEmpty(tbody, colspan, message = 'No records found.') {
  tbody.textContent = '';
  const row = document.createElement('tr');
  const cell = document.createElement('td');
  cell.colSpan = colspan;
  cell.className = 'empty';
  cell.textContent = message;
  row.appendChild(cell);
  tbody.appendChild(row);
}

/**
 * Formats a YYYY-MM-DD date string for display.
 * Returns the original string if parsing fails.
 * @param {string|null} dateStr
 * @returns {string}
 */
export function formatDate(dateStr) {
  if (!dateStr) return '-';
  const d = new Date(dateStr + 'T00:00:00Z');
  if (isNaN(d.getTime())) return dateStr;
  return d.toLocaleDateString('en-CA', {
    year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC',
  });
}
