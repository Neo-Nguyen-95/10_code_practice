---
title: Other advanced features
section: fastapi-microservices
chapter: 9
minutes: 110
summary: Sessions that really end, CORS that lets in only your own web app, big downloads, documentation people can trust, and tests that find bugs.
---

## How to use this lesson

This chapter is a collection: the things your API needs when a browser uses it, when other teams use it, and when you change it next year.

- **In the book:** chapter 9, *Utilizing Other Advanced Features* (pages 287–324). You can skim the pages on HTML, Bootstrap and Jinja2 if you only build APIs.
- **From earlier chapters:** middleware (chapter 2), `dependency_overrides` (chapter 3), logins and tokens (chapter 7), status codes before a stream starts (chapter 8).

As before: read the tests first, use hints one at a time, and redo each exercise from the starter a week later.

## 1. Sessions and cookies

HTTP has no memory: each request stands alone. A **session** connects them. The server sends a cookie once, and the browser returns it with every request.

Starlette has a middleware for it (it needs the package `itsdangerous`):

```python
app.add_middleware(SessionMiddleware, secret_key=settings.session_key, https_only=True, max_age=1800)

@app.post("/basket/{item_id}")
def add_to_basket(item_id: int, request: Request):
    request.session["basket"] = [*request.session.get("basket", []), item_id]
```

(Always assign a new value, as here. If you `append` to a list that's already in the session, the middleware doesn't notice the change, and the new item is lost.)

It looks like a dict on the server, but it isn't one. **The whole dict travels in the cookie**, as Base64 with a signature:

```quiz
After the login, an app stores `request.session["user"] = "lan"` and `request.session["note"] = "late payer"` with `SessionMiddleware`. The logout calls `request.session.clear()`. What's true? Select all that apply.
- [x] Lan can read the note in the browser
- [ ] Lan can change `"user"` to `"minh"`
- [x] Somebody who copied the cookie before the logout is still logged in as Lan afterwards
- [ ] The data is lost when the server restarts
> It's the same as with a JWT: signed, not encrypted, and impossible to take back. The logout only asks **this** browser to delete its cookie. The server keeps nothing, so it can't tell that the old copy should no longer count. (That's also why a restart loses nothing.) Use it for a language or a basket, not for logins or secrets.
```

For a login that can really end, keep the data on the server, and put only a random id into the cookie:

```python
session_id = secrets.token_urlsafe(32)                  # impossible to guess
sessions[session_id] = {"user": "lan", "expires": ...}  # in a database or Redis
response.set_cookie("session_id", session_id, httponly=True, secure=True, samesite="lax", max_age=1800)
```

Logging out deletes the row. The three flags are for protection:

| Flag | What it prevents |
|---|---|
| `httponly` | JavaScript can't read the cookie, so an injected script can't steal it |
| `secure` | It's only sent over HTTPS |
| `samesite="lax"` | Another website can't use it for a `POST`. That attack is called **CSRF**: the evil page can't see your cookie, but the browser would send it along |

**Cookie or token?** Browsers: a session cookie. Other programs and mobile apps: a token in the `Authorization` header. The book mixes both and puts a JWT into a cookie without any of these flags.

## 2. CORS: which websites may read your answers

An **origin** is scheme + host + port. `https://app.bank.test` and `https://api.bank.test` are two origins. By default, a browser doesn't let JavaScript from one origin **read** answers from another. Otherwise any page you visit could read your bank balance in the background.

Your own web app is on another origin too, so the API has to allow it. That's **CORS**: a few response headers in which the server says who may read.

Before anything unusual (a `DELETE`, a JSON body, an `Authorization` header), the browser first asks for permission with an `OPTIONS` request, called a **preflight**. FastAPI's `CORSMiddleware` answers it:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://shop.example"],
    allow_credentials=True,                      # cookies may be sent along
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization"],             # what the browser may SEND
    expose_headers=["X-Request-ID"],             # what the script may READ
)
```

CORS protects **the user of a browser**. It doesn't protect your API: `curl`, Postman and every script ignore it.

```quiz
An API allows no other origins. Someone opens `https://evil.test`, and its JavaScript runs this. What happens?

