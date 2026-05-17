# Fullstack Site Audit

## What issues do you find?

1. Wrong pagination offset in (`routes/animals.js line 11`)

2. animal_count not decremented when paddock changes (`routes/animals.js` lines 65–71)

3. Health event form doesn't disable the submit button while posting
    - A user can click "Log Event" multiple times quickly and submit duplicate events before the first response returns.

4. `animals.html` shows `paddock_id` (a number) instead of the paddock name (line 66)

5. `animals.js` `POST` method returns 200 error code instead of 201 error code. (line 44) 

6. No UI to **create** animals even though the `POST /api/animals` route exists.

7. No `PUT` or `DELETE` tests for existing animal routes.

8. No UI to **delete** an animal even though route exists.

9. `server.js` — `module.exports` is set twice (lines 31–32)

10. No guard when animalId is null (`animal-detail.html` line 50–53)

11. No error handling in frontend async functions
    - `loadAnimals()`, `load()`, `loadEvents()` have no `try/catch`. If the API fails, the page silently stays on "Loading…" with no feedback to the user.

12. XSS vulnerability in the frontend
    - Security issue but isn't urgent since the app is internal and doesn't have authentication.

13. Health events: no validation that `date` is a valid date
    - `POST /events` accepts any string. 
    - Not insanely urgent since frontend submits through a datetime-picker, but still bad practice.

14. Health events: no UI to **delete** an event

15. No UI to **create** paddocks even though the `POST /api/paddocks` route exists.

16. `paddocks.js` — `capacity` of `0` is treated as missing. The conditional treats `0` as falsy. No check for negative capacity. (line 12)

17. No UI to **update** a paddock.

18. No `PUT` or `DELETE` routes for paddocks.

19. No authentication or authorization middleware. Anyone can access any API route and modify data.

20. Lack of eperation of concerns in backend API. (Architecutral change)


## What would you fix first, and why?

The first bug I would fix is the pagination offset because the it's on of the first bugs a user would encounter when using the app affecting the current functionality of the application. It is also a quick fix with a high impact. 

In my audit list, I prioritized the user facing bugs affecting current functionality, issues causing data corruption, issues affecting the core functionality, and quick fixes with high impact. Certain issues were prereq for others. For example, you don't really need to prioritize PUT and DELETE animal route tests until UI for updates is implemented, and even then, you would want such a change added right before you implement the UI. 

## What would you leave for later?
Issues 13 - 19

I've placed the UI issues regarding updating, and deleting health events and paddocks on a lower priority because they do not affect the basic current functionality of the application, and even though the core intended purpose of the application is to manage livestock, paddocks are logically less frequently created or deleted than animals and health events. 

