---
title: Requests and responses
section: fastapi-microservices
chapter: 1
minutes: 90
summary: Turn HTTP requests into typed Python values, let Pydantic reject bad input, and control exactly what goes back to the client.
---

## How to use this lesson

An API is a contract: *send me this, and I'll send you that*. In FastAPI you write the contract as **type hints**, and the framework does the parsing, the checking, the error messages and the documentation. This lesson is about writing that contract well.

- **In the book:** chapter 1, *Setting Up FastAPI for Starters* (pages 3–24). Read it before or after. The table near the end shows what has changed since 2022.
- **The example:** every lesson in this course builds the same service, a small **bank API** with accounts and transfers.
- **The exercises run real FastAPI.** The tests call your app with `TestClient`, which sends requests to it without starting a server. Read the tests first: they are the spec.

Plan in words before you type, use hints one at a time, and redo each exercise from the starter a week later.

## 1. What FastAPI is made of

```python
from fastapi import FastAPI

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok"}
```

Three pieces work together here:

- **Uvicorn** is the *server*. It listens on a port, reads HTTP, and calls your app. The interface between the two is called **ASGI**.
- **Starlette** is the *web framework* under FastAPI: routing, middleware, responses.
- **Pydantic** is the *data* layer: it checks and converts values using type hints.

FastAPI joins them. It reads the signature of your function (called a **path operation**) and works out what to take from the request.

```diagram
title: One request, from client to function and back
digraph {
  rankdir=LR;
  client [label="Client"];
  server [label="Uvicorn\n(ASGI server)"];
  route [label="Find the route"];
  validate [label="Check the input\n(Pydantic)"];
  function [label="Your function"];
  output [label="Filter the output\n(response model)"];
  client -> server -> route -> validate -> function -> output;
  output -> client [label="JSON"];
  validate -> client [label="422 if invalid", style=dashed];
}
```

Look at the dashed line: if the input is wrong, **your function never runs**. That's why a FastAPI function can be so short.

FastAPI also turns the same type hints into an **OpenAPI** document, and shows it as an interactive page at `/docs`.

## 2. Methods and the three places input comes from

The HTTP method says what kind of action it is:

| Method | Use it to | Sending it twice |
|---|---|---|
| `GET` | Read. Never changes anything | Harmless |
| `POST` | Create something, or start an action | May create two |
| `PUT` | Replace the whole thing | Same result as once |
| `PATCH` | Change some fields | Usually the same result |
| `DELETE` | Remove | Same result as once |

The last column matters in a bank. A network can drop a *response*, so clients retry. A repeated `PUT` is safe, but a repeated `POST /transfers` could send the money twice.

FastAPI decides where each parameter comes from with three simple rules:

1. The name is in the path (`/accounts/{account_id}`) → **path** parameter.
2. It's a simple type (`int`, `str`, `bool`…) → **query** parameter (`?limit=10`).
3. It's a Pydantic model → the JSON **body**.

```python
from typing import Annotated

from fastapi import FastAPI, HTTPException, Path, Query

@app.get("/accounts/{account_id}/transactions")
def list_transactions(
    account_id: Annotated[int, Path(ge=1)],           # from the path
    limit: Annotated[int, Query(ge=1, le=100)] = 20,  # from the query, with a default
    category: str | None = None,                      # from the query, optional
):
    ...
```

- **`Annotated[type, extra]`** keeps the type and adds rules to it. `ge` means ≥, `le` means ≤, and strings have `min_length`, `max_length` and `pattern`.
- **A default value makes a parameter optional.** Without one, it's required.
- **Always cap a `limit`.** Without `le=100`, one client can ask for the whole table.
- When the thing isn't there, use `raise HTTPException(status_code=404, detail="Account not found")`. Chapter 2 covers errors properly.

```quiz
`PUT /accounts/7?notify=true` is sent with a JSON body. The function is `def replace_account(account_id: int, account: AccountIn, notify: bool = False)`, the path is `/accounts/{account_id}`, and `AccountIn` is a Pydantic model. Where does each value come from?
- [ ] All three come from the JSON body
- [ ] `account_id` and `notify` come from the path, `account` from the body
- [x] `account_id` comes from the path, `notify` from the query, `account` from the body
- [ ] `account_id` comes from the path, `account` and `notify` from the body
> `account_id` is named in the path. `notify` is a simple type that isn't in the path, so it's a query parameter. `account` is a Pydantic model, so it's the body.
```