~~~javascript
fetch("https://api.bank.test/newsletter/unsubscribe-all", {method: "POST"})
~~~
- [ ] The browser refuses to send it
- [ ] The API sees the wrong origin and answers 403
- [x] The endpoint runs. The script just can't read the answer
- [ ] The endpoint runs only if `evil.test` is in `allow_origins`
> A simple `POST` like this needs no preflight, so it's sent and your code runs. `CORSMiddleware` doesn't stop it, it only leaves out the header, and then the browser hides the **answer**. So CORS never replaces a login. If the login is in a cookie, `samesite` is what stops this. (A JSON body would trigger a preflight, and since version 0.132, FastAPI refuses JSON that doesn't say `application/json`.)
```

### The dangerous star

Many people "fix" a CORS error with `allow_origins=["*"]` and `allow_credentials=True`. The CORS standard forbids that combination, and FastAPI's docs say it can't be used. But Starlette doesn't raise an error. It answers **every** origin with "yes, you, with cookies":

```text
Origin: https://evil.test
→ access-control-allow-origin: https://evil.test
→ access-control-allow-credentials: true
```

So it seems to work, and now every website in the world may read your customers' answers, if the browser sends the cookie. List your origins.

```py-exercise
title: Let the web app in, and nobody else
kind: spec
packages: fastapi httpx2
hint: `allow_origins` takes a list of complete origins, with the scheme and without a slash at the end.
hint: For the test copies, use `allow_origin_regex=r"https://pr-\d+\.preview\.bank\.test"`. In a regex, a dot means "any character", so it needs a backslash.
hint: `allow_headers` is about what the browser sends: `["Authorization"]`. `Content-Type` is always allowed. What the script may read goes into `expose_headers`.
Somebody made the CORS errors go away, and now every website is allowed. Change the settings of the middleware:

- The web app `https://app.bank.test` may call the API, with cookies.
- So may the test copies, whose addresses look like `https://pr-17.preview.bank.test`, with any number.
- Nobody else, including addresses that only look similar.
- The browser may send `GET` and `POST`, and the header `Authorization`. Nothing more.
- The script may read the header `X-Total-Count`.
--- starter
from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/accounts")
def list_accounts(response: Response):
    response.headers["X-Total-Count"] = "2"
    return [{"id": 7}, {"id": 9}]
--- tests
from fastapi.testclient import TestClient

client = TestClient(app)
WEB_APP = "https://app.bank.test"


def allowed_origin(origin):
    """Whom the browser would let read the answer."""
    response = client.get("/accounts", headers={"Origin": origin})
    assert response.status_code == 200
    return response.headers.get("access-control-allow-origin")


def may_send(method, *headers, origin=WEB_APP):
    """Asks for permission first, as a browser does."""
    question = {"Origin": origin, "Access-Control-Request-Method": method}
    if headers:
        question["Access-Control-Request-Headers"] = ", ".join(headers)
    return client.options("/accounts", headers=question).status_code == 200


def test_the_web_app_may_read():
    assert allowed_origin(WEB_APP) == WEB_APP


def test_with_cookies():
    response = client.get("/accounts", headers={"Origin": WEB_APP})
    assert response.headers.get("access-control-allow-credentials") == "true"


def test_the_test_copies_may_read():
    for number in (3, 17, 1024):
        origin = f"https://pr-{number}.preview.bank.test"
        assert allowed_origin(origin) == origin


def test_nobody_else():
    for origin in (
        "https://evil.test",
        "http://app.bank.test",
        "https://app.bank.test.evil.test",
        "https://pr-17.preview.bank.test.evil.test",
        "https://pr-17.previewXbank.test",
        "https://pr-evil.preview.bank.test",
        "null",
    ):
        assert allowed_origin(origin) is None, f"{origin} may read our customers' data"


def test_what_the_web_app_may_send():
    assert may_send("GET", "authorization")
    assert may_send("POST", "authorization", "content-type")


def test_nothing_more():
    assert not may_send("DELETE"), "DELETE is allowed"
    assert not may_send("POST", "x-admin"), "any header is allowed"
    assert not may_send("POST", origin="https://evil.test")


def test_the_script_can_read_the_total():
    response = client.get("/accounts", headers={"Origin": WEB_APP})
    exposed = response.headers.get("access-control-expose-headers", "")
    assert "x-total-count" in exposed.lower()
--- solution
from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.bank.test"],
    allow_origin_regex=r"https://pr-\d+\.preview\.bank\.test",
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization"],
    expose_headers=["X-Total-Count"],
)


