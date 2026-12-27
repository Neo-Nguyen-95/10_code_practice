---
title: Building the microservice application
section: fastapi-microservices
chapter: 4
minutes: 25
draft: true
summary: Decide where to split, what a gateway does, how services talk to each other, and how to keep logs and settings under control.
---

In the book: chapter 4, *Building the Microservice Application* (pages 77–104).

## Key ideas

- **A microservice owns one business capability and its data.** In a bank: accounts, cards, notifications. Two ways to find the borders: by **business unit** (who does the work) or by **subdomain** (which rules and words belong together).
- **The test of a good border:** can you change and deploy one service without touching the others? If every feature needs three services changed at once, the borders are wrong.
- **API gateway:** one front door that sends each request to the right service, and handles shared concerns such as login and rate limits.
- **Services call each other over the network**, so every call can be slow, fail, or succeed without you hearing about it. Each one needs a **timeout** and a plan for failure.
- **Central logging:** every service logs the same request id (chapter 2), so one search shows the whole story.
- **Layers inside a service:** endpoint, service, repository (chapter 3). Keep the database models and the API models separate, so one can change without the other.
- **Settings come from the environment**, not from the code. The same build then runs in test and in production. This is one of the *12-factor app* rules.

## Book vs today

- **`app.mount()` doesn't make microservices.** The book mounts several FastAPI apps in one main app and calls them independent. They have separate docs, but they share one process, one deployment and one crash. That is a **modular monolith**, and it's often the better choice.
- **Start with one well-structured app.** Split when there's a reason: different teams, different load, or a different release rhythm. Splitting early gives you all the network problems and none of the benefits.
- **Settings** now live in their own package: `from pydantic_settings import BaseSettings, SettingsConfigDict`.
- **One shared HTTP client with a timeout.** The book opens a new client for each call, and sets no timeout.
- **A log line must tell the truth.** The book's logging middleware writes "successfully accessed" in a `finally` block, so it says so after failures too.
- Loguru is still maintained, but the standard `logging` module works fine with FastAPI.

## Try it

Draw the bank as boxes: accounts, transfers, cards, notifications, reports. Then follow one transfer through them. How many network calls is it, and what does the customer see if the third one fails? Would you still split it that way?
