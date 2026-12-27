---
title: Core features
section: fastapi-microservices
chapter: 2
minutes: 100
summary: Split an app into routers, report errors with honest status codes, run work after the response, choose between def and async def, and wrap every request in middleware.
---

## How to use this lesson

Chapter 1 was about one endpoint. This one is about an **app**: many endpoints, spread over files, that fail in a consistent way and don't block each other.

- **In the book:** chapter 2, *Exploring the Core Features* (pages 25–46).
- **Read the async section with care.** The book explains it with threads, and that explanation is wrong in a way that will hurt you in production. Section 5 has the correct version.

As before: read the tests first, use hints one at a time, and redo each exercise from the starter a week later.

## 1. Routers: one file per topic

An `APIRouter` is a small collection of endpoints that you plug into the app:

```python
# routers/cards.py
from fastapi import APIRouter

router = APIRouter(prefix="/cards", tags=["cards"])

@router.get("/{card_id}")          # becomes GET /cards/{card_id}
def read_card(card_id: int): ...

# main.py
from routers import cards

app.include_router(cards.router)
```

- **`prefix`** is written once instead of in every path. It starts with `/` and doesn't end with one.
- **`tags`** group the endpoints in `/docs`.
- **Split by topic** (accounts, transfers, cards), not by method or by "all the models here, all the endpoints there". When one feature changes, one file should change.

Routers are only a way to organise code. The result is still **one** app in **one** process. Splitting into services that run separately is a much bigger decision, and it's the subject of chapter 4.

```py-exercise
title: Split the app into two routers
kind: spec
packages: fastapi httpx2
hint: Create the routers first: `accounts_router = APIRouter(prefix="/accounts", tags=["accounts"])`, and the same for transfers.
hint: Change each decorator from `@app.get("/accounts/{account_id}")` to `@accounts_router.get("/{account_id}")`. For the list, the path that's left is an empty string: `""`.
hint: Include the routers at the **bottom**, after all their endpoints are defined.
All the endpoints sit on `app`, and `/accounts` and `/transfers` are repeated in every path. In a real project these would be two files. Here, make two routers in one:

- `accounts_router`, with the prefix `/accounts` and the tag `accounts`
- `transfers_router`, with the prefix `/transfers` and the tag `transfers`

`/health` stays on the app, with no tag. No URL may change.
--- starter
from fastapi import APIRouter, FastAPI

app = FastAPI()

ACCOUNTS = {1: {"id": 1, "owner": "Lan"}, 2: {"id": 2, "owner": "Minh"}}
TRANSFERS = [{"id": 1, "from_account": 1, "to_account": 2, "amount": 50_000}]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/accounts")
def list_accounts():
    return list(ACCOUNTS.values())


@app.get("/accounts/{account_id}")
def read_account(account_id: int):
    return ACCOUNTS[account_id]


@app.get("/transfers")
def list_transfers():
    return TRANSFERS
--- tests
from fastapi.testclient import TestClient

client = TestClient(app)


def tags_of(path):
    return app.openapi()["paths"][path]["get"].get("tags")


def test_every_url_still_works():
    assert client.get("/health").json() == {"status": "ok"}
    assert len(client.get("/accounts").json()) == 2
    assert client.get("/accounts/2").json()["owner"] == "Minh"
    assert client.get("/transfers").json()[0]["amount"] == 50_000


def test_the_list_urls_answer_directly_without_a_redirect():
    for path in ("/accounts", "/transfers"):
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 200, f"{path} gave {response.status_code}"


def test_each_router_has_its_prefix():
    assert accounts_router.prefix == "/accounts"
    assert transfers_router.prefix == "/transfers"


def test_docs_are_grouped_by_tag():
    assert tags_of("/accounts") == ["accounts"]
    assert tags_of("/accounts/{account_id}") == ["accounts"]
    assert tags_of("/transfers") == ["transfers"]
    assert tags_of("/health") is None
--- solution
from fastapi import APIRouter, FastAPI

ACCOUNTS = {1: {"id": 1, "owner": "Lan"}, 2: {"id": 2, "owner": "Minh"}}
TRANSFERS = [{"id": 1, "from_account": 1, "to_account": 2, "amount": 50_000}]

accounts_router = APIRouter(prefix="/accounts", tags=["accounts"])
transfers_router = APIRouter(prefix="/transfers", tags=["transfers"])


@accounts_router.get("")
def list_accounts():
    return list(ACCOUNTS.values())


@accounts_router.get("/{account_id}")
def read_account(account_id: int):
    return ACCOUNTS[account_id]


@transfers_router.get("")
def list_transfers():
    return TRANSFERS


app = FastAPI()
app.include_router(accounts_router)
app.include_router(transfers_router)


@app.get("/health")
def health():
    return {"status": "ok"}
```

