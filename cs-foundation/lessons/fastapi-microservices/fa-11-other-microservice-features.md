---
title: Ready for production
section: fastapi-microservices
chapter: 11
minutes: 120
summary: See inside a running system with metrics and traces, tell the platform when you're ready, know who is really calling, and ship everything with Docker.
---

## How to use this lesson

Your API works on your computer. This last chapter is about the rest of its life: other people run it, in several copies, and you find out what's wrong **without** a debugger.

- **In the book:** chapter 11, *Adding Other Microservice Features* (pages 361–380). Its tools have changed more than those of any other chapter, so read it for the ideas.
- **From earlier chapters:** middleware (chapter 2), context variables and request ids (chapter 4), clean shutdown with `lifespan` (chapter 8).

As before: read the tests first, use hints one at a time, and redo each exercise from the starter a week later. The challenge at the end needs Docker Desktop.

## 1. Three ways to look inside

| | Answers | Looks like | Tool |
|---|---|---|---|
| **Metrics** | *Is something wrong?* | Numbers over time: requests, errors, seconds | Prometheus, with Grafana for the charts |
| **Traces** | *Where?* | The path of one request through all the services | OpenTelemetry, with Jaeger |
| **Logs** | *Why?* | Lines with details | `logging` (chapter 4) |

You use them in this order: an alarm on a metric wakes you up, a trace shows the slow service, and its log shows the reason.

```quiz
Since yesterday, some customers say that transfers are "sometimes slow". Your bank has six services. Where do you look **first** to find out which one is slow?
- [ ] In the logs of all six services
- [ ] At the average response time of the gateway
- [x] At the traces of a few slow transfers
- [ ] At the processor load of the database
> A trace shows one slow transfer as a picture, with a bar for each service, so you see where the time went. Reading six logs side by side answers the same question in an hour. The average hides the problem: if 1 of 50 transfers takes 10 seconds and the others 0.1, the average is 0.3 seconds, which looks fine. That's why people look at **percentiles**: "99% of the transfers are faster than ...".
```

## 2. Metrics

A metric has a name, a number, and **labels** that split it up. Your app only counts. **Prometheus** visits `/metrics` every few seconds and stores what it reads:

```text
http_requests_total{method="GET",route="/cards/{card_id}",status="200"} 1027
http_requests_total{method="GET",route="/cards/{card_id}",status="404"} 3
```

The package `prometheus-client` has the types you need:

```python
from prometheus_client import Counter, Histogram

LOGINS = Counter("logins", "Login attempts", ["result"])       # only goes up. Shown as logins_total
LOGINS.labels(result="failed").inc()

DURATION = Histogram("export_duration_seconds", "Time for one export")
DURATION.observe(0.42)                                         # counts into ranges, for percentiles
```

Each combination of labels is a separate series that Prometheus stores. So a label needs **few** different values:

```quiz
You want to know which endpoints are slow. Which label do you use?
- [ ] `path="/accounts/84213"`, the address that was called
- [x] `route="/accounts/{account_id}"`, the pattern from your code
- [ ] `customer="c-84213"`, so you can also see who is affected
- [ ] No label. One number is enough
> With the address, every account makes its own series. A million accounts are a million series, and Prometheus runs out of memory. And no chart helps you if every line in it stands for one request. This is called **high cardinality**, and it's the classic way to break the monitoring. Details about one customer belong in logs and traces.
```

