# Retro

For this assessment, I prioritized getting a working API, tests, and a basic frontend in place. I started with the backend because the database and endpoints needed to be solid before the UI could use them. After that, I added tests for the main weight tracking cases, then added the simple weight history section on the animal detail page.

I avoided a large refactor because it would add risk without being required for the feature. The current route files are not perfect, but changing the whole backend structure at the same time as adding weight tracking would make bugs harder to spot. I kept the changes smaller so the new behavior was easier to review.

With more time, I would split the backend into routes, services, and data access files. I would also add better frontend error messages for failed form submissions, improve the weight history display a bit, and add more seed data so the feature is easier to demo right away.

I deliberately left the existing paddock count logic and most of the old frontend structure alone. Those areas already worked for the current task, and changing them would have been extra scope. I also kept the UI basic so it matched the rest of the app instead of making one section feel different.
