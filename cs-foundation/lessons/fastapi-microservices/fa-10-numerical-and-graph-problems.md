---
title: Numerical and graph problems
section: fastapi-microservices
chapter: 10
minutes: 120
summary: Import files you can't trust, send numbers that survive JSON, compute a report once for everyone, and follow the money through a graph.
---

## How to use this lesson

This is the chapter closest to **data work**: an API that takes data in, and hands analysis out.

- **In the book:** chapter 10, *Solving Numerical, Symbolic, and Graphical Problems* (pages 325–360). You can skip the Piccolo setup at the start: it's one more ORM, and you already know SQLAlchemy.
- **From earlier chapters:** `def` and `async def` (chapter 2), 202 and workers (chapter 8), CSV downloads (chapter 9).

As before: read the tests first, use hints one at a time, and redo each exercise from the starter a week later. If you've never used pandas, you can still do everything here: the hints name the methods you need.

## 1. When is the answer computed?

Every report has two numbers: **how long it takes** to compute, and **how old** it may be. They decide the design:

| It takes | It may be old | Build it as |
|---|---|---|
| Milliseconds | No | A normal endpoint. Let the database do the adding up |
| Seconds | A minute | An endpoint that computes it **once** and keeps it for a while (section 4) |
| Minutes | No: it depends on what the user typed in | 202 and a worker (chapter 8) |
| Minutes or hours | Until tomorrow | A nightly job that saves the result in a table. The endpoint only reads it |

```quiz
The branch managers open a report between 8:00 and 8:30 each morning. It needs 40 seconds to compute and shows the numbers up to midnight. What do you build?
- [ ] A `def` endpoint that computes it. Forty seconds is fine if people know about it
- [ ] An `async def` endpoint, so that it doesn't block
- [ ] A 202 with a job id for each manager
- [x] A job at night that saves the result, and an endpoint that reads it
> The numbers don't change after midnight, so everyone gets the same answer. Compute it once, when nobody waits. The 202 would work too, but every manager would start the same 40 seconds of work, all at the same time. Most reports in a bank are of the last kind, and building those jobs is a large part of a data engineer's work.
```

Section 4 shows what to do about the second row. But first, the data has to get in.

## 2. Files from outside

`UploadFile` gives you the file that somebody sent. (It needs the package `python-multipart`, which is part of `fastapi[standard]`.) Small files stay in memory, and big ones go to a temporary file on disk.

```python
@app.post("/documents")
def upload(file: UploadFile):
    file.size           # in bytes
    file.file           # an open file in binary mode
    file.filename       # chosen by the client!
    file.content_type   # also chosen by the client!
```

Two of these are only what the client **says**. Never use `filename` as a path on your server: it can be `../../main.py`. And `text/csv` doesn't make a CSV file.

The next danger is a friendly one. pandas guesses the type of every column:

```python
pd.read_csv(file)      # the file says:  007   and   (empty)
#    code
# 0   7.0             # the zeros are gone, and the number is a float
# 1   NaN             # the empty cell became "not a number"
```

It's a fine guess for a price and a wrong one for an account number, a phone number or a postcode. You can name the types (`dtype={"account": str}`), but in an API you want more: a **message for the sender** that says which line is wrong. You already have the tool for it. A row is input like any other, so give it a Pydantic model.

