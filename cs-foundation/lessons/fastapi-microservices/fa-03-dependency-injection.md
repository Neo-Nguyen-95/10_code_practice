---
title: Dependency injection
section: fastapi-microservices
chapter: 3
minutes: 100
summary: Let FastAPI hand each endpoint what it needs, guard whole routers, clean up resources reliably, and build layers you can test without a database.
---

## How to use this lesson

**Dependency injection** is a long name for a simple habit: *a function receives what it needs, instead of creating or finding it*. FastAPI has it built in, and most of the structure of a real FastAPI service is built on it.

- **In the book:** chapter 3, *Investigating Dependency Injection* (pages 47–76).
- **You've met the idea before:** the Clean Code chapter 11 outline calls it "separate construction from use".

As before: read the tests first, use hints one at a time, and redo each exercise from the starter a week later.

## 1. `Depends`: ask, and you shall receive

Three endpoints need the same two query parameters, with the same limits. Instead of repeating them, put them in a function and **depend** on it:

```python
from typing import Annotated
from fastapi import Depends, Query

def date_range(start: date, end: date):
    if end < start:
        raise HTTPException(status_code=400, detail="end is before start")
    return start, end

DateRange = Annotated[tuple[date, date], Depends(date_range)]

@app.get("/transactions")
def list_transactions(period: DateRange): ...

@app.get("/fees")
def list_fees(period: DateRange): ...
```

For each request, FastAPI calls `date_range` first and passes the result in. A dependency is a normal function with the same powers as an endpoint: it can read the path, query, headers and body, it can raise `HTTPException`, and it shows up in `/docs`.

- Write `Depends(date_range)`, **without** brackets after the name. You hand over the function, and FastAPI calls it.
- The name `DateRange` is a type alias. Every endpoint can use it, and it works in your editor too.
- **A class works as well**, because calling a class creates an object: `Annotated[Pagination, Depends()]` uses the class itself.

```py-exercise
title: One pagination for every list
kind: spec
packages: fastapi httpx2
hint: A class is a good fit, because the two numbers belong together. FastAPI reads the parameters of its `__init__`, exactly like those of an endpoint.
hint: A dataclass works too: `@dataclass class Pagination:` with the fields `page: Annotated[int, Query(ge=1)] = 1` and `size: Annotated[int, Query(ge=1, le=50)] = 10`.
hint: Page 1 starts at index 0, so the start is `(page - 1) * size`. Give the class a method `cut(items)`.
hint: In the endpoints: `pagination: Annotated[Pagination, Depends()]`.
`/accounts` and `/transfers` both return everything. Write **one** dependency named `Pagination` and use it in both:

- `page`: 1 or more, default 1
- `size`: 1 to 50, default 10
- anything else is a 422
- a page after the end is an empty list, not an error
--- starter
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, FastAPI, Query

app = FastAPI()

ACCOUNTS = [f"account-{number}" for number in range(1, 26)]
TRANSFERS = [f"transfer-{number}" for number in range(1, 101)]


@app.get("/accounts")
def list_accounts():
    return ACCOUNTS


@app.get("/transfers")
def list_transfers():
    return TRANSFERS
--- tests
from fastapi.testclient import TestClient

client = TestClient(app)


def test_defaults_to_the_first_ten():
    assert client.get("/accounts").json() == [f"account-{number}" for number in range(1, 11)]
    assert len(client.get("/transfers").json()) == 10


def test_second_page():
    response = client.get("/transfers", params={"page": 2, "size": 3})
    assert response.json() == ["transfer-4", "transfer-5", "transfer-6"]


def test_last_page_can_be_shorter():
    assert len(client.get("/accounts", params={"page": 3}).json()) == 5


def test_after_the_end_is_empty():
    response = client.get("/accounts", params={"page": 99})
    assert response.status_code == 200
    assert response.json() == []


def test_limits_apply_to_both_lists():
    for path in ("/accounts", "/transfers"):
        for bad in ({"page": 0}, {"size": 0}, {"size": 51}):
            assert client.get(path, params=bad).status_code == 422, f"{path} accepted {bad}"


def test_both_endpoints_share_one_dependency():
    shared = {
        dependency.call
        for route in app.routes
        if getattr(route, "path", None) in ("/accounts", "/transfers")
        for dependency in route.dependant.dependencies
    }
    assert shared == {Pagination}
--- solution
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, FastAPI, Query

app = FastAPI()

ACCOUNTS = [f"account-{number}" for number in range(1, 26)]
TRANSFERS = [f"transfer-{number}" for number in range(1, 101)]


@dataclass
class Pagination:
    page: Annotated[int, Query(ge=1)] = 1
    size: Annotated[int, Query(ge=1, le=50)] = 10

    def cut(self, items):
        start = (self.page - 1) * self.size
        return items[start : start + self.size]


@app.get("/accounts")
def list_accounts(pagination: Annotated[Pagination, Depends()]):
    return pagination.cut(ACCOUNTS)


@app.get("/transfers")
def list_transfers(pagination: Annotated[Pagination, Depends()]):
    return pagination.cut(TRANSFERS)
```

