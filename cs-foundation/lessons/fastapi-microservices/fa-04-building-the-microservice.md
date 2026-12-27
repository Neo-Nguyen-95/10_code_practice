---
title: Building the microservice application
section: fastapi-microservices
chapter: 4
minutes: 110
summary: Decide when to split a service, call another one without going down with it, build a small gateway, write logs that tell the truth, and keep settings out of the code.
---

## How to use this lesson

Until now you had one app. This chapter is about **several**: where to draw the border between them, and what changes once a function call becomes a network call.

- **In the book:** chapter 4, *Building the Microservice Application* (pages 77–104).
- **From earlier chapters:** middleware and request ids (chapter 2), `Depends` and layers (chapter 3).

As before: read the tests first, use hints one at a time, and redo each exercise from the starter a week later.

## 1. One app or many?

A **microservice** owns one business capability **and its data**. In a bank: accounts, cards, notifications. The book gives two ways to find the borders:

- **By business unit:** follow the organisation. The cards department gets the cards service.
- **By subdomain:** follow the rules and the words. "Limit" means one thing for a card and another for a loan, so those are two subdomains.

**The test of a good border:** can you change and deploy one service without touching the others? If every feature needs three services changed on the same day, you have one application that happens to be cut into three pieces.

Splitting has a price, and you pay it on every request:

| Inside one app | Between two services |
|---|---|
| A function call takes nanoseconds | A network call takes milliseconds, or never answers |
| It works or raises | It works, fails, or **works and you never hear about it** |
| One database transaction covers everything | Each service has its own database, and no shared transaction |
| One log, one deployment | Several of each |

So start with **one well-structured app**, with a router and a service layer per module. This is called a **modular monolith**. Split a module off when you have a reason, not because of a diagram.

```quiz
Which of these are good reasons to split a module into its own service? Select all that apply.
- [x] Another team owns it and needs to release on its own schedule
- [x] It needs twenty copies at the end of the month, and the rest needs two
- [ ] The file `main.py` has become too long
- [x] It must keep running when the rest of the bank is down
- [ ] Two modules often change together
> Teams, load and failure are reasons to split, because they're about *running* the software. A long file needs routers (chapter 2), not a network. And two modules that change together belong together: split them, and every change becomes two deployments.
```

### Mounting is not splitting

The book builds its "microservices" by **mounting** FastAPI apps inside a main app:

```python
app = FastAPI()
app.mount("/accounts", accounts_app)
app.mount("/cards", cards_app)
```

A mounted app has its own `/docs`, routes and exception handlers. But all of them share one process, one deployment and one crash, so this is a modular monolith. That's fine, as long as you call it that.

There's one trap. The main app's **middleware** also runs for mounted apps, but its **dependencies** don't:

```quiz
What does this app answer to `GET /cards/7` without an API key?

~~~python
cards_app = FastAPI()

@cards_app.get("/{card_id}")
def read_card(card_id: int):
    return {"id": card_id}

app = FastAPI(dependencies=[Depends(require_api_key)])
app.mount("/cards", cards_app)
~~~
- [ ] 401, because the guard covers the whole app
- [x] 200, with the card: the guard doesn't reach mounted apps
- [ ] 404, because mounted apps need their own prefix
- [ ] 500, because `cards_app` doesn't know `require_api_key`
> A mounted app is a separate FastAPI app. The main one only passes the request on, so `dependencies=[...]` applies to its own routes and to included routers. Give each mounted app its own guard, or use `include_router`, where the guard does apply. And write a test that calls every module without a key.
```

## 2. Settings come from outside

The same code runs on your laptop, in test and in production. Only the settings differ: addresses, passwords, limits. They come from **environment variables**, which is one of the rules of the *12-factor app*. `pydantic-settings` reads and checks them:

```python
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="LOANS_", env_file=".env", extra="ignore", hide_input_in_errors=True
    )

    database_url: SecretStr                       # required: no default
    max_term_months: int = Field(default=60, ge=6, le=360)
```

`LOANS_MAX_TERM_MONTHS=120` in the environment becomes the number `120`. Things to know:

- **A required setting has no default.** Then a forgotten password stops the app at startup, with a clear message. A default like `"changeme"` lets it start, and you find out much later.
- **`SecretStr`** prints as `**********`, so the password doesn't end up in a log by accident. Call `.get_secret_value()` where you really need it.
- **`.env` is for your laptop.** Put it in `.gitignore`. Real environment variables win over it.
- **`extra="ignore"`** matters when `.env` has other lines too. Without it, an unknown name in the file is an error.
- **`hide_input_in_errors=True`** closes a leak. Without it, the error about one missing setting also prints the values of the others, passwords included.