```py-exercise
title: Check the file before you trust it
kind: spec
packages: fastapi httpx2 pandas python_multipart
hint: Check the size first: `if file.size > MAX_BYTES: raise HTTPException(status_code=413, ...)`. Then `text = file.file.read().decode("utf-8-sig")`. That name accepts files with and without the invisible first character that Excel writes. Bytes that aren't UTF-8 raise a `UnicodeDecodeError`.
hint: `reader = csv.DictReader(io.StringIO(text, newline=""))`. The header is in `reader.fieldnames`, and `reader.line_num` tells you which line you're on.
hint: `class PaymentRow(BaseModel)` with `account: str = Field(pattern=r"^\d{3}$")`, `amount: int = Field(gt=0)` and `note: str = ""`. Then `PaymentRow.model_validate(row)` for each row, in a `try`.
hint: A `ValidationError` has a list, `error.errors()`. The first part of `["loc"]` in each entry is the name of the column.
hint: `DictReader` puts the cells that are too many under the key `None`. So `if None in row:` finds such a line.
hint: Collect the good rows in one list and the problems in another. Only when the second one is empty, call `PAYMENTS.extend(...)`.
A partner sends payments as a CSV file. The endpoint below believes everything. Make it careful:

- A file with more than `MAX_BYTES` bytes is a **413**.
- A file that isn't UTF-8 text, or whose header isn't exactly `account,amount,note`, is a **422**.
- `account` has exactly three digits, and **stays text**: `007` is not `7`. `amount` is a whole number above 0. `note` may be empty.
- If any row is wrong, **nothing** is saved. The answer is a 422, and its `detail` lists **all** problems, one for each wrong column: `[{"line": 3, "column": "amount"}, ...]`. The header is line 1.
- A line with too many cells is wrong too (somebody forgot the quotes around `Rice, 5 kg`). Its `column` is `null`.
- A good file answers 201 with `{"imported": 2}`, and the rows are added to `PAYMENTS` as dicts. Files saved by Excel (they start with `\ufeff`) are good files.
--- starter
import csv
import io

import pandas as pd
from fastapi import FastAPI, HTTPException, UploadFile
from pydantic import BaseModel, Field, ValidationError

MAX_BYTES = 2_000
COLUMNS = ["account", "amount", "note"]
PAYMENTS = []

app = FastAPI()


@app.post("/payments/import", status_code=201)
def import_payments(file: UploadFile):
    rows = pd.read_csv(file.file).to_dict("records")
    PAYMENTS.extend(rows)
    return {"imported": len(rows)}
--- tests
from fastapi.testclient import TestClient

client = TestClient(app, raise_server_exceptions=False)
HEADER = "account,amount,note\n"


def send(content):
    PAYMENTS.clear()
    if isinstance(content, str):
        content = content.encode("utf-8")
    return client.post("/payments/import", files={"file": ("payments.csv", content, "text/csv")})


def problems_in(response):
    assert response.status_code == 422, f"got {response.status_code}"
    assert PAYMENTS == [], "something was saved, although the file has a problem"
    return [(problem["line"], problem["column"]) for problem in response.json()["detail"]]


def test_a_good_file_is_imported():
    response = send(HEADER + "007,45000,Cà phê\n112,120000,\n")
    assert response.status_code == 201, f"got {response.status_code}"
    assert response.json() == {"imported": 2}


def test_an_account_number_is_not_a_number():
    send(HEADER + "007,45000,Tea\n")
    assert PAYMENTS == [{"account": "007", "amount": 45000, "note": "Tea"}]


def test_an_empty_note_is_an_empty_text():
    send(HEADER + "112,120000,\n")
    assert PAYMENTS and PAYMENTS[0]["note"] == ""


def test_a_file_from_excel():
    assert send("\ufeff" + HEADER + "007,45000,Tea\n").status_code == 201


def test_a_comma_inside_a_note():
    send(HEADER + '007,45000,"Rice, 5 kg"\n')
    assert PAYMENTS and PAYMENTS[0]["note"] == "Rice, 5 kg"


def test_all_problems_are_reported_at_once():
    response = send(HEADER + "007,45000,Tea\n7,100,Tea\n112,-5,Tea\n12a,free,Tea\n")
    assert sorted(problems_in(response)) == [(3, "account"), (4, "amount"), (5, "account"), (5, "amount")]


def test_a_missing_amount_is_a_problem():
    assert problems_in(send(HEADER + "007,,Tea\n")) == [(2, "amount")]


def test_forgotten_quotes():
    assert problems_in(send(HEADER + "007,1,Tea\n112,45000,Rice, 5 kg\n")) == [(3, None)]


def test_the_wrong_columns():
    for header in ("account,note,amount\n", "account,amount\n", "account,amount,note,extra\n"):
        assert send(header + "007,1,1\n").status_code == 422, f"accepted the header {header!r}"
        assert PAYMENTS == []


def test_an_empty_file():
    assert send("").status_code == 422


def test_something_that_is_not_text():
    assert send(b"\x89PNG\xff\xfe\x00").status_code == 422


def test_a_file_that_is_too_big():
    assert send(HEADER + "007,1,Tea\n" * 500).status_code == 413
    assert PAYMENTS == []
--- solution
import csv
import io

from fastapi import FastAPI, HTTPException, UploadFile
from pydantic import BaseModel, Field, ValidationError

MAX_BYTES = 2_000
COLUMNS = ["account", "amount", "note"]
PAYMENTS = []

app = FastAPI()


class PaymentRow(BaseModel):
    account: str = Field(pattern=r"^\d{3}$")
    amount: int = Field(gt=0)
    note: str = ""


def read_text(file):
    if file.size > MAX_BYTES:
        raise HTTPException(status_code=413, detail=f"The file is larger than {MAX_BYTES} bytes")
    try:
        return file.file.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=422, detail="The file isn't UTF-8 text")


def check_rows(reader):
    """Returns the good rows, and a list of everything that's wrong."""
    rows, problems = [], []
    for row in reader:
        if None in row:
            problems.append({"line": reader.line_num, "column": None})
            continue
        try:
            rows.append(PaymentRow.model_validate(row))
        except ValidationError as error:
            problems += [{"line": reader.line_num, "column": str(e["loc"][0])} for e in error.errors()]
    return rows, problems


@app.post("/payments/import", status_code=201)
def import_payments(file: UploadFile):
    reader = csv.DictReader(io.StringIO(read_text(file), newline=""))
    if reader.fieldnames != COLUMNS:
        raise HTTPException(status_code=422, detail=f"The columns must be {', '.join(COLUMNS)}")
    rows, problems = check_rows(reader)
    if problems:
        raise HTTPException(status_code=422, detail=problems)
    PAYMENTS.extend(row.model_dump() for row in rows)
    return {"imported": len(rows)}
```

**All or nothing** is the important rule. If 990 of 1,000 rows were saved, what would the partner send next? The whole file, and then you'd have 990 payments twice.

**About the limit:** when your function starts, the whole file has already arrived and is on your disk. So the check protects your memory and your database, but not your network. The real limit belongs in front of the app, in the reverse proxy (chapter 11).

## 3. Numbers that survive the trip

pandas and NumPy have their own number types, and JSON doesn't know them:

| You return | The client gets |
|---|---|
| A DataFrame, a NumPy array or a `numpy.int64` | **500**: FastAPI can't turn it into JSON |
| `df.to_json()` | A **text** that contains JSON, in quotes. The client has to decode it twice |
| `df.to_dict("records")` | Normal numbers. But if one value is missing: 500, *Out of range float values are not JSON compliant: nan* |
| A list of Pydantic models | JSON with the fields you promised |

