---
title: Non-relational databases
section: fastapi-microservices
chapter: 6
minutes: 25
draft: true
summary: When documents fit better than tables, how to shape them, and which MongoDB libraries to use now that Motor is being retired.
---

In the book: chapter 6, *Using a Non-Relational Database* (pages 161–212).

## Key ideas

- **A document database stores JSON-like objects** (BSON in MongoDB) in collections. Documents in one collection don't need the same fields.
- **Four families of NoSQL:** key–value (Redis), document (MongoDB), wide-column (Cassandra) and graph (Neo4j, chapter 10).
- **The main design question is: embed or reference?**
  - **Embed** what you always read together and what belongs to one parent: the lines of an order.
  - **Reference** what is shared, or what grows without limit: the transactions of an account.
- **Design from the queries**, not from the objects. In a relational database you start from the data. Here you start from the questions.
- **"No schema" means the schema is in your code.** Pydantic models at the edge matter even more.
- **An ODM** (object–document mapper) does for documents what an ORM does for tables.
- `_id` is an `ObjectId`, not a string, so convert it before you send it out as JSON.

## Book vs today

- **Motor is deprecated.** MongoDB announced it in May 2025 in favour of the async API built into **PyMongo** itself: `from pymongo import AsyncMongoClient`. Its normal support ended in May 2026, with only critical fixes until May 2027. The ideas in the book's Motor section still apply, and the method names are nearly the same.
- **Beanie** now runs directly on PyMongo, and it's a good first ODM for FastAPI: async, and its documents are Pydantic models.
- MongoEngine (sync only) and ODMantic both had releases in 2026. MongoFrames' last one was in April 2025.
- **`pip install bson` is a trap.** The book suggests it, but PyMongo brings its own `bson` module, and the separate package clashes with it.
- The book compares five libraries. Read PyMongo and Beanie, and skim the rest.

## Try it

Model a bank customer with addresses, accounts and transactions as documents. What do you embed, and what do you reference? Then ask: "all transactions over 100 million, for all customers, yesterday". Is your model still good? For money, would you choose MongoDB or PostgreSQL, and why?