Read the settings once, through a dependency. Then a test can replace them, as in chapter 3:

```python
@lru_cache
def get_settings() -> Settings:
    return Settings()
```

```py-exercise
title: Settings that fail early
kind: spec
packages: fastapi httpx2 pydantic_settings
hint: `class Settings(BaseSettings)` with `model_config = SettingsConfigDict(env_prefix="BANK_")`. The field `cards_url` is then read from `BANK_CARDS_URL`.
hint: A field without a default is required. A field with limits is `timeout_seconds: float = Field(default=2, gt=0, le=10)`.
hint: `api_key: SecretStr` hides the value when the settings are printed.
hint: `get_settings()` returns `Settings()`, with `@lru_cache` above it. The endpoint takes `settings: Annotated[Settings, Depends(get_settings)]`.
This app reads its settings when the file is imported, invents an API key when there is none, and accepts any timeout. Write a `Settings` class instead:

- `BANK_CARDS_URL`: required
- `BANK_API_KEY`: required, and hidden when the settings are printed
- `BANK_TIMEOUT_SECONDS`: a number above 0 and at most 10, default 2

Add `get_settings()`, which creates the settings on the first call and returns the same object afterwards. `/info` gets them through `Depends`.
--- starter
import os
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

CARDS_URL = os.environ.get("BANK_CARDS_URL", "http://localhost:8001")
API_KEY = os.environ.get("BANK_API_KEY", "changeme")
TIMEOUT_SECONDS = os.environ.get("BANK_TIMEOUT_SECONDS", 2)

app = FastAPI()


@app.get("/info")
def info():
    return {"cards_url": CARDS_URL, "timeout_seconds": TIMEOUT_SECONDS}
--- tests
import os

from fastapi.testclient import TestClient
from pydantic import ValidationError


def set_environment(**values):
    for name in [name for name in os.environ if name.startswith("BANK_")]:
        del os.environ[name]
    os.environ.update(values)


def is_rejected(**values):
    set_environment(**values)
    try:
        Settings()
    except ValidationError:
        return True
    return False


GOOD = {"BANK_CARDS_URL": "http://cards.test", "BANK_API_KEY": "s3cret-key"}


def test_values_come_from_the_environment():
    set_environment(**GOOD, BANK_TIMEOUT_SECONDS="1.5")
    settings = Settings()
    assert settings.cards_url == "http://cards.test"
    assert settings.timeout_seconds == 1.5


def test_the_timeout_has_a_default():
    set_environment(**GOOD)
    assert Settings().timeout_seconds == 2


def test_missing_settings_stop_the_app():
    assert is_rejected(BANK_CARDS_URL="http://cards.test"), "started without an API key"
    assert is_rejected(BANK_API_KEY="s3cret-key"), "started without the address of the cards service"


def test_a_bad_timeout_stops_the_app():
    for bad in ("soon", "0", "-1", "60"):
        assert is_rejected(**GOOD, BANK_TIMEOUT_SECONDS=bad), f"accepted a timeout of {bad}"


def test_the_key_is_hidden_when_printed():
    set_environment(**GOOD)
    settings = Settings()
    assert "s3cret-key" not in f"{settings} {settings!r}"
    assert settings.api_key.get_secret_value() == "s3cret-key"


def test_settings_are_read_once():
    set_environment(**GOOD)
    assert get_settings() is get_settings()


def test_the_endpoint_gets_its_settings_injected():
    other = Settings(cards_url="http://other.test", api_key="x", timeout_seconds=5)
    app.dependency_overrides[get_settings] = lambda: other
    try:
        response = TestClient(app).get("/info")
    finally:
        app.dependency_overrides.clear()
    assert response.json() == {"cards_url": "http://other.test", "timeout_seconds": 5}
--- solution
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="BANK_")

    cards_url: str
    api_key: SecretStr
    timeout_seconds: float = Field(default=2, gt=0, le=10)


@lru_cache
def get_settings():
    return Settings()


app = FastAPI()


@app.get("/info")
def info(settings: Annotated[Settings, Depends(get_settings)]):
    return {"cards_url": settings.cards_url, "timeout_seconds": settings.timeout_seconds}
```

One catch: `get_settings()` runs on the first request that needs it. To fail at **startup**, also call it when the app starts, for example in a `lifespan` function or next to `app = FastAPI()` in `main.py`.

## 3. Calling another service

When the accounts service needs a customer's cards, it sends an HTTP request:

```python
client = httpx2.Client(base_url="http://loans.internal", timeout=2)

response = client.get(f"/customers/{customer_id}/loans")
response.raise_for_status()      # 4xx and 5xx become an exception
loans = response.json()
```

Four rules turn this into something you can run in production:

1. **Always choose a timeout.** `httpx2` gives up after 5 seconds by default, and the `requests` package that the book also uses waits **forever**. While you wait, your own caller waits too.
2. **Check the status before you read the body.** An error has a JSON body as well.
3. **Share one client**, so connections are reused. The book opens a new client for each call.
4. **Decide what a failure means for you.** Is the answer essential? Then fail with a 503. Is it an extra? Then answer without it, and **say so**.

`httpx2` reports trouble in three ways, and they mean different things:

| What happened | Exception |
|---|---|
| No answer in time | `httpx2.TimeoutException` |
| No connection (also covers timeouts) | `httpx2.TransportError` |
| An answer with 4xx or 5xx, after `raise_for_status()` | `httpx2.HTTPStatusError` |

All three are kinds of `httpx2.HTTPError`.

```quiz
This is how the book's services call each other. The other service has a bug and answers **500** with `{"detail": "Internal error"}`. What does *your* caller get?

~~~python
@app.get("/customers/{customer_id}/loans")
def list_loans(customer_id: int):
    response = client.get(f"/customers/{customer_id}/loans")
    return response.json()
~~~
- [ ] 500 with the same body
- [x] 200 with `{"detail": "Internal error"}`
- [ ] 502 Bad Gateway
- [ ] An empty list
> `response.json()` is just a dict, and returning a dict from an endpoint means 200. The error has become a success, and the caller will look for loans inside it. `raise_for_status()` is the smallest fix.
```

### The answer you never hear

A timeout tells you that **you stopped waiting**. It doesn't tell you what the other side did.

```quiz
You send `POST /cards` to the cards service to order a new card. After 2 seconds you get a timeout. Was the card ordered?
- [ ] No: a timeout cancels the request
- [ ] Yes: the request was sent
- [x] You can't know from here
- [ ] Only if the cards service uses `async def`
> The request may never have arrived, or the card may be in the printer with only the answer lost. If you simply retry, the customer could get two cards. For a `GET`, retrying is safe. For a `POST`, send a unique **idempotency key** with each order, so the other side can recognise the second attempt and not repeat the work. Chapter 5 has an exercise with one.
```