```py-exercise
title: Metrics that don't explode
kind: spec
packages: fastapi httpx2 prometheus_client
hint: After `call_next`, the route is in `request.scope.get("route")`, and its `.path` is the pattern. For an unknown address there's no route, so use the text `unknown`.
hint: Put `call_next` into a `try`. In `except Exception:` set the status to 500 and `raise` again. In `finally:` count and measure.
hint: `REQUESTS.labels(method=..., route=..., status=...).inc()` and `DURATION.labels(method=..., route=...).observe(seconds)`. The names of the labels go into the list when you create the metric.
hint: Leave `/metrics` out with an early `return await call_next(request)`.
This middleware counts, but in a way that would break Prometheus, and it misses the most important requests. Change it:

- `http_requests_total` has the labels `method`, `route` and `status`. `route` is the **pattern**, such as `/accounts/{account_id}`. Every unknown address counts under the one route `unknown`.
- A request that **crashes** counts with the status `500`. The exception still goes on, so that it's logged as before.
- A histogram `http_request_duration_seconds` with the labels `method` and `route` measures the time, also for crashes.
- The visits of Prometheus itself (`/metrics`) don't count.
--- starter
import time

from fastapi import APIRouter, FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Histogram, generate_latest

REGISTRY = CollectorRegistry()
REQUESTS = Counter("http_requests", "Answered requests", ["path"], registry=REGISTRY)

app = FastAPI()


@app.middleware("http")
async def measure(request: Request, call_next):
    response = await call_next(request)
    REQUESTS.labels(path=request.url.path).inc()
    return response


@app.get("/metrics")
def read_metrics():
    return Response(generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)


@app.get("/accounts/{account_id}")
def read_account(account_id: int):
    if account_id > 100:
        raise HTTPException(status_code=404, detail="Unknown account")
    return {"id": account_id}


cards = APIRouter(prefix="/cards")


@cards.post("/{card_id}/block")
def block_card(card_id: int):
    if card_id == 13:
        raise RuntimeError("the card system is down")
    time.sleep(0.05)
    return {"id": card_id, "blocked": True}


app.include_router(cards)
--- tests
import re

from fastapi.testclient import TestClient

client = TestClient(app, raise_server_exceptions=False)


def series(name):
    """All lines of one metric, as {labels: value}."""
    found = {}
    for line in client.get("/metrics").text.splitlines():
        match = re.fullmatch(name + r"\{(.*)\} (\S+)", line)
        if match:
            labels = dict(re.findall(r'(\w+)="([^"]*)"', match[1]))
            found[tuple(sorted(labels.items()))] = float(match[2])
    return found


def count(**labels):
    return series("http_requests_total").get(tuple(sorted(labels.items())), 0)


def counted(send, **labels):
    before = count(**labels)
    send()
    return count(**labels) - before


def test_the_pattern_is_the_label():
    def send():
        for account_id in (1, 2, 3):
            client.get(f"/accounts/{account_id}")

    assert counted(send, method="GET", route="/accounts/{account_id}", status="200") == 3


def test_errors_are_counted_with_their_status():
    route = "/accounts/{account_id}"
    assert counted(lambda: client.get("/accounts/999"), method="GET", route=route, status="404") == 1
    assert counted(lambda: client.get("/accounts/abc"), method="GET", route=route, status="422") == 1


def test_a_route_from_a_router():
    route = "/cards/{card_id}/block"
    assert counted(lambda: client.post("/cards/7/block"), method="POST", route=route, status="200") == 1


def test_crashes_are_counted():
    route = "/cards/{card_id}/block"
    assert counted(lambda: client.post("/cards/13/block"), method="POST", route=route, status="500") == 1


def test_a_crash_still_goes_on():
    strict = TestClient(app)
    try:
        strict.post("/cards/13/block")
    except RuntimeError:
        return
    raise AssertionError("the exception was swallowed, so nobody will find it in the log")


def test_strangers_can_not_make_new_series():
    def send():
        for number in range(20):
            client.get(f"/wp-admin/{number}.php")

    before = len(series("http_requests_total"))
    assert counted(send, method="GET", route="unknown", status="404") == 20
    assert len(series("http_requests_total")) <= before + 1


def test_the_time_is_measured_in_seconds():
    labels = (("method", "POST"), ("route", "/cards/{card_id}/block"))
    name = "http_request_duration_seconds"
    before = series(name + "_sum").get(labels, 0), series(name + "_count").get(labels, 0)
    client.post("/cards/7/block")
    client.post("/cards/13/block")
    seconds, number = series(name + "_sum").get(labels, 0), series(name + "_count").get(labels, 0)
    assert number - before[1] == 2, "both requests must be measured, also the crash"
    assert 0.05 <= seconds - before[0] < 2, "the block takes about 0.05 seconds"


def test_prometheus_does_not_count_itself():
    client.get("/metrics")
    client.get("/metrics")
    assert not [labels for labels in series("http_requests_total") if "/metrics" in dict(labels).values()]
--- solution
import time

from fastapi import APIRouter, FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Histogram, generate_latest

REGISTRY = CollectorRegistry()
REQUESTS = Counter("http_requests", "Answered requests", ["method", "route", "status"], registry=REGISTRY)
DURATION = Histogram("http_request_duration_seconds", "Time per request", ["method", "route"], registry=REGISTRY)

app = FastAPI()


def route_of(request):
    route = request.scope.get("route")
    return route.path if route else "unknown"


@app.middleware("http")
async def measure(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)
    started = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        route = route_of(request)
        REQUESTS.labels(method=request.method, route=route, status=status).inc()
        DURATION.labels(method=request.method, route=route).observe(time.perf_counter() - started)


@app.get("/metrics")
def read_metrics():
    return Response(generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)


@app.get("/accounts/{account_id}")
def read_account(account_id: int):
    if account_id > 100:
        raise HTTPException(status_code=404, detail="Unknown account")
    return {"id": account_id}


cards = APIRouter(prefix="/cards")


@cards.post("/{card_id}/block")
def block_card(card_id: int):
    if card_id == 13:
        raise RuntimeError("the card system is down")
    time.sleep(0.05)
    return {"id": card_id, "blocked": True}


app.include_router(cards)
```

Three things for real life:

- **Put the prefix into the router:** `APIRouter(prefix="/cards")`. A prefix that you only give to `include_router(...)` is missing in `route.path`.
- **Several workers** (`--workers 4`) are several processes, each with its own numbers, and Prometheus reads a random one. Run one process per container, or use the *multiprocess mode* of `prometheus-client`.
- **`/metrics` isn't for customers.** Don't pass it through your proxy.

Ready-made packages do all this too. The book uses `starlette-exporter`, and it's still maintained. But the most useful metrics are the ones only you can write: transfers per minute, refused payments, the age of the last report.

## 3. Traces

In chapter 4, one id connected the log lines of several services. A trace goes one step further: it also knows **who called whom**, and how long each part took. Each part is a **span**:

```diagram
title: One transfer is one trace. Each box is a span, and each arrow says "called"
digraph {
  gateway [label="gateway\n480 ms"];
  bank [label="bank\n450 ms"];
  fees [label="fees\n20 ms"];
  fraud [label="fraud check\n400 ms"];
  gateway -> bank;
  bank -> fees;
  bank -> fraud;
}
```

For that, each call to another service carries a header. Its format is a web standard, so services in Java, Go and Python understand each other:

```text
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
             │  │                                │                └ flags
             │  └ trace id: the same everywhere  └ span id of the caller
             └ version
```

A service that gets this header does three things: it keeps the trace id, makes a **new** span id for itself, and remembers the caller's span id as its **parent**. When it calls someone, it sends its own span id. To understand it, build it once by hand:

```py-exercise
title: One transfer, one picture
kind: spec
packages: fastapi httpx2
hint: `re.fullmatch(r"00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}", header)` gives you both ids as `match[1]` and `match[2]`. An id of only zeros isn't valid either.
hint: New ids: `secrets.token_hex(16)` for a trace, and `secrets.token_hex(8)` for a span.
hint: Keep the current span in `CURRENT_SPAN`: `token = CURRENT_SPAN.set(span)` before `call_next`, and `CURRENT_SPAN.reset(token)` in the `finally`. `outgoing_headers()` reads it from there.
hint: Fill in `duration_ms` and append the span to `SPANS` in the `finally`, so failed requests are recorded too.
`add_tracing(app, service)` is used by every service of the bank. Complete it, so that the spans in `SPANS` form a tree:

- Each request adds one span, a dict with `service`, `name` (for example `GET /fees`), `trace_id`, `span_id`, `parent_id` and `duration_ms`. A request that crashes does too.
- With a valid `traceparent` header, the span belongs to the caller's trace, and `parent_id` is the caller's span id.
- Without one, or with a broken one, it starts a new trace, and `parent_id` is `None`.
- `outgoing_headers()` returns the `traceparent` header for calls to other services, with the **current** span as the parent. Outside a request, it returns `{}`.
--- starter
import re
import secrets
import time
from contextvars import ContextVar

from fastapi import FastAPI, Request

SPANS = []
CURRENT_SPAN = ContextVar("current_span", default=None)


def outgoing_headers():
    return {}


def add_tracing(app, service):
    @app.middleware("http")
    async def trace(request: Request, call_next):
        SPANS.append(
            {
                "service": service,
                "name": f"{request.method} {request.url.path}",
                "trace_id": secrets.token_hex(16),
                "span_id": secrets.token_hex(8),
                "parent_id": None,
                "duration_ms": 0,
            }
        )
        return await call_next(request)
--- tests
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

TRACE, CALLER = "4bf92f3577b34da6a3ce929d0e0e4736", "00f067aa0ba902b7"


def new_service(name):
    app = FastAPI()
    add_tracing(app, name)
    return app, TestClient(app, raise_server_exceptions=False)


gateway_app, gateway = new_service("gateway")
bank_app, bank = new_service("bank")
fees_app, fees = new_service("fees")
fraud_app, fraud = new_service("fraud")


@fees_app.get("/fees")
def read_fees():
    return {"fee": 5}


@fraud_app.get("/check")
def check_fraud():
    time.sleep(0.05)
    return {"ok": True}


@bank_app.get("/transfer")
def transfer():
    fraud.get("/check", headers=outgoing_headers())
    return fees.get("/fees", headers=outgoing_headers()).json()


@bank_app.get("/crash")
def crash():
    raise RuntimeError("no")


@gateway_app.get("/pay")
def pay():
    return bank.get("/transfer", headers=outgoing_headers()).json()


def spans_of(send):
    SPANS.clear()
    send()
    return {span["service"]: span for span in SPANS}


def test_the_first_service_starts_a_trace():
    span = spans_of(lambda: fees.get("/fees"))["fees"]
    assert span["name"] == "GET /fees"
    assert span["parent_id"] is None
    assert re.fullmatch("[0-9a-f]{32}", span["trace_id"]) and re.fullmatch("[0-9a-f]{16}", span["span_id"])


def test_a_caller_is_the_parent():
    headers = {"traceparent": f"00-{TRACE}-{CALLER}-01"}
    span = spans_of(lambda: fees.get("/fees", headers=headers))["fees"]
    assert (span["trace_id"], span["parent_id"]) == (TRACE, CALLER)
    assert span["span_id"] != CALLER, "each span needs its own id"


def test_a_broken_header_starts_a_new_trace():
    broken = ["hello", "", f"00-{TRACE}-{CALLER}", f"00-{TRACE[:-1]}-{CALLER}-01", f"00-{TRACE}-{CALLER}-01-<script>",
              f"00-{'0' * 32}-{CALLER}-01", f"00-{TRACE}-{'0' * 16}-01"]
    for header in broken:
        span = spans_of(lambda: fees.get("/fees", headers={"traceparent": header}))["fees"]
        assert span["parent_id"] is None and span["trace_id"] not in header, f"believed {header!r}"


def test_one_payment_is_one_tree():
    spans = spans_of(lambda: gateway.get("/pay"))
    assert set(spans) == {"gateway", "bank", "fees", "fraud"}
    assert len({span["trace_id"] for span in spans.values()}) == 1, "the services recorded different traces"
    assert spans["gateway"]["parent_id"] is None
    assert spans["bank"]["parent_id"] == spans["gateway"]["span_id"]
    assert spans["fees"]["parent_id"] == spans["bank"]["span_id"], "the fees service was called by the bank"
    assert spans["fraud"]["parent_id"] == spans["bank"]["span_id"], "the fraud check was called by the bank"


def test_the_time():
    spans = spans_of(lambda: gateway.get("/pay"))
    assert spans["fraud"]["duration_ms"] >= 50
    assert spans["gateway"]["duration_ms"] >= spans["bank"]["duration_ms"] >= spans["fraud"]["duration_ms"]
    assert spans["fees"]["duration_ms"] < spans["fraud"]["duration_ms"]


def test_a_crash_leaves_a_span():
    assert spans_of(lambda: bank.get("/crash"))["bank"]["name"] == "GET /crash"


def test_payments_at_the_same_time():
    SPANS.clear()
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda _: gateway.get("/pay"), range(8)))
    traces = {}
    for span in SPANS:
        traces.setdefault(span["trace_id"], []).append(span["service"])
    assert len(traces) == 8, f"8 payments, but {len(traces)} traces"
    assert all(sorted(services) == ["bank", "fees", "fraud", "gateway"] for services in traces.values())


def test_outside_a_request():
    assert outgoing_headers() == {}
--- solution
import re
import secrets
import time
from contextvars import ContextVar

from fastapi import FastAPI, Request

SPANS = []
CURRENT_SPAN = ContextVar("current_span", default=None)
TRACEPARENT = re.compile(r"00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}")


def read_caller(header):
    """The trace id and the caller's span id, or a new trace without a caller."""
    match = TRACEPARENT.fullmatch(header)
    if match and int(match[1], 16) and int(match[2], 16):
        return match[1], match[2]
    return secrets.token_hex(16), None


def outgoing_headers():
    span = CURRENT_SPAN.get()
    if span is None:
        return {}
    return {"traceparent": f"00-{span['trace_id']}-{span['span_id']}-01"}


def add_tracing(app, service):
    @app.middleware("http")
    async def trace(request: Request, call_next):
        trace_id, parent_id = read_caller(request.headers.get("traceparent", ""))
        span = {
            "service": service,
            "name": f"{request.method} {request.url.path}",
            "trace_id": trace_id,
            "span_id": secrets.token_hex(8),
            "parent_id": parent_id,
        }
        token = CURRENT_SPAN.set(span)
        started = time.perf_counter()
        try:
            return await call_next(request)
        finally:
            CURRENT_SPAN.reset(token)
            span["duration_ms"] = (time.perf_counter() - started) * 1000
            SPANS.append(span)
```

