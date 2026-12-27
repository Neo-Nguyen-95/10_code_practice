---
title: Other microservice features
section: fastapi-microservices
chapter: 11
minutes: 25
draft: true
summary: What a service needs before it goes live, from metrics and traces to containers, Compose and a reverse proxy.
---

In the book: chapter 11, *Adding Other Microservice Features* (pages 361–380).

## Key ideas

- **Three ways to see inside a running system:**
  - **Metrics** (Prometheus): numbers over time. *Is something wrong?*
  - **Traces** (OpenTelemetry with Jaeger): one request's path through all the services. *Where is it slow?*
  - **Logs**: the details. *Why did it happen?*
- **Service discovery:** instances come and go, so a registry keeps the current addresses, and services ask it by name.
- **A container image** packs the app with its Python and its libraries, so it runs the same way everywhere.
- **Docker Compose** starts the whole set (API, database, broker) with one command. Containers find each other by **service name**: the database host is `db`, not an IP address.
- **A reverse proxy** (NGINX) stands in front: HTTPS, routing, rate limits, and several copies of the app behind one address.
- **Health checks:** an endpoint the platform calls to decide whether to restart the container or send it traffic.
- **Old apps can move step by step:** a Flask or Django app can run inside FastAPI under a path while you replace it.

## Book vs today

- **OpenTelemetry's own Jaeger exporter is retired.** Jaeger understands OpenTelemetry's protocol (**OTLP**) directly, so install the OTLP exporter instead.
- **Service discovery:** on Kubernetes or in Docker Compose, the platform's DNS already does this. You meet Eureka mostly in companies with many Java Spring services.
- **Dockerfile:** `python:3.9` no longer gets security fixes, so use a current version. Copy the dependency files and install them **before** you copy the code, so that a code change doesn't reinstall everything. End with `CMD ["fastapi", "run", "app/main.py", "--port", "80"]`, and add `--proxy-headers` when it runs behind a proxy.
- **Dependencies:** `uv` with a lock file replaces `virtualenv` and `pip freeze`.
- **The command** is `docker compose up` (two words), and the `version:` line in the file is no longer needed.
- **Flask or Django inside FastAPI:** `WSGIMiddleware` now comes from the `a2wsgi` package.

## Try it

Write a Dockerfile for your bank API and run it. Change one line of code and build again: which steps say `CACHED`? If the install step runs again, change the order until it doesn't.