```py-exercise
title: Go on without the cards service
kind: spec
packages: fastapi httpx2
hint: Look up the account first and raise the 404. Then the cards service isn't asked about an account that doesn't exist.
hint: `client.get(path, headers={"X-Request-ID": request_id})`. Read the incoming header with `x_request_id: Annotated[str | None, Header()] = None`.
hint: A 404 from the cards service is an answer: this customer has no cards. Handle it before `raise_for_status()`.
hint: Put the call in its own function that returns a list, or `None` when anything goes wrong: `except httpx2.HTTPError: return None`. That covers timeouts, lost connections and 5xx.
The account page shows an account **and** its cards. The cards come from another service, and today the whole page breaks when that service does. Finish `GET /accounts/{account_id}`:

| The cards service | Your answer (status 200) |
|---|---|
| returns a list | `"cards": [...]`, `"cards_available": true` |
| answers 404 (no cards) | `"cards": []`, `"cards_available": true` |
| is too slow, unreachable, or answers 5xx | `"cards": null`, `"cards_available": false` |

Also:

- An unknown account is a 404, **without** asking the cards service.
- Pass the caller's `X-Request-ID` on to the cards service, if there is one.
- `get_cards_client()` returns one shared client that waits 2 seconds at most.

The tests replace the network with `httpx2.MockTransport`: a function that plays the other service.
--- starter
from functools import lru_cache
from typing import Annotated

import httpx2
from fastapi import Depends, FastAPI, Header, HTTPException

ACCOUNTS = {1: "Lan", 2: "Minh"}

app = FastAPI()


def get_cards_client():
    return httpx2.Client(base_url="http://cards.internal", timeout=None)


@app.get("/accounts/{account_id}")
def read_account(account_id: int, client: Annotated[httpx2.Client, Depends(get_cards_client)]):
    cards = client.get(f"/accounts/{account_id}/cards").json()
    return {"id": account_id, "owner": ACCOUNTS[account_id], "cards": cards, "cards_available": True}
--- tests
import httpx2
from fastapi.testclient import TestClient


def get_account(account_id, cards_service, headers=None):
    fake = httpx2.Client(base_url="http://cards.internal", transport=httpx2.MockTransport(cards_service))
    app.dependency_overrides[get_cards_client] = lambda: fake
    try:
        client = TestClient(app, raise_server_exceptions=False)
        return client.get(f"/accounts/{account_id}", headers=headers)
    finally:
        app.dependency_overrides.clear()


def check_works_without_cards(cards_service):
    response = get_account(1, cards_service)
    assert response.status_code == 200, f"the page is down: {response.status_code}"
    assert response.json() == {"id": 1, "owner": "Lan", "cards": None, "cards_available": False}


def test_shows_the_cards():
    response = get_account(1, lambda request: httpx2.Response(200, json=[{"last4": "4242"}]))
    assert response.json() == {
        "id": 1, "owner": "Lan", "cards": [{"last4": "4242"}], "cards_available": True,
    }


def test_no_cards_is_not_a_failure():
    response = get_account(2, lambda request: httpx2.Response(404, json={"detail": "no cards"}))
    assert response.status_code == 200
    assert response.json() == {"id": 2, "owner": "Minh", "cards": [], "cards_available": True}


def test_too_slow():
    def too_slow(request):
        raise httpx2.ReadTimeout("no answer", request=request)

    check_works_without_cards(too_slow)


def test_unreachable():
    def unreachable(request):
        raise httpx2.ConnectError("connection refused", request=request)

    check_works_without_cards(unreachable)


def test_broken():
    check_works_without_cards(lambda request: httpx2.Response(500, json={"detail": "bug"}))


def test_unknown_account_is_404_without_a_call():
    calls = []

    def cards_service(request):
        calls.append(request)
        return httpx2.Response(200, json=[])

    assert get_account(99, cards_service).status_code == 404
    assert calls == [], "the cards service was asked about an account that doesn't exist"


def test_the_request_id_travels_along():
    seen = []

    def cards_service(request):
        seen.append(request.headers.get("X-Request-ID"))
        return httpx2.Response(200, json=[])

    get_account(1, cards_service, headers={"X-Request-ID": "abc-123"})
    assert seen == ["abc-123"]


def test_the_real_client_is_shared_and_impatient():
    client = get_cards_client()
    assert client is get_cards_client(), "every call creates a new client"
    waits = client.timeout
    for limit in (waits.connect, waits.read):
        assert limit is not None and limit <= 2, f"waits {limit} seconds"
--- solution
from functools import lru_cache
from typing import Annotated

import httpx2
from fastapi import Depends, FastAPI, Header, HTTPException

ACCOUNTS = {1: "Lan", 2: "Minh"}

app = FastAPI()


@lru_cache
def get_cards_client():
    return httpx2.Client(base_url="http://cards.internal", timeout=2)


def fetch_cards(client, account_id, request_id):
    """The cards of an account, or None if the cards service can't tell us."""
    headers = {"X-Request-ID": request_id} if request_id else {}
    try:
        response = client.get(f"/accounts/{account_id}/cards", headers=headers)
        if response.status_code == 404:
            return []
        response.raise_for_status()
        return response.json()
    except httpx2.HTTPError:
        return None


@app.get("/accounts/{account_id}")
def read_account(
    account_id: int,
    client: Annotated[httpx2.Client, Depends(get_cards_client)],
    x_request_id: Annotated[str | None, Header()] = None,
):
    if account_id not in ACCOUNTS:
        raise HTTPException(status_code=404, detail="Account not found")
    cards = fetch_cards(client, account_id, x_request_id)
    return {
        "id": account_id,
        "owner": ACCOUNTS[account_id],
        "cards": cards,
        "cards_available": cards is not None,
    }
```

Look at the difference between `[]` and `null` in the answer. "You have no cards" and "we can't show your cards right now" are different messages, and a customer who reads the wrong one calls the bank.

In a real service, also **log** the failure before you return `None`. Otherwise the cards can be missing for a week before somebody notices.

## 4. A gateway: one front door

Your mobile app shouldn't need to know that accounts live on one server and cards on another. An **API gateway** gives it a single address:

```diagram
title: The gateway knows where each service lives. The clients don't
digraph {
  rankdir=LR;
  mobile [label="Mobile app"];
  web [label="Web bank"];
  gateway [label="Gateway"];
  accounts [label="accounts service"];
  cards [label="cards service"];
  notifications [label="notifications service"];
  mobile -> gateway;
  web -> gateway;
  gateway -> accounts;
  gateway -> cards;
  gateway -> notifications;
}
```

It's also the place for jobs that every service needs once: checking the login, limiting the number of requests, adding the request id.

