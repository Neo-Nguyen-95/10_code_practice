---
title: Boundaries
section: clean-code
chapter: 8
minutes: 15
draft: true
summary: Keep third-party code at the edges. Wrap it, learn it with tests, and design against interfaces that don't exist yet.
---

## Key ideas

- **Third-party interfaces are built to be broad**, and your needs are narrow. Passing a generic structure (a raw dict, a library's session object) all over your code means that when it changes, everything changes.
- **Wrap the boundary:** hide the library behind a small class of your own that offers only what your app needs (`Sensors.get(sensor_id)`, not a raw dict with any key and any value).
- **Learning tests:** when you learn a new library, write small tests that call it the way you plan to. They cost nothing extra (you had to learn it anyway). When the library's next version comes out, run them to see what changed.
- **Code that doesn't exist yet:** when another team's API isn't ready, define the interface **you wish** you had, code against it, and write an *adapter* later. A fake implementation makes testing easy too.
- **Clean boundaries:** few places in the code should know about the third-party details. Depend on something you control.

## In Python

- Wrap libraries in a module of your own (`myapp/storage.py` around `boto3`), so the rest of the code imports `storage`, not `boto3`.
- **`typing.Protocol`** describes the interface you wish you had. Any class with matching methods fits, so a fake for tests is just a small class.
- Write learning tests with `pytest` in a `tests/learning/` folder, for example *what does `requests` do on a 500 response?*
- Pin versions (`uv lock`) and re-run the learning tests when you upgrade.

## Try it

Pick one library you use directly in many files. How many files would change if you swapped it? Sketch the wrapper's three or four methods.