## 2. Errors: the status code is the answer

A client reads the **status code** first, and often nothing else. Monitoring, retries and caches work the same way. An error sent as `200 {"message": "account not found"}` tells all of them that everything went well.

| Code | Meaning | In the bank API |
|---|---|---|
| 400 | The request makes no sense | A transfer from an account to itself |
| 401 | I don't know who you are | No token, or a bad one |
| 403 | I know you, and you may not | Another customer's account |
| 404 | It isn't there | Unknown account |
| 409 | It clashes with the current state | Not enough money |
| 422 | The data breaks the contract | A negative amount (FastAPI sends this one for you) |
| 500 | *We* broke | A bug. Never send it on purpose |

**4xx means the client should change something. 5xx means the server should.** Alerts usually fire on 5xx, so a wrong code either wakes somebody up for nothing or hides a real outage.

`HTTPException` stops the function at once and sends the response:

```python
if card_id not in CARDS:
    raise HTTPException(status_code=404, detail="Card not found")
```

You **raise** it. If you `return` it, FastAPI sends a 200 with the exception's fields as JSON, which is the very problem you were trying to fix.

```quiz
What does the client get when the username is unknown?

~~~python
@app.post("/login")
def login(credentials: Credentials):
    try:
        user = find_user(credentials.username)
        if user is None:
            raise HTTPException(status_code=401, detail="Bad credentials")
        return {"token": create_token(user)}
    except:
        raise HTTPException(status_code=500, detail="Something went wrong")
~~~
- [ ] 401, because it is raised first
- [x] 500, because the bare `except:` catches the 401 as well
- [ ] Both, one after the other
- [ ] 200, because the error was handled
> `HTTPException` is a normal Python exception, so a bare `except:` swallows it and turns a client mistake into a "server crash". Catch only the specific errors you expect, or don't catch at all: FastAPI already turns an unexpected exception into a 500 and logs the traceback.
```

```py-exercise
title: Stop saying 200
kind: spec
packages: fastapi httpx2
hint: Three things change: the success code goes in the decorator (`status_code=201`), and each `return {"message": ...}` becomes a `raise HTTPException(...)`.
hint: 404 for an unknown account (sender or receiver), 409 for not enough money.
hint: Do all the checks before you change any balance. Otherwise a failed transfer could take money from one side only.
`POST /transfers` always answers 200, even when it fails. It also has a bug that loses money. Fix it:

- success → **201**, with `{"from_account": …, "to_account": …, "amount": …}`
- unknown sender **or** receiver → **404**
- not enough money → **409**
- after any error, **no balance has changed**
- `amount` must be more than 0 (422 otherwise)
--- starter
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

BALANCES = {1: 100_000, 2: 0}


class Transfer(BaseModel):
    from_account: int
    to_account: int
    amount: int


@app.post("/transfers")
def create_transfer(transfer: Transfer):
    if transfer.from_account not in BALANCES:
        return {"message": "unknown account"}
    if BALANCES[transfer.from_account] < transfer.amount:
        return {"message": "not enough money"}
    BALANCES[transfer.from_account] -= transfer.amount
    if transfer.to_account not in BALANCES:
        return {"message": "unknown account"}
    BALANCES[transfer.to_account] += transfer.amount
    return transfer
--- tests
from fastapi.testclient import TestClient

client = TestClient(app)


def send(from_account=1, to_account=2, amount=30_000):
    BALANCES.clear()
    BALANCES.update({1: 100_000, 2: 0})
    body = {"from_account": from_account, "to_account": to_account, "amount": amount}
    return client.post("/transfers", json=body)


def test_success_is_201_and_moves_the_money():
    response = send(amount=30_000)
    assert response.status_code == 201
    assert response.json() == {"from_account": 1, "to_account": 2, "amount": 30_000}
    assert BALANCES == {1: 70_000, 2: 30_000}


def test_unknown_sender_is_404():
    assert send(from_account=9).status_code == 404
    assert BALANCES == {1: 100_000, 2: 0}


def test_unknown_receiver_is_404_and_loses_no_money():
    assert send(to_account=9).status_code == 404
    assert BALANCES == {1: 100_000, 2: 0}


def test_not_enough_money_is_409():
    response = send(amount=100_001)
    assert response.status_code == 409
    assert "detail" in response.json()
    assert BALANCES == {1: 100_000, 2: 0}


def test_all_the_money_is_allowed():
    assert send(amount=100_000).status_code == 201


def test_amount_must_be_positive():
    assert send(amount=0).status_code == 422
    assert send(amount=-5_000).status_code == 422
--- solution
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI()

BALANCES = {1: 100_000, 2: 0}


class Transfer(BaseModel):
    from_account: int
    to_account: int
    amount: int = Field(gt=0)


@app.post("/transfers", status_code=201)
def create_transfer(transfer: Transfer):
    for account_id in (transfer.from_account, transfer.to_account):
        if account_id not in BALANCES:
            raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
    if BALANCES[transfer.from_account] < transfer.amount:
        raise HTTPException(status_code=409, detail="Not enough money")
    BALANCES[transfer.from_account] -= transfer.amount
    BALANCES[transfer.to_account] += transfer.amount
    return transfer
```

