---
title: Coroutines, events and messages
section: fastapi-microservices
chapter: 8
minutes: 120
summary: Wait for several services at once, move slow work out of the request, let services talk through messages that may arrive twice, and push updates to the browser.
---

## How to use this lesson

Until now, every request did its work while the client waited. This chapter is about the other ways: waiting for several things **together**, doing the work **later**, and telling others that something **has happened**.

- **In the book:** chapter 8, *Creating Coroutines, Events, and Message-Driven Transactions* (pages 253–284). You can skip the pages on `@asyncio.coroutine` (removed from Python) and on reactive programming with RxPY (rare in FastAPI services).
- **From earlier chapters:** `async def` and the event loop (chapter 2), timeouts and calling other services (chapter 4), transactions and unique references (chapter 5).

As before: read the tests first, use hints one at a time, and redo each exercise from the starter a week later.

## 1. Waiting together

A coroutine gives up the event loop at each `await`. While it waits, others can run. But inside **one** coroutine, the lines still run one after another:

```python
rates = await fetch_rates()          # 1 second
news = await fetch_news()            # 1 more second
```

These two don't need each other, so wait for both at the same time:

```python
rates, news = await asyncio.gather(fetch_rates(), fetch_news())      # 1 second in total
```

`gather` returns the results in the order you asked for them, not in the order they arrived. Things to know:

- **If one fails**, `gather` raises its exception at once. The others keep running, and nobody looks at their results. `asyncio.TaskGroup` is stricter: it cancels them.
- **A time limit** for a block of code: `async with asyncio.timeout(2):`. It cancels what's inside and raises `TimeoutError`.
- **Don't start 5,000 calls at once.** The other service won't thank you. An `asyncio.Semaphore(20)` lets only 20 through at a time.

What `gather` can't do is speed up computation:

```quiz
`count_fraud` computes for 2 seconds and never waits for anything. How long does this endpoint take, and what happens to the other requests meanwhile?

~~~python
async def count_fraud(month):
    return sum(looks_like_fraud(payment) for payment in PAYMENTS[month])

@app.get("/fraud")
async def fraud():
    january, february = await asyncio.gather(count_fraud(1), count_fraud(2))
    return january + february
~~~
- [ ] 2 seconds, and the others are served normally
- [ ] 2 seconds, and the others wait
- [ ] 4 seconds, and the others are served normally
- [x] 4 seconds, and the others wait
> There's one event loop in one thread, and it only switches at an `await` that really waits. `count_fraud` has none, so the second call starts when the first is done, and nobody else gets a turn for 4 seconds. The book suggests cutting work into many small coroutines, because more switching makes it faster. It doesn't: switching only helps when there's **waiting** to fill. Computation needs another process, which is section 2.
```