```py-exercise
title: List and read accounts
kind: spec
packages: fastapi httpx2
hint: `account_id: int` in the function signature is enough to turn "abc" into a 422. You don't need any `if` for that.
hint: `limit: Annotated[int, Query(ge=1, le=100)] = 10` sets the range and the default. `currency: str | None = None` makes the filter optional.
hint: Filter first, then cut: build the list of matching accounts, and return `matching[:limit]`.
Write two endpoints over the `ACCOUNTS` dict:

- `GET /accounts` returns a list of accounts.
  - `limit`: 1 to 100, default 10. Anything else is rejected with 422.
  - `currency`: optional. When it's given, return only accounts in that currency. Apply it **before** the limit.
- `GET /accounts/{account_id}` returns one account, or 404 if there's no such account. A non-number is rejected with 422.

Balances are whole numbers in the currency's smallest unit (đồng for VND, cents for USD). **Never use `float` for money.**
--- starter
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query

app = FastAPI()

ACCOUNTS = {
    1: {"id": 1, "owner": "Lan", "currency": "VND", "balance": 5_000_000},
    2: {"id": 2, "owner": "Minh", "currency": "USD", "balance": 120_050},
    3: {"id": 3, "owner": "Hoa", "currency": "VND", "balance": 750_000},
}


@app.get("/accounts")
def list_accounts():
    return []
--- tests
from fastapi.testclient import TestClient

client = TestClient(app)


def ids(response):
    return [account["id"] for account in response.json()]


def test_lists_all_accounts():
    response = client.get("/accounts")
    assert response.status_code == 200
    assert ids(response) == [1, 2, 3]


def test_limit_cuts_the_list():
    assert ids(client.get("/accounts", params={"limit": 2})) == [1, 2]


def test_limit_must_be_between_1_and_100():
    for bad_limit in (0, 101, "many"):
        response = client.get("/accounts", params={"limit": bad_limit})
        assert response.status_code == 422, f"limit={bad_limit} gave {response.status_code}"


def test_currency_filter_runs_before_the_limit():
    response = client.get("/accounts", params={"currency": "VND", "limit": 2})
    assert ids(response) == [1, 3]


def test_reads_one_account():
    response = client.get("/accounts/2")
    assert response.status_code == 200
    assert response.json() == {"id": 2, "owner": "Minh", "currency": "USD", "balance": 120_050}


def test_unknown_account_is_404():
    assert client.get("/accounts/99").status_code == 404


def test_account_id_must_be_a_number():
    assert client.get("/accounts/abc").status_code == 422
--- solution
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query

app = FastAPI()

ACCOUNTS = {
    1: {"id": 1, "owner": "Lan", "currency": "VND", "balance": 5_000_000},
    2: {"id": 2, "owner": "Minh", "currency": "USD", "balance": 120_050},
    3: {"id": 3, "owner": "Hoa", "currency": "VND", "balance": 750_000},
}


@app.get("/accounts")
def list_accounts(
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    currency: str | None = None,
):
    matching = [
        account
        for account in ACCOUNTS.values()
        if currency is None or account["currency"] == currency
    ]
    return matching[:limit]


@app.get("/accounts/{account_id}")
def read_account(account_id: int):
    if account_id not in ACCOUNTS:
        raise HTTPException(status_code=404, detail="Account not found")
    return ACCOUNTS[account_id]
```

## 3. Route order: the first match wins

FastAPI tries routes **in the order you wrote them**, and stops at the first path that fits. `/transfers/{transfer_id}` fits `/transfers/summary` too, with `transfer_id="summary"`.

So put **fixed paths before paths with parameters**. The error you get when you forget is confusing: a 422 that complains about a parameter you never sent.