@app.get("/accounts")
def list_accounts(response: Response):
    response.headers["X-Total-Count"] = "2"
    return [{"id": 7}, {"id": 9}]
```

One thing that costs people hours: when your endpoint **crashes**, the 500 has no CORS headers. So the browser reports a CORS error, although the real problem is a bug in your Python code. Look into the server's log first.

## 3. Answers that aren't JSON

| Response | For |
|---|---|
| A return type or a dict | JSON, the normal case. Pydantic writes it directly, and fast |
| `RedirectResponse` | "Look over there" |
| `FileResponse` | A file on disk |
| `StreamingResponse` | Something big, or something you produce while sending |
| `HTMLResponse`, `Jinja2Templates` | Pages for people |
| `Response(content=..., media_type=...)` | Everything else, such as XML or a PDF |

**Streaming** is for data that doesn't fit into memory. You write a generator, and each `yield` goes out at once:

```python
def lines():
    for row in session.execute(big_query.execution_options(yield_per=1000)):   # 1,000 rows at a time
        yield f"{row.id}\n"

return StreamingResponse(lines(), media_type="text/plain")
```

With a million rows, a list needs hundreds of megabytes, for every user who presses the button. The generator needs almost nothing.

The option on the **query** matters. Without it, the PostgreSQL driver first loads the whole result into memory, and your generator only pretends to stream.

The price is the one from chapter 8: the 200 goes out first. If the query fails after half of the rows, the client gets half a file **and a 200**. So check what you can before the first line.

```py-exercise
title: A statement of any size
kind: spec
packages: fastapi httpx2
hint: `csv.writer` writes into a file-like object. Use an `io.StringIO`: write one row, `yield buffer.getvalue()`, then empty it with `buffer.seek(0)` and `buffer.truncate(0)`.
hint: Yield the header first: `"\ufeff"` plus the line with the column names. That invisible character tells Excel that the file is UTF-8.
hint: `StreamingResponse(csv_lines(read_payments(account_id)), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="..."'})`
hint: `read_payments` is a generator, so nothing in it runs until the first row is needed. Check the account in the endpoint, before you create the response.
This export has two problems. It collects everything in memory first, and a comma in a description breaks the columns. Fix both:

- `csv_lines(payments)` is a **generator** of texts: first the header line `id,description,amount`, then one line per payment. It never reads ahead. Python's `csv` module takes care of commas, quotes and line breaks.
- The file starts with `\ufeff`, so that Excel shows *Cà phê* and not *CÃ  phÃª*.
- `GET /accounts/{account_id}/statement.csv` streams these lines as `text/csv`, and the browser saves the file as `statement-7.csv` (for account 7).
- An unknown account is a 404.
--- starter
import csv
import io

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import StreamingResponse

PAYMENTS = {
    7: [
        (1, "Cà phê", 45000),
        (2, "Rice, 5 kg", 120000),
        (3, 'The "big" lamp', 990000),
    ],
    8: [],
}

app = FastAPI()


def read_payments(account_id):
    """Imagine a database cursor over a million rows."""
    yield from PAYMENTS[account_id]


def csv_lines(payments):
    lines = ["id,description,amount"]
    for number, description, amount in payments:
        lines.append(f"{number},{description},{amount}")
    return lines


@app.get("/accounts/{account_id}/statement.csv")
def download_statement(account_id: int):
    return Response("\n".join(csv_lines(read_payments(account_id))))
--- tests
from fastapi.testclient import TestClient

client = TestClient(app, raise_server_exceptions=False)


def download(account_id):
    response = client.get(f"/accounts/{account_id}/statement.csv")
    assert response.status_code == 200, f"got {response.status_code}"
    return response


def rows_in(response):
    text = response.content.decode("utf-8-sig")
    return list(csv.reader(io.StringIO(text, newline="")))


def test_all_rows_arrive():
    assert rows_in(download(7)) == [
        ["id", "description", "amount"],
        ["1", "Cà phê", "45000"],
        ["2", "Rice, 5 kg", "120000"],
        ["3", 'The "big" lamp', "990000"],
    ]


def test_an_account_without_payments():
    assert rows_in(download(8)) == [["id", "description", "amount"]]


def test_excel_recognizes_the_letters():
    assert download(7).content.startswith(b"\xef\xbb\xbf"), "the file doesn't start with \\ufeff"
    assert download(7).content.count(b"\xef\xbb\xbf") == 1