## 2. Dependencies of dependencies

A dependency can have its own dependencies. FastAPI works out the whole tree and calls it from the bottom up:

```python
def get_token(authorization: Annotated[str, Header()]): ...
def get_current_user(token: Annotated[str, Depends(get_token)]): ...
def require_admin(user: Annotated[User, Depends(get_current_user)]): ...
```

```diagram
title: One request: each dependency runs once, even when two others need it
digraph {
  rankdir=LR;
  session [label="get_session"];
  user [label="get_current_user"];
  repo [label="get_repository"];
  endpoint [label="read_account"];
  session -> user;
  session -> repo;
  user -> endpoint;
  repo -> endpoint;
}
```

In the picture, both the user lookup and the repository need a database session. FastAPI calls `get_session` **once per request** and gives both of them the same result. That's exactly what you want: one request, one session, one transaction.

The cache lasts for **one request only**. The next request gets a new session.

```quiz
`get_session` is used by two other dependencies of the same endpoint. Two clients each call that endpoint once. How many times does `get_session` run?
- [ ] Once: the result is cached for the life of the app
- [x] Twice: once per request
- [ ] Four times: once for every place it's used
- [ ] It depends on the number of worker processes
> The result is shared inside one request and thrown away afterwards. If you really need a fresh value each time inside one request, write `Depends(get_session, use_cache=False)`.
```

## 3. Guards: dependencies for a whole router

Sometimes you want the check but not a value. Then put the dependency in the decorator, on the router, or on the whole app:

```python
@app.delete("/cards/{card_id}", dependencies=[Depends(require_admin)])   # one endpoint
router = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])  # a router
app = FastAPI(dependencies=[Depends(check_maintenance_mode)])               # everything
```

**Guard the router, not each endpoint.** With one guard per endpoint, forgetting one leaves an open door, and nothing fails to warn you. With a guard on the router, a new endpoint is protected before you've thought about it.

The opposite mistake is a guard on a level that's too high. If the login check covers the whole app, then nobody can reach `/login`.