The third row is the mean one: it works in every test and fails on the first day with a gap in the data.

`NaN` is how pandas writes "missing". Three things to know about it:

```python
amounts = pd.Series([45000, None, 30000])
amounts.sum()      # 75000.0: the missing one is skipped, silently
len(amounts)       # 3, but .count() is 2
pd.Series([], dtype=float).mean()    # nan: there's no average of nothing
```

```quiz
An endpoint is declared like this, and for a branch without payments, `mean` is `NaN`. What does the client see?

~~~python
class Report(BaseModel):
    average: float

@app.get("/reports/{branch}")
def read_report(branch: str) -> Report:
    return Report(average=mean)
~~~
- [ ] A 500
- [ ] `{"average": NaN}`
- [ ] `{"average": 0.0}`
- [x] `{"average": null}`, although the documentation promises a number
> Pydantic accepts `NaN` as a float and writes it as `null`. So nothing crashes on your side, and the program that trusted your documentation crashes on theirs. Say what's true: `average: float | None`, and turn `NaN` into `None` yourself.
```

```py-exercise
title: A report with gaps in the data
kind: spec
packages: fastapi httpx2 pandas
hint: `payments.groupby("branch")["amount"].agg(["size", "count", "sum", "mean"])` gives you one row per branch. `size` counts all rows, and `count` only those with a value. So `missing` is the difference.
hint: Branches without payments aren't in that table. `.reindex(branches)` adds them, full of `NaN`. Then fill the counts and the sum, but not the mean: `.fillna({"size": 0, "count": 0, "sum": 0})`.
hint: `None if pd.isna(value) else value` turns a `NaN` into a `None`.
hint: A loop with `for row in table.itertuples():` gives you `row.Index` for the branch, and `row.count` and `row.sum` for the values. Careful with `row.count`: tuples have a method of that name. Better names help: `.agg(payments="size", known="count", total="sum", average="mean")`.
The report below works with perfect data. Real data has payments without an amount, and branches without payments. Write `branch_reports(payments, branches)`, which returns a list of `BranchReport`, and use it in the endpoint:

- One entry for **every** branch in `branches`, also for those without payments.
- `payments` is the number of payments, and `missing` says how many of them have no amount. A total that silently leaves something out is a wrong total.
- `total` is a whole number. `average` is the average of the amounts that are known, or `null` if there are none.
- The biggest total comes first. If two are equal, sort by name.
- The documentation says that `average` can be `null`.
--- starter
import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel

BRANCHES = ["Da Nang", "Hanoi", "Hue"]
PAYMENTS = pd.DataFrame(
    {
        "branch": ["Hanoi", "Hue", "Hanoi", "Hanoi"],
        "amount": [120000, None, 45000, 30000],
    }
)

app = FastAPI()


class BranchReport(BaseModel):
    branch: str
    payments: int
    missing: int
    total: int
    average: float


def branch_reports(payments, branches):
    table = payments.groupby("branch")["amount"].agg(payments="size", total="sum", average="mean")
    return table.reset_index().to_dict("records")


@app.get("/reports/branches")
def read_branch_reports():
    return branch_reports(PAYMENTS, BRANCHES)
--- tests
from fastapi.testclient import TestClient

client = TestClient(app, raise_server_exceptions=False)


def plain(report):
    return report if isinstance(report, dict) else report.model_dump()


def reports_for(rows, branches):
    frame = pd.DataFrame(rows, columns=["branch", "amount"]).astype({"branch": "object", "amount": "float64"})
    return [plain(report) for report in branch_reports(frame, branches)]


def test_the_endpoint_answers():
    response = client.get("/reports/branches")
    assert response.status_code == 200, f"got {response.status_code}"
    assert response.json() == [
        {"branch": "Hanoi", "payments": 3, "missing": 0, "total": 195000, "average": 65000.0},
        {"branch": "Da Nang", "payments": 0, "missing": 0, "total": 0, "average": None},
        {"branch": "Hue", "payments": 1, "missing": 1, "total": 0, "average": None},
    ]


def test_a_missing_amount_is_reported():
    [report] = reports_for([("Hue", 100), ("Hue", None), ("Hue", 200)], ["Hue"])
    assert (report["payments"], report["missing"], report["total"]) == (3, 1, 300)
    assert report["average"] == 150, "the average of the known amounts"


def test_a_branch_without_payments():
    reports = reports_for([("Hue", 100)], ["Hue", "Can Tho"])
    assert [report["branch"] for report in reports] == ["Hue", "Can Tho"]
    assert reports[1]["average"] is None, "there's no average of nothing"


def test_no_payments_at_all():
    assert [report["total"] for report in reports_for([], ["Hue", "Hanoi"])] == [0, 0]


def test_the_biggest_comes_first():
    rows = [("A", 5), ("B", 50), ("C", 20), ("D", 20)]
    assert [report["branch"] for report in reports_for(rows, ["A", "D", "C", "B"])] == ["B", "C", "D", "A"]


def test_the_documentation_tells_the_truth():
    schemas = app.openapi()["components"]["schemas"] if "components" in app.openapi() else {}
    assert "BranchReport" in schemas, "the endpoint doesn't say what it returns"
    average = schemas["BranchReport"]["properties"]["average"]
    assert {"type": "null"} in average.get("anyOf", []), "average can be null, but the documentation doesn't say so"
--- solution
import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel

BRANCHES = ["Da Nang", "Hanoi", "Hue"]
PAYMENTS = pd.DataFrame(
    {
        "branch": ["Hanoi", "Hue", "Hanoi", "Hanoi"],
        "amount": [120000, None, 45000, 30000],
    }
)

app = FastAPI()


class BranchReport(BaseModel):
    branch: str
    payments: int
    missing: int
    total: int
    average: float | None


def branch_reports(payments, branches):
    table = (
        payments.groupby("branch")["amount"]
        .agg(payments="size", known="count", total="sum", average="mean")
        .reindex(branches)
        .fillna({"payments": 0, "known": 0, "total": 0})
    )
    reports = [
        BranchReport(
            branch=row.Index,
            payments=row.payments,
            missing=row.payments - row.known,
            total=row.total,
            average=None if pd.isna(row.average) else row.average,
        )
        for row in table.itertuples()
    ]
    return sorted(reports, key=lambda report: (-report.total, report.branch))


@app.get("/reports/branches")
def read_branch_reports() -> list[BranchReport]:
    return branch_reports(PAYMENTS, BRANCHES)
```

In a real service, most of this work belongs in the database: `GROUP BY` with a `LEFT JOIN` from the branches sends you three rows instead of a million. `COUNT(*)`, `COUNT(amount)` and `SUM(amount)` treat missing values just like pandas does. The gaps, and the need to report them, are the same.

### Files and charts for people

**Excel:** pandas writes into memory, and you send the bytes. (It needs `openpyxl`.)

```python
buffer = io.BytesIO()
frame.to_excel(buffer, index=False)
return Response(
    buffer.getvalue(),
    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    headers={"Content-Disposition": 'attachment; filename="branches.xlsx"'},
)
```

A sheet holds 1,048,576 rows at most. For more, or for other programs, send CSV (chapter 9) or Parquet.

**Charts:** normally, send the numbers and let the web page draw them. Then people can hover, filter and zoom. A picture is right for an email or a PDF. If you draw one on a server, don't use `plt`:

```python
from matplotlib.figure import Figure

figure = Figure()                 # not plt.figure()
axes = figure.subplots()
axes.bar(names, totals)
figure.savefig(buffer, format="png")
```

`plt` is made for one person at one screen. It remembers every figure until somebody closes it, and the book's endpoints never do. After 20 requests, Matplotlib warns you, and the memory keeps growing.

## 4. Heavy work

Chapter 2 said: blocking work goes into a `def` endpoint, which runs in a thread. That's right for **waiting**. For **computing** in Python, threads have a limit: only one of them runs Python code at a time (this lock is called the **GIL**).

Here is a calculation of 0.3 seconds, measured on this computer. The last column shows how long everybody else had to wait in the meantime:

| Where it runs | One | Four at once | Others wait up to |
|---|---|---|---|
| `async def`, directly | 0.32 s | one after the other | 315 ms |
| `def` (thread pool) | 0.32 s | 1.13 s | 129 ms |
| `ProcessPoolExecutor` | 0.30 s | 0.35 s | 1 ms |

```quiz
Four people press *Calculate* at the same moment. The endpoint is a `def`, and the calculation is 1 second of pure Python. After how long does the **last** one get the answer?
- [ ] After about 1 second: there are four threads
- [x] After about 4 seconds: the threads take turns
- [ ] After about 2 seconds: the threads share the processor cores in pairs
- [ ] Never: the event loop is blocked
> Threads help with waiting. Four threads that compute share one lock, so together they're as fast as one. The event loop also gets its turns, so `/health` still answers, only a bit later. Two things weaken the rule: NumPy lets go of the lock during many of its operations, and there are now special builds of Python without the GIL. Measure before you decide.
```

To use more cores, hand the work to another **process**:

```python
@asynccontextmanager
async def lifespan(app):
    with ProcessPoolExecutor(max_workers=2) as pool:
        yield {"pool": pool}

@app.post("/simulations")
async def simulate(order: Simulation, request: Request):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(request.state.pool, run_simulation, order.rounds)
```

The arguments and the result are copied between the processes. So send an id or a few numbers, not a big DataFrame. And as soon as it takes longer than people wait for a page, it's a job for a worker (chapter 8).

### Compute it once

Often the best way to make a calculation faster is to not do it again. The hard part is what happens at the edges:

- **Many ask at the same moment** when the stored report has just expired. Without care, all of them compute it. This is called a **cache stampede**.
- **The calculation fails.** An old report that says how old it is helps people more than an error does.

