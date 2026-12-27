---
title: Relational databases
section: fastapi-microservices
chapter: 5
minutes: 30
draft: true
summary: One engine per process, one session per request, a repository around the queries, and a transaction around everything that belongs together.
---

In the book: chapter 5, *Connecting to a Relational Database* (pages 107–160).

## Key ideas

- **An ORM maps classes to tables** and rows to objects. You still need to know SQL: the ORM writes it, but you answer for it.
- **SQLAlchemy has three parts to know:** the **engine** (a pool of connections, one per process), the **session** (one unit of work, one per request), and the **models**.
- **A transaction is all or nothing.** Taking money from one account and adding it to another is one transaction, with one `commit()`.
- **The repository** is the only place that knows about the ORM. Everything above it asks for accounts, not for rows.
- **Relationships and loading:** by default, related rows are loaded when you first touch them. In a loop, that means one query per row: the **N+1 problem**.
- **CQRS** separates the code that reads from the code that writes, because they often need different models and different speeds. It earns its cost when the two sides really differ.

## Book vs today

- **SQLAlchemy 2** changed the style: `Mapped[int] = mapped_column(...)` for models, and `session.execute(select(Account))` instead of `session.query(Account)`.
- **One session per request**, through a `yield` dependency (chapter 3). The book recommends one per `APIRouter`, but sharing a session between requests mixes their transactions.
- **Pydantic reads ORM objects** with `model_config = ConfigDict(from_attributes=True)`. It used to be `orm_mode`.
- **The other ORMs:** GINO's last release was in 2020, so skip that section. Pony and Peewee are still maintained. For a new service, choose SQLAlchemy, or **SQLModel** on top of it, by the author of FastAPI.
- **Drivers:** `psycopg` 3 works in both sync and async code. `asyncpg` is async only.
- **Async is optional.** Sync SQLAlchemy in `def` endpoints is simple and fast enough for most services. With async, load relationships explicitly (`selectinload`), because loading them on first touch doesn't work there.
- **Create tables with migrations** (Alembic), not with `create_all()` at startup.

## Try it

Two transfers read the same balance at the same moment, both see 100, and both take out 80. Write down the order of the steps that makes this possible. Then look up `SELECT … FOR UPDATE`: which step does it change?