```py-exercise
title: Guard the whole router
kind: spec
packages: fastapi httpx2
hint: Read the header with `x_api_key: Annotated[str | None, Header()] = None`. FastAPI maps it to `X-API-Key`. With a default of `None`, you decide what happens when it's missing.
hint: `secrets.compare_digest(a, b)` compares two strings in constant time, so an attacker can't learn the key from tiny differences in response time.
hint: `raise HTTPException(status_code=401, ...)` for a missing key and for a wrong key. Then `APIRouter(prefix="/accounts", dependencies=[Depends(require_api_key)])`.
Only partner systems with the key may use the `/accounts` endpoints:

- Write `require_api_key`, which checks the `X-API-Key` header against `API_KEY`. A missing or wrong key is a **401**.
- Protect `accounts_router` with it, in **one** place.
- `/health` stays open, because the monitoring system has no key.

The last test adds a new endpoint to your router and expects it to be protected already.
--- starter
import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException

API_KEY = "partner-key-123"

accounts_router = APIRouter(prefix="/accounts")


@accounts_router.get("")
def list_accounts():
    return [{"id": 1, "owner": "Lan"}]


@accounts_router.delete("/{account_id}", status_code=204)
def close_account(account_id: int):
    return None


app = FastAPI()
app.include_router(accounts_router)


@app.get("/health")
def health():
    return {"status": "ok"}
--- tests
from fastapi.testclient import TestClient

client = TestClient(app)
GOOD_KEY = {"X-API-Key": API_KEY}


def test_the_right_key_opens_the_door():
    assert client.get("/accounts", headers=GOOD_KEY).status_code == 200
    assert client.delete("/accounts/1", headers=GOOD_KEY).status_code == 204


def test_a_missing_key_is_401():
    assert client.get("/accounts").status_code == 401
    assert client.delete("/accounts/1").status_code == 401


def test_a_wrong_key_is_401():
    assert client.get("/accounts", headers={"X-API-Key": "guess"}).status_code == 401


def test_health_needs_no_key():
    assert client.get("/health").status_code == 200


def test_new_endpoints_are_protected_from_the_start():
    @accounts_router.get("/export")
    def export():
        return "everything"

    new_app = FastAPI()
    new_app.include_router(accounts_router)
    new_client = TestClient(new_app)
    assert new_client.get("/accounts/export").status_code == 401
    assert new_client.get("/accounts/export", headers=GOOD_KEY).status_code == 200
--- solution
import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException

API_KEY = "partner-key-123"


def require_api_key(x_api_key: Annotated[str | None, Header()] = None):
    if x_api_key is None or not secrets.compare_digest(x_api_key.encode(), API_KEY.encode()):
        raise HTTPException(status_code=401, detail="Missing or wrong API key")


accounts_router = APIRouter(prefix="/accounts", dependencies=[Depends(require_api_key)])


@accounts_router.get("")
def list_accounts():
    return [{"id": 1, "owner": "Lan"}]


@accounts_router.delete("/{account_id}", status_code=204)
def close_account(account_id: int):
    return None


app = FastAPI()
app.include_router(accounts_router)


@app.get("/health")
def health():
    return {"status": "ok"}
```

A real service reads the key from its settings, never from the source code. Chapter 4 covers settings, and chapter 7 covers proper logins.

## 4. Layers: repository, service, endpoint

So far the endpoints did everything. In a service that lives for years, three jobs are kept apart:

| Layer | Its one job | Knows about |
|---|---|---|
| **Endpoint** | HTTP: read the request, choose the status code | The service |
| **Service** | The business rules: "a transfer needs enough money" | The repository |
| **Repository** | Storage: get and save | The database |

Each layer receives the one below it, and `Depends` does the wiring:

```python
def get_repository() -> CardRepository:
    return PostgresCardRepository(...)

def get_service(repository: Annotated[CardRepository, Depends(get_repository)]) -> CardService:
    return CardService(repository)

@app.post("/cards/{card_id}/block")
def block_card(card_id: int, service: Annotated[CardService, Depends(get_service)]):
    return service.block(card_id)
```

What does this buy you? **You can swap a layer.** In a test, you replace the database with a dict by changing one entry:

```python
app.dependency_overrides[get_repository] = lambda: FakeCardRepository()
```

Every endpoint that needs a repository, directly or through a service, now gets the fake one. No database, no mocking library, no patching.

**Don't build the layers too early.** For an app with four endpoints and no rules, a service class that only passes calls along is extra code to read. Add the service layer when there's a real rule to put in it.