```py-exercise
title: One report for everybody
kind: spec
packages: fastapi httpx2
hint: `build_report` blocks, so it must not run on the event loop. Either make the endpoint a `def`, or call it with `await run_in_threadpool(build_report)` from `fastapi.concurrency`.
hint: Put a lock around "look, and build if necessary": `threading.Lock()` with a `def` endpoint, or `asyncio.Lock()` with an `async def`. The next one who gets the lock must **look again**: the report may be there by now.
hint: Keep the time next to the report: `CACHE["daily"] = {"report": report, "built_at": now()}`. It's fresh while `now() - built_at < MAX_AGE_S`.
hint: `try: report = build_report()`, `except Exception:` then look into `CACHE`. If there's an old one, return it. If not, raise a 503.
`build_report()` is slow, and it runs again for every visitor. While it runs, the whole server stands still. Change the endpoint:

- The report is built at most once per `MAX_AGE_S` seconds, and everyone else gets the stored one. Keep it in the dict `CACHE`, which the tests empty before each test. Use `now()` as the clock.
- If ten people ask at the same moment, it's still built **once**, and all ten get it.
- While it's being built, `/health` answers at once.
- The answer is `{"report": ..., "age_s": ...}`, where `age_s` says how many seconds ago the report was built (0 for a new one).
- If building fails, people get the **old** report with its real age. If there's no old one, it's a **503**. The next request tries again.
--- starter
import asyncio
import threading
import time

from fastapi import FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool

MAX_AGE_S = 60
CACHE = {}

app = FastAPI()


def now():
    return time.monotonic()


def build_report():
    """Slow, and it blocks. Imagine a big query."""
    time.sleep(0.2)
    return {"total": 195000}


@app.get("/reports/daily")
async def read_daily_report():
    return {"report": build_report(), "age_s": 0}


@app.get("/health")
async def health():
    return {"status": "ok"}
--- tests
import asyncio
import time

import httpx2
import solution

LOOP = asyncio.new_event_loop()


class World:
    """A fake clock and a fake report, so the tests can control both."""

    def __init__(self):
        CACHE.clear()
        self.time, self.built, self.broken, self.duration = 1000.0, 0, False, 0.0
        solution.now = lambda: self.time
        solution.build_report = self.build

    def build(self):
        self.built += 1
        number = self.built
        time.sleep(self.duration)
        if self.broken:
            raise RuntimeError("the database is down")
        return {"number": number}


def run(work):
    async def with_client():
        transport = httpx2.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx2.AsyncClient(transport=transport, base_url="http://test") as client:
            return await work(client)

    return LOOP.run_until_complete(with_client())


def read(times=1):
    async def work(client):
        return await asyncio.gather(*[client.get("/reports/daily") for _ in range(times)])

    return run(work)


def test_a_new_report():
    World()
    [response] = read()
    assert response.status_code == 200
    assert response.json() == {"report": {"number": 1}, "age_s": 0}


def test_the_stored_report_is_used():
    world = World()
    read()
    world.time += 59
    [response] = read()
    assert world.built == 1, "it was built again after 59 seconds"
    assert response.json() == {"report": {"number": 1}, "age_s": 59}


def test_after_a_minute_there_is_a_new_one():
    world = World()
    read()
    world.time += 61
    [response] = read()
    assert response.json() == {"report": {"number": 2}, "age_s": 0}


def test_ten_people_at_the_same_moment():
    world = World()
    world.duration = 0.1
    responses = read(10)
    assert world.built == 1, f"the report was built {world.built} times"
    assert all(response.json()["report"] == {"number": 1} for response in responses)


def test_ten_people_when_the_report_has_expired():
    world = World()
    read()
    world.time += 61
    world.duration = 0.1
    read(10)
    assert world.built == 2, f"the report was built {world.built - 1} more times"


def test_the_others_do_not_wait():
    world = World()
    world.duration = 0.5

    async def work(client):
        report = asyncio.create_task(client.get("/reports/daily"))
        started = time.perf_counter()
        await asyncio.sleep(0.05)
        await client.get("/health")
        waited = time.perf_counter() - started
        await report
        return waited

    waited = run(work)
    assert waited < 0.35, f"/health answered after {waited:.2f} s, because the event loop was blocked"


def test_the_old_report_is_better_than_none():
    world = World()
    read()
    world.time += 100
    world.broken = True
    [response] = read()
    assert response.status_code == 200, f"got {response.status_code}"
    assert response.json() == {"report": {"number": 1}, "age_s": 100}


def test_it_tries_again_after_a_failure():
    world = World()
    read()
    world.time += 100
    world.broken = True
    read()
    world.broken = False
    [response] = read()
    assert response.json() == {"report": {"number": 3}, "age_s": 0}


def test_no_report_at_all():
    world = World()
    world.broken = True
    [response] = read()
    assert response.status_code == 503, f"got {response.status_code}"
    world.broken = False
    assert read()[0].status_code == 200, "one failure broke it for good"
--- solution
import threading
import time

from fastapi import FastAPI, HTTPException

MAX_AGE_S = 60
CACHE = {}
BUILDING = threading.Lock()

app = FastAPI()


def now():
    return time.monotonic()


def build_report():
    """Slow, and it blocks. Imagine a big query."""
    time.sleep(0.2)
    return {"total": 195000}


def refresh_if_needed():
    """Only one thread at a time gets here. The others find the finished report."""
    stored = CACHE.get("daily")
    if stored and now() - stored["built_at"] < MAX_AGE_S:
        return
    try:
        CACHE["daily"] = {"report": build_report(), "built_at": now()}
    except Exception as error:
        if stored is None:
            raise HTTPException(status_code=503, detail="The report isn't available") from error


@app.get("/reports/daily")
def read_daily_report():
    with BUILDING:
        refresh_if_needed()
        stored = CACHE["daily"]
    return {"report": stored["report"], "age_s": now() - stored["built_at"]}


@app.get("/health")
async def health():
    return {"status": "ok"}
```

In real code, also log the error that you swallow here. Otherwise nobody notices that the report is three days old.

This cache lives in **one process**. With four workers, you get four caches and up to four calculations, and all are empty after a restart. If that hurts, keep the result in Redis or in a table.

### Workflows

Celery (chapter 8) can combine tasks:

```python
chain(extract.s(day), transform.s(), load.s())            # one after the other
group(report.s(branch) for branch in branches)            # side by side
chord((report.s(b) for b in branches), combine.s())       # side by side, then join
```