Did you spot what the negative amount did? Without `gt=0`, sending `-5000` **takes** money from the receiver. Validation is part of security.

## 3. Domain errors and exception handlers

`HTTPException` is fine inside an endpoint. But the rule "you can't take out more than you have" is a **bank** rule, not an HTTP rule. The same rule should work from a nightly script that has no status codes.

So let the business code raise its own exceptions, and translate them **in one place**:

```python
class CardBlocked(Exception):
    """The card can't be used."""

@app.exception_handler(CardBlocked)
def handle_card_blocked(request: Request, error: CardBlocked):
    return JSONResponse(status_code=403, content={"detail": str(error)})
```

Now any endpoint can call code that raises `CardBlocked`, without a `try`. A handler for a **parent** class also catches its children, so one handler can cover a whole family of errors.

```py-exercise
title: One handler instead of three try blocks
kind: refactor
packages: fastapi httpx2
check: forbid HTTPException
check: max_function_lines 5
check: max_nesting 1
hint: Give the two exceptions a shared parent: `class BankError(Exception)`, then `class AccountNotFound(BankError)`.
hint: Put the HTTP knowledge in one dict: `STATUS_CODES = {AccountNotFound: 404, InsufficientFunds: 409}`.
hint: Write one handler: `@app.exception_handler(BankError)`. It returns `JSONResponse(status_code=STATUS_CODES[type(error)], content={"detail": str(error)})`.
hint: With the handler in place, each endpoint shrinks to one `return` line.
Three endpoints repeat the same translation from bank errors to HTTP errors. It works, but every new endpoint must copy the block again, and one day somebody will forget a line.

Keep the endpoints, the status codes and the messages exactly as they are, and do the translation in **one** exception handler. Don't use `HTTPException` at all.
--- starter
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

BALANCES = {1: 100_000}


class AccountNotFound(Exception):
    pass


class InsufficientFunds(Exception):
    pass


class Cash(BaseModel):
    amount: int


def get_balance(account_id):
    if account_id not in BALANCES:
        raise AccountNotFound(f"Account {account_id} not found")
    return BALANCES[account_id]


def change_balance(account_id, difference):
    new_balance = get_balance(account_id) + difference
    if new_balance < 0:
        raise InsufficientFunds("Not enough money")
    BALANCES[account_id] = new_balance
    return new_balance


@app.get("/accounts/{account_id}/balance")
def read_balance(account_id: int):
    try:
        return {"balance": get_balance(account_id)}
    except AccountNotFound as error:
        raise HTTPException(status_code=404, detail=str(error))


@app.post("/accounts/{account_id}/deposits")
def deposit(account_id: int, cash: Cash):
    try:
        return {"balance": change_balance(account_id, cash.amount)}
    except AccountNotFound as error:
        raise HTTPException(status_code=404, detail=str(error))
    except InsufficientFunds as error:
        raise HTTPException(status_code=409, detail=str(error))


@app.post("/accounts/{account_id}/withdrawals")
def withdraw(account_id: int, cash: Cash):
    try:
        return {"balance": change_balance(account_id, -cash.amount)}
    except AccountNotFound as error:
        raise HTTPException(status_code=404, detail=str(error))
    except InsufficientFunds as error:
        raise HTTPException(status_code=409, detail=str(error))
--- tests
from fastapi.testclient import TestClient

client = TestClient(app)


def test_reads_the_balance():
    BALANCES[1] = 100_000
    assert client.get("/accounts/1/balance").json() == {"balance": 100_000}


def test_deposit_and_withdraw():
    BALANCES[1] = 100_000
    assert client.post("/accounts/1/deposits", json={"amount": 5_000}).json() == {"balance": 105_000}
    assert client.post("/accounts/1/withdrawals", json={"amount": 105_000}).json() == {"balance": 0}


def test_unknown_account_is_404_everywhere():
    responses = [
        client.get("/accounts/9/balance"),
        client.post("/accounts/9/deposits", json={"amount": 1}),
        client.post("/accounts/9/withdrawals", json={"amount": 1}),
    ]
    for response in responses:
        assert response.status_code == 404
        assert response.json() == {"detail": "Account 9 not found"}


def test_not_enough_money_is_409_and_changes_nothing():
    BALANCES[1] = 100_000
    response = client.post("/accounts/1/withdrawals", json={"amount": 100_001})
    assert response.status_code == 409
    assert response.json() == {"detail": "Not enough money"}
    assert BALANCES[1] == 100_000
--- solution
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI()

BALANCES = {1: 100_000}


class BankError(Exception):
    """A bank rule said no."""


class AccountNotFound(BankError):
    pass


class InsufficientFunds(BankError):
    pass


STATUS_CODES = {AccountNotFound: 404, InsufficientFunds: 409}


@app.exception_handler(BankError)
def handle_bank_error(request: Request, error: BankError):
    return JSONResponse(status_code=STATUS_CODES[type(error)], content={"detail": str(error)})


class Cash(BaseModel):
    amount: int


def get_balance(account_id):
    if account_id not in BALANCES:
        raise AccountNotFound(f"Account {account_id} not found")
    return BALANCES[account_id]


def change_balance(account_id, difference):
    new_balance = get_balance(account_id) + difference
    if new_balance < 0:
        raise InsufficientFunds("Not enough money")
    BALANCES[account_id] = new_balance
    return new_balance


@app.get("/accounts/{account_id}/balance")
def read_balance(account_id: int):
    return {"balance": get_balance(account_id)}


@app.post("/accounts/{account_id}/deposits")
def deposit(account_id: int, cash: Cash):
    return {"balance": change_balance(account_id, cash.amount)}


@app.post("/accounts/{account_id}/withdrawals")
def withdraw(account_id: int, cash: Cash):
    return {"balance": change_balance(account_id, -cash.amount)}
```