Now you know what **OpenTelemetry** does, and you'll never write it yourself again. It adds the spans for your endpoints **and** your SQL queries, and sends them to any tool:

```python
def set_up_tracing(app, engine):
    provider = TracerProvider()
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app, excluded_urls="health")
    SQLAlchemyInstrumentor().instrument(engine=engine)
```

The address of the tool and the name of the service come from the environment (`OTEL_EXPORTER_OTLP_ENDPOINT`, `OTEL_SERVICE_NAME`). In the picture, the N+1 problem from chapter 5 looks like a staircase of 31 small bars. You can't miss it.

**What not to record:** no tokens, no PINs, no account numbers. Many people can read traces, and they're often stored at another company.

## 4. Alive and ready

Something has to decide whether your copies are fine: Docker, Kubernetes, or a load balancer. It calls an address every few seconds, and there are **two different questions**:

| | Liveness | Readiness |
|---|---|---|
| Question | *Is the process stuck?* | *Can it work right now?* |
| If the answer is no | The container is **restarted** | It gets **no requests** for a while |
| Checks | Nothing: an answer is enough | What it can't work without, such as the database |

```quiz
Your only health check is used for liveness, and it runs `SELECT 1` on the database. At noon, the database is overloaded for two minutes. What happens?
- [ ] Nothing: the check protects the database
- [ ] The copies get no requests until the database is back
- [x] The platform restarts all copies of your API, again and again
- [ ] The platform restarts the database
> The check says "I'm broken", and restarting is the only thing the platform can do about it. But the API was fine. Now all copies start at the same time, open new connections, and make the load on the database even worse. A small problem has become a big one. A liveness check must only depend on the process itself.
```

```py-exercise
title: Ready, or only alive?
kind: spec
packages: fastapi httpx2
hint: One function for one check: `async with asyncio.timeout(CHECK_TIMEOUT_S): await check()` in a `try`. It returns `"ok"`, or `"failed"` for any `Exception`. (`TimeoutError` is one too.)
hint: Run all checks at the same time with `asyncio.gather`, as in chapter 8. Otherwise three slow checks take three times as long.
hint: To choose the status code, take a `response: Response` parameter and set `response.status_code = 503`.
hint: Look at the two groups separately: only a problem in `REQUIRED`, or `STATE["stopping"]`, makes it a 503. A problem in `OPTIONAL` changes `"ready"` to `"degraded"`.
The API has one health check, and it mixes everything. Replace it with two:

- `GET /health/live` always answers 200 with `{"status": "ok"}`, and checks nothing.
- `GET /health/ready` runs all the checks in `REQUIRED` and `OPTIONAL` **at the same time** and answers `{"status": ..., "checks": {"database": "ok", ...}}`, with `"ok"` or `"failed"` for each.
- If something in `REQUIRED` fails, the answer is a **503** with the status `not ready`.
- If only something in `OPTIONAL` fails, the bank can still work: **200** with the status `degraded`. If all is well, it's `ready`.
- A check that takes longer than `CHECK_TIMEOUT_S` has failed.
- After `STATE["stopping"] = True`, the answer is a **503** with the status `stopping`, so no new requests arrive during a shutdown. It's still alive.
- The reason of a failure isn't in the answer. It can contain addresses and passwords.
--- starter
import asyncio

from fastapi import FastAPI, Response

CHECK_TIMEOUT_S = 0.3
STATE = {"stopping": False}


async def check_database():
    """Imagine a SELECT 1."""


async def check_kafka():
    """Imagine a question to the broker."""


async def check_cards_service():
    """Imagine GET /health/live on the cards service."""


REQUIRED = {"database": check_database}
OPTIONAL = {"kafka": check_kafka, "cards": check_cards_service}

app = FastAPI()


@app.get("/health/live")
async def is_alive():
    for check in (*REQUIRED.values(), *OPTIONAL.values()):
        await check()
    return {"status": "ok"}
--- tests
import time

from fastapi.testclient import TestClient

client = TestClient(app, raise_server_exceptions=False)
CHECKS = {**REQUIRED, **OPTIONAL}


async def broken():
    raise ConnectionError("can't connect to postgres:secret@10.0.0.7")


async def hanging():
    await asyncio.sleep(1.5)


def ask(address, stopping=False, **changed):
    """Calls the address while some of the checks are replaced."""
    for group in (REQUIRED, OPTIONAL):
        for name in group:
            group[name] = changed.get(name, CHECKS[name])
    STATE["stopping"] = stopping
    return client.get(address)


def test_all_is_well():
    response = ask("/health/ready")
    assert response.status_code == 200, f"got {response.status_code}"
    assert response.json() == {"status": "ready", "checks": {"database": "ok", "kafka": "ok", "cards": "ok"}}


def test_without_the_database():
    response = ask("/health/ready", database=broken)
    assert response.status_code == 503, f"got {response.status_code}"
    assert response.json() == {"status": "not ready", "checks": {"database": "failed", "kafka": "ok", "cards": "ok"}}


def test_without_the_cards_service():
    response = ask("/health/ready", cards=broken)
    assert response.status_code == 200, "the bank can work without the cards service"
    assert response.json()["status"] == "degraded"
    assert response.json()["checks"]["cards"] == "failed"


def test_a_check_that_hangs():
    started = time.perf_counter()
    response = ask("/health/ready", database=hanging)
    assert response.status_code == 503
    assert time.perf_counter() - started < 1, "the check itself hangs"


def test_the_checks_run_at_the_same_time():
    started = time.perf_counter()
    response = ask("/health/ready", database=hanging, kafka=hanging, cards=hanging)
    assert time.perf_counter() - started < 0.6, "three slow checks took three times as long"
    assert set(response.json()["checks"].values()) == {"failed"}


def test_alive_without_a_database():
    assert ask("/health/live", database=broken).status_code == 200, "a restart doesn't repair the database"
    started = time.perf_counter()
    assert ask("/health/live", database=hanging, cards=hanging).json() == {"status": "ok"}
    assert time.perf_counter() - started < 0.2


def test_during_a_shutdown():
    response = ask("/health/ready", stopping=True)
    assert response.status_code == 503
    assert response.json()["status"] == "stopping"
    assert ask("/health/live", stopping=True).status_code == 200, "a restart would cut off the last requests"


def test_no_secrets():
    text = ask("/health/ready", database=broken).text
    assert "secret" not in text and "10.0.0.7" not in text
--- solution
import asyncio

from fastapi import FastAPI, Response

CHECK_TIMEOUT_S = 0.3
STATE = {"stopping": False}


async def check_database():
    """Imagine a SELECT 1."""


async def check_kafka():
    """Imagine a question to the broker."""


async def check_cards_service():
    """Imagine GET /health/live on the cards service."""


REQUIRED = {"database": check_database}
OPTIONAL = {"kafka": check_kafka, "cards": check_cards_service}

app = FastAPI()


async def result_of(check):
    try:
        async with asyncio.timeout(CHECK_TIMEOUT_S):
            await check()
    except Exception:
        return "failed"
    return "ok"


async def run_checks():
    checks = {**REQUIRED, **OPTIONAL}
    results = await asyncio.gather(*[result_of(check) for check in checks.values()])
    return dict(zip(checks, results))


def summarize(results):
    if STATE["stopping"]:
        return "stopping"
    failed = {name for name, result in results.items() if result == "failed"}
    if failed & set(REQUIRED):
        return "not ready"
    return "degraded" if failed else "ready"


@app.get("/health/live")
async def is_alive():
    return {"status": "ok"}


@app.get("/health/ready")
async def is_ready(response: Response):
    results = await run_checks()
    status = summarize(results)
    if status in ("stopping", "not ready"):
        response.status_code = 503
    return {"status": status, "checks": results}
```

Here too, log the reason of a failure, because the answer doesn't contain it. And who sets `stopping`? Usually the deployment script, a moment before it stops the container. Kubernetes doesn't need it: it takes a container that is shutting down out of the traffic by itself.

## 5. A container

An **image** is a package with your app, its Python and its libraries. A **container** is a running copy of it. The image is built from a **Dockerfile**:

```text
FROM ghcr.io/astral-sh/uv:python3.13-trixie-slim
WORKDIR /app
ENV UV_NO_DEV=1 UV_COMPILE_BYTECODE=1 PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project

COPY . .
RUN useradd --system app
USER app
CMD ["fastapi", "run", "main.py", "--port", "8000"]
```

Docker stores the result of each step as a **layer**. When a step or its files change, this step **and all after it** run again.

```quiz
Why does this Dockerfile copy `pyproject.toml` and `uv.lock` first, and the rest of the code later?
- [ ] `uv sync` fails if there's other code in the folder
- [x] So that a change in your code doesn't install all the packages again
- [ ] To keep the code out of the final image
- [ ] The order makes no difference. It's a convention
> You change your code many times a day, and your packages once a week. In this order, the slow step stays in the cache. With a single `COPY . .` before `uv sync`, one changed letter in `main.py` means a new installation. The rule: what changes rarely goes to the top.
```

What the other lines are for:

- **`--locked`** installs exactly the versions you tested, and stops if the lock file is out of date.
- **`USER app`**: if somebody breaks into the app, they aren't root.
- **`CMD [...]` with brackets.** Without them, Docker starts a shell, and the shell doesn't pass on the signal to stop. We tried it: the app is killed after 10 seconds, and the code after `yield` in your `lifespan` never runs.
- **`.dockerignore`** keeps `.venv`, `.git` and `.env` out. A secret that was copied into an image can still be read from its layer, even if a later step deletes it. Secrets come from outside, when the container **starts**.

```quiz
You start your API in one container and PostgreSQL in another. The setting says `BANK_DATABASE_URL=postgresql+psycopg://...@localhost:5432/bank`, as on your computer. What happens?
- [x] The API can't connect: inside a container, `localhost` is the container itself
- [ ] It works, because both containers run on the same computer
- [ ] It works, if PostgreSQL has the option `-p 5432:5432`
- [ ] Docker replaces `localhost` with the right address
> Each container has its own network, like a small computer. The book looks up the address of the database container and writes it into the code. But that address can change with every start. The right answer is a **name**: in the same Docker network, containers find each other by service name, such as `db`. It works the other way round, too: an app that only listens on `127.0.0.1` can't be reached from outside its container. (`fastapi run` listens on all addresses, `fastapi dev` doesn't.)
```

## 6. The whole set with Compose

`compose.yaml` describes all containers, and `docker compose up` starts them. This is the core of it:

```yaml
services:
  db:
    image: postgres:17-alpine
    environment:
      POSTGRES_PASSWORD: ${DB_PASSWORD}      # from the file .env, which is not in Git
      POSTGRES_DB: bank
    volumes:
      - bank-data:/var/lib/postgresql/data   # the data survives a new container
    healthcheck:
      test: ["CMD", "pg_isready", "-h", "127.0.0.1", "-U", "postgres"]
      interval: 2s
      retries: 15

  migrate:
    build: .
    command: ["alembic", "upgrade", "head"]
    environment: &bank-settings
      BANK_DATABASE_URL: postgresql+psycopg://postgres:${DB_PASSWORD}@db:5432/bank
    depends_on:
      db:
        condition: service_healthy

  api:
    build: .
    environment: *bank-settings              # the same settings as above
    depends_on:
      migrate:
        condition: service_completed_successfully

volumes:
  bank-data:
```

Three details that the book's version is missing:

- **`depends_on` alone only waits until the container has started**, not until the database is ready. With `condition: service_healthy`, it waits for the health check.
- **Migrations are a step of their own.** If every copy of the API ran them at the start, three copies would change the tables at the same time.
- **The database has no `ports`.** The other containers reach it anyway, and nobody else should.

### Finding each other

When copies come and go, how does one service find another? That's **service discovery**. The book uses **Eureka**, a server where every service registers itself. You'll meet it in companies with many Java Spring services. Docker Compose and Kubernetes have it built in: you call `http://cards:8000`, and the platform knows the current addresses behind this name.

## 7. A proxy in front

A **reverse proxy** such as **NGINX** receives all requests and passes them on. It takes care of HTTPS, big files, too many requests, and several copies behind one address:

```text
limit_req_zone $binary_remote_addr zone=per_client:10m rate=10r/s;

upstream bank {
    zone bank 64k;
    resolver 127.0.0.11 valid=5s;        # Docker's own address book
    server api:8000 resolve;             # look the name up again and again
}

server {
    listen 80;
    client_max_body_size 5m;             # larger uploads are a 413, before they reach you

    location / {
        limit_req zone=per_client burst=20 nodelay;
        limit_req_status 429;
        proxy_pass http://bank;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Without `resolve`, NGINX looks up the address once, when it starts. After the next deployment, `api` can have a new address, and NGINX still calls the old one: **502**.

### Who is calling?

Your app now gets every request from the proxy. So `request.client.host` is always the proxy's address, and a limit "per client" would be one limit for everybody. The proxy tells you the real address in a header:

```text
X-Forwarded-For: 203.0.113.9, 10.0.0.3
```

Each proxy **appends** the address that it got the request from. So the list grows to the right, and the **left** end is whatever the client wrote there:

```quiz
Your proxy appends to `X-Forwarded-For`. The app takes the **first** address in the list and allows 5 login attempts per address. An attacker wants more. What do they do?
- [ ] They need a new internet connection for every 5 attempts
- [x] They send their own `X-Forwarded-For` header, with a different address each time
- [ ] Nothing: the proxy removes headers from clients
- [ ] They change the address of their computer
> A header is only text. If the client sends `X-Forwarded-For: 1.2.3.4`, a proxy that appends makes `1.2.3.4, 203.0.113.9` of it, and the first entry is invented. Only the entries that **your own** proxies wrote can be trusted, so you read from the right. The other cure is in the configuration above: `$remote_addr` replaces the whole header instead of appending to it.
```

```py-exercise
title: Whose address is it?
kind: spec
packages: fastapi httpx2
hint: Start with `request.client.host`. If that isn't in one of the `OUR_PROXIES` networks, the request didn't come through a proxy, so return it and ignore the header.
hint: `ipaddress.ip_address(text)` gives you an address, and raises a `ValueError` for anything else. `address in network` tests whether it belongs to a network.
hint: Go through `reversed(header.split(","))`. Skip your own proxies. The first other address is the client.
hint: If you meet something that isn't an address, stop. Return the last address that you could trust, which is the one before it on your way from the right.
Five wrong logins per address, then it's a 429. But the function below believes everything, so nobody is ever stopped. Write `client_address(request)`:

- If the request doesn't come from one of `OUR_PROXIES`, its own address counts, and the header is ignored.
- Otherwise, read `X-Forwarded-For` from the **right**, and skip our own proxies. The first other address is the client.
- If the header is missing, or contains only our own proxies, return the address of the proxy that called you.
- If there's something in the way that isn't an IP address, somebody is playing with you. Return the last proxy before it, reading from the right.
--- starter
import ipaddress

from fastapi import Depends, FastAPI, HTTPException, Request

OUR_PROXIES = [ipaddress.ip_network("10.0.0.0/24")]
MAX_ATTEMPTS = 5
FAILED_LOGINS = {}

app = FastAPI()


def client_address(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host


@app.post("/login")
def login(password: str = "", address: str = Depends(client_address)):
    if FAILED_LOGINS.get(address, 0) >= MAX_ATTEMPTS:
        raise HTTPException(status_code=429, detail="Too many attempts", headers={"Retry-After": "60"})
    FAILED_LOGINS[address] = FAILED_LOGINS.get(address, 0) + 1
    raise HTTPException(status_code=401, detail="Wrong password")


@app.get("/whoami")
def whoami(address: str = Depends(client_address)):
    return {"address": address}
--- tests
from fastapi.testclient import TestClient

PROXY = "10.0.0.2"


def address_for(peer, forwarded=None):
    headers = {} if forwarded is None else {"X-Forwarded-For": forwarded}
    response = TestClient(app, client=(peer, 50000), raise_server_exceptions=False).get("/whoami", headers=headers)
    assert response.status_code == 200, f"got {response.status_code} for {forwarded!r}"
    return response.json()["address"]


def test_without_a_proxy():
    assert address_for("203.0.113.9") == "203.0.113.9"


def test_through_our_proxy():
    assert address_for(PROXY, "203.0.113.9") == "203.0.113.9"


def test_through_two_of_our_proxies():
    assert address_for(PROXY, "203.0.113.9, 10.0.0.3") == "203.0.113.9"


def test_an_invented_address_is_ignored():
    assert address_for(PROXY, "1.2.3.4, 203.0.113.9") == "203.0.113.9"
    assert address_for(PROXY, "10.0.0.7, 203.0.113.9, 10.0.0.3") == "203.0.113.9"


def test_a_stranger_can_not_use_the_header():
    assert address_for("203.0.113.9", "1.2.3.4") == "203.0.113.9"


def test_only_our_own_proxies():
    assert address_for(PROXY) == PROXY
    assert address_for(PROXY, "10.0.0.3") == PROXY


def test_nonsense_in_the_header():
    assert address_for(PROXY, "unknown") == PROXY
    assert address_for(PROXY, "") == PROXY
    assert address_for(PROXY, "203.0.113.9, '; DROP TABLE users, 10.0.0.3") == "10.0.0.3"


def test_the_new_internet_addresses():
    assert address_for(PROXY, "2001:db8::7") == "2001:db8::7"


def test_the_attacker_is_stopped():
    FAILED_LOGINS.clear()
    client = TestClient(app, client=(PROXY, 50000))
    answers = [
        client.post("/login", headers={"X-Forwarded-For": f"1.2.3.{number}, 203.0.113.9"}).status_code
        for number in range(8)
    ]
    assert answers == [401] * 5 + [429] * 3, f"got {answers}"


def test_the_neighbour_can_still_log_in():
    client = TestClient(app, client=(PROXY, 50000))
    assert client.post("/login", headers={"X-Forwarded-For": "198.51.100.4"}).status_code == 401
--- solution
import ipaddress

from fastapi import Depends, FastAPI, HTTPException, Request

OUR_PROXIES = [ipaddress.ip_network("10.0.0.0/24")]
MAX_ATTEMPTS = 5
FAILED_LOGINS = {}

app = FastAPI()


def is_our_proxy(address: str) -> bool:
    """Raises a ValueError if the text isn't an address."""
    return any(ipaddress.ip_address(address) in network for network in OUR_PROXIES)


def client_address(request: Request) -> str:
    peer = request.client.host
    if not is_our_proxy(peer):
        return peer
    trusted = peer
    for entry in reversed(request.headers.get("X-Forwarded-For", "").split(",")):
        address = entry.strip()
        try:
            if not is_our_proxy(address):
                return address
        except ValueError:
            return trusted
        trusted = address
    return peer


@app.post("/login")
def login(password: str = "", address: str = Depends(client_address)):
    if FAILED_LOGINS.get(address, 0) >= MAX_ATTEMPTS:
        raise HTTPException(status_code=429, detail="Too many attempts", headers={"Retry-After": "60"})
    FAILED_LOGINS[address] = FAILED_LOGINS.get(address, 0) + 1
    raise HTTPException(status_code=401, detail="Wrong password")


@app.get("/whoami")
def whoami(address: str = Depends(client_address)):
    return {"address": address}
```

In your real project, Uvicorn does this for you, and `request.client.host` is then already the right one. You only have to say whom it may believe:

| Setting | Result |
|---|---|
| Nothing, or only `--proxy-headers` | It believes proxies on the same computer. In a container, that's nobody, so you always see the proxy's address |
| `--forwarded-allow-ips="10.0.0.0/24"` | It reads from the right, as in your exercise |
| `--forwarded-allow-ips="*"` | It believes everybody and takes the **leftmost** address. Only safe if nobody can reach the app without the proxy **and** the proxy replaces the header |

You can also set it with the environment variable `FORWARDED_ALLOW_IPS`.

## 8. Replacing an old app, step by step

A Flask or Django app doesn't have to be rewritten in one go. Put FastAPI in front, and move one address at a time:

```python
from a2wsgi import WSGIMiddleware

@app.get("/accounts/{account_id}")          # already moved
def read_account(account_id: int): ...

app.mount("/", WSGIMiddleware(old_flask_app))   # everything else. This must be the last line
```

FastAPI looks at its own routes first, and what it doesn't know goes to the old app. When nothing arrives there any more (your metrics will tell you), delete it. This is called the **strangler fig** pattern, after a plant that slowly grows around a tree.

## Book vs today

| In the book | Today | Why |
|---|---|---|
| `opentelemetry-exporter-jaeger` | `opentelemetry-exporter-otlp-proto-http` | The old one ended in 2023. Jaeger understands OpenTelemetry directly |
| Downloading a Jaeger program | `docker run ... jaegertracing/jaeger:2.23.0` | Jaeger 2 |
| "A span is equivalent to a trace" | A trace is a tree of spans | See section 3 |
| Eureka | The names of Compose or Kubernetes | Built in. See section 6 |
| `virtualenv`, then `pip freeze > requirements.txt` | `uv` with `uv.lock` | `pip freeze` also lists what you only tried once |
| `FROM python:3.9` | A supported version | 3.9 has had no security updates since October 2025 |
| `mongo:latest`, `nginx:latest` | A fixed version | `latest` is something else tomorrow |
| `CMD ["uvicorn", ..., "--reload"]` | `fastapi run` | `--reload` watches your files. It's for development |
| `docker inspect` to find the database's address | Its service name | The address changes |
| "`EXPOSE` binds port 8000" | `-p` or `ports:` does | `EXPOSE` is only documentation |
| `docker-compose up` and `version: "3"` | `docker compose up`, without `version` | Compose warns that `version` is obsolete |
| `depends_on: [db]` | With `condition: service_healthy` | It has to be ready, not only started |
| `proxy_pass http://192.168.1.7:8000` | `http://bank`, with an `upstream` | See section 7 |
| `fastapi.middleware.wsgi` | `a2wsgi` | The old one is deprecated |
| `@app.on_event("startup")` | `lifespan` | Deprecated, see chapter 8 |

## Build it for real

This is the last challenge, and it puts everything together. When it's done, you have a project that you can show in a job interview.

```challenge
title: The bank goes live
Pack `practice/fastapi/bank_api/` so that anybody can start it with one command. Work step by step, and let each one run before you go on.
- [ ] Write the `Dockerfile` and `.dockerignore` from section 5. Build it: `docker build -t bank-api .` Change one line of code and build again. Does the install step say `CACHED`?
- [ ] Write `compose.yaml` from section 6, with `DB_PASSWORD` in `.env`. Then `docker compose up --build`. Delete everything with `docker compose down`, start again, and check that your accounts are still there. (`down -v` would delete the data too)
- [ ] Add `/health/live` and `/health/ready`. Stop only the database (`docker compose stop db`): what do the two say?
- [ ] Add a service `proxy` with `nginx:1.30-alpine` and the configuration from section 7, mounted as `/etc/nginx/conf.d/default.conf`, with `ports: ["127.0.0.1:8080:80"]`. Only the proxy has a port now
- [ ] Set `FORWARDED_ALLOW_IPS: "*"` for the API, and log the client's address. Send `curl -H "X-Forwarded-For: 1.2.3.4" http://localhost:8080/health/live`. Which address do you see? Why is the star all right here?
- [ ] Start three copies: `docker compose up -d --scale api=3`. Let an endpoint return `socket.gethostname()`, and call it a few times. Which of your features breaks with three copies? (Think of everything that you keep in a dict)
- [ ] Add `jaeger` (`jaegertracing/jaeger:2.23.0`, port 16686) and tracing: `uv add opentelemetry-sdk opentelemetry-exporter-otlp-proto-http opentelemetry-instrumentation-fastapi opentelemetry-instrumentation-sqlalchemy "sqlalchemy[asyncio]"`. In Compose, set `OTEL_SERVICE_NAME: bank-api` and `OTEL_EXPORTER_OTLP_ENDPOINT: http://jaeger:4318`. Make a transfer and find it on <http://localhost:16686>
- [ ] Add `/metrics`, but not through the proxy: `location = /metrics { return 404; }`
- [ ] Deploy without losing a request: call a slow endpoint through the proxy, and run `docker compose stop api` while it's working. Do you still get the answer?
- [ ] Write a `README.md` for a stranger: what it is, one command to start it, one picture of the services, and three decisions you'd defend. Then delete your folder, clone the project again, and follow your own instructions
> The proxy replaces the header with the real address, and nobody else can reach the API. That's why the star is fine here, and only here. With three copies, everything in memory exists three times: caches, counters, rate limits. That's why such things live in a database or in Redis.
```

## Recap

- Metrics say that something is wrong, traces say where, and logs say why.
- Labels need few values: the pattern of the route, never the address or the customer.
- One trace id for all services, a new span id for each, and the caller is the parent.
- Liveness restarts, readiness redirects. Never check the database in the first one.
- In a Dockerfile, what changes rarely comes first. Secrets never go into an image.
- Containers find each other by name. `localhost` is the container itself.
- Believe `X-Forwarded-For` only from the right, and only as far as your own proxies go.

**That was the last chapter.** You've built one service from the first endpoint to a set of containers with logins, a database, events, tests and monitoring. **Next time:** redo two exercises from the starter, the ones that were hardest. And look at your project's README with the eyes of somebody who wants to hire you: what would they ask first?