Each task gets the result of the one before it. As in chapter 8, don't wait for the result with `.get()` inside an endpoint, as the book does: answer 202.

For workflows that run by the clock, such as "every night at 1:00, load, check, calculate", companies use an **orchestrator**, for example Airflow. It adds what Celery doesn't have: a calendar, a history of every run, and a button that repeats last Tuesday. That's phase 5 of your learning path.

## 5. Formulas from users

The book has endpoints that take a formula as text, turn it into a SymPy expression, and solve it. SymPy is a good library, but look at its first step:

```quiz
This endpoint is from the book, only shorter. Somebody sends `eqn=__import__('os').listdir('/')`. What happens?

~~~python
@router.post("/sym/equation")
async def substitute(eqn: str, xval: int):
    expr = sympify(eqn)
    return str(expr.subs({x: xval}))
~~~
- [ ] A `SympifyError`, because it isn't a formula
- [ ] SymPy treats `listdir` as an unknown symbol
- [x] Python runs it, with all the rights of your server
- [ ] FastAPI refuses the text with a 422
> `sympify` calls `eval`, and so does `parse_expr`. SymPy's documentation warns about it. So the text is a program, and it can read your settings, delete files or open a connection. The book says to clean the text first, but nobody has found a safe way to clean Python code. The answer: never pass text from outside to `eval`, `exec`, `pickle.loads`, or anything built on them.
```

If users need formulas, for example for a fee, there are two safe ways:

- **Let them choose, not write.** `{"kind": "percent", "rate": 0.5, "minimum": 5000}` covers most cases, and Pydantic checks it.
- **Read the text yourself.** `ast.parse(text, mode="eval")` turns it into a tree **without** running it. Then walk through the tree and allow only numbers, known names, and `+ - * /`. Refuse everything else, including `**`: `9**9**9` keeps a processor busy for a very long time.

## 6. GraphQL: the client chooses the fields

With REST, the server decides what an answer contains. With **GraphQL**, the client sends a question, and gets exactly that:

```text
{ accounts { id owner { name } } }
```

FastAPI's documentation recommends **Strawberry**, because it also works with type hints:

```python
@strawberry.type
class Account:
    id: int
    balance: int

@strawberry.type
class Query:
    @strawberry.field
    def accounts(self) -> list[Account]: ...

app.include_router(GraphQLRouter(strawberry.Schema(query=Query)), prefix="/graphql")
```

It's good when many different apps need different parts of the same data. The price:

| | REST | GraphQL |
|---|---|---|
| Errors | Status codes | Usually **200**, with an `errors` list in the body. Your monitoring must look inside |
| Caching | By address | Difficult: everything is a `POST` to one address |
| Cost of a request | You know it | The client decides. Limit the depth of the questions |
| Who may see what | For each endpoint | For each **field** |

```quiz
A client asks `{ accounts { id owner { name } } }`. There are 100 accounts, and `owner` is a function that loads one customer from the database. How many queries does the server make?
- [ ] 1, because GraphQL sends one request
- [ ] 2, because GraphQL joins the tables
- [x] 101: one for the accounts, and one for each owner
- [ ] 200
> It's the N+1 problem from chapter 5 again, and here it happens by default, because each field has its own function. The cure is a **DataLoader**: it collects all the ids that are needed at the moment, and loads them with one query. Strawberry includes one. One more thing: by default, the text of an exception in your code goes to the client. Replace it with something harmless, as in chapter 2.
```

For one web app and one team, REST is simpler. Know what GraphQL is, and use it when the problem is there.

## 7. Follow the money

Some questions are about **connections**: which accounts got money that came from this one, through any number of others? That's how fraud teams look at data. A stolen amount goes to one account, then to three others, then to twenty.

```diagram
title: Money from account 1. Account 4 is two steps away, by the shortest path
digraph {
  rankdir=LR;
  1 -> 2;
  1 -> 3;
  2 -> 4;
  3 -> 2;
  4 -> 5;
  5 -> 1;
}
```

In SQL, one `JOIN` is one step. For "up to five steps", you need a query that uses **its own result**:

```sql
WITH RECURSIVE bosses(id, level) AS (
    SELECT 17, 0                          -- where we start
  UNION
    SELECT employees.boss_id, level + 1   -- one step further
    FROM bosses JOIN employees ON employees.id = bosses.id
    WHERE level < 10                      -- when to stop
)
SELECT * FROM bosses;
```

The second part runs again and again, each time with the rows that are new. It ends when there are none.

- **The limit** protects you from circles: 1 → 2 → 4 → 5 → 1 never ends.
- **`UNION`** removes duplicates, and `UNION ALL` keeps them. With 30 accounts that all pay each other, `UNION ALL` finds 29 rows in the first step, and more than 20 million in the fifth.

