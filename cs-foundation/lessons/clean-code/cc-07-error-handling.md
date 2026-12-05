---
title: Error handling
section: clean-code
chapter: 7
minutes: 20
draft: true
summary: Use exceptions with context, define them for the caller's needs, write the try first, and don't return or pass None.
---

## Key ideas

- **Use exceptions rather than return codes.** They keep the happy path clean, and error handling stays out of the way (see chapter 3).
- **Write the `try/except/finally` first** when code might fail. It defines what the caller can count on, like a transaction. Then write tests that force the exceptions, and fill in the logic.
- **Unchecked exceptions:** Java's checked exceptions force every layer to declare them, which breaks encapsulation. Python exceptions are all unchecked, so this one is free.
- **Provide context:** the message should say what failed and why. `ValueError("not a duration: '1x'")`, not `ValueError("bad input")`.
- **Define exception classes for the caller's needs.** Wrap a third-party API's many exceptions in **one** of your own, so callers handle a single type.
- **Define the normal flow:** if a "special case" is normal (for example, no expenses filed → use the per-diem), use a *Special Case object* instead of an exception the caller must catch.
- **Don't return `None`** for "nothing": every caller then needs an `if x is None` check, and one forgotten check crashes far from the cause. Return an empty list, a special-case object, or raise.
- **Don't pass `None`** as an argument unless the API says it's allowed.

## In Python

- Build an exception hierarchy: `class PaymentError(Exception)`, then `class CardDeclined(PaymentError)`. Callers can catch the whole family or one case.
- **Chain** wrapped exceptions so the original isn't lost: `raise PaymentError("charge failed") from err`.
- **Context managers** (`with open(...)`, `with lock:`) are Python's `finally`: cleanup always runs.
- Catch **specific** exceptions. A bare `except:` or `except Exception: pass` hides bugs.
- Type hints make `None` visible: `-> User | None` forces callers (and `mypy`) to handle it. Prefer `-> list[User]` returning `[]`.
- "Easier to ask forgiveness than permission" (EAFP) is idiomatic: `try: value = cache[key] except KeyError: ...`.

## Try it

Search your code for `return None` and `except Exception`. For each one, would an empty value, a special-case object, or a narrower exception be clearer?
