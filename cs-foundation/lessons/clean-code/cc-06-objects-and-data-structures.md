---
title: Objects and data structures
section: clean-code
chapter: 6
minutes: 20
draft: true
summary: Objects hide data and expose behaviour, data structures expose data and have no behaviour. Choose on purpose, and respect the Law of Demeter.
---

## Key ideas

- **Data abstraction:** don't just add getters and setters for every field. Expose an abstract interface that lets callers work with the *essence* of the data (`fuel_percent_remaining()`) without knowing how it's stored (`gallons`, `capacity`).
- **Data/object anti-symmetry:**
  - *Objects* hide their data and expose functions. Adding a new **type** is easy (a new class), but adding a new **function** means changing every class.
  - *Data structures* expose data and have no meaningful functions. Adding a new **function** is easy, but adding a new **type** means changing every function.
  - Neither is always better. Choose based on what you expect to change.
- **The Law of Demeter:** a method should only talk to its friends: its own object, its arguments, objects it creates, and its own fields. Not to strangers it reaches *through* them.
- **Train wrecks:** `ctx.get_options().get_scratch_dir().get_absolute_path()` couples you to the whole chain. Ask the object to *do* the thing instead: `ctx.create_scratch_file_stream(name)`.
- **Hybrids** (half object, half data structure, with public fields *and* behaviour) get the worst of both. Avoid them.
- **Data transfer objects (DTOs):** plain classes with fields and nothing else, used at boundaries (databases, APIs, messages).

## In Python

- A **DTO is a `@dataclass`** (or a `NamedTuple` / `TypedDict`): honest, typed data with no logic. `@dataclass(frozen=True)` makes it immutable.
- An **object** keeps its state "private" by convention (`_balance`) and exposes behaviour: `account.withdraw(10)`, not `account._balance -= 10`.
- **Use `@property`** to replace an attribute with computed behaviour without changing the callers. That's Python's version of data abstraction.
- The Law of Demeter applies to dicts too: `config["db"]["primary"]["host"]` everywhere couples every caller to the shape of `config`.

## Try it

Find a chain of three or more dots or `[...]` in your code. Can the first object answer the question itself?
