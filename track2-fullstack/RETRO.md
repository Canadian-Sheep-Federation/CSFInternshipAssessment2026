# Retrospective

## Trade-offs Made

### 1. Transaction Implementation Approach

**Decision:** Used raw SQL `BEGIN/COMMIT/ROLLBACK` instead of introducing a transaction abstraction layer.

**Rationale:** The project already uses raw SQL and sqlite's native APIs. Adding a transaction wrapper utility would be premature abstraction for this codebase size. I kept the implementation simple and consistent with the existing patterns.

**Trade-off:** More boilerplate (repeated try/catch blocks) but easier for reviewers to understand. A future refactor to a service layer (see ARCH_PROPOSAL.md) would centralize this.

### 2. Weight Table Schema Design

**Decision:** Included both `date` (user-specified) and `created_at` (automatic timestamp) columns.

**Rationale:** Farmers may want to backdate weight records (e.g., logging yesterday's weigh-in today). The `created_at` provides an audit trail and handles multiple weights on the same date.

**Trade-off:** Slightly more complex schema, but prevents data loss and supports real-world usage patterns.

### 3. Architectural Improvement Scope

**Decision:** Wrote a detailed proposal (ARCH_PROPOSAL.md) rather than fully implementing a service layer.

**Rationale:** A proper service layer refactor would take 10-14 days and touch every endpoint. For this assessment, demonstrating architectural thinking and providing an executable roadmap shows judgment better than over-engineering. I fixed the critical transaction bugs without massive refactoring.

**Trade-off:** The codebase still has some duplication and mixed concerns, but it's functional and documented for future work.

### 4. Testing Strategy

**Decision:** Used Node.js built-in test runner with simple assertions instead of Jest or Mocha.

**Rationale:** The project already uses `node --test`. Staying consistent keeps dependencies minimal and respects the project's philosophy of using platform capabilities.

**Trade-off:** Fewer features (no snapshot testing, mocking is manual), but faster test execution and zero additional dependencies.

## What I'd Do Differently With More Time

### 1. Implement Full Service Layer

I'd implement the service layer architecture described in ARCH_PROPOSAL.md, starting with the AnimalService. This would eliminate code duplication and make the codebase more maintainable. The proposal provides a complete roadmap—I'd execute it.

### 2. Fix the N+1 Query Problem

The GET `/animals` endpoint executes N+1 queries (one for animals, one per animal for latest health event). With more time, I'd refactor to use a LEFT JOIN or subquery:

```sql
SELECT 
  a.*,
  (SELECT * FROM health_events WHERE animal_id = a.id ORDER BY date DESC LIMIT 1) as latest_health_event
FROM animals a
LIMIT ? OFFSET ?
```

This is a performance optimization, not a correctness issue, so it was lower priority than the data integrity bugs.

### 3. Add Input Sanitization and Validation Library

Currently, validation is manual (`if (!name || !tag_number)`). I'd add a validation library like Joi or Zod for consistent, declarative validation with better error messages:

```javascript
const schema = z.object({
  weight_kg: z.number().positive(),
  date: z.string().regex(/^\d{4}-\d{2}-\d{2}$/),
  notes: z.string().optional()
});
```

### 4. Add Integration Tests for Paddock Count Consistency

While I fixed the bugs, I'd add explicit integration tests that verify paddock counts remain accurate through create/update/delete/move operations. This would catch regression if the transaction guards are accidentally removed.

### 5. Frontend Error Handling

The frontend currently throws generic errors. I'd add user-friendly error messages and display them in the UI:

```javascript
try {
  await api.post(`/animals/${id}/weights`, data);
} catch (error) {
  document.getElementById('error-message').textContent = 
    error.message || 'Failed to save weight';
}
```

## What I Deliberately Left Alone and Why

### 1. Paddock Capacity Validation

I did not add validation to prevent animals from being assigned to full paddocks (where `animal_count >= capacity`). 

**Why:** This is a business rule, not a critical bug. The TODO.md didn't mention it, and the requirements focused on weight tracking. It's a nice-to-have feature that could be added later based on actual farmer needs.

### 2. The N+1 Query in GET /animals

As mentioned above, this is a performance issue, not a correctness issue. The endpoint returns the correct data, just inefficiently. With the current dataset (~12 animals), the performance impact is negligible. This is a good candidate for future optimization when scale requires it.

### 3. Health Events API

The health events endpoints work correctly. I didn't add transaction safety there because they don't have dependent operations (no paddock counts to update). It's a single INSERT, which is already atomic. Adding transactions would be defensive programming without clear benefit.

### 4. Frontend UI/UX Polish

The UI is functional but basic. I didn't add:
- Loading spinners
- Success/error toast notifications  
- Form validation feedback
- Responsive design improvements
- Date range filtering for weights

**Why:** The acceptance criteria require functional weight tracking, not a polished UI. These are enhancements that could be added based on user feedback. The current UI meets all TODO.md requirements.

### 5. Authentication/Authorization

No user accounts, sessions, or permissions. Any user can view/edit all data.

**Why:** Out of scope for this assessment. The TODO.md and BRIEF.md don't mention auth. In production, this would obviously be required, but adding it here would be scope creep.

## Stack Decision

I **kept the existing stack**: Node.js, Express, SQLite, vanilla JavaScript frontend.

**Why:** The assessment stated this was acceptable and that we should justify changes if made. The current stack is appropriate for this use case:
- Simple deployment (single process, file-based DB)
- No unnecessary dependencies
- Fast development cycle
- Suitable for small-to-medium farm operations

Switching to TypeScript, React, or PostgreSQL would add complexity without clear benefit for this project's scope. The existing stack's simplicity is a feature, not a limitation.

## Final Thoughts

The most valuable work was **fixing the data integrity bugs**. The paddock count desynchronization issue would have caused real problems in production—data corruption that compounds over time and cannot be automatically repaired.

The **weight tracking feature** demonstrates end-to-end full-stack capability with proper testing, validation, and user experience.

The **architectural proposal** shows I can identify systemic issues and create actionable plans for addressing them, while demonstrating judgment about when **not** to over-engineer.

If I were joining the team, my first priorities would be:
1. Implementing the service layer (2-3 weeks)
2. Adding comprehensive integration tests (1 week)
3. Fixing the N+1 query (1 day)
4. Adding input validation library (2-3 days)

These improvements would set up the codebase for sustainable growth as the product evolves.
