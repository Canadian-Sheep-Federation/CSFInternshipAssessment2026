# RETRO.md

## Retrospective

One of the main trade-offs I made during this assessment was prioritising correctness and maintainability improvements over larger architectural refactors. The application is relatively small, so I focused first on fixing issues that could lead to inconsistent data or broken functionality, such as paddock count synchronization, pagination issues, and paddock capacity validation.

For the new weight tracking feature, I chose to follow the existing Express + SQLite structure rather than introducing a completely new stack or framework. This kept the implementation consistent with the existing codebase and reduced unnecessary complexity during the assessment timeframe.

With more time, I would refactor the backend into a clearer layered architecture using services or repositories to separate business logic from route handlers. I would also introduce database transactions for multi-step paddock update operations to improve reliability and consistency.

I deliberately left the frontend styling mostly unchanged because the primary focus of the assessment appeared to be backend correctness, feature implementation, testing, and code quality rather than UI redesign. Instead, I focused on integrating the new feature cleanly into the existing interface while keeping the user experience simple and functional.