You can replace FastAPI's own handlers in the same way, for example the one for `RequestValidationError`. Be careful: the default 422 tells the client which field is wrong. Many "nicer" versions, including the book's, throw that information away.

## 4. Background tasks: answer first, work later

Some work doesn't need to finish before the client gets an answer:

```python
from fastapi import BackgroundTasks

@app.post("/transfers", status_code=201)
def create_transfer(transfer: Transfer, background_tasks: BackgroundTasks):
    receipt = move_money(transfer)
    background_tasks.add_task(send_receipt_email, receipt)   # function, then its arguments
    return receipt
```

The email is sent **after** the response. Note that you pass the function itself: `add_task(send_receipt_email(receipt))` would call it immediately.

The task runs **inside the same process**, and the only record of it is in memory:

- If the server restarts, waiting tasks are **gone**. Nobody retries them.
- If the task fails, the client has already been told "201, all good".
- A heavy task competes with your requests for the same CPU.

So use it for small, nice-to-have work. When the work **must** happen, it needs a queue that survives a restart, such as Celery with RabbitMQ or Redis (chapter 8).

```quiz
Which of these are good uses of `BackgroundTasks`? Select all that apply.
- [ ] Adding the money to the receiver's account after a transfer
- [x] Sending a "your receipt is ready" email that the customer can also request again
- [x] Clearing a small in-memory cache after an update
- [ ] Building the 40-minute monthly report for every customer
> If the process restarts, the task is lost. A lost courtesy email or cache cleanup is a small problem. Lost money is not: both sides of a transfer belong in one database transaction. The report is far too heavy: it would compete with every request, and a deployment would kill it halfway.
```