```py-exercise
title: Three services, one wait
kind: spec
packages: fastapi httpx2
hint: Write a small helper for the extras: `async def or_none(call)`. It awaits the call inside `async with asyncio.timeout(EXTRA_TIMEOUT_S)` and returns `None` for `TimeoutError` and `ConnectionError`.
hint: `accounts, cards, offers = await asyncio.gather(bank.accounts(customer_id), or_none(bank.cards(customer_id)), or_none(bank.offers(customer_id)))`
hint: `gather` raises the error of the accounts service. Put a `try` around it: `except ConnectionError as error: raise HTTPException(status_code=503, ...) from error`.
The start page of the banking app needs three services, and today it asks them one after another. If one is down, the whole page is. Finish `GET /overview/{customer_id}`:

- Ask all three **at the same time**.
- `accounts` is essential. If that service fails (`ConnectionError`), answer **503**.
- `cards` and `offers` are extras. If one fails, or takes longer than `EXTRA_TIMEOUT_S`, its value is `null` and the rest of the page still arrives.
- The time limit is only for the extras. The accounts may take longer.
--- starter
import asyncio
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

EXTRA_TIMEOUT_S = 0.2

app = FastAPI()


class Bank:
    """Calls the three services. The tests use their own version."""

    async def accounts(self, customer_id):
        return [{"id": 7, "balance": 100}]

    async def cards(self, customer_id):
        return [{"last4": "4242"}]

    async def offers(self, customer_id):
        return ["A loan for a motorbike"]


def get_bank():
    return Bank()


@app.get("/overview/{customer_id}")
async def overview(customer_id: int, bank: Annotated[Bank, Depends(get_bank)]):
    accounts = await bank.accounts(customer_id)
    cards = await bank.cards(customer_id)
    offers = await bank.offers(customer_id)
    return {"accounts": accounts, "cards": cards, "offers": offers}
--- tests
import time

from fastapi.testclient import TestClient


class FakeBank:
    """Each service takes some seconds, then answers with its name or raises its error."""

    def __init__(self, seconds=None, errors=None):
        self.seconds = {"accounts": 0.05, "cards": 0.05, "offers": 0.05, **(seconds or {})}
        self.errors = errors or {}
        self.log = []

    async def answer(self, service):
        self.log.append(f"{service} starts")
        await asyncio.sleep(self.seconds[service])
        self.log.append(f"{service} ends")
        if service in self.errors:
            raise self.errors[service]
        return [service]

    async def accounts(self, customer_id):
        return await self.answer("accounts")

    async def cards(self, customer_id):
        return await self.answer("cards")

    async def offers(self, customer_id):
        return await self.answer("offers")


def get_overview(bank):
    app.dependency_overrides[get_bank] = lambda: bank
    try:
        return TestClient(app, raise_server_exceptions=False).get("/overview/7")
    finally:
        app.dependency_overrides.clear()


def test_everything_works():
    response = get_overview(FakeBank())
    assert response.status_code == 200
    assert response.json() == {"accounts": ["accounts"], "cards": ["cards"], "offers": ["offers"]}


def test_all_three_start_before_the_first_one_ends():
    bank = FakeBank()
    get_overview(bank)
    first_three = bank.log[:3]
    assert all(line.endswith("starts") for line in first_three), f"one after another: {bank.log}"


def test_a_broken_extra_is_left_out():
    for extra in ("cards", "offers"):
        response = get_overview(FakeBank(errors={extra: ConnectionError("down")}))
        assert response.status_code == 200, f"no page without the {extra}"
        assert response.json()[extra] is None
        assert response.json()["accounts"] == ["accounts"]


def test_a_slow_extra_is_not_waited_for():
    started = time.perf_counter()
    response = get_overview(FakeBank(seconds={"offers": 1.5}))
    seconds = time.perf_counter() - started
    assert response.json() == {"accounts": ["accounts"], "cards": ["cards"], "offers": None}
    assert seconds < 1, f"the page took {seconds:.1f} s"


def test_the_accounts_may_take_longer():
    response = get_overview(FakeBank(seconds={"accounts": 0.4}))
    assert response.status_code == 200, "the time limit is only for the extras"
    assert response.json()["accounts"] == ["accounts"]


def test_no_page_without_accounts():
    response = get_overview(FakeBank(errors={"accounts": ConnectionError("down")}))
    assert response.status_code == 503


def test_a_bug_is_not_hidden():
    response = get_overview(FakeBank(errors={"cards": KeyError("a typo in our own code")}))
    assert response.status_code == 500, "only connection problems and timeouts are expected here"
--- solution
import asyncio
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

EXTRA_TIMEOUT_S = 0.2

app = FastAPI()


class Bank:
    """Calls the three services. The tests use their own version."""

    async def accounts(self, customer_id):
        return [{"id": 7, "balance": 100}]

    async def cards(self, customer_id):
        return [{"last4": "4242"}]

    async def offers(self, customer_id):
        return ["A loan for a motorbike"]


def get_bank():
    return Bank()


async def or_none(call):
    try:
        async with asyncio.timeout(EXTRA_TIMEOUT_S):
            return await call
    except (TimeoutError, ConnectionError):
        return None


@app.get("/overview/{customer_id}")
async def overview(customer_id: int, bank: Annotated[Bank, Depends(get_bank)]):
    try:
        accounts, cards, offers = await asyncio.gather(
            bank.accounts(customer_id),
            or_none(bank.cards(customer_id)),
            or_none(bank.offers(customer_id)),
        )
    except ConnectionError as error:
        raise HTTPException(status_code=503, detail="The accounts are not available") from error
    return {"accounts": accounts, "cards": cards, "offers": offers}
```

In a real service, the three methods use one shared `httpx2.AsyncClient` (chapter 4), and you'd also catch its `httpx2.HTTPError`.

## 2. Work that takes longer than a request

A yearly statement takes two minutes to build. No browser waits that long, and if the connection breaks, the work is lost. So split it in two:

1. `POST /statements` only **writes the job down** and answers **202 Accepted**, with the job's address in the `Location` header.
2. A **worker**, which is a separate process, takes jobs from the queue and does them.
3. The client asks `GET /statements/{id}` until the status is `done`.

The difference from `BackgroundTasks` (chapter 2): those run inside the web process, and a restart loses them. A job in a queue survives, can be tried again, and can run on another machine.

