# Retrospective

## Trade-offs
1. Inline forms vs. modal-based UI

I changed the inline forms for modal forms for a cleaner UI. In order to be able to fit both health events and weight tables in one page without cluttering it making them share the space with the forms, I made them into modals triggered by buttons. For a cleaner UI I used a more complex front end code. This approach scales better as more features are added to the page.

2. Removal of animal_count in schema vs. more complex queries

In order to avoid breaches in data integrity, I removed **animal_count** from the database schema and made it so tha it was dynamically calculated from the animal table. This was the biggest architectural improvement for me. For a more reliable animal count I added more complex queries to the code base.

## Done differently?
Something I would've done differently would be to add some functionalities to the paddock page, like making more interactve and turning the paddock pages into buttons, where one could press them and get the information on the animals placed in said paddocks. A list similar to the one in animals except it would be filtered by the paddocks.

## Deliberately left alone
Something I deliberately left alone was the paddock page. I did so, because of the scope of the project. I wanted to focus more on the requirerments before moving onto UI improvements, but given more time and some discussion about the look of the website I would have probably added the feature listed above as well.