```py-exercise
title: Follow the money
kind: spec
packages: fastapi httpx2
timeout_message: Do you visit the same account again and again? With `UNION ALL`, the number of rows explodes. Use `UNION`.
hint: Start with `SELECT ?, 0`, which is the account itself at step 0. One step further is `SELECT transfers.to_account, step + 1 FROM reached JOIN transfers ON transfers.from_account = reached.account WHERE step < ?`.
hint: An account can be in the result several times, with different steps. `SELECT account, MIN(step) AS step ... GROUP BY account` keeps the shortest way.
hint: The start itself appears too, at step 0, and again if there's a circle. Leave it out with `WHERE account <> ?`.
hint: In the endpoint: `steps: Annotated[int, Query(ge=1, le=5)] = 3`.
Somebody has reported account 1 as stolen. Find out where its money may have gone. The function below only finds the direct receivers:

- `reached_accounts(database, account_id, steps)` returns every account that can be reached in **at most** `steps` transfers, as `[{"account": 2, "step": 1}, ...]`.
- `step` is the length of the **shortest** way.
- The account itself isn't in the result, even if money came back to it.
- Sort by step, then by account.
- `GET /accounts/{account_id}/reached?steps=3` returns this list. `steps` goes from 1 to 5, and 3 is the default. Anything else is a 422.
- It must be fast, also when everybody has paid everybody.
--- starter
import sqlite3
from typing import Annotated

from fastapi import FastAPI, Query


def new_database(transfers):
    database = sqlite3.connect(":memory:", check_same_thread=False)
    database.row_factory = sqlite3.Row
    database.execute("CREATE TABLE transfers (from_account INTEGER, to_account INTEGER)")
    database.execute("CREATE INDEX by_sender ON transfers (from_account, to_account)")
    database.executemany("INSERT INTO transfers VALUES (?, ?)", transfers)
    return database


DATABASE = new_database([(1, 2), (1, 3), (3, 2), (2, 4), (4, 5), (5, 1), (8, 9)])

app = FastAPI()


def reached_accounts(database, account_id, steps):
    rows = database.execute(
        "SELECT to_account AS account, 1 AS step FROM transfers WHERE from_account = ?",
        (account_id,),
    )
    return [dict(row) for row in rows]


@app.get("/accounts/{account_id}/reached")
def read_reached_accounts(account_id: int, steps: int = 3):
    return reached_accounts(DATABASE, account_id, steps)
--- tests
from fastapi.testclient import TestClient

client = TestClient(app)


def reached(transfers, account_id, steps):
    return [(row["account"], row["step"]) for row in reached_accounts(new_database(transfers), account_id, steps)]


def test_one_step():
    assert reached([(1, 2), (1, 3), (2, 4)], 1, 1) == [(2, 1), (3, 1)]


def test_two_steps():
    assert reached([(1, 2), (1, 3), (2, 4), (4, 5)], 1, 2) == [(2, 1), (3, 1), (4, 2)]


def test_only_in_the_direction_of_the_money():
    assert reached([(1, 2), (3, 2)], 2, 5) == []


def test_the_shortest_way_counts():
    assert reached([(1, 2), (2, 3), (3, 4), (1, 4)], 1, 5) == [(2, 1), (4, 1), (3, 2)]


def test_a_circle_ends():
    assert reached([(1, 2), (2, 3), (3, 1)], 1, 5) == [(2, 1), (3, 2)]


def test_two_payments_to_the_same_account():
    assert reached([(1, 2), (1, 2), (2, 3)], 1, 2) == [(2, 1), (3, 2)]


def test_a_payment_to_oneself():
    assert reached([(1, 1), (1, 2)], 1, 3) == [(2, 1)]


def test_everybody_has_paid_everybody():
    accounts = range(1, 61)
    everybody = [(sender, receiver) for sender in accounts for receiver in accounts if sender != receiver]
    assert reached(everybody, 1, 5) == [(account, 1) for account in range(2, 61)]


def test_the_endpoint():
    response = client.get("/accounts/1/reached")
    assert [(row["account"], row["step"]) for row in response.json()] == [(2, 1), (3, 1), (4, 2), (5, 3)]
    assert len(client.get("/accounts/1/reached?steps=1").json()) == 2


def test_the_limits():
    for steps in ("0", "6", "1000000", "all"):
        assert client.get(f"/accounts/1/reached?steps={steps}").status_code == 422, f"accepted steps={steps}"
--- solution
import sqlite3
from typing import Annotated

from fastapi import FastAPI, Query

REACHED = """
    WITH RECURSIVE reached(account, step) AS (
        SELECT ?, 0
      UNION
        SELECT transfers.to_account, step + 1
        FROM reached JOIN transfers ON transfers.from_account = reached.account
        WHERE step < ?
    )
    SELECT account, MIN(step) AS step
    FROM reached
    WHERE account <> ?
    GROUP BY account
    ORDER BY step, account
"""


def new_database(transfers):
    database = sqlite3.connect(":memory:", check_same_thread=False)
    database.row_factory = sqlite3.Row
    database.execute("CREATE TABLE transfers (from_account INTEGER, to_account INTEGER)")
    database.execute("CREATE INDEX by_sender ON transfers (from_account, to_account)")
    database.executemany("INSERT INTO transfers VALUES (?, ?)", transfers)
    return database


DATABASE = new_database([(1, 2), (1, 3), (3, 2), (2, 4), (4, 5), (5, 1), (8, 9)])

app = FastAPI()


def reached_accounts(database, account_id, steps):
    rows = database.execute(REACHED, (account_id, steps, account_id))
    return [dict(row) for row in rows]


@app.get("/accounts/{account_id}/reached")
def read_reached_accounts(account_id: int, steps: Annotated[int, Query(ge=1, le=5)] = 3):
    return reached_accounts(DATABASE, account_id, steps)
```

### Or with a graph database

**Neo4j** stores the connections themselves, and its language **Cypher** draws them:

```python
records, _, _ = driver.execute_query(
    """
    MATCH path = (start:Account {id: $id})-[:PAID*1..3]->(other:Account)
    WHERE other <> start
    RETURN other.id AS account, min(length(path)) AS step
    ORDER BY step, account
    """,
    id=account_id,
)
```