The book's version raises an exception to **redirect** the client to the right app. With a redirect, the client makes the second call itself, so it still has to reach the inner service. A real gateway **forwards**: it makes the second call for the client.

Two status codes exist for exactly this job:

- **502 Bad Gateway:** I couldn't get a proper answer from the service behind me.
- **504 Gateway Timeout:** the service behind me didn't answer in time.

```py-exercise
title: A small gateway
kind: spec
packages: fastapi httpx2
hint: `{path:path}` in the route also matches slashes, so `/api/accounts/1/transfers` gives `service="accounts"` and `path="1/transfers"`.
hint: `await client.request(request.method, url, params=request.query_params.multi_items(), content=await request.body(), headers=...)`. A plain `params=request.query_params` loses repeated parameters like `?tag=a&tag=b`.
hint: Build the headers from your list: `{name: request.headers[name] for name in FORWARDED_HEADERS if name in request.headers}`.
hint: Answer with `Response(content=answer.content, status_code=answer.status_code, media_type=answer.headers.get("content-type"))`. Then an upstream 404 stays a 404.
hint: A timeout is also a `TransportError`, so catch `httpx2.TimeoutException` first.
Finish the gateway. `/api/{service}/{path}` is forwarded to the service with that name:

- The method, path, query parameters and body arrive unchanged. So do the headers in `FORWARDED_HEADERS`, and no others from the client.
- The client gets the service's status code, body and content type, also when the service says 404 or 409.
- An unknown service name is a **404**.
- A service that doesn't answer in time is a **504**, and one that can't be reached is a **502**.

The endpoint is `async def`, because it has to `await request.body()`. So the client is an `AsyncClient`, and its calls need `await`.
--- starter
from typing import Annotated

import httpx2
from fastapi import Depends, FastAPI, HTTPException, Request, Response

SERVICES = {
    "accounts": "http://accounts.internal",
    "cards": "http://cards.internal",
}
FORWARDED_HEADERS = ("authorization", "content-type", "x-request-id")

app = FastAPI()
shared_client = httpx2.AsyncClient(timeout=2)


def get_client():
    return shared_client


@app.api_route("/api/{service}/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def forward(
    service: str,
    path: str,
    request: Request,
    client: Annotated[httpx2.AsyncClient, Depends(get_client)],
):
    answer = await client.get(f"{SERVICES[service]}/{path}")
    return answer.json()
--- tests
import json

import httpx2
from fastapi.testclient import TestClient


def send(service, method, path, **kwargs):
    fake = httpx2.AsyncClient(transport=httpx2.MockTransport(service))
    app.dependency_overrides[get_client] = lambda: fake
    try:
        return TestClient(app, raise_server_exceptions=False).request(method, path, **kwargs)
    finally:
        app.dependency_overrides.clear()


def echo(request):
    """Plays any service: tells what it received."""
    return httpx2.Response(200, json={
        "method": request.method,
        "host": request.url.host,
        "path": request.url.path,
        "query": request.url.query.decode(),
        "body": request.content.decode(),
    })


def test_finds_the_right_service():
    assert send(echo, "GET", "/api/accounts/1").json()["host"] == "accounts.internal"
    assert send(echo, "GET", "/api/cards/1").json()["host"] == "cards.internal"


def test_forwards_path_and_query():
    received = send(echo, "GET", "/api/accounts/1/transfers?page=2&tag=a&tag=b").json()
    assert received["path"] == "/1/transfers"
    assert received["query"] == "page=2&tag=a&tag=b"


def test_forwards_method_and_body():
    received = send(echo, "POST", "/api/cards/orders", json={"account_id": 1}).json()
    assert received["method"] == "POST"
    assert json.loads(received["body"]) == {"account_id": 1}
    assert send(echo, "DELETE", "/api/cards/1").json()["method"] == "DELETE"


def test_forwards_only_the_chosen_headers():
    seen = {}

    def service(request):
        seen.update(request.headers)
        return httpx2.Response(200, json={})

    send(service, "GET", "/api/accounts/1",
         headers={"Authorization": "Bearer t", "X-Request-ID": "abc", "X-Internal-Admin": "yes"})
    assert seen.get("authorization") == "Bearer t"
    assert seen.get("x-request-id") == "abc"
    assert "x-internal-admin" not in seen, "a client could pretend to be an internal service"


def test_the_answer_comes_back_unchanged():
    def conflict(request):
        return httpx2.Response(409, json={"detail": "Not enough money"})

    response = send(conflict, "POST", "/api/accounts/1/transfers", json={"amount": 5})
    assert response.status_code == 409
    assert response.json() == {"detail": "Not enough money"}


def test_the_answer_does_not_have_to_be_json():
    def csv_file(request):
        return httpx2.Response(200, text="id,amount\n1,50\n", headers={"content-type": "text/csv"})

    response = send(csv_file, "GET", "/api/accounts/1/export")
    assert response.text == "id,amount\n1,50\n"
    assert response.headers["content-type"].startswith("text/csv")


def test_unknown_service_is_404():
    assert send(echo, "GET", "/api/loans/1").status_code == 404


def test_too_slow_is_504():
    def too_slow(request):
        raise httpx2.ReadTimeout("no answer", request=request)

    assert send(too_slow, "GET", "/api/cards/1").status_code == 504


def test_unreachable_is_502():
    def unreachable(request):
        raise httpx2.ConnectError("connection refused", request=request)

    assert send(unreachable, "GET", "/api/cards/1").status_code == 502
--- solution
from typing import Annotated

import httpx2
from fastapi import Depends, FastAPI, HTTPException, Request, Response

SERVICES = {
    "accounts": "http://accounts.internal",
    "cards": "http://cards.internal",
}
FORWARDED_HEADERS = ("authorization", "content-type", "x-request-id")

app = FastAPI()
shared_client = httpx2.AsyncClient(timeout=2)


def get_client():
    return shared_client


@app.api_route("/api/{service}/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def forward(
    service: str,
    path: str,
    request: Request,
    client: Annotated[httpx2.AsyncClient, Depends(get_client)],
):
    if service not in SERVICES:
        raise HTTPException(status_code=404, detail="Unknown service")
    try:
        answer = await client.request(
            request.method,
            f"{SERVICES[service]}/{path}",
            params=request.query_params.multi_items(),
            content=await request.body(),
            headers={name: request.headers[name] for name in FORWARDED_HEADERS if name in request.headers},
        )
    except httpx2.TimeoutException:
        raise HTTPException(status_code=504, detail=f"{service} did not answer in time")
    except httpx2.TransportError:
        raise HTTPException(status_code=502, detail=f"{service} can't be reached")
    return Response(
        content=answer.content,
        status_code=answer.status_code,
        media_type=answer.headers.get("content-type"),
    )
```