def test_the_browser_saves_a_csv_file():
    headers = download(7).headers
    assert headers.get("content-type", "").startswith("text/csv")
    assert "attachment" in headers.get("content-disposition", "")
    assert "statement-7.csv" in headers.get("content-disposition", "")


def test_the_lines_are_made_one_at_a_time():
    taken = []

    def endless_payments():
        for number in range(1, 1000):
            taken.append(number)
            yield (number, "Tea", 10)

    lines = iter(csv_lines(endless_payments()))
    next(lines)
    assert len(taken) <= 1, f"{len(taken)} payments were read before the first line went out"
    next(lines)
    next(lines)
    assert len(taken) <= 3, f"{len(taken)} payments were read for 2 lines"


def test_a_line_is_not_sent_twice():
    lines = list(csv_lines([(1, "Tea", 10), (2, "Milk", 20)]))
    assert "".join(lines).count("Tea") == 1


def test_the_endpoint_streams():
    assert "content-length" not in download(7).headers, "the whole file was built before sending"


def test_an_unknown_account():
    assert client.get("/accounts/999/statement.csv").status_code == 404
--- solution
import csv
import io

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse

PAYMENTS = {
    7: [
        (1, "Cà phê", 45000),
        (2, "Rice, 5 kg", 120000),
        (3, 'The "big" lamp', 990000),
    ],
    8: [],
}

app = FastAPI()


def read_payments(account_id):
    """Imagine a database cursor over a million rows."""
    yield from PAYMENTS[account_id]


def csv_lines(payments):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    buffer.write("\ufeff")
    writer.writerow(["id", "description", "amount"])
    yield buffer.getvalue()
    for payment in payments:
        buffer.seek(0)
        buffer.truncate(0)
        writer.writerow(payment)
        yield buffer.getvalue()


@app.get("/accounts/{account_id}/statement.csv")
def download_statement(account_id: int):
    if account_id not in PAYMENTS:
        raise HTTPException(status_code=404, detail="Unknown account")
    return StreamingResponse(
        csv_lines(read_payments(account_id)),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="statement-{account_id}.csv"'},
    )
```

If customers can choose the text in a cell, a description like `=HYPERLINK(...)` becomes a **formula** when a colleague opens the file in Excel. This is called *CSV injection*. A common protection is an apostrophe in front of texts that start with `=`, `+`, `-` or `@`.

## 4. Documentation is part of the product

FastAPI writes the documentation from your code, as an **OpenAPI** file at `/openapi.json`. `/docs` is only one reader of it. Others generate clients, test the API, or check whether a new version breaks the old one.

But FastAPI can't know everything. It sees the 201 and the 422. It **doesn't** see the errors you raise yourself:

```python
class Problem(BaseModel):
    detail: str

@app.post(
    "/cards/{card_id}/block",
    status_code=201,
    summary="Block a card",
    tags=["cards"],
    responses={404: {"model": Problem, "description": "There is no such card"}},
)
def block_card(card_id: int) -> Card:
    """The card stops working at once. This can't be undone."""
```

The docstring becomes the longer description, in Markdown. Examples belong to the fields: `Field(examples=[250])`.

```quiz
`GET /internal/all-customers` has `include_in_schema=False`, so it doesn't appear in `/docs`. Is it safe from outsiders?
- [ ] Yes: nobody can find it
- [ ] Yes: FastAPI answers 404 to calls from outside
- [x] No: it answers everyone who knows or guesses the address
- [ ] No, but only while the server runs in development mode
> The setting changes the documentation and nothing else. Hiding is not protecting. The endpoint needs a login (chapter 7), and really internal ones shouldn't be reachable from the internet at all. The same goes for switching off `/docs` in production: it's tidy, but it isn't a lock.
```

```py-exercise
title: No surprises for the reader
kind: spec
packages: fastapi httpx2
hint: The details go into the decorator: `summary=`, `tags=["transfers"]` and `responses={404: {"model": Problem, "description": "..."}, 409: {...}}`.
hint: `class Problem(BaseModel)` with `detail: str`. That's the shape of every `HTTPException`.
hint: An example for a field: `amount: int = Field(gt=0, examples=[250])`.
hint: The answer needs a model too: `class TransferOut(BaseModel)` with `id` and `status`, as the return type. For the last point: `@app.get("/internal/metrics", include_in_schema=False)`.
Another team wants to use your transfers. All they get is `/docs`, and it says nothing about errors and nothing about the answer. Improve the documentation, **without** changing what the endpoint does:

- The app has the title `Bank API`.
- `POST /transfers` has a `summary`, a longer description, and the tag `transfers`.
- Its **404** and **409** are documented, each with the shape `Problem` (one field, `detail`) and a description that says **when** it happens. The default texts "Not Found" and "Conflict" don't count.
- The answer is described: a model `TransferOut` with `id` and `status`.
- `amount` has an example.
- `/internal/metrics` doesn't appear.
--- starter
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

BALANCES = {1: 100, 2: 50}

app = FastAPI()


class Transfer(BaseModel):
    from_account: int
    to_account: int
    amount: int = Field(gt=0)


@app.post("/transfers", status_code=201)
def create_transfer(transfer: Transfer):
    if transfer.from_account not in BALANCES or transfer.to_account not in BALANCES:
        raise HTTPException(status_code=404, detail="Unknown account")
    if BALANCES[transfer.from_account] < transfer.amount:
        raise HTTPException(status_code=409, detail="Not enough money")
    BALANCES[transfer.from_account] -= transfer.amount
    BALANCES[transfer.to_account] += transfer.amount
    return {"id": 1, "status": "done"}


@app.get("/internal/metrics")
def read_metrics():
    return {"transfers": 1}
--- tests
from fastapi.testclient import TestClient

client = TestClient(app)


def documentation():
    app.openapi_schema = None
    return app.openapi()


def documented_transfer():
    return documentation()["paths"]["/transfers"]["post"]


def shape_of(answer):
    """The fields of a documented answer."""
    schema = answer.get("content", {}).get("application/json", {}).get("schema", {})
    name = schema.get("$ref", "").rsplit("/", 1)[-1]
    model = documentation()["components"]["schemas"].get(name, {})
    return set(model.get("properties", {}))


def transfer(from_account, amount):
    body = {"from_account": from_account, "to_account": 2, "amount": amount}
    return client.post("/transfers", json=body)


def test_the_title():
    assert documentation()["info"]["title"] == "Bank API"


def test_the_endpoint_introduces_itself():
    endpoint = documented_transfer()
    assert endpoint["summary"] != "Create Transfer", "that's only the function's name"
    assert endpoint.get("description"), "there's no longer description"
    assert endpoint.get("tags") == ["transfers"]


def test_the_errors_are_documented():
    answers = documented_transfer()["responses"]
    assert set(answers) == {"201", "404", "409", "422"}
    for status in ("404", "409"):
        assert shape_of(answers[status]) == {"detail"}, f"the {status} has no model"
        assert answers[status]["description"] not in ("Not Found", "Conflict"), f"when does a {status} happen?"


def test_the_answer_is_described():
    assert shape_of(documented_transfer()["responses"]["201"]) == {"id", "status"}


def test_the_amount_has_an_example():
    amount = documentation()["components"]["schemas"]["Transfer"]["properties"]["amount"]
    assert amount.get("examples")
    assert all(example > 0 for example in amount["examples"]), "an example that isn't allowed"


def test_internal_things_stay_inside():
    assert "/internal/metrics" not in documentation()["paths"]
    assert client.get("/internal/metrics").status_code == 200


def test_the_api_still_does_what_it_did():
    BALANCES.update({1: 100, 2: 50})
    assert transfer(1, 30).json() == {"id": 1, "status": "done"}
    assert BALANCES == {1: 70, 2: 80}
    assert transfer(99, 10).status_code == 404
    assert transfer(1, 1000).status_code == 409
    assert transfer(1, 0).status_code == 422
--- solution
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

BALANCES = {1: 100, 2: 50}

app = FastAPI(title="Bank API")


class Transfer(BaseModel):
    from_account: int
    to_account: int
    amount: int = Field(gt=0, examples=[250])


class TransferOut(BaseModel):
    id: int
    status: str


class Problem(BaseModel):
    detail: str


