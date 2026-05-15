/**
 * js/types.js
 *
 * JSDoc type definitions shared across all frontend modules.
 *
 * No runtime code lives here. Import this file only for editor type
 * checking via JSDoc @type annotations.
 */

/**
 * @typedef {{ id: number, name: string, capacity: number, animal_count: number }} Paddock
 *
 * @typedef {{
 *   id: number, name: string, tag_number: string, breed: string|null,
 *   date_of_birth: string|null, paddock_id: number|null,
 *   paddock_name: string|null, latest_health_event: HealthEvent|null
 * }} Animal
 *
 * @typedef {{
 *   id: number, animal_id: number, event_type: string,
 *   notes: string|null, date: string, vet_name: string|null
 * }} HealthEvent
 *
 * @typedef {{
 *   id: number, animal_id: number, weight_kg: number,
 *   date: string, notes: string|null
 * }} WeightRecord
 */

export {};