## 5. `def` or `async def`?

This is the part to get right. A FastAPI process has **one event loop, running in one thread**. What happens to your endpoint depends on one word:

- **`async def`** runs **on the event loop**. While it's waiting at an `await`, the loop serves other requests. While it's doing anything else, **nobody else is served**.
- **`def`** runs in a **thread pool** (40 threads by default), so it can block without stopping the loop.

`async` doesn't make code faster, and it doesn't move work to another thread. It's a promise: *"I'll never block. I'll `await` whenever I have to wait."*

```python
@app.get("/rates/good")
async def good():
    return (await http_client.get(RATES_URL)).json()    # waits politely

@app.get("/rates/also-good")
def also_good():
    return requests.get(RATES_URL).json()                # blocks one pool thread, not the loop

@app.get("/rates/terrible")
async def terrible():
    return requests.get(RATES_URL).json()                # freezes the whole process
```

If the rates service takes 3 seconds, `terrible` stops **every** user of the process for 3 seconds, on every endpoint. It works perfectly on your laptop, where you're the only user.

| Your endpoint calls | Write |
|---|---|
| Libraries you `await` (`httpx2`, `asyncpg`, async SQLAlchemy) | `async def` |
| Blocking libraries (`requests`, most classic database drivers, `time.sleep`) | `def` |
| Heavy computation | Neither. Send it to a worker process (chapters 8 and 10) |
| You aren't sure | `def`. FastAPI's own docs give the same advice |

```quiz
An `async def` endpoint calls `time.sleep(5)`. Ten clients call it at the same moment, with one worker process. When does the last client get an answer?
- [ ] After about 5 seconds: async endpoints run at the same time
- [ ] After about 5 seconds: each one gets its own thread
- [x] After about 50 seconds: they run one after another
- [ ] Never: `time.sleep` raises an error in async code
> `time.sleep` has no `await`, so the event loop is stuck for 5 seconds with each client: 10 × 5 = 50. During that time even `/health` doesn't answer. With `await asyncio.sleep(5)`, or with a plain `def` (ten threads from the pool), all ten finish after about 5 seconds.
```

To use more CPU cores, you run more **processes**: `fastapi run --workers 4`. The book calls these workers threads. The difference matters, because processes **don't share memory**. With four workers, a dict of accounts becomes four different dicts, and a client sees a different one on each request.

## 6. Middleware: code around every request

Middleware wraps the whole app. It sees each request on the way in, and each response on the way out:

```python
@app.middleware("http")
async def add_version(request: Request, call_next):
    response = await call_next(request)     # everything else happens in here
    response.headers["X-API-Version"] = "1"
    return response
```

Use it for things that belong to **every** request: timing, request ids, logging, CORS. If only some endpoints need it, use a dependency instead (chapter 3): it's easier to test and can return data to your function.

A **request id** is the most useful one in a system with several services. Each service logs the id and passes it on, so you can find everything that happened to one customer's request with a single search.

```py-exercise
title: A request id and a timer on every response
kind: spec
packages: fastapi httpx2
hint: `request.headers.get("X-Request-ID")` is `None` when the client didn't send one. `or str(uuid.uuid4())` fills the gap.
hint: Take `time.perf_counter()` before and after `await call_next(request)`. The difference is in seconds.
hint: Header values must be strings: `f"{milliseconds:.2f}"`.
Write one middleware that adds two headers to **every** response, including errors like 404:

- `X-Request-ID`: the id the client sent in the same header, or a new `uuid4` if it sent none. The endpoint `/whoami` must be able to read it from `request.state.request_id`.
- `X-Process-Time-Ms`: how long the request took, in milliseconds, as a number.

Don't change the endpoints.
--- starter
import time
import uuid

from fastapi import FastAPI, Request

app = FastAPI()


@app.middleware("http")
async def trace_request(request: Request, call_next):
    return await call_next(request)


@app.get("/whoami")
def whoami(request: Request):
    return {"request_id": getattr(request.state, "request_id", None)}


@app.get("/slow")
def slow():
    time.sleep(0.05)
    return {"done": True}
--- tests
from fastapi.testclient import TestClient

client = TestClient(app)


def test_keeps_the_id_the_client_sent():
    response = client.get("/whoami", headers={"X-Request-ID": "abc-123"})
    assert response.headers["X-Request-ID"] == "abc-123"


def test_the_endpoint_sees_the_same_id():
    response = client.get("/whoami")
    assert response.json()["request_id"] is not None
    assert response.json()["request_id"] == response.headers["X-Request-ID"]


def test_creates_a_new_id_for_each_request():
    first = client.get("/whoami").headers["X-Request-ID"]
    second = client.get("/whoami").headers["X-Request-ID"]
    assert len(first) == 36
    assert first != second


def test_measures_the_time_in_milliseconds():
    milliseconds = float(client.get("/slow").headers["X-Process-Time-Ms"])
    assert 45 <= milliseconds < 5_000


def test_errors_have_the_headers_too():
    response = client.get("/no-such-page")
    assert response.status_code == 404
    assert "X-Request-ID" in response.headers
    assert "X-Process-Time-Ms" in response.headers
--- solution
import time
import uuid

from fastapi import FastAPI, Request

app = FastAPI()


@app.middleware("http")
async def trace_request(request: Request, call_next):
    request.state.request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    started_at = time.perf_counter()
    response = await call_next(request)
    milliseconds = (time.perf_counter() - started_at) * 1000
    response.headers["X-Request-ID"] = request.state.request_id
    response.headers["X-Process-Time-Ms"] = f"{milliseconds:.2f}"
    return response


@app.get("/whoami")
def whoami(request: Request):
    return {"request_id": getattr(request.state, "request_id", None)}


@app.get("/slow")
def slow():
    time.sleep(0.05)
    return {"done": True}
```

In a public API, don't trust the client's id blindly. It ends up in your logs, so limit its length and its characters first.

## Book vs today

| In the book | Today | Why |
|---|---|---|
| One `status_code=202` for success, and failures sent through `JSONResponse` | 201 for success, `raise` for errors | The code must tell the truth |
| Bare `except:` around a whole endpoint | Catch specific errors, or nothing | A bare `except:` swallows your own `HTTPException` |
| `JSONResponse(content=jsonable_encoder(x))` in most endpoints | `return x`, with a response model | FastAPI converts it, checks it and documents it. A hand-made `JSONResponse` skips the last two |
| 403 or 500 when a user doesn't exist | 404 | 403 means "not allowed", 500 means "we have a bug" |
| "`async` runs outside the main thread" | `async def` runs on the event loop's one thread. `def` runs in a thread pool | See section 5 |
| `--workers` described as threads, and combined with `--reload` | Workers are processes. Use reload only in development | They don't share memory |

## Build it for real

```challenge
title: Routers, honest errors and a Postman collection
Grow `practice/fastapi/bank_api/` from chapter 1. Then test it from the outside with the Postman CLI, which is installed at `/Users/neonguyen/.local/bin/postman`.
- [ ] Split `main.py`: `routers/accounts.py`, `routers/transfers.py`, and an `errors.py` with the bank's exceptions and the handler
- [ ] Add `POST /transfers` with 201, 404, 409 and 422, and the request-id middleware
- [ ] Feel the event loop freeze: add an `async def` endpoint with `time.sleep(10)`, call it, and open `/health` in another tab while it waits. Change it to `def` and try again. Then delete it
- [ ] Create a collection in Postman with four requests: create an account, a good transfer, a transfer without enough money, and a transfer to an unknown account
- [ ] Add a test to each request that checks the status code, for example `pm.test("409", () => pm.response.to.have.status(409))`
- [ ] Export the collection as `bank_api.postman_collection.json` in the project, and run it while the server is up: `/Users/neonguyen/.local/bin/postman collection run bank_api.postman_collection.json`
- [ ] Break something on purpose (return 200 instead of 409) and check that the run fails
> With `async def`, `/health` waited for the full 10 seconds. With `def`, it answered at once. The collection is your first **contract test**: it knows nothing about your Python code, so it keeps working when you restructure the app in chapter 3.
```

## Recap

- One router per topic, with its prefix and tags written once. It's still one app.
- The status code is the answer: 4xx means the client should change something, 5xx means we should.
- Business code raises business exceptions. One handler translates them to HTTP.
- `BackgroundTasks` can be lost. Never use it for work that must happen.
- `async def` is a promise not to block. If you aren't sure, write `def`.
- Middleware is for what every request needs. Workers are processes, and they don't share memory.

**Next time:** redo the exercises from the starter. Then look through any async code you have for `requests.`, `time.sleep(` and `open(` inside an `async def`.