@app.post(
    "/transfers",
    status_code=201,
    summary="Move money between two accounts",
    tags=["transfers"],
    responses={
        404: {"model": Problem, "description": "One of the two accounts doesn't exist"},
        409: {"model": Problem, "description": "The balance is lower than the amount"},
    },
)
def create_transfer(transfer: Transfer) -> TransferOut:
    """The money moves at once. If anything is wrong, **neither** balance changes."""
    if transfer.from_account not in BALANCES or transfer.to_account not in BALANCES:
        raise HTTPException(status_code=404, detail="Unknown account")
    if BALANCES[transfer.from_account] < transfer.amount:
        raise HTTPException(status_code=409, detail="Not enough money")
    BALANCES[transfer.from_account] -= transfer.amount
    BALANCES[transfer.to_account] += transfer.amount
    return TransferOut(id=1, status="done")


@app.get("/internal/metrics", include_in_schema=False)
def read_metrics():
    return {"transfers": 1}
```

The book changes the finished OpenAPI dictionary by hand, path by path. Those texts are far away from the endpoints, so they're wrong after the next change. Next to the code, they have a chance.

## 5. Tests that find bugs

You've been **reading** tests since chapter 1. Now it's your turn to write them. In pytest, a test is a function whose name starts with `test_`. What it needs comes in as an argument, from a **fixture**:

```python
@pytest.fixture
def client():
    app.dependency_overrides[get_repository] = lambda: InMemoryRepository()
    yield TestClient(app)
    app.dependency_overrides.clear()

def test_an_unknown_card(client):
    assert client.get("/cards/999").status_code == 404
```

A test that can't fail is worse than none, because it makes you feel safe:

```quiz
This test is green. What does it tell you about the endpoint?

~~~python
def test_create_transfer(client):
    assert client.post("/transfers", json={"from_account": 1, "to_account": 2, "amount": 30})
~~~
- [ ] That the transfer worked
- [ ] That the answer was in the 200s
- [x] Only that the endpoint didn't crash. A 404 or a 409 would be green too
- [ ] That the JSON body is valid
> The test client returns a response **object**, and an object counts as true, whatever is in it. Compare the status code, and then look at the **effect**: did the money arrive? The habit that protects you: see every new test fail once. Break the code, run the test, repair the code.
```

What to test for one endpoint:

- **The good case**, and its effect, read back through the API.
- **Each error you documented**, and that nothing has changed afterwards.
- **The edges:** exactly the whole balance, one more than the balance, 0, a negative number.

In the next exercise, the roles are swapped. You write the tests, and the app checks **them**: they must pass on a correct bank, and catch six banks with a bug in them. This is called *mutation testing*.

```py-exercise
title: You write the tests
kind: spec
packages: fastapi httpx2
hint: A small helper saves a lot of typing: `def transfer(client, from_account, to_account, amount): return client.post("/transfers", json={...})`, and another one that reads a balance.
hint: After a good transfer of 30, account 1 has 70 **and** account 2 has 80. Check both.
hint: After every refused transfer, check the status code and that both balances are still 100 and 50.
hint: The edges: a transfer of exactly 100 works, and 101 doesn't. And 0 and -10 are both a 422.
The bank API below is finished, but you only see its rules. Write tests that would notice if somebody broke one of them:

- `GET /accounts/{account_id}` answers `{"id": ..., "balance": ...}`. Account 1 has 100, and account 2 has 50.
- `POST /transfers` with `from_account`, `to_account` and `amount` moves the money and answers **201**.
- An unknown account, on either side, is a **404**.
- More than the balance is a **409**. The whole balance is fine.
- An amount of 0 or less is a **422**.
- A refused transfer changes nothing.

Each test is a function `test_...(client)`. It gets a client for a **new** bank every time, like a pytest fixture. Write as many as you like.

Try it without reading the broken banks in the tests first. If one gets past you, its name tells you which rule you haven't tested.
--- starter
def test_a_transfer(client):
    assert client.post("/transfers", json={"from_account": 1, "to_account": 2, "amount": 30})
--- tests
WRITTEN = {name: test for name, test in list(globals().items()) if name.startswith("test_") and callable(test)}

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel


def new_bank(bug=None):
    """A bank that follows all the rules, or breaks exactly one of them."""
    app = FastAPI()
    balances = {1: 100, 2: 50}

    class Transfer(BaseModel):
        from_account: int
        to_account: int
        amount: int

    @app.get("/accounts/{account_id}")
    def read_account(account_id: int):
        if account_id not in balances:
            raise HTTPException(status_code=404)
        return {"id": account_id, "balance": balances[account_id]}

    @app.post("/transfers", status_code=201)
    def create_transfer(transfer: Transfer):
        source, target, amount = transfer.from_account, transfer.to_account, transfer.amount
        if amount < 0 or (amount == 0 and bug != "zero"):
            raise HTTPException(status_code=422)
        if source not in balances:
            raise HTTPException(status_code=404)
        if target not in balances:
            if bug == "money vanishes":
                balances[source] -= amount
            raise HTTPException(status_code=404)
        too_much = amount >= balances[source] if bug == "whole balance" else amount > balances[source]
        if too_much and bug != "no limit":
            raise HTTPException(status_code=200 if bug == "polite error" else 409, detail="Not enough money")
        balances[source] -= amount
        if bug != "never arrives":
            balances[target] += amount
        return {"status": "done"}

    return TestClient(app, raise_server_exceptions=False)


def failing_tests(bug=None):
    failed = []
    for name, test in WRITTEN.items():
        try:
            test(new_bank(bug))
        except Exception as error:
            failed.append(f"{name} ({error or type(error).__name__})")
    return failed


def check_bug_is_found(bug, rule):
    assert not failing_tests(), "first make your tests pass on the correct bank"
    assert failing_tests(bug), f"your tests are green, although {rule}"


def test_0_your_tests_pass_on_the_correct_bank():
    assert WRITTEN, "there are no functions whose names start with test_"
    assert not failing_tests(), f"the bank is correct, but these fail: {failing_tests()}"


def test_1_finds_money_that_never_arrives():
    check_bug_is_found("never arrives", "the money never reaches the other account")


def test_2_finds_transfers_without_enough_money():
    check_bug_is_found("no limit", "you can transfer more than you have")


def test_3_finds_an_error_with_status_200():
    check_bug_is_found("polite error", "a refused transfer answers 200")


def test_4_finds_a_whole_balance_that_is_refused():
    check_bug_is_found("whole balance", "nobody can transfer their whole balance")


def test_5_finds_a_transfer_of_nothing():
    check_bug_is_found("zero", "a transfer of 0 is accepted")


def test_6_finds_money_that_vanishes():
    check_bug_is_found("money vanishes", "a transfer to an unknown account takes the money and answers 404")
--- solution
def transfer(client, from_account, to_account, amount):
    body = {"from_account": from_account, "to_account": to_account, "amount": amount}
    return client.post("/transfers", json=body)


def balances(client):
    return [client.get(f"/accounts/{account_id}").json()["balance"] for account_id in (1, 2)]


def check_refused(client, response, status):
    assert response.status_code == status
    assert balances(client) == [100, 50]


def test_the_money_moves(client):
    assert transfer(client, 1, 2, 30).status_code == 201
    assert balances(client) == [70, 80]


def test_the_whole_balance_can_be_sent(client):
    assert transfer(client, 1, 2, 100).status_code == 201
    assert balances(client) == [0, 150]


def test_one_more_than_the_balance_is_refused(client):
    check_refused(client, transfer(client, 1, 2, 101), 409)


def test_an_amount_must_be_positive(client):
    for amount in (0, -10):
        check_refused(client, transfer(client, 1, 2, amount), 422)


def test_an_unknown_sender(client):
    check_refused(client, transfer(client, 99, 2, 10), 404)


def test_an_unknown_receiver(client):
    check_refused(client, transfer(client, 1, 99, 10), 404)
