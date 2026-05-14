# Retrospective

## What trade-offs did you make?

I kept input validation in the control layer, rather than implementing it in the database itself.
I implemented the weight logging function in a new table, following the pattern established by the existing health event logging function.

## What would you do differently with more time?

I would refactor the app to use an MVC architecture. I would also implement a database access microservice to prevent multiple users from writing to the database at the same time.

## Is there anything in the codebase you deliberately left alone and why?

I did not fix the bug in animals.html with the page change buttons. I did this because the bug does not affect the functionality of the app.