```py-exercise
title: 202, and ask again later
kind: spec
packages: fastapi httpx2
hint: Keep each job as a dict in `JOBS`: id, account, month, `"status": "queued"`, `"result": None`, and the number of attempts. Put its id into `QUEUE`.
hint: For the header, take `response: Response` as a parameter and set `response.headers["Location"] = f"/statements/{job_id}"`.
hint: In `work_once`, return `False` if `QUEUE` is empty. Otherwise take the oldest id with `QUEUE.popleft()`, and count the attempt.
hint: In the `except ConnectionError`: at `MAX_ATTEMPTS`, the status becomes `failed`. Before that, append the id to `QUEUE` again.
This endpoint builds the statement while the client waits. Split it into an API and a worker:

- `POST /statements` answers **202** with `{"id": ..., "status": "queued", "result": null}` and a `Location` header. It builds nothing.
- `GET /statements/{job_id}` answers with the same three fields. An unknown id is a 404.
- `work_once()` is the worker. It takes the oldest job from the queue, builds the statement, and sets the status to `done` and the `result`. It returns `True` if there was a job, and `False` if the queue was empty.
- If `build_statement` raises a `ConnectionError`, the job goes to the **end** of the queue again. After `MAX_ATTEMPTS` failures, its status is `failed`. The worker itself never crashes, and the client never sees the text of the error.
--- starter
from collections import deque
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

MAX_ATTEMPTS = 3
JOBS = {}
QUEUE = deque()

BUILT = []      # every attempt, in order: the account ids
FAILURES = {}   # account id -> how many more attempts will fail

app = FastAPI()


class StatementRequest(BaseModel):
    account_id: int
    month: str


class Job(BaseModel):
    id: str
    status: str
    result: str | None


def build_statement(account_id, month):
    """Imagine that this takes two minutes."""
    BUILT.append(account_id)
    if FAILURES.get(account_id, 0) > 0:
        FAILURES[account_id] -= 1
        raise ConnectionError("no answer from the database at 10.0.3.17")
    return f"Statement of account {account_id} for {month}"


@app.post("/statements")
def order_statement(order: StatementRequest):
    return build_statement(order.account_id, order.month)


def work_once():
    return False
--- tests
from fastapi.testclient import TestClient


def new_office(failures=None):
    JOBS.clear()
    QUEUE.clear()
    BUILT.clear()
    FAILURES.clear()
    FAILURES.update(failures or {})
    return TestClient(app, raise_server_exceptions=False)


def order(client, account_id):
    response = client.post("/statements", json={"account_id": account_id, "month": "2026-12"})
    assert response.status_code == 202, f"got {response.status_code}, not 202"
    return response


def status_of(client, response):
    return client.get(response.headers["Location"]).json()["status"]


def test_ordering_builds_nothing():
    client = new_office()
    response = order(client, 7)
    assert BUILT == [], "the client had to wait for the statement"
    job = response.json()
    assert job == {"id": job["id"], "status": "queued", "result": None}
    assert response.headers["Location"] == f"/statements/{job['id']}"


def test_the_worker_builds_it():
    client = new_office()
    response = order(client, 7)
    assert status_of(client, response) == "queued"
    assert work_once() is True
    job = client.get(response.headers["Location"]).json()
    assert job["status"] == "done"
    assert job["result"] == "Statement of account 7 for 2026-12"


def test_an_empty_queue():
    new_office()
    assert work_once() is False


def test_first_come_first_served():
    client = new_office()
    for account_id in (1, 2, 3):
        order(client, account_id)
    while work_once():
        pass
    assert BUILT == [1, 2, 3]


def test_a_short_failure_is_repaired_by_trying_again():
    client = new_office(failures={7: 2})
    response = order(client, 7)
    work_once()
    assert status_of(client, response) == "queued"
    work_once()
    work_once()
    assert status_of(client, response) == "done"


def test_a_failing_job_goes_to_the_end_of_the_queue():
    client = new_office(failures={1: 1})
    order(client, 1)
    order(client, 2)
    while work_once():
        pass
    assert BUILT == [1, 2, 1]


def test_it_gives_up_after_three_attempts():
    client = new_office(failures={7: 99})
    response = order(client, 7)
    for _ in range(10):
        work_once()
    assert BUILT == [7, 7, 7]
    answer = client.get(response.headers["Location"])
    assert answer.json()["status"] == "failed"
    assert "10.0.3.17" not in answer.text, "the client can read our internal address"


def test_an_unknown_job():
    assert new_office().get("/statements/nope").status_code == 404
--- solution
from collections import deque
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

MAX_ATTEMPTS = 3
JOBS = {}
QUEUE = deque()

BUILT = []      # every attempt, in order: the account ids
FAILURES = {}   # account id -> how many more attempts will fail

app = FastAPI()


class StatementRequest(BaseModel):
    account_id: int
    month: str


class Job(BaseModel):
    id: str
    status: str
    result: str | None


def build_statement(account_id, month):
    """Imagine that this takes two minutes."""
    BUILT.append(account_id)
    if FAILURES.get(account_id, 0) > 0:
        FAILURES[account_id] -= 1
        raise ConnectionError("no answer from the database at 10.0.3.17")
    return f"Statement of account {account_id} for {month}"


@app.post("/statements", status_code=202)
def order_statement(order: StatementRequest, response: Response) -> Job:
    job_id = str(uuid4())
    JOBS[job_id] = {
        "id": job_id, "status": "queued", "result": None, "attempts": 0, **order.model_dump()
    }
    QUEUE.append(job_id)
    response.headers["Location"] = f"/statements/{job_id}"
    return JOBS[job_id]


@app.get("/statements/{job_id}")
def read_job(job_id: str) -> Job:
    if job_id not in JOBS:
        raise HTTPException(status_code=404, detail="Unknown statement")
    return JOBS[job_id]


def work_once():
    if not QUEUE:
        return False
    job = JOBS[QUEUE.popleft()]
    job["attempts"] += 1
    try:
        job["result"] = build_statement(job["account_id"], job["month"])
        job["status"] = "done"
    except ConnectionError:
        if job["attempts"] >= MAX_ATTEMPTS:
            job["status"] = "failed"
        else:
            QUEUE.append(job["id"])
    return True
```

### Celery

In a real system, the queue lives outside your process. **Celery** is the best-known tool for it in Python. It brings the worker, the retries and the results. The queue itself is in RabbitMQ or Redis:

```python
from celery import Celery

queue = Celery("exports", broker="amqp://localhost", backend="redis://localhost")

@queue.task(autoretry_for=(ConnectionError,), retry_backoff=True, max_retries=5, acks_late=True)
def export_payments(day: str) -> str:
    ...

job = export_payments.delay("2026-12-27")     # puts it in the queue, and returns at once
job.id                                        # give this to the client
```

- **Pass ids and simple values**, not objects. The worker loads the fresh data itself. Messages are JSON by default.
- **`acks_late=True`** keeps the message in the queue until the work is done. If the worker dies halfway, another one starts the job again, so it must be safe to run twice.
- **Keep your own table of jobs.** Celery says `PENDING` for an id that it has never heard of, so you couldn't answer 404. You also need to know **whose** job it is (chapter 7).

```quiz
The book starts a Celery task and then waits for its result. What's the problem?

~~~python
@app.post("/totals")
async def compute_totals(day: date):
    job = add_up_payments.apply_async(args=[day.isoformat()])
    return {"total": job.get(timeout=5)}
~~~
- [ ] Nothing: the worker does the computing, so the API stays free
- [ ] `apply_async` can't be called inside `async def`
- [x] `get` blocks the event loop, so for up to 5 seconds this process serves nobody
- [ ] The total could be wrong
> `job.get()` is an ordinary blocking call, like `time.sleep` in chapter 2. The work has moved to another process, but the waiting has stayed here, in the worst possible place. Return the job's id with a 202. If the client really needs the answer right away, and it takes a second, then you don't need a queue.
```

## 3. Messages between services

In chapter 6, the bank called the activity service after each transfer. When that service was down, the activity was lost. The alternative: the bank **announces** that something has happened, and whoever is interested reads it when they can. A **message broker** stands in the middle and keeps the messages.

There are two kinds, and people often mix them up:

| | RabbitMQ: a **queue** | Kafka: a **log** |
|---|---|---|
| Idea | A to-do list. Each task goes to one worker | A diary. Everyone reads it at their own pace |
| After reading | The message is gone | It stays, for days or forever |
| A new reader | Sees only new messages | Can start from the beginning |
| Order | Per queue, but lost with several workers | Kept within a **partition** (same key, same partition) |
| Good for | Jobs: send this email, build that report | Events: *a transfer happened*. Data pipelines, analytics |

In a data job you'll meet Kafka again and again: the warehouse, the fraud model and the app's activity list can all read the same `transfers` topic, without knowing about each other.

```quiz
Three needs of a bank. Which of them ask for a **log** like Kafka, and not for a queue? Select all that apply.
- [ ] Resize the photos of ID cards, on ten machines at once
- [x] Fraud detection, the data warehouse and the loyalty program all need every card payment
- [x] A new team wants to compute something from last month's payments again
- [ ] Send one SMS per login code
> Resizing and SMS are jobs: one worker does each of them, once, and then the message has no more use. The payments are events: several readers need **all** of them, and want to go back in time. With a queue, the first reader would take the message away from the others.
```

### Sending: two places, one truth

A transfer must be saved **and** announced. These are two systems, so there's no shared transaction, and the process can die between the two steps:

```quiz
What can go wrong here?

~~~python
session.commit()                                    # the transfer is saved
producer.produce("transfers", value=event_json)     # and announced
return {"status": "done"}
~~~
- [ ] Nothing: if `produce` fails, it raises and the client gets a 500
- [x] The transfer is saved, but the announcement is never sent, and nobody notices
- [ ] Kafka rolls back the transfer if it can't store the message
- [ ] It's only a problem with RabbitMQ
> If the process dies between the two lines, the warehouse never hears about this transfer. And `produce` doesn't even fail when Kafka is **down**: it puts the message into a buffer in memory and returns at once. The error arrives later, in a callback that this code doesn't have. (The book's `producer.send(...)` works the same way.) The other order is worse: you'd announce transfers that were never saved.
```

The usual solution is the **outbox pattern**:

1. In **one transaction**, save the transfer *and* insert a row into a table called `outbox`, with the event as JSON.
2. A small separate program (the *relay*) reads the unsent rows, sends them to Kafka, waits for the confirmation, and marks them as sent.

If the relay dies after sending but before marking, it sends that event **again**. That's on purpose: twice is better than never. This is called **at-least-once** delivery, and it's what almost every messaging system gives you.

### Receiving: the same event twice

So the receiver must cope with duplicates. A handler is **idempotent** if handling the same event again changes nothing. "Set the address to X" is idempotent by nature. "Add 3 points" isn't, so it needs a memory of the events it has seen.

And that memory has to be in the **same transaction** as the change itself. Otherwise you have the same problem as above, one level deeper.

```py-exercise
title: The same event twice
kind: spec
hint: `with db:` commits at the end of the block, and rolls back if an exception leaves it. Both writes belong inside **one** `with db:`.
hint: `processed_events.event_id` is a primary key. `INSERT OR IGNORE INTO processed_events VALUES (?)` adds the row, or does nothing if it's already there.
hint: `db.execute(...).rowcount` is 1 if the row is new and 0 if it was ignored. Only add the points when it's 1.
hint: For the points: `INSERT INTO points VALUES (?, ?) ON CONFLICT (customer_id) DO UPDATE SET points = points + excluded.points`.
The loyalty program listens to transfers: one point for every 10 in the amount. When Kafka delivers an event again, the customer gets the points twice. Fix `handle(db, event)`:

- An event with an `event_id` that has already been handled changes nothing.
- The points and the entry in `processed_events` are saved in **one** transaction. If anything fails, neither is saved, the error goes up to the caller, and the event can be delivered again.
- Only `transfer.completed` counts. Ignore other types without an error, because new ones will appear.

An event looks like this: `{"event_id": "e-1", "type": "transfer.completed", "customer_id": 7, "amount": 250}`.
--- starter
import sqlite3


def open_database():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE points (customer_id INTEGER PRIMARY KEY, points INTEGER NOT NULL)")
    db.execute("CREATE TABLE processed_events (event_id TEXT PRIMARY KEY)")
    return db


def handle(db, event):
    points = event["amount"] // 10
    known = db.execute("SELECT 1 FROM points WHERE customer_id = ?", (event["customer_id"],)).fetchone()
    if known:
        db.execute(
            "UPDATE points SET points = points + ? WHERE customer_id = ?", (points, event["customer_id"])
        )
    else:
        db.execute("INSERT INTO points VALUES (?, ?)", (event["customer_id"], points))
    db.commit()
--- tests
def transfer(event_id, amount=250, customer_id=7, kind="transfer.completed"):
    return {"event_id": event_id, "type": kind, "customer_id": customer_id, "amount": amount}


def points_of(db, customer_id=7):
    row = db.execute("SELECT points FROM points WHERE customer_id = ?", (customer_id,)).fetchone()
    return row[0] if row else 0


class DatabaseThatBreaks:
    """Passes everything on, but breaks when a statement mentions `word`."""

    def __init__(self, db, word):
        self.db = db
        self.word = word

    def execute(self, sql, *args):
        if self.word in sql and not sql.lstrip().upper().startswith("SELECT"):
            raise sqlite3.OperationalError("disk full")
        return self.db.execute(sql, *args)

    def __enter__(self):
        self.db.__enter__()
        return self

    def __exit__(self, *error):
        return self.db.__exit__(*error)

    def __getattr__(self, name):
        return getattr(self.db, name)


def check_a_crash_changes_nothing(word):
    db = open_database()
    try:
        handle(DatabaseThatBreaks(db, word), transfer("e-1"))
    except sqlite3.OperationalError:
        pass
    else:
        raise AssertionError("the error was swallowed, so nobody will deliver this event again")
    db.rollback()       # what a lost connection does
    assert points_of(db) == 0, "the points were saved, but the event wasn't marked"
    handle(db, transfer("e-1"))
    assert points_of(db) == 25, "after the crash, the second delivery didn't count exactly once"


def test_points_add_up():
    db = open_database()
    handle(db, transfer("e-1", 250))
    handle(db, transfer("e-2", 100))
    handle(db, transfer("e-3", 40, customer_id=8))
    assert points_of(db) == 35
    assert points_of(db, 8) == 4


def test_the_same_event_counts_once():
    db = open_database()
    for _ in range(3):
        handle(db, transfer("e-1"))
    assert points_of(db) == 25


def test_equal_amounts_are_not_the_same_event():
    db = open_database()
    handle(db, transfer("e-1", 250))
    handle(db, transfer("e-2", 250))
    assert points_of(db) == 50


def test_an_old_event_can_come_back_much_later():
    db = open_database()
    for event_id in ("e-1", "e-2", "e-1", "e-3", "e-1"):
        handle(db, transfer(event_id, 100))
    assert points_of(db) == 30


def test_a_crash_while_adding_the_points():
    check_a_crash_changes_nothing("INTO points")


def test_a_crash_while_marking_the_event():
    check_a_crash_changes_nothing("processed_events")


def test_everything_is_committed():
    db = open_database()
    handle(db, transfer("e-1"))
    assert not db.in_transaction, "the changes aren't committed"


def test_other_events_are_ignored():
    db = open_database()
    handle(db, transfer("e-1", kind="transfer.cancelled"))
    handle(db, {"event_id": "e-2", "type": "customer.moved", "customer_id": 7})
    assert points_of(db) == 0
--- solution
import sqlite3


def open_database():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE points (customer_id INTEGER PRIMARY KEY, points INTEGER NOT NULL)")
    db.execute("CREATE TABLE processed_events (event_id TEXT PRIMARY KEY)")
    return db


def handle(db, event):
    if event["type"] != "transfer.completed":
        return
    with db:
        marked = db.execute(
            "INSERT OR IGNORE INTO processed_events VALUES (?)", (event["event_id"],)
        )
        if marked.rowcount == 1:
            db.execute(
                "INSERT INTO points VALUES (?, ?) "
                "ON CONFLICT (customer_id) DO UPDATE SET points = points + excluded.points",
                (event["customer_id"], event["amount"] // 10),
            )
```

You've seen this idea before: it's the unique reference that made a repeated transfer harmless in chapter 5. The `INSERT` decides, not a `SELECT` before it, so it's also safe when two consumers get the same event at the same moment.

## 4. Pushing to the browser

The customer has the app open, and money arrives. How does the page find out?

| | How it works | Use it for |
|---|---|---|
| **Polling** | The browser asks every few seconds | Rare changes. Simple, and often good enough |
| **Server-sent events** (SSE) | One long answer, to which the server keeps adding | Feeds, notifications, progress, AI chat answers |
| **WebSocket** | A connection where both sides talk at any time | Chat, games, editing together |

SSE is plain HTTP. FastAPI has it built in since version 0.135 (2026), so you no longer need the book's extra package:

```python
from collections.abc import AsyncIterable
from fastapi.sse import EventSourceResponse, ServerSentEvent

@app.get("/rates/stream", response_class=EventSourceResponse)
async def stream_rates() -> AsyncIterable[ServerSentEvent]:
    async for rate in exchange_rates():
        yield ServerSentEvent(data=rate, event="rate", id=str(rate.number))
```

On the wire, it's readable text, with an empty line after each event:

```text
event: rate
data: {"number": 118, "currency": "USD", "vnd": 26315}
id: 118
```

**The `id` is what makes it reliable.** When the connection breaks, the browser connects again **by itself**, and sends the last id it saw in the `Last-Event-ID` header. Your endpoint continues from there. If you ignore that header, customers lose events in every tunnel.

There's one trap. The status code is the first thing that goes out, before any data. When your generator raises a 404, **200 OK** is already on its way. So check everything **before** the stream starts, in a dependency.

```py-exercise
title: A feed that picks up where it stopped
kind: spec
packages: fastapi httpx2
hint: `last_event_id: Annotated[int | None, Header()] = None` reads the `Last-Event-ID` header. FastAPI turns the underscores into hyphens.
hint: Yield `ServerSentEvent(data={"amount": ...}, event=item["kind"], id=str(item["id"]))` for each item that belongs to the account and has a larger id than the last one.
hint: A 404 inside the generator comes too late. Write `def existing_account(account_id: int)` that raises it, and use it with `Depends` in the endpoint.
hint: The endpoint starts with `@app.get("/accounts/{account_id}/events", response_class=EventSourceResponse)`, is an `async def` with `yield`, and has the return type `AsyncIterable[ServerSentEvent]`.
Today, the app loads the whole list again every few seconds. Turn the endpoint into a stream of server-sent events:

- One event for each item of this account, in order. `id` is the item's id, `event` is its kind, and the data is `{"amount": ...}`.
- With a `Last-Event-ID` header, only the items after it.
- An unknown account is a real **404**, not an empty stream.

So that the tests can finish, the stream ends after the last item in `HISTORY`. A real feed would then wait for the next one.
--- starter
from collections.abc import AsyncIterable
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.sse import EventSourceResponse, ServerSentEvent

ACCOUNTS = {7, 8, 9}
HISTORY = [
    {"id": 1, "account_id": 7, "kind": "received", "amount": 500},
    {"id": 2, "account_id": 8, "kind": "received", "amount": 90},
    {"id": 3, "account_id": 7, "kind": "sent", "amount": 120},
    {"id": 4, "account_id": 7, "kind": "received", "amount": 35},
]

app = FastAPI()


@app.get("/accounts/{account_id}/events")
async def read_events(account_id: int):
    return [item for item in HISTORY if item["account_id"] == account_id]
--- tests
import json

from fastapi.testclient import TestClient

client = TestClient(app)


def read_stream(account_id, last_event_id=None):
    """The events as (id, kind, data), read as a browser would."""
    headers = {"Last-Event-ID": str(last_event_id)} if last_event_id is not None else {}
    response = client.get(f"/accounts/{account_id}/events", headers=headers)
    assert response.status_code == 200
    content_type = response.headers.get("content-type", "")
    assert content_type.startswith("text/event-stream"), f"this isn't a stream, but {content_type}"
    events = []
    for block in response.text.split("\n\n"):
        fields = dict(line.split(": ", 1) for line in block.splitlines() if ": " in line)
        if "data" in fields:
            events.append((fields.get("id"), fields.get("event"), json.loads(fields["data"])))
    return events


def test_the_stream_of_one_account():
    assert read_stream(7) == [
        ("1", "received", {"amount": 500}),
        ("3", "sent", {"amount": 120}),
        ("4", "received", {"amount": 35}),
    ]


def test_it_continues_after_the_last_event():
    assert read_stream(7, last_event_id=1) == [
        ("3", "sent", {"amount": 120}),
        ("4", "received", {"amount": 35}),
    ]


def test_the_last_id_can_be_between_two_events():
    assert [event_id for event_id, _, _ in read_stream(7, last_event_id=2)] == ["3", "4"]


def test_nothing_new():
    assert read_stream(7, last_event_id=4) == []


def test_new_events_arrive():
    HISTORY.append({"id": 5, "account_id": 8, "kind": "sent", "amount": 10})
    try:
        assert read_stream(8, last_event_id=2) == [("5", "sent", {"amount": 10})]
    finally:
        HISTORY.pop()


def test_an_account_without_events_is_an_empty_stream():
    assert read_stream(9) == []


def test_an_unknown_account_is_404():
    response = client.get("/accounts/999/events")
    assert response.status_code == 404, f"got {response.status_code}: was the 404 raised too late?"
--- solution
from collections.abc import AsyncIterable
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.sse import EventSourceResponse, ServerSentEvent

ACCOUNTS = {7, 8, 9}
HISTORY = [
    {"id": 1, "account_id": 7, "kind": "received", "amount": 500},
    {"id": 2, "account_id": 8, "kind": "received", "amount": 90},
    {"id": 3, "account_id": 7, "kind": "sent", "amount": 120},
    {"id": 4, "account_id": 7, "kind": "received", "amount": 35},
]

app = FastAPI()


def existing_account(account_id: int):
    if account_id not in ACCOUNTS:
        raise HTTPException(status_code=404, detail="Unknown account")
    return account_id


@app.get("/accounts/{account_id}/events", response_class=EventSourceResponse)
async def stream_events(
    account_id: Annotated[int, Depends(existing_account)],
    last_event_id: Annotated[int | None, Header()] = None,
) -> AsyncIterable[ServerSentEvent]:
    for item in HISTORY:
        if item["account_id"] == account_id and item["id"] > (last_event_id or 0):
            yield ServerSentEvent(
                data={"amount": item["amount"]}, event=item["kind"], id=str(item["id"])
            )
```

In the browser, three lines of JavaScript are enough: `const feed = new EventSource("/accounts/7/events")`, then `feed.addEventListener("received", event => ...)`. One limit: `EventSource` can't send an `Authorization` header, so log in with a cookie (chapter 9). Don't put the token in the address instead, because addresses end up in logs.

```quiz
A feed keeps its open connections in a list: `LISTENERS = []`. The transfer endpoint sends each new transfer to everyone in the list. On your laptop it works. In production, with `--workers 4`, about three out of four notifications never arrive. Why?
- [ ] SSE doesn't work with more than one worker
- [x] Each worker is its own process with its own list, and the transfer often runs in a different one
- [ ] The workers are too busy to send events
- [ ] The browser closes the connection after a few seconds
> Four processes share no memory. A transfer handled by worker 2 only reaches the browsers connected to worker 2. So something **outside** has to pass the message around: a broker, Redis pub/sub, or PostgreSQL's `LISTEN`/`NOTIFY`. The same is true for every dict in this course that plays a database.
```

### WebSockets

When the browser also has a lot to say, use a WebSocket:

```python
@app.websocket("/support/{ticket_id}")
async def support_chat(websocket: WebSocket, ticket_id: int):
    await websocket.accept()
    try:
        while True:
            question = await websocket.receive_text()
            await websocket.send_json({"answer": await find_answer(question)})
    except WebSocketDisconnect:
        pass                                 # the customer closed the page: that's normal
```

You have to build more yourself: connecting again, continuing after a break, and noticing dead connections. So take SSE when only the server talks.

## 5. Starting and stopping

A consumer or a Kafka client lives as long as the app. Open it once at the start and close it at the end, with a lifespan dependency or a `lifespan` function (chapter 3):

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    producer = Producer({"bootstrap.servers": settings.kafka_servers})
    yield {"producer": producer}             # request.state.producer in the endpoints
    producer.flush(10)                       # send what's still in the buffer
```

That last line matters: without it, a restart loses the messages that are still in memory.

Don't run a consumer loop **inside** the web app. It gets one copy per worker, it stops with every deployment of the API, and a blocking `poll` would freeze your event loop. A small program of its own, `python consumer.py`, is simpler.

## Book vs today

| In the book | Today | Why |
|---|---|---|
| `@asyncio.coroutine` and `yield from` | `async def` and `await` | Removed in Python 3.11 |
| "`--worker` sets the number of threads" | `--workers` sets the number of **processes** | They share no memory. See the quiz |
| Splitting work into more coroutines to make it faster | `gather` for waiting, other processes for computing | See the first quiz |
| `job.get(timeout=...)` in an `async def` | 202 and a job id | It blocks the event loop |
| `task_serializer = "pickle"`, "sanitize the data first" | JSON, which is Celery's default | Loading a pickle can **run code**. Removing passwords from it doesn't help |
| Passing database objects to a task | Passing ids | The data may be old when the task starts |
| `auto_retry=[...]`, `max_tries=5` | `autoretry_for=(...)`, `max_retries=5` | Those are the real names |
| Kafka with ZooKeeper | `docker run -p 9092:9092 apache/kafka:4.3.2` | Kafka 4 no longer has ZooKeeper |
| `producer.send(...)`, then "sent" | An outbox and a relay that waits for the confirmation | See the quiz |
| A Kafka consumer inside an SSE endpoint, which also writes to the database | A separate consumer program | In the book, nothing is saved while nobody has the page open |
| `sse-starlette` | `fastapi.sse` | Built in since 0.135 |
| `@app.on_event("startup")` | `lifespan` or lifespan dependencies | `on_event` is deprecated |
| `asyncio.get_event_loop()` | `asyncio.get_running_loop()`, or better, don't touch the loop | `asyncio.run` and `create_task` are enough |

**The libraries:** for Kafka, `confluent-kafka` is the client from the company behind Kafka's main distribution, and `aiokafka` is made for `async`. `kafka-python` had a long pause, but is maintained again. If Celery feels heavy, look at `dramatiq` or `taskiq` (async).

## Build it for real

```challenge
title: Transfers that announce themselves
Connect `practice/fastapi/bank_api/` (chapter 5) and `activity_api/` (chapter 6) through Kafka, so no activity is ever lost again. You need Docker Desktop to be running.
- [ ] Start Kafka: `docker run --name bank-kafka -p 9092:9092 -d apache/kafka:4.3.2`
- [ ] Create a topic: `docker exec bank-kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --create --topic transfers --partitions 3`
- [ ] In `bank_api`, add an `outbox` table (id, event as JSON, created, sent), with an Alembic migration. Save the event in the **same transaction** as the transfer
- [ ] Add the client with `uv add confluent-kafka`, and write `relay.py`: read the unsent rows, `produce` each one with the account id as `key`, then `flush`. Mark a row as sent only when the delivery callback (`on_delivery=`) reported no error
- [ ] Watch the topic: `docker exec bank-kafka /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic transfers --from-beginning`
- [ ] In `activity_api`, write `consumer.py` with the group id `activity` and `"enable.auto.commit": False`. Save the activity first, then `consumer.commit(message)`. A unique index on `event_id` makes duplicates harmless
- [ ] Stop the consumer, make five transfers, and start it again. Do all five arrive?
- [ ] Kill the consumer between saving and committing (put a `sleep` there, and press Ctrl+C). What happens after the restart, and why is that fine?
- [ ] Stop Kafka and make a transfer. Does the customer notice anything? Start it again, and run the relay
- [ ] Start a **second** consumer with another group id that only adds up the amounts. Give it `"auto.offset.reset": "earliest"`. Which transfers does it see?
> The second group sees every transfer since the beginning, because Kafka keeps them. That's how a data warehouse is filled from the same topic. To clean up later: `docker rm -f -v bank-kafka`. That also deletes the messages.
```

## Recap

- `gather` waits for several things at once. It doesn't compute faster.
- Work that takes longer than a request gets a 202, a job id and a worker.
- A queue hands out tasks. A log keeps events for many readers.
- Save the change and the event in one transaction (outbox), and let a relay send it.
- Messages can arrive twice. Remember the event's id in the same transaction as the change.
- For pushing to the browser, SSE is usually enough. Give each event an id, and check for errors before the stream starts.

**Next time:** redo the exercises from the starter. Then think of a report or an export at work that people wait for. Which steps wait, which ones compute, and what would a 202 change for the person at the screen?