```

The last bug is the nasty one: the status code is right, and the money is gone. You only see it if you look at the balance **after an error**.

Your functions work in pytest as they are. All that's missing there is a `client` fixture.

Three more things about testing FastAPI:

- **`with TestClient(app) as client:`** also runs the startup and shutdown code. Without the `with`, your `lifespan` never runs.
- **Most tests can be normal `def` functions**, even for `async def` endpoints. Only if the test itself must `await` something, use `AsyncClient` with `ASGITransport`.
- **Replace what's outside** (other services, the login) with `dependency_overrides`. But test your SQL against a real database: SQLite forgives things that PostgreSQL doesn't.

## 6. Custom routes and requests: the last resort

The book also shows how to replace FastAPI's `APIRoute` and `Request` classes, for example to compute an average from the body, or to decrypt it. It works, but it hides what an endpoint does. Try these first:

| You want to... | Use |
|---|---|
| compute something from the request | a dependency |
| do something for **every** request (ids, timing, headers) | middleware |
| change the input before it's checked | a Pydantic validator |
| see the raw bytes, for example to check a signature | `await request.body()` in a dependency |

And don't build your own encryption of the body, as the book does: its request carries the encrypted text **and the key**. HTTPS already does this, properly.

## Book vs today

| In the book | Today | Why |
|---|---|---|
| Username and password in the query of the login | In the body, over HTTPS | Addresses end up in logs and in the browser's history |
| `response.set_cookie("session", token)` | Add `httponly=True, secure=True, samesite="lax"` | See the table in section 1 |
| `jwt.decode(session, key)` without `algorithms` | Always name them | PyJWT refuses it otherwise (chapter 7) |
| Logging out deletes the cookies | Delete the session on the server too | See the first quiz |
| Lists of data in `request.session` | Only an id | Browsers limit a cookie to about 4 KB |
| `allow_headers=["Access-Control-Allow-Origin", ...]` | `allow_headers=["Authorization"]` | Those are **response** headers. With the book's list, the browser refuses to send a token |
| `ORJSONResponse`, `UJSONResponse` | A return type or response model | Both are deprecated. Pydantic is at least as fast |
| **201** for a GET | 200 | Nothing was created |
| `file_path = os.getcwd() + '\\files\\...'` | `Path(__file__).parent / "files" / ...` | It works on every system, and from every folder |
| `TemplateResponse("page.html", {"request": req})` | `TemplateResponse(request, "page.html", {...})` | The old order no longer works in current Starlette |
| `pip install aiofiles` for static files | Not needed | Starlette doesn't use it any more |
| A page that lists everyone's passwords | Never | They shouldn't even exist (chapter 7) |
| Changing `openapi_schema["paths"][...]` by hand | `summary=`, `responses=`, docstrings | See section 4 |

## Build it for real

```challenge
title: An API that others can use
Finish `practice/fastapi/bank_api/` as if another team started using it on Monday.
- [ ] Write a one-page web app, `practice/fastapi/web/index.html`, with a button that calls `GET /health` with `fetch` and shows the answer. Serve it: `python3 -m http.server 5500 --bind 127.0.0.1 --directory practice/fastapi/web`
- [ ] Open <http://127.0.0.1:5500> and press the button. Read the error in the browser's console. Did the request reach your API? Look in its log
- [ ] Add `CORSMiddleware` with exactly this origin, read from the settings. Then try <http://localhost:5500>. Why does that fail?
- [ ] Add `GET /accounts/{account_id}/statement.csv`, streamed from the database with `execution_options(yield_per=1000)`. Fill an account with 200,000 payments, download the file, and watch the memory of the server while it runs
- [ ] Open the file in Excel or Numbers. Are the Vietnamese letters right?
- [ ] Document every error of every endpoint. Then let a program compare the documentation with reality, while the server runs: `uvx schemathesis run http://127.0.0.1:8000/openapi.json`. It sends hundreds of strange requests, so use it only on your own computer, with test data
- [ ] Repair what it finds. A 500 is always a bug. An undocumented 404 is a gap in your documentation. (A 400 for unreadable bytes comes from FastAPI itself)
- [ ] Measure what your tests cover: `uv add --dev pytest-cov`, then `uv run python -m pytest --cov=. --cov-report=term-missing`. Which lines have never run?
- [ ] Break one rule in `service.py` on purpose. Does a test fail? If not, write the one that was missing
- [ ] Let somebody else make a transfer using only `/docs`. Say nothing, and write down where they get stuck
> `127.0.0.1` and `localhost` are the same computer, but two different origins, because the browser compares the text. Coverage shows which lines have **run**, not which are **checked**: the useless test from the quiz gives you coverage too. That's why the last two steps matter more than the percentage.
```

## Recap

- `SessionMiddleware` puts the data into the cookie: readable, and valid even after a logout. For logins, keep the session on the server.
- CORS tells browsers which websites may **read** your answers. It isn't a login. List your origins, and never combine `*` with credentials.
- Stream big answers, and find errors before the first byte.
- Document the errors you raise. Hiding an endpoint doesn't protect it.
- A good test looks at the effect, and it has failed at least once.

**Next time:** redo the exercises from the starter, especially the last one. Then take a test you wrote earlier, break the code it tests, and see whether it notices.
