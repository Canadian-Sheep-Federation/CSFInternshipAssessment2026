# Code Review Audit

## Overview
In this document I will be looking at the code, before any changes to it, and checking for bugs or design problems.

I ran **npm test** and all pset tests pass.
After running **npm audit**, 0 vulnerabilities were found.

Adding health events seem fine.

## Issues
Looking at my local host, I see a list of the padock names and how many animals they hold, however, when looking at the list of animals, the paddocks names are displayed as their id numbers (9,10,11), with no numbers to associate them with in the paddock list window. So there is no clear way to tell, exactly which animal is placed where.

The animal display could use some improvement, since the pages have overlaps between them. There seems to be an issue related to this in **animals.js** and the pagination in the get fucntion.

For the PUT function in **animals.js**, the number is increased in the new paddock, but there is no funciton to decrease the old one, causing a consistency bug. 

I see that this code base is also missing some error and validation handling, which would help with debbugging in the future. By using postman, I was able to add new paddocks with negative capacities as well as string capacities, which could've been flagge by data validation techniques.

## Fixing

I would start by fixing the bugs inside **animals.js**, which would fix the pagination error and the PUT function bugs

Then, I would fix the display the paddock names: I will be adding queries which fetch the names of the paddocks from their ids, instead of displaying their ids.

Finally I would add some error handling to parts of the code base, just to prepare for future cases.

Now, something I would fix later would be the database schema. There are some data points that could be stored in a different way like the animal count, which we could get from the animal table, instead of actually storing it in the paddock table. This could reduce redundancies, but changing a database schema is risky and take a lot of time. Which is why I would leave it for later.