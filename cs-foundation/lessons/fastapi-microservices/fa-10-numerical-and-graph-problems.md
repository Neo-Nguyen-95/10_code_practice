---
title: Numerical, symbolic and graph problems
section: fastapi-microservices
chapter: 10
minutes: 25
draft: true
summary: Serve data work through an API without blocking it, stream reports, and know when GraphQL or a graph database is the right tool.
---

In the book: chapter 10, *Solving Numerical, Symbolic, and Graphical Problems* (pages 325–360).

## Key ideas

This is the chapter closest to data work: the API as a way to deliver analysis.

- **Computation blocks.** A pandas aggregation inside `async def` freezes every other request (chapter 2). Small ones belong in a `def` endpoint, big ones in a worker or a scheduled job that saves the result.
- **Send summaries, not DataFrames.** Convert to plain types and describe the result with a response model. NumPy's number types aren't JSON types.
- **Reports as files:** write the CSV, XLSX or PNG to memory (`io.BytesIO`) and return it with a `Content-Disposition` header, so the browser saves it under a good name.
- **Uploads:** use `UploadFile`, which moves big files to disk instead of keeping them in memory. Check the size and the type before you read it.
- **Workflows:** Celery can chain tasks (`chain`), run them side by side (`group`), and join them (`chord`).
- **GraphQL** lets the client choose the fields and combine several objects in one request. The price is harder caching, harder access control, and expensive queries you didn't plan for.
- **A graph database** (Neo4j) stores relationships as first-class data. Good for "which accounts are connected to this one within three transfers?", the kind of question fraud teams ask.

## Book vs today

- **Never give user input to `sympify()`.** It uses `eval()`, so a formula can run code on your server. Cleaning the string first, as the book suggests, isn't reliable protection.
- **GraphQL:** FastAPI's docs recommend **Strawberry**, which is built on type hints. The package that connects Graphene to Starlette hasn't had a release since 2022.
- **Scheduled data workflows** are the job of an orchestrator such as Airflow (Phase 5 of the learning path). Celery is for work started by a request.
- **Neo4j:** pass values as Cypher parameters, never by building the query string. It's the same mistake as SQL injection.
- Piccolo is still maintained, but SQLAlchemy is what teams and job ads ask for.

## Try it

Think of a report that somebody at work waits for. Would you build it as an endpoint that computes it, an endpoint that reads a stored result, or a scheduled file? Decide from two numbers: how long it takes, and how old the data may be.