Two details are about security:

- **The client chooses a name from your list, never an address.** A gateway that calls whatever URL it's given lets outsiders reach your internal network. That attack is called *SSRF* (server-side request forgery).
- **Headers are forwarded from a list.** If the services trust a header like `X-Internal-Admin`, a client must not be able to send it through the front door.

You've now seen what's inside a gateway. In production, use a ready-made one such as NGINX, Traefik or your cloud provider's. Chapter 11 comes back to this.

## 5. Logs that tell the truth

With several services, "what happened to this transfer?" is answered by the logs, or not at all. Two things make them useful: a **request id on every line**, and lines that are **true**.

You could pass the request id to every function, but then all your code would carry it around. A **context variable** does it for you: each request sees its own value, even with many requests at once.

```python
from contextvars import ContextVar

customer_id = ContextVar("customer_id", default="-")

token = customer_id.set("c-42")   # from here on, in this request only
customer_id.get()                 # "c-42", in any function that's called from here
customer_id.reset(token)          # back to what it was
```

A logging **filter** can then add the value to every line:

```python
class CustomerIdFilter(logging.Filter):
    def filter(self, record):
        record.customer_id = customer_id.get()
        return True               # True means: keep this line

logger.addFilter(CustomerIdFilter())
```

Now the second part. This is the shape of the book's logging middleware:

```python
try:
    response = await call_next(request)
except Exception as error:
    logger.error(f"Request to {request.url.path} failed")
    response = JSONResponse({"success": False}, status_code=500)
finally:
    logger.info(f"Successfully accessed {request.url.path}")
    return response
```

`finally` runs in every case, so a failed request is logged as failed **and** as successful. The reason for the failure (the traceback) isn't logged at all, because the exception was caught and dropped.

```py-exercise
title: Every line knows its request
kind: spec
packages: fastapi httpx2
hint: Create `request_id_var = ContextVar("request_id", default="-")` at the top of the file, and a `logging.Filter` class that copies its value to `record.request_id`. Add the filter to `logger`.
hint: In the middleware: `request_id = request.headers.get("X-Request-ID") or str(uuid4())`, then `token = request_id_var.set(request_id)`.
hint: Write the success line **after** `call_next`, inside the `try`, with the real status code: `logger.info("%s %s %s", request.method, request.url.path, response.status_code)`.
hint: `except Exception:` then `logger.exception(...)`, which logs at ERROR level **with** the traceback, then a bare `raise`. The only thing in `finally` is `request_id_var.reset(token)`.
The middleware below is built like the book's. Make its logs useful:

- Every line that `logger` writes during a request has the attribute `record.request_id`, also the line inside `calculate_interest`, which knows nothing about requests. The id comes from the `X-Request-ID` header, or is a new one.
- Outside a request, `record.request_id` is `"-"`.
- The response carries the id in its `X-Request-ID` header.
- After each answered request there is one INFO line with method, path and status code: `GET /accounts/1/interest 200`. A 404 is an answer too.
- After an unexpected exception there is one ERROR line **with the traceback**, and no INFO line that claims success. The exception goes on, so FastAPI answers 500.
--- starter
import logging
from contextvars import ContextVar
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger("bank")
logger.setLevel(logging.INFO)

BALANCES = {1: 1000, 2: None}

app = FastAPI()


@app.middleware("http")
async def log_requests(request: Request, call_next):
    try:
        response = await call_next(request)
    except Exception:
        logger.error(f"{request.method} {request.url.path} failed")
        response = JSONResponse({"success": False}, status_code=500)
    finally:
        logger.info(f"Successfully accessed {request.url.path}")
        return response


def calculate_interest(balance):
    logger.info("calculating interest")
    return balance * 5 // 100


@app.get("/accounts/{account_id}/interest")
def read_interest(account_id: int):
    if account_id not in BALANCES:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"interest": calculate_interest(BALANCES[account_id])}
--- tests
import logging

from fastapi.testclient import TestClient


class RecordList(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append(record)


def call(path, **kwargs):
    """The response, and everything that was logged on the way."""
    handler = RecordList()
    logger.addHandler(handler)
    try:
        response = TestClient(app, raise_server_exceptions=False).get(path, **kwargs)
    finally:
        logger.removeHandler(handler)
    return response, handler.records


def test_every_line_has_the_request_id():
    response, records = call("/accounts/1/interest", headers={"X-Request-ID": "abc-123"})
    assert response.json() == {"interest": 50}
    assert [record.request_id for record in records] == ["abc-123", "abc-123"]
    assert response.headers["X-Request-ID"] == "abc-123"


def test_a_missing_id_is_created():
    first, first_records = call("/accounts/1/interest")
    second, _ = call("/accounts/1/interest")
    assert first.headers["X-Request-ID"] != second.headers["X-Request-ID"]
    assert {record.request_id for record in first_records} == {first.headers["X-Request-ID"]}


def test_outside_a_request_there_is_a_dash():
    call("/accounts/1/interest", headers={"X-Request-ID": "abc-123"})
    handler = RecordList()
    logger.addHandler(handler)
    logger.info("nightly job")
    logger.removeHandler(handler)
    assert handler.records[0].request_id == "-"


def test_an_answered_request_is_one_info_line():
    _, records = call("/accounts/1/interest")
    assert records[-1].levelname == "INFO"
    assert records[-1].getMessage() == "GET /accounts/1/interest 200"


def test_a_404_is_logged_as_a_404():
    response, records = call("/accounts/99/interest")
    assert response.status_code == 404
    assert [record.getMessage() for record in records] == ["GET /accounts/99/interest 404"]


def test_a_crash_is_logged_with_its_reason():
    response, records = call("/accounts/2/interest", headers={"X-Request-ID": "crash-1"})
    assert response.status_code == 500
    assert [record.levelname for record in records] == ["INFO", "ERROR"], "one ERROR line, and no success line"
    error = records[-1]
    assert error.request_id == "crash-1"
    assert error.exc_info and error.exc_info[0] is TypeError, "the traceback is missing"


def test_the_exception_is_not_swallowed():
    try:
        TestClient(app).get("/accounts/2/interest")
    except TypeError:
        return
    raise AssertionError("the TypeError disappeared")
--- solution
import logging
from contextvars import ContextVar
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request

request_id_var = ContextVar("request_id", default="-")


class RequestIdFilter(logging.Filter):
    def filter(self, record):
        record.request_id = request_id_var.get()
        return True


logger = logging.getLogger("bank")
logger.setLevel(logging.INFO)
logger.addFilter(RequestIdFilter())

BALANCES = {1: 1000, 2: None}

app = FastAPI()


@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid4())
    token = request_id_var.set(request_id)
    try:
        response = await call_next(request)
        logger.info("%s %s %s", request.method, request.url.path, response.status_code)
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception:
        logger.exception("%s %s failed", request.method, request.url.path)
        raise
    finally:
        request_id_var.reset(token)


def calculate_interest(balance):
    logger.info("calculating interest")
    return balance * 5 // 100


@app.get("/accounts/{account_id}/interest")
def read_interest(account_id: int):
    if account_id not in BALANCES:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"interest": calculate_interest(BALANCES[account_id])}
```

