# FastAPI Microservices

Interactive lessons for the **FastAPI Microservices** page of the [tracker](../../tracker/README.md). They follow *Building Python Microservices with FastAPI* by Sherwin John C. Tragura (Packt, 2022; the PDF is in `docs/books/`), one chapter at a time.

The book builds a different demo app in each chapter. These lessons build **one** service from start to finish: a small **bank API** with accounts and transfers. The prose and the code are written for these lessons. Read the book for the longer walkthroughs.

**The book is from 2022**, and FastAPI has moved on. The lessons teach today's FastAPI, and each one says what has changed: a *Book vs today* section shows what to write instead when you follow the book, and which of its habits not to copy.

## Start the app with FastAPI

The exercises run real FastAPI, SQLAlchemy and PyMongo, so the tracker needs a few more packages. They're listed in [requirements.txt](../../tracker/requirements.txt). From the repository root:

```bash
uv run --with-requirements cs-foundation/tracker/requirements.txt streamlit run cs-foundation/tracker/app.py
```

The first start downloads the packages, and later starts reuse them. If one is missing, its exercises show this command again, and everything else keeps working.

**No servers needed:** the database exercises use SQLite in a temporary file (chapter 5) and `mongomock`, a MongoDB stand-in in memory (chapter 6). The queue in chapter 8 is a plain Python one. The challenges use the real PostgreSQL, MongoDB and Kafka, in Docker.

## Four kinds of practice

| Kind | What you do | When it counts as solved |
|---|---|---|
| **Quick check** | Predict what an endpoint does, or spot the mistake | The right answer |
| **Write to spec** | Write or fix a small API. The tests send it real requests | All tests pass |
| **Refactor** | The API works, but its structure is poor. Improve it | All tests still pass **and** all checks pass |
| **Challenge** | Build the same service for real in `practice/fastapi/bank_api/`, outside the app | You tick every step |

Your code runs in a separate Python process on your computer, with a 10-second limit. The tests use FastAPI's `TestClient`, which calls your app directly: no server, no port, no network.

## How to study a chapter

1. Skim the chapter in the book, then open the lesson here.
2. For each exercise: read the tests first (they're the spec), plan in plain words, then code in small steps, pressing **Run tests** often.
3. Use **Hint** one at a time. **Show solution** unlocks after your first run.
4. Do the challenge. The exercises teach one idea each, and the challenge is where they come together.
5. A week later, press **Reset to starter** and redo the exercises without hints.

## Roadmap

| Chapter | Lesson | Status |
|---|---|---|
| 1. Setting Up FastAPI for Starters | `fa-01-requests-and-responses.md` | **Interactive**: 4 quizzes, 4 exercises, 1 challenge |
| 2. Exploring the Core Features | `fa-02-core-features.md` | **Interactive**: 3 quizzes, 4 exercises, 1 challenge |
| 3. Investigating Dependency Injection | `fa-03-dependency-injection.md` | **Interactive**: 3 quizzes, 4 exercises, 1 challenge |
| 4. Building the Microservice Application | `fa-04-building-the-microservice.md` | **Interactive**: 4 quizzes, 4 exercises, 1 challenge |
| 5. Connecting to a Relational Database | `fa-05-relational-databases.md` | **Interactive**: 3 quizzes, 4 exercises, 1 challenge |
| 6. Using a Non-Relational Database | `fa-06-non-relational-databases.md` | **Interactive**: 3 quizzes, 4 exercises, 1 challenge |
| 7. Securing the REST APIs | `fa-07-security.md` | **Interactive**: 5 quizzes, 4 exercises, 1 challenge |
| 8. Coroutines, Events, and Message-Driven Transactions | `fa-08-async-events-and-messaging.md` | **Interactive**: 5 quizzes, 4 exercises, 1 challenge |
| 9. Utilizing Other Advanced Features | `fa-09-other-advanced-features.md` | **Interactive**: 4 quizzes, 4 exercises, 1 challenge |
| 10. Numerical, Symbolic, and Graphical Problems | `fa-10-numerical-and-graph-problems.md` | Outline |
| 11. Adding Other Microservice Features | `fa-11-other-microservice-features.md` | Outline |

**Outline** lessons have the key ideas and what has changed since the book, but no exercises yet. Exercise ideas for them are in the [learning app roadmap](../../../docs/learning-app-roadmap.md). To turn one into an interactive lesson, add `quiz` and `py-exercise` blocks (with `packages: fastapi httpx2`) and remove `draft: true`. The format is in the [lessons README](../README.md).
