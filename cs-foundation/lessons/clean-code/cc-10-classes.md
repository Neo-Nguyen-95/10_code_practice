---
title: Classes
section: clean-code
chapter: 10
minutes: 20
draft: true
summary: Small classes with one reason to change (SRP), high cohesion, and designs that are open for extension and isolated from change.
---

## Key ideas

- **Organisation:** constants, then fields, then public methods, with each private helper right after the public method that uses it (the stepdown rule again).
- **Classes should be small**, measured in **responsibilities**, not lines. If you can't name a class without "and", "or", "Manager" or "Processor", it does too much.
- **Single Responsibility Principle (SRP):** a class should have **one reason to change**. Many small classes, each with a clear name, beat a few big ones, in the same way that labelled drawers beat one junk drawer.
- **Cohesion:** each method should use most of the class's fields. When a group of methods uses only some fields, that group wants to be its own class. Splitting long functions often reveals these classes.
- **Organise for change:** adding a feature should mean adding a class, not editing a big one. That's the **Open–Closed Principle**: open for extension, closed for modification.
- **Isolate from change:** depend on abstractions, not concrete details (the **Dependency Inversion Principle**). A `Portfolio` that takes a `StockExchange` interface can be tested with a fake exchange.

## In Python

- A module is a perfectly good unit of organisation too. Not everything needs a class. Small functions plus a `@dataclass` are often enough.
- Name private helpers `_helper`. Use `@property` for computed values.
- Express abstractions with **`typing.Protocol`** or `abc.ABC`, and pass dependencies in through `__init__` (dependency injection) rather than creating them inside.

```python
class StockExchange(Protocol):
    def current_price(self, symbol: str) -> float: ...

class Portfolio:
    def __init__(self, exchange: StockExchange) -> None:
        self._exchange = exchange
```

## Try it

Pick your biggest class. List its reasons to change. Does any group of methods use only a subset of the fields?