```py-exercise
title: Three layers, and a test without the database
kind: spec
packages: fastapi httpx2
hint: Start at the bottom: `get_repository()` returns `SlowDatabaseRepository()`. The tests replace this function, so everything must get its repository through it.
hint: `class TransferService` takes the repository in `__init__`. Its `transfer(from_id, to_id, amount)` calls `get_balance` and `save_balance`, and raises `InsufficientFunds`.
hint: `get_service` has one parameter: `repository: Annotated[SlowDatabaseRepository, Depends(get_repository)]`. The endpoint depends on `get_service`.
hint: The endpoint catches `InsufficientFunds` and raises a 409. The service must not import or mention HTTP.
The endpoint below creates its own repository, so it can't be tested without a (pretend) database that always fails. Restructure it:

- `get_repository()` returns the repository
- `TransferService(repository)` has a method `transfer(from_id, to_id, amount)`, which raises `InsufficientFunds` if there isn't enough money. It must work **without** FastAPI
- `get_service(...)` builds the service from the injected repository
- `POST /transfers` uses the service: 201 on success, 409 if there isn't enough money

The tests swap in `FakeRepository` with `app.dependency_overrides`.
--- starter
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field


class InsufficientFunds(Exception):
    pass


class SlowDatabaseRepository:
    """Stands in for a real database, which isn't available in tests."""

    def get_balance(self, account_id):
        raise ConnectionError("no database here")

    def save_balance(self, account_id, balance):
        raise ConnectionError("no database here")


class Transfer(BaseModel):
    from_id: int
    to_id: int
    amount: int = Field(gt=0)


app = FastAPI()


@app.post("/transfers", status_code=201)
def create_transfer(transfer: Transfer):
    repository = SlowDatabaseRepository()
    balance = repository.get_balance(transfer.from_id)
    if balance < transfer.amount:
        raise HTTPException(status_code=409, detail="Not enough money")
    repository.save_balance(transfer.from_id, balance - transfer.amount)
    repository.save_balance(transfer.to_id, repository.get_balance(transfer.to_id) + transfer.amount)
    return transfer
--- tests
from fastapi.testclient import TestClient


class FakeRepository:
    def __init__(self, balances):
        self.balances = balances

    def get_balance(self, account_id):
        return self.balances[account_id]

    def save_balance(self, account_id, balance):
        self.balances[account_id] = balance


def send(repository, amount):
    app.dependency_overrides[get_repository] = lambda: repository
    try:
        body = {"from_id": 1, "to_id": 2, "amount": amount}
        return TestClient(app).post("/transfers", json=body)
    finally:
        app.dependency_overrides.clear()


def test_the_endpoint_moves_the_money():
    repository = FakeRepository({1: 100, 2: 0})
    assert send(repository, amount=40).status_code == 201
    assert repository.balances == {1: 60, 2: 40}


def test_the_endpoint_answers_409():
    repository = FakeRepository({1: 100, 2: 0})
    assert send(repository, amount=101).status_code == 409
    assert repository.balances == {1: 100, 2: 0}


def test_the_service_works_without_fastapi():
    repository = FakeRepository({1: 100, 2: 0})
    TransferService(repository).transfer(1, 2, 100)
    assert repository.balances == {1: 0, 2: 100}


def test_the_service_raises_a_bank_error():
    repository = FakeRepository({1: 100, 2: 0})
    try:
        TransferService(repository).transfer(1, 2, 101)
    except InsufficientFunds:
        assert repository.balances == {1: 100, 2: 0}
        return
    raise AssertionError("expected InsufficientFunds")


def test_the_real_app_still_uses_the_database():
    assert isinstance(get_repository(), SlowDatabaseRepository)
--- solution
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field


class InsufficientFunds(Exception):
    pass


class SlowDatabaseRepository:
    """Stands in for a real database, which isn't available in tests."""

    def get_balance(self, account_id):
        raise ConnectionError("no database here")

    def save_balance(self, account_id, balance):
        raise ConnectionError("no database here")


class TransferService:
    def __init__(self, repository):
        self.repository = repository

    def transfer(self, from_id, to_id, amount):
        balance = self.repository.get_balance(from_id)
        if balance < amount:
            raise InsufficientFunds(f"{from_id} has {balance}, needs {amount}")
        self.repository.save_balance(from_id, balance - amount)
        self.repository.save_balance(to_id, self.repository.get_balance(to_id) + amount)


def get_repository():
    return SlowDatabaseRepository()


def get_service(repository: Annotated[SlowDatabaseRepository, Depends(get_repository)]):
    return TransferService(repository)


class Transfer(BaseModel):
    from_id: int
    to_id: int
    amount: int = Field(gt=0)


app = FastAPI()


@app.post("/transfers", status_code=201)
def create_transfer(transfer: Transfer, service: Annotated[TransferService, Depends(get_service)]):
    try:
        service.transfer(transfer.from_id, transfer.to_id, transfer.amount)
    except InsufficientFunds:
        raise HTTPException(status_code=409, detail="Not enough money")
    return transfer
```

One thing is still missing: if the second `save_balance` fails, the money has left one account and arrived nowhere. The two saves must succeed or fail **together**, which is what a database *transaction* is for. That brings us to cleaning up.

## 5. `yield`: always clean up

A database session has to be closed, even when the request fails. A dependency with `yield` has a "before" and an "after":

```python
def get_session():
    session = SessionLocal()      # before: runs ahead of the endpoint
    try:
        yield session             # the endpoint gets this value
    except Exception:
        session.rollback()        # the endpoint (or the code it called) raised
        raise                     # always pass the error on
    finally:
        session.close()           # runs in every case
```

It works like a `with` block around your endpoint. Two rules to remember:

- **Re-raise.** If you catch the exception and don't `raise`, the client gets a 500 and your log shows **nothing**. Those are the worst bugs to find.
- **Commit before the response, not after it.** By default, the code after `yield` runs *after* the response has been sent. If you put `session.commit()` there and it fails, the client has already been told "201 Created". Call `commit()` in the endpoint or the service. (Alternatively, `Depends(get_session, scope="function")` runs the "after" part before the response is sent.)

```quiz
What's wrong with this dependency?

~~~python
def get_session():
    session = SessionLocal()
    yield session
    session.close()
~~~
- [ ] Nothing: `close()` always runs after the response
- [x] If the endpoint raises, `close()` never runs and the connection leaks
- [ ] A dependency can't use `yield`
- [ ] It must be `async def`
> The exception is raised at the `yield` line, so the lines after it are skipped. Each failed request then keeps a connection, until the pool is empty and the whole service stops. The bug is invisible until errors become frequent, which is the worst moment. `try` / `finally` fixes it.
```

```py-exercise
title: A session that always cleans up
kind: spec
packages: fastapi httpx2
hint: The shape is `try: yield session`, then `except Exception:`, then `finally:`.
hint: In `except`: roll back, then a bare `raise`. That passes the same exception on, so a 409 stays a 409.
hint: The endpoint already calls `commit()`. The dependency shouldn't commit.
`get_session` opens a session and forgets about it. Finish it, so that:

- after a successful request, the session is closed
- if the endpoint raises **anything**, the session is rolled back first and then closed
- the client still gets the original error (the 409 stays a 409)

`EVENTS` records what happened to the session.
--- starter
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

EVENTS = []


class Session:
    def __init__(self):
        EVENTS.append("open")

    def commit(self):
        EVENTS.append("commit")

    def rollback(self):
        EVENTS.append("rollback")

    def close(self):
        EVENTS.append("close")


def get_session():
    yield Session()


app = FastAPI()


@app.post("/transfers")
def create_transfer(amount: int, session: Annotated[Session, Depends(get_session)]):
    if amount > 100:
        raise HTTPException(status_code=409, detail="Not enough money")
    if amount == 13:
        raise RuntimeError("a bug nobody expected")
    session.commit()
    return {"amount": amount}
--- tests
from fastapi.testclient import TestClient

client = TestClient(app, raise_server_exceptions=False)


def send(amount):
    EVENTS.clear()
    return client.post("/transfers", params={"amount": amount})


def test_success_commits_and_closes():
    assert send(50).status_code == 200
    assert EVENTS == ["open", "commit", "close"]


def test_http_error_rolls_back_and_closes():
    response = send(500)
    assert EVENTS == ["open", "rollback", "close"]
    assert response.status_code == 409
    assert response.json() == {"detail": "Not enough money"}


def test_unexpected_error_rolls_back_and_closes():
    assert send(13).status_code == 500
    assert EVENTS == ["open", "rollback", "close"]


def test_the_original_error_is_not_swallowed():
    try:
        TestClient(app).post("/transfers", params={"amount": 13})
    except RuntimeError as error:
        assert str(error) == "a bug nobody expected"
        return
    raise AssertionError("the RuntimeError disappeared")
--- solution
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

EVENTS = []


class Session:
    def __init__(self):
        EVENTS.append("open")

    def commit(self):
        EVENTS.append("commit")

    def rollback(self):
        EVENTS.append("rollback")

    def close(self):
        EVENTS.append("close")


def get_session():
    session = Session()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


app = FastAPI()


@app.post("/transfers")
def create_transfer(amount: int, session: Annotated[Session, Depends(get_session)]):
    if amount > 100:
        raise HTTPException(status_code=409, detail="Not enough money")
    if amount == 13:
        raise RuntimeError("a bug nobody expected")
    session.commit()
    return {"amount": amount}
```

## 6. One per request, or one for the whole app?