`(start)-[:PAID*1..3]->(other)` is the whole recursion. When a question has several kinds of connections (the same phone, the same address, the same device), this stays readable, and SQL doesn't.

Values go in as **parameters** (`$id`). The book builds the query with an f-string from the request, and that's an injection, exactly as in SQL. Only the number of steps can't be a parameter, so check it with a type and a limit before you put it into the text.

Do you need it? If one question of many is about connections, a recursive query on the database you already have is enough. If the connections **are** the product, as in fraud detection or recommendations, look at a graph database.

## Book vs today

| In the book | Today | Why |
|---|---|---|
| `sympify(eqn)` with text from the request | Never | It runs code. See section 5 |
| All calculations in `async def` | `def`, a process pool or a stored result | See the table in section 4 |
| `return ujson.loads(ujson.dumps(arr.tolist()))` | A list of response models | `arr.tolist()` already contains normal numbers, and nobody knows what they mean |
| `return json.dumps(result._asdict())` | A response model | The client gets a text in quotes, and has to decode it twice |
| `isinstance(o, np.int32)` as a converter | A Pydantic field `int` | On most computers it's `int64`, which this converter refuses |
| `pd.read_csv(StringIO(str(file.file.read(), 'utf-8')))` | Check size, header and rows first | See the first exercise |
| `plt.figure()` in an endpoint | `Figure()`, or send the numbers | `plt` keeps every figure |
| `media_type="image/jpeg"` for a PNG | The type that it really is | |
| `result.get(timeout=10)` in an `async def` | 202 and a job id | It blocks the event loop (chapter 8) |
| Graphene with `starlette-graphene3` | Strawberry | The last release of `starlette-graphene3` is from 2022 |
| A GraphQL answer that contains passwords | Never | They shouldn't even exist (chapter 7) |
| f-strings in Cypher | Parameters | Injection |
| `WHERE ID(node) = 5` in Neo4j | Your own id: `{id: $id}` | `ID()` is deprecated, and Neo4j may give the number of a deleted node to a new one |
| `except: ... "unsuccessful"` | Let it crash, and log it | You can't repair what you can't see |

## Build it for real

```challenge
title: The report that people wait for
Give `practice/fastapi/bank_api/` a million transfers, a report, and a graph. You need your PostgreSQL from chapter 5: `docker start bank-db`.
- [ ] Create a second table `big_transfers` and fill it with one statement: `INSERT INTO big_transfers (from_account, to_account, amount, made_at) SELECT 1 + floor(random() * 5000), 1 + floor(random() * 5000), 1000 * (1 + floor(random() * 900)), now() - random() * interval '90 days' FROM generate_series(1, 1000000)`
- [ ] Calculate count, total and average **per day** in two ways: load all rows into pandas, and `GROUP BY` in SQL. Write down the time and the memory of both
- [ ] Write `report_job.py`. It computes the report for one day and saves it in a table `daily_reports`, with the time when it was built. Run it twice for the same day: there must be one row, not two (`INSERT ... ON CONFLICT (day) DO UPDATE`)
- [ ] Add `GET /reports/daily/{day}`. It only reads the finished report, and shows how old it is. What does it answer for a day without a report?
- [ ] Add `POST /transfers/import` for CSV files, with your checks from the first exercise, in **one** database transaction. Break line 500 of a file with 1,000 lines. How many rows arrive?
- [ ] Use your recursive query on the big table: who can be reached from account 1 in 1, 2, 3 steps? Measure each one, first without and then with an index on `(from_account, to_account)`. How many of the 5,000 accounts do you reach? Does the index help every time?
- [ ] Start Neo4j: `docker run --name bank-graph -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/bank-graph-1 -d neo4j:2026.11.0`. Then `uv add neo4j`
- [ ] Copy 20,000 of the transfers into it. First `CREATE CONSTRAINT FOR (a:Account) REQUIRE a.id IS UNIQUE`, then in blocks: `UNWIND $rows AS row MERGE (a:Account {id: row.from}) MERGE (b:Account {id: row.to}) CREATE (a)-[:PAID {amount: row.amount}]->(b)`
- [ ] Open <http://localhost:7474>, log in, and look at the picture: `MATCH path = (:Account {id: 1})-[:PAID*1..2]->() RETURN path LIMIT 50`
- [ ] Hide a circle in the data, where money comes back to where it started: 1 pays 9001, 9001 pays 9002, and 9002 pays 1. Then find it: `MATCH path = (a:Account {id: 1})-[:PAID*2..4]->(a) RETURN path LIMIT 10`. How would you write that in SQL?
> With random data, you reach almost everybody after two steps. Real transfers form small groups, and that's what makes the connections useful. The index helps a lot when you look for a few rows, and not at all when you need most of the table. To clean up later: `docker rm -f -v bank-graph`.
```

## Recap

- Two numbers decide how to build a report: how long it takes, and how old it may be.
- Check a file like any other input: size, header, every row. Save all or nothing, and tell the sender which lines are wrong.
- Pass on your numbers through a response model, and say what's missing.
- Threads help with waiting, processes help with computing, and a stored result helps with both.
- Never run text from outside as code.
- One `WITH RECURSIVE` answers most questions about connections. Limit the steps, and use `UNION`.

**Next time:** redo the exercises from the starter. Then take a report from your work and find its two numbers. Is it built in the right way?