Now put this exercise and the cards exercise together. If every service reads `X-Request-ID`, logs it and passes it on, then one search shows a request's whole journey. This is the idea behind **distributed tracing** (chapter 11).

Never log passwords, tokens, full card numbers or PINs. Logs are copied to many places, and many people can read them.

## 6. Inside a service: two kinds of models

The book ends its tour with the layers you built in chapter 3: endpoint, service, repository. It adds one useful rule: keep **data models** (how you store things) apart from **request and response models** (what clients see).

It feels like writing the same class twice. The gain comes later:

- You can rename a column without breaking every client.
- A new internal field, like a risk score, doesn't appear in the API by accident.
- The client can't set fields that are yours to set, like `balance`.

One warning about the book's repositories: each method has a bare `except:` that returns `False`. "Not found", "the disk is full" and "I misspelled a name" all become the same `False`. Let exceptions out, or raise one with a meaning, as you did in chapter 2.

## Book vs today

| In the book | Today | Why |
|---|---|---|
| Mounted apps are independent microservices | They're a modular monolith, and often the better choice | One process, one deployment, one crash |
| A gateway that redirects by raising exceptions | A gateway that forwards | With a redirect, clients still need to reach the inner services |
| `from pydantic import BaseSettings` | `from pydantic_settings import BaseSettings, SettingsConfigDict` | Settings moved to their own package with Pydantic 2 |
| `class Config: env_file = ...` | `model_config = SettingsConfigDict(env_file=...)` | The Pydantic 2 style |
| A new `httpx` client per call, or `requests` | One shared client with a timeout you chose | Reused connections. `requests` has no default timeout |
| `data=json.dumps(jsonable_encoder(model))` | `json=model.model_dump(mode="json")` | Shorter, and it also sets the `Content-Type` header |
| "The `logging` module always causes errors with FastAPI" | It works fine, and Uvicorn itself uses it | Loguru is a matter of taste, not a requirement |
| "Successfully accessed" in `finally` | Log the status code after the answer, and the traceback after a crash | A log line must be true |

## Build it for real

```challenge
title: Two services and a power cut
Give `practice/fastapi/bank_api/` a neighbour, then see what happens when the neighbour dies.
- [ ] Add settings: `uv add pydantic-settings`, a `config.py` with a `Settings` class (address of the cards service, timeout, API key), and a `.env` file with your local values
- [ ] Check that Git ignores the file: `git check-ignore -v .env` must print a line. If it prints nothing, add `.env` to `.gitignore`
- [ ] Call `get_settings()` in `main.py`, next to `app = FastAPI()`. Then remove a required value from `.env` and start the app. It should stop with a message that names the missing setting
- [ ] Create a second project next to the first: `uv init --bare cards_api`, then `uv add "fastapi[standard]"`. One file is enough: `GET /accounts/{account_id}/cards` with some fixed data
- [ ] Start both, each in its own terminal: `uv run fastapi dev main.py` for the bank, and `uv run fastapi dev main.py --port 8001` for the cards
- [ ] Your app itself now needs `httpx2`, not only your tests, so run `uv add httpx2`. Then show the cards on the account page
- [ ] Stop the cards service with Ctrl+C and call the account page. Does it still answer 200, with `cards_available: false`?
- [ ] Now make it slow instead: add `time.sleep(30)` to the cards endpoint. How long does your account page take? Is that the timeout you chose?
- [ ] Add the request id to the logs of both services, and send one request with `curl -H "X-Request-ID: test-1" ...`. Find `test-1` in both terminals
> A dead neighbour is easy: the connection is refused within milliseconds. A **slow** one is worse, because every request keeps waiting, and soon all your threads do nothing else. That's how one slow service takes down a whole company. The timeout is what stops it from spreading to you.
```

## Recap

- Start with one well-structured app. Split for teams, load or failure, not for file size.
- Mounted apps are one process. Middleware reaches them, app-level dependencies don't.
- Settings come from the environment, are checked at startup, and hide their secrets.
- Every network call needs a timeout, a status check and a plan for failure. After a timeout, you don't know what happened.
- A gateway forwards: 502 for no connection, 504 for no answer in time.
- Put one request id on every log line, and never log a success you haven't seen.

**Next time:** redo the exercises from the starter. Then look at a program you know that calls another system. What is its timeout, and who chose it?