```py-exercise
title: Fix the hidden route
kind: spec
packages: fastapi httpx2
hint: Read the failing test's response. FastAPI tried to turn the word "summary" into an `int`. Which route did that?
hint: Move the whole `transfer_summary` function (with its decorator) above `read_transfer`. Nothing else needs to change.
A colleague reports: "`GET /transfers/summary` always gives a 422, and I don't send any parameters!" Find out why and fix it.

Both endpoints must work, and `GET /transfers/abc` must still be rejected with 422.
--- starter
from fastapi import FastAPI, HTTPException

app = FastAPI()

TRANSFERS = {
    1: {"id": 1, "amount": 200_000},
    2: {"id": 2, "amount": 50_000},
}


@app.get("/transfers/{transfer_id}")
def read_transfer(transfer_id: int):
    if transfer_id not in TRANSFERS:
        raise HTTPException(status_code=404, detail="Transfer not found")
    return TRANSFERS[transfer_id]


@app.get("/transfers/summary")
def transfer_summary():
    amounts = [transfer["amount"] for transfer in TRANSFERS.values()]
    return {"count": len(amounts), "total": sum(amounts)}
--- tests
from fastapi.testclient import TestClient

client = TestClient(app)


def test_summary_is_reachable():
    response = client.get("/transfers/summary")
    assert response.status_code == 200, response.json()
    assert response.json() == {"count": 2, "total": 250_000}


def test_reading_one_transfer_still_works():
    assert client.get("/transfers/2").json() == {"id": 2, "amount": 50_000}


def test_a_word_is_still_not_a_transfer_id():
    assert client.get("/transfers/abc").status_code == 422
--- solution
from fastapi import FastAPI, HTTPException

app = FastAPI()

TRANSFERS = {
    1: {"id": 1, "amount": 200_000},
    2: {"id": 2, "amount": 50_000},
}


@app.get("/transfers/summary")
def transfer_summary():
    amounts = [transfer["amount"] for transfer in TRANSFERS.values()]
    return {"count": len(amounts), "total": sum(amounts)}


@app.get("/transfers/{transfer_id}")
def read_transfer(transfer_id: int):
    if transfer_id not in TRANSFERS:
        raise HTTPException(status_code=404, detail="Transfer not found")
    return TRANSFERS[transfer_id]
```

## 4. Request bodies and response models

A body is a **Pydantic model**: a class whose type hints are the rules.

```python
from typing import Literal

from pydantic import BaseModel, Field

class TransferIn(BaseModel):
    from_account: int
    to_account: int
    amount: int = Field(gt=0)
    channel: Literal["app", "branch"] = "app"
    note: str = Field(default="", max_length=100)
```

If the body breaks a rule, the client gets a 422 that names the field and the problem. You write no `if` statements for it.

**The output needs a contract too.** This is the more dangerous side, because nothing *looks* broken when you return too much:

```python
@app.get("/users/{user_id}")
def read_user(user_id: int):
    return USERS[user_id]      # includes password_hash. Oops.
```

Declare what goes out, as the return type (or as `response_model=` in the decorator):

```python
class UserOut(BaseModel):
    id: int
    name: str

@app.get("/users/{user_id}", response_model=UserOut)
def read_user(user_id: int):
    return USERS[user_id]      # only id and name leave the server
```

FastAPI builds the response **from the model**, so fields that aren't in `UserOut` are dropped.

- **Use separate models for input and output**: `AccountIn` has the PIN, `AccountOut` doesn't. One shared model will leak something sooner or later.
- **Set the success code**: `status_code=201` for *created*. The default is 200.

```quiz
A login endpoint is written as `@app.get("/login")` with `def login(username: str, password: str)`, and it returns the whole user record from the database. What is wrong with it? Select all that apply.
- [x] The password is in the URL, so it ends up in server logs and browser history
- [ ] `GET` can't have parameters
- [x] The response can include private fields such as the password hash
- [x] `GET` is for reading, but logging in starts a session or issues a token
- [ ] The function must be `async def`
> A simple-typed parameter of a `GET` is a query parameter, so the URL becomes `/login?username=lan&password=…`, and URLs are logged everywhere. Use `POST` with the credentials in the body, and a response model that lists only what the client needs. You will meet this pattern in the book's chapter 1 code.
```

