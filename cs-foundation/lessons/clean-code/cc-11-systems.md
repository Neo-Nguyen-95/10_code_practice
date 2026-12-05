---
title: Systems
section: clean-code
chapter: 11
minutes: 15
draft: true
summary: Separate building a system from using it, inject dependencies, grow the architecture step by step, and keep cross-cutting concerns out of the domain.
---

## Key ideas

- **Separate construction from use.** Starting up (creating objects and wiring them together) is a different concern from the runtime logic. Don't mix `if self._service is None: self._service = Service()` (lazy creation) all through the domain code.
- **Move construction to `main`:** build the object graph in one place, and hand ready-made objects to the rest of the app. Use **factories** when the app decides *when* to create something.
- **Dependency injection:** an object receives its dependencies instead of finding or creating them.
- **Scaling up:** systems can **grow incrementally** if concerns are kept separate. You don't need the perfect architecture up front ("Big Design Up Front"), only one that keeps change cheap.
- **Cross-cutting concerns** (persistence, transactions, security, logging) shouldn't be tangled into every domain class. Keep the domain logic as plain objects and add those concerns from the outside.
- **Use standards wisely**, when they add real value. Domain-specific languages can make code read like the domain.
- *Use the simplest thing that can possibly work.*

## In Python

- A `main()` or an app factory (`create_app(config)` in Flask or FastAPI) is the construction site. Everything else receives its collaborators as arguments.
- **Decorators** and **context managers** are Python's light tools for cross-cutting concerns: `@retry`, `@log_calls`, `with transaction():`. The domain functions stay clean.
- FastAPI's `Depends(...)` is dependency injection built into a framework.
- Keep domain code free of framework imports (plain classes and dataclasses), so it's easy to test and to move.

## Try it

Search your code for objects created inside functions that also use them (`Client()`, `Session()`). Could they be passed in instead?
