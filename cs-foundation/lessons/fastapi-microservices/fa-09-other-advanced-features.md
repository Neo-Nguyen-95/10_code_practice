---
title: Other advanced features
section: fastapi-microservices
chapter: 9
minutes: 25
draft: true
summary: Sessions, CORS, response types, better documentation, and testing the API properly.
---

In the book: chapter 9, *Utilizing Other Advanced Features* (pages 287–324).

## Key ideas

- **HTTP has no memory.** A session gives it one: a cookie holds an id (or signed data), and the server uses it to recognise the client.
- **`SessionMiddleware` signs the data but doesn't encrypt it.** Users can read their own session cookie. Keep an id in it, and the real data on the server.
- **CORS is a browser rule.** By default, JavaScript on `app.bank.vn` can't read answers from `api.bank.vn`. `CORSMiddleware` tells the browser which origins may. It isn't security for your API: `curl` ignores it completely.
- **Response types:** JSON is the default. There's also `RedirectResponse`, `FileResponse`, `HTMLResponse`, and `StreamingResponse` for data too big to hold in memory.
- **Documentation is part of the product.** Add a `summary`, a `description`, examples, and `responses={404: ...}` for the errors. Generated clients depend on it.
- **Testing:** `TestClient` for the endpoints, and `dependency_overrides` to replace logins and databases (chapter 3).

## Book vs today

- **`ORJSONResponse` and `UJSONResponse` are deprecated.** Declare a return type or a response model, and FastAPI turns the data into JSON directly with Pydantic, which is faster.
- **CORS:** list your origins. `allow_origins=["*"]` doesn't work together with cookies, and it shouldn't. The book lists `Access-Control-…` names under `allow_headers`, but those are *response* headers. That list is for the headers a client may *send*, such as `Authorization`.
- **A custom `APIRoute` or `Request` class is the last resort.** The book uses one to compute statistics from the body. A dependency does the same job and is easier to test.
- **Don't encrypt the body and send the key along with it**, as the book's example does. HTTPS already protects the body on the way.
- **Async tests:** most tests can stay normal `def` functions with `TestClient`. When a test itself must `await` something, use `AsyncClient` with `ASGITransport`.

## Try it

Open `/docs` of your bank API as if you had never seen it. Could you make a transfer without asking anyone? Fix the three things that confused you most.