```py-exercise
title: Create an account without leaking the PIN
kind: spec
packages: fastapi httpx2
hint: `Literal["VND", "USD"]` allows exactly two values. `Field(pattern=r"^[0-9]{4}$")` allows exactly four digits.
hint: You need two models: `AccountIn` (owner, currency, opening_balance, pin) and `AccountOut` (id, owner, currency, balance).
hint: The decorator says both things about success: `@app.post("/accounts", status_code=201, response_model=AccountOut)`.
hint: Store a record with `pin_hash` in `ACCOUNTS` and simply return it. The response model drops the hash.
Write `POST /accounts`. The body has:

| Field | Rule |
|---|---|
| `owner` | 1 to 50 characters |
| `currency` | `"VND"` or `"USD"` |
| `opening_balance` | a whole number, 0 or more, default 0 |
| `pin` | exactly 4 digits, as a string |

On success, save the account in `ACCOUNTS` under the next free id (1, 2, 3…), with `hash_pin(pin)` instead of the PIN. Respond with **201** and exactly `id`, `owner`, `currency` and `balance`.

The documentation must be right as well: the last test reads the response schema that `/docs` shows.
--- starter
import hashlib
import os
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()

ACCOUNTS = {}


def hash_pin(pin):
    salt = os.urandom(16)
    digest = hashlib.scrypt(pin.encode(), salt=salt, n=2**12, r=8, p=1)
    return f"{salt.hex()}:{digest.hex()}"


@app.post("/accounts")
def create_account(account: dict):
    account["id"] = len(ACCOUNTS) + 1
    ACCOUNTS[account["id"]] = account
    return account
--- tests
from fastapi.testclient import TestClient

client = TestClient(app)


def new_account(**changes):
    body = {"owner": "Lan", "currency": "VND", "opening_balance": 100_000, "pin": "4821"}
    return client.post("/accounts", json=body | changes)


def test_created_with_201_and_public_fields_only():
    ACCOUNTS.clear()
    response = new_account()
    assert response.status_code == 201
    assert response.json() == {"id": 1, "owner": "Lan", "currency": "VND", "balance": 100_000}


def test_opening_balance_defaults_to_zero():
    response = client.post("/accounts", json={"owner": "Minh", "currency": "USD", "pin": "0000"})
    assert response.status_code == 201, response.json()
    assert response.json()["balance"] == 0


def test_the_plain_pin_is_not_stored():
    ACCOUNTS.clear()
    new_account(pin="4821")
    assert len(ACCOUNTS) == 1
    assert "4821" not in dict(ACCOUNTS[1]).values()


def test_bad_input_is_rejected():
    bad_changes = [
        {"owner": ""},
        {"owner": "x" * 51},
        {"currency": "EUR"},
        {"opening_balance": -1},
        {"pin": "123"},
        {"pin": "12345"},
        {"pin": "12a4"},
    ]
    for changes in bad_changes:
        response = new_account(**changes)
        assert response.status_code == 422, f"{changes} gave {response.status_code}"


def test_the_docs_show_the_real_response():
    schema = app.openapi()
    responses = schema["paths"]["/accounts"]["post"]["responses"]
    model_name = responses["201"]["content"]["application/json"]["schema"]["$ref"].split("/")[-1]
    fields = schema["components"]["schemas"][model_name]["properties"]
    assert set(fields) == {"id", "owner", "currency", "balance"}
--- solution
import hashlib
import os
from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()

ACCOUNTS = {}


class AccountIn(BaseModel):
    owner: str = Field(min_length=1, max_length=50)
    currency: Literal["VND", "USD"]
    opening_balance: int = Field(default=0, ge=0)
    pin: str = Field(pattern=r"^[0-9]{4}$")


class AccountOut(BaseModel):
    id: int
    owner: str
    currency: str
    balance: int


def hash_pin(pin):
    salt = os.urandom(16)
    digest = hashlib.scrypt(pin.encode(), salt=salt, n=2**12, r=8, p=1)
    return f"{salt.hex()}:{digest.hex()}"


@app.post("/accounts", status_code=201, response_model=AccountOut)
def create_account(account: AccountIn):
    account_id = len(ACCOUNTS) + 1
    ACCOUNTS[account_id] = {
        "id": account_id,
        "owner": account.owner,
        "currency": account.currency,
        "balance": account.opening_balance,
        "pin_hash": hash_pin(account.pin),
    }
    return ACCOUNTS[account_id]
```

## 5. Partial updates: "not sent" is not "null"

With `PATCH`, the client sends only what should change, so every field in the model is optional. That creates a trap:

```python
class AccountPatch(BaseModel):
    nickname: str | None = None
    daily_limit: int | None = None
```

