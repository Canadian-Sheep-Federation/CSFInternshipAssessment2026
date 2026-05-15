# README

Hannah Snider

[Hannah_Snider@Outlook.com](Hannah_Snider@Outlook.com)

Track 2 - Fullstack

## Summary

Firstly, input validation was added to prevent an animal from being added to a paddock that does not exist.
Next, a bug causing the number of animals in a paddock to not decrease when an animal is moved from that paddock to another paddock was fixed.
New tests were then added to ensure that each API endpoint has a happy path test.
A new feature allowing the user to log the weight of an animal was added, the information of which is now displayed on the animal details pages.
Tests for the happy path of each new API endpoint, as well as for common errors, were added.

## Setup

```bash
cd app/backend
npm install
node seed.js
npm start
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

## Running tests

The test suite starts its own server and temporary SQLite database:

```bash
cd app/backend
npm test
```

## Screenshots

![Screenshot of the new weight logging function](Screenshot-WeightFunction.png "Weight Function")

## Trade-offs

I chose to implement the weight function in a new table, following the pattern established by the existing health event logging function.

## Limitations

The database can only be accessed by one user at a time, preventing the app from scaling.

## Next Steps

My next steps would be to decouple the database access code from the control layer.
