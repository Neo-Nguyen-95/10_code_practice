---
title: Coroutines, events and messages
section: fastapi-microservices
chapter: 8
minutes: 30
draft: true
summary: Run waiting work together, move heavy work to a queue, let services talk through events, and push updates to the browser.
---

In the book: chapter 8, *Creating Coroutines, Events, and Message-Driven Transactions* (pages 253–284).

## Key ideas

- **A coroutine gives up the event loop at each `await`.** `asyncio.gather(a(), b())` waits for both at once, so two 1-second calls take 1 second, not 2. It doesn't speed up computation.
- **A task queue** (Celery) runs heavy or important work in separate worker processes. The API answers `202 Accepted` with a task id, and the client asks for the result later.
- **A message broker** stands between services, so the sender doesn't need the receiver to be running:
  - **RabbitMQ** is a *queue*: each message goes to one worker and is then gone. Good for jobs.
  - **Kafka** is a *log*: messages stay, and many readers go through them at their own speed. Good for events and data pipelines.
- **Messages can arrive twice.** Make the receiver **idempotent**: handling the same event again changes nothing, for example by remembering its `event_id`.
- **Server-sent events (SSE)** push from server to browser over normal HTTP. **WebSockets** go both ways. For a feed of new transactions, SSE is enough.
- **Startup and shutdown:** open pools and clients once, and close them cleanly.

## Book vs today

- **Startup and shutdown:** `@app.on_event` is deprecated. FastAPI now recommends lifespan dependencies, `Depends(..., scope="lifespan")` (chapter 3).
- **SSE is built in:** `from fastapi.sse import EventSourceResponse`, then `yield` your items. The book needs the `sse-starlette` package.
- **Kafka 4 runs without ZooKeeper**, so skip the book's ZooKeeper steps.
- **Never wait for a Celery result inside an `async def`.** The book calls `.get(timeout=5)` there, which blocks the event loop and removes the point of a queue.
- **Use JSON for Celery messages, not pickle.** The danger of pickle isn't leaked data, as the book suggests: loading a pickle can **run code**.
- `@asyncio.coroutine` was removed in Python 3.11. Reactive programming (RxPY, now called `reactivex`) is rare in FastAPI services. Skip it for now.

## Try it

A transfer must save to the database **and** publish a `transfer.completed` event. What happens if the process dies between the two? Try both orders. Then look up the *outbox pattern*, which you'll build in Phase 3 of the learning path.
