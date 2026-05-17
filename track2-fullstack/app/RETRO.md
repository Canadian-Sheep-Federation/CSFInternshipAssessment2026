# Retrospective — FarmTracker

Overall, I think the main trade-off I made was prioritising getting "main" features working correctly over building a more structured architecture from the start. The app works end-to-end, but a lot of logic ended up living inside the route handlers, which makes the backend a bit more tightly coupled than I would ideally want.

If I had more time, I would definitely refactor the backend into a proper service layer. Right now, database queries, validation, and business logic are all mixed together in the same files. Splitting that up would make the code easier to test and extend, especially if the project grew larger or more people worked on it.

Another thing I would improve is error handling consistency. While basic validation and 404 checks are in place, a more unified approach (like shared middleware or helper functions) would make the behaviour more consistent across endpoints.

I also deliberately left the frontend fairly simple. It gets the job done, but I focused more on functionality than polish or UX improvements. Things like loading states, better layout structure, and form feedback could definitely be improved.

To conclude, I think the project is solid in terms of functionality, but there is clear room to improve structure and maintainability.