| The client sends | It means | The model holds |
|---|---|---|
| `{}` | Change nothing | `nickname=None` |
| `{"nickname": null}` | Remove the nickname | `nickname=None` |

Same value, different meaning. Pydantic remembers which fields were really sent: `patch.model_dump(exclude_unset=True)` returns `{}` for the first and `{"nickname": None}` for the second.

```quiz
A `PATCH` handler has this loop. A client sends `{"daily_limit": 500}` to an account whose nickname is "Savings". What happens?

~~~python
for field, value in patch.model_dump().items():
    account[field] = value
~~~
- [ ] Only `daily_limit` changes
- [ ] The request is rejected with 422, because `nickname` is missing
- [x] `daily_limit` changes, and the nickname is wiped
- [ ] Nothing changes, because `model_dump()` returns only the sent fields
> `model_dump()` includes **every** field with its default, so `nickname` comes back as `None` and overwrites "Savings". The client never mentioned the nickname. Use `model_dump(exclude_unset=True)`.
```

```py-exercise
title: Update only what was sent
kind: spec
packages: fastapi httpx2
hint: The bug isn't in the model. It's in how the handler reads it.
hint: `changes = patch.model_dump(exclude_unset=True)` is a dict of only the fields the client sent. Then `account.update(changes)`.
hint: Don't skip `None` values with an `if`: that would make it impossible to remove a nickname.
This `PATCH` wipes fields the client never mentioned. Fix it so that:

- fields that weren't sent stay as they were
- `{"nickname": null}` removes the nickname
- `{}` changes nothing
- an unknown account is a 404, and a negative `daily_limit` is a 422

It returns the updated account.
--- starter
from typing import Annotated

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI()

ACCOUNTS = {
    1: {"id": 1, "nickname": "Savings", "daily_limit": 1_000_000},
}


class AccountPatch(BaseModel):
    nickname: str | None = None
    daily_limit: Annotated[int, Field(ge=0)] | None = None


@app.patch("/accounts/{account_id}")
def update_account(account_id: int, patch: AccountPatch):
    account = ACCOUNTS[account_id]
    account["nickname"] = patch.nickname
    account["daily_limit"] = patch.daily_limit
    return account
--- tests
from fastapi.testclient import TestClient

client = TestClient(app, raise_server_exceptions=False)


def patch_fresh_account(body):
    ACCOUNTS[1] = {"id": 1, "nickname": "Savings", "daily_limit": 1_000_000}
    return client.patch("/accounts/1", json=body)


def test_changes_only_the_field_that_was_sent():
    response = patch_fresh_account({"daily_limit": 500_000})
    assert response.json() == {"id": 1, "nickname": "Savings", "daily_limit": 500_000}


def test_null_removes_the_nickname():
    response = patch_fresh_account({"nickname": None})
    assert response.json() == {"id": 1, "nickname": None, "daily_limit": 1_000_000}


def test_empty_body_changes_nothing():
    response = patch_fresh_account({})
    assert response.json() == {"id": 1, "nickname": "Savings", "daily_limit": 1_000_000}


def test_the_change_is_saved():
    patch_fresh_account({"nickname": "Travel"})
    assert ACCOUNTS[1]["nickname"] == "Travel"


def test_unknown_account_is_404():
    assert client.patch("/accounts/9", json={"nickname": "x"}).status_code == 404


def test_negative_limit_is_rejected():
    assert patch_fresh_account({"daily_limit": -1}).status_code == 422
--- solution
from typing import Annotated

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI()

ACCOUNTS = {
    1: {"id": 1, "nickname": "Savings", "daily_limit": 1_000_000},
}


class AccountPatch(BaseModel):
    nickname: str | None = None
    daily_limit: Annotated[int, Field(ge=0)] | None = None


@app.patch("/accounts/{account_id}")
def update_account(account_id: int, patch: AccountPatch):
    if account_id not in ACCOUNTS:
        raise HTTPException(status_code=404, detail="Account not found")
    account = ACCOUNTS[account_id]
    account.update(patch.model_dump(exclude_unset=True))
    return account
```

## 6. Headers, forms and cookies

Simple types are read from the query unless you say otherwise. `Header()`, `Cookie()` and `Form()` say otherwise:

```python
from fastapi import Cookie, Form, Header, Response

@app.get("/statements")
def read_statements(
    accept_language: Annotated[str | None, Header()] = None,  # the Accept-Language header
    theme: Annotated[str | None, Cookie()] = None,
):
    ...

@app.post("/login")
def login(
    username: Annotated[str, Form()],
    password: Annotated[str, Form()],
    response: Response,
):
    ...
    response.set_cookie("session_id", new_session_id, httponly=True, secure=True, samesite="lax")
```

- **Headers:** Python names can't contain `-`, so FastAPI converts `accept_language` to `Accept-Language` for you.
- **Forms** are how an HTML `<form>` sends data. They need the `python-multipart` package, and one endpoint can't take both a form and a JSON body.
- **Cookies** are stored by the browser and sent back with later requests. Three attributes protect them:
  - `httponly`: JavaScript can't read it, so an injected script can't steal it.
  - `secure`: it's only sent over HTTPS.
  - `samesite`: limits when it's sent with requests that come from other sites.

```quiz
`response.set_cookie("session_id", token, httponly=True, secure=True, max_age=3600)` runs once. How many cookies does the browser store?
- [ ] Four: one for each argument
- [ ] Three: `httponly`, `secure` and `max_age`
- [ ] Two: the session and its expiry time
- [x] One, called `session_id`. The rest are rules the browser follows for it
> `httponly`, `secure` and `max_age` are **attributes** of one cookie. They tell the browser how to treat it, and they are never sent back to the server. To store three values, you call `set_cookie` three times.
```

## Book vs today

The book was written in 2022, for Python 3.8 and Pydantic 1. Its ideas still hold, but read its code with this table next to it:

| In the book | Today | Why |
|---|---|---|
| `Optional[str] = None` | `str \| None = None` | Built into Python since 3.10 |
| `q: str = Query(...)`, `Header(None)` | `q: Annotated[str, Query()]` | The default stays a normal Python default, and the order of parameters stops mattering |
| `uvicorn main:app --reload` | `fastapi dev` while developing, `fastapi run` in production | The same server, with sensible settings for each |
| `.dict()`, `@validator`, `class Config` | `.model_dump()`, `@field_validator`, `model_config` | Pydantic 2 renamed them |
| Errors returned as `{"message": "…"}` with status 200 | `raise HTTPException(...)` with a 4xx code | Clients check the status code first (chapter 2) |
| Login as a `GET` with the password in the URL | `POST` with a form or JSON body | URLs are logged |

## Build it for real

```challenge
title: Start the bank API
The exercises tested small apps without a server. Now start your own service, which grows with every chapter. Work in the repository's `practice/` folder.
- [ ] Create the project: `mkdir -p practice/fastapi && cd practice/fastapi && uv init --bare bank_api && cd bank_api`
- [ ] Add FastAPI with its command-line tools: `uv add "fastapi[standard]"`
- [ ] Create `main.py` and write `GET /health`, plus list, read, create and patch for accounts, with a dict as the "database". Type it from memory, not by pasting
- [ ] Start it with `uv run fastapi dev` and open <http://127.0.0.1:8000/docs>
- [ ] In `/docs`, press **Try it out** and create an account. Check that the response has no PIN
- [ ] Send a bad body (a 3-digit PIN) and read the 422: which part tells you *where* the problem is, and which part tells you *what* it is?
- [ ] Call it from another terminal: `curl -i "http://127.0.0.1:8000/accounts?limit=1"`. Find the status line and the content type
- [ ] Save `main.py` with a small change while the server runs. Then list the accounts again. Where did your data go?
> The 422 body has a `detail` list. In each item, `loc` says where (for example `["body", "pin"]`) and `msg` says what. Your accounts disappeared because `fastapi dev` restarts the process on every save, and a dict lives only in that process's memory. That's why chapter 5 brings in a database.
```

## Recap

- FastAPI reads your type hints: path, query or body. Bad input gets a 422 before your function runs.
- The first matching route wins, so fixed paths go before `/{id}`.
- Use separate models for input and output. The response model is what stops private data from leaking.
- In a `PATCH`, "not sent" and "null" are different. Use `model_dump(exclude_unset=True)`.
- `GET` never changes anything, and secrets never go in a URL.
- Money is a whole number of the smallest unit, never a `float`.

**Next time:** redo the exercises from the starter. Then open any public API's docs and pick one endpoint. What would its function signature look like in FastAPI?