Dependencies are created again for every request. That's right for a session, but wasteful for things that are slow to build and safe to share: settings, a connection pool, an HTTP client. There are three common ways to share them:

```python
# 1. Settings: read once, remember the result
@lru_cache
def get_settings() -> Settings:
    return Settings()

# 2. A resource that must be opened and closed: a lifespan dependency
async def get_http_client():
    async with httpx2.AsyncClient(timeout=5) as client:
        yield client              # opened at startup, closed at shutdown

HttpClient = Annotated[httpx2.AsyncClient, Depends(get_http_client, scope="lifespan")]

# 3. A module-level object, for something simple with nothing to close
engine = create_engine(DATABASE_URL)
```

- "One for the whole app" really means **one per worker process**.
- Never share anything that holds the state of **one user's request**, like a session or the current user.
- `scope="lifespan"` is a recent addition to FastAPI. In older code you'll see a `lifespan` function passed to `FastAPI(...)`, or the deprecated `@app.on_event("startup")`.

```quiz
Which of these should be created once and shared by all requests? Select all that apply.
- [x] A pool of database connections
- [ ] A database session with an open transaction
- [x] The settings read from environment variables
- [ ] The object that holds the current user
- [x] An HTTP client that keeps connections open to another service
> Share what's expensive to build and holds nothing about a single request. A shared session would mix the transactions of different customers, and a shared "current user" would show one customer another customer's account.
```

The book uses extra packages for this (Dependency Injector and Lagom). Both are still published, but `Depends` now covers most services. Look at a container only when you need the same wiring outside FastAPI too, for example in workers and scripts.

## Book vs today

| In the book | Today | Why |
|---|---|---|
| `service=Depends(get_service)` | `service: Annotated[Service, Depends(get_service)]` | Real types for your editor, and an alias you can reuse |
| Dependency Injector or Lagom for singletons | `lru_cache`, or `Depends(..., scope="lifespan")` | Built in |
| A guard that raises 403 inside `try` / bare `except:` | Raise outside, or catch specific errors | The bare `except:` turns the 403 into a 500 |
| Repository methods that return `False` when anything fails | Let the exception out, or raise a domain error | `False` hides the reason, and callers forget to check it |
| Dependencies mostly for sharing code | Also the main tool for testing: `dependency_overrides` | Swap the database for a fake in one line |

## Build it for real

```challenge
title: Layers and your own tests
Restructure `practice/fastapi/bank_api/` once more. The Postman collection from chapter 2 is your safety net: it must pass before **and** after.
- [ ] Run the collection first, to be sure you start from green
- [ ] Add `repository.py` (get and save accounts, still a dict inside), `service.py` (the transfer rules, no FastAPI imports) and `dependencies.py` (`get_repository`, `get_service`)
- [ ] Make the endpoints short: read the request, call the service, return. Most need 1–3 lines
- [ ] Protect the accounts router with an API key read from an environment variable
- [ ] Add pytest: `uv add --dev pytest httpx2`
- [ ] In `tests/test_service.py`, test the transfer rules with a fake repository and no HTTP at all
- [ ] In `tests/test_api.py`, test the status codes with `TestClient` and `app.dependency_overrides`. Clear the overrides after each test with a fixture that uses `yield`
- [ ] Run `uv run python -m pytest` (the `python -m` lets the tests import `main` and `service`), then the Postman collection again
- [ ] Check the direction of the layers: `grep -n fastapi service.py repository.py` should print nothing
> You now have three kinds of tests: fast ones for the rules, some for the HTTP layer, and the collection for the running service. When chapter 5 replaces the dict with PostgreSQL, only `repository.py` and `dependencies.py` should need to change. That's the test of whether your layers are real.
```

## Recap

- A function receives what it needs. `Depends` does the calling and the passing.
- A dependency runs once per request, and its result is shared inside that request.
- Put guards on the router, so new endpoints are protected from the start.
- Endpoint for HTTP, service for rules, repository for storage. Swap any of them in tests with `dependency_overrides`.
- `yield` with `try` / `except` / `raise` / `finally`. Commit before the response.
- Share pools, clients and settings. Never share a session or a user.

**Next time:** redo the exercises from the starter. Then find one function in your own code that creates its own client or connection, and pass it in instead. How much easier is the test?
