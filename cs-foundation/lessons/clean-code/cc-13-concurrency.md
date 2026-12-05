---
title: Concurrency
section: clean-code
chapter: 13
minutes: 20
draft: true
summary: Concurrency is hard. Keep concurrent code separate, limit shared data, know the execution models, and test with many configurations.
---

## Key ideas

- **Why concurrency:** it separates *what* gets done from *when*, which can improve throughput and structure. But it adds overhead and complexity, and its bugs are hard to reproduce.
- **Myths:** concurrency doesn't always improve performance, and it *does* change the design.
- **Defence principles:**
  - **SRP:** keep concurrency code separate from other code.
  - **Limit the scope of shared data:** protect it, and share as little as possible.
  - **Use copies of data** instead of sharing.
  - **Threads should be as independent as possible.**
- **Know your library:** use thread-safe collections and executor frameworks. Don't hand-roll threads.
- **Execution models:** producer–consumer, readers–writers, dining philosophers. Know them, and recognise them in your problem.
- **Keep synchronised sections small**, and beware of dependencies between synchronised methods.
- **Shutting down gracefully is hard.** Plan for it early.
- **Testing threaded code:** treat rare failures as real threading bugs, get the non-threaded code working first, make the threading configurable, and run it with more threads than processors on different platforms.

## In Python

- **The GIL:** CPython threads don't run Python bytecode in parallel (unless you use the free-threaded build). Threads help **I/O-bound** work. **CPU-bound** work needs processes (`multiprocessing`, `ProcessPoolExecutor`).
- Prefer `concurrent.futures` (`ThreadPoolExecutor`, `ProcessPoolExecutor`) over raw `threading.Thread`.
- `queue.Queue` is the thread-safe producer–consumer channel. `threading.Lock` used with `with lock:` keeps the critical section small and always releases it.
- **`asyncio`** offers single-threaded concurrency for lots of I/O. Never block the event loop with `time.sleep` or CPU-heavy work.
- Immutable data (`frozen=True` dataclasses, tuples) is safe to share.

## Try it

Write a script that fetches 20 URLs one by one, then with `ThreadPoolExecutor(max_workers=8)`. Time both. Why can't it help a CPU-bound loop?
