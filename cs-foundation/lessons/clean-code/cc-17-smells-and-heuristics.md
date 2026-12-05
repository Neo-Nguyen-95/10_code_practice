---
title: Smells and heuristics
section: clean-code
chapter: 17
minutes: 30
draft: true
summary: The book's checklist of code smells, grouped, with the Python version of each, plus the refactoring lessons of chapters 14–16.
---

## Chapters 14–16: refactoring in practice

Chapters 14 to 16 are long case studies in Java. They refactor a command-line argument parser, the JUnit comparison code, and a date class, one small step at a time with tests always green. The lessons that apply to Python too:

- **Make it work, then make it right.** A first draft that works is not finished.
- **Keep the tests passing after every tiny step.** If a step breaks things, undo it and take a smaller step.
- **Incrementalism beats rewrites.** Big "clean up later" changes almost never ship.
- **Leave it better than you found it**, even in good code (the Boy Scout Rule).

The *refactor* exercises in these lessons are small versions of exactly this.

## The checklist (selected), with Python equivalents

**Comments**
- Inappropriate information (history, authors: use git).
- Obsolete, redundant or poorly written comments.
- **Commented-out code.** Delete it.

**Environment**
- The build or the tests take more than one step. Use one command: `uv run pytest`.

**Functions**
- Too many arguments.
- Output arguments.
- Flag arguments.
- **Dead functions.** Delete them (`vulture` can find them).

**General**
- **Duplication** (the most important one).
- Code at the wrong level of abstraction.
- Base classes that depend on their subclasses.
- Dead code, and vertical separation (things defined far from where they're used).
- Inconsistency (one word per concept).
- **Feature envy:** a function that uses another object's data more than its own.
- Selector (flag) arguments.
- Obscured intent: dense one-liners or golf code.
- **Magic numbers.** Use named constants.
- Prefer polymorphism (or a dict of functions) to `if/elif` on types.
- **Encapsulate conditionals:** `if should_retry(response):`, not `if r.status >= 500 and attempts < 3:`.
- Avoid negative conditionals: `if buffer.should_compact()`, not `if not buffer.should_not_compact()`.
- Functions should do one thing. Hidden temporal couplings should be made explicit.
- Keep configurable data at high levels. Avoid transitive navigation (the Law of Demeter).

**Java → Python** (the book's Java-only items, adapted)
- The book suggests wildcard imports to shorten long Java import lists. In Python it's the opposite: avoid `from module import *` (PEP 8), because it hides where names come from.
- Use `Enum` instead of bare constants for a closed set of values.
- Don't inherit constants: import them from a module.

**Names**
- Descriptive, unambiguous names at the right level of abstraction. Use standard names, and long names for long scopes.
- Avoid encodings.
- Names should describe side effects (`get_or_create_user`, not `get_user` that also creates).

**Tests**
- Insufficient tests. Use a coverage tool (`pytest --cov`).
- Don't skip trivial tests. An ignored test is a question to answer.
- Test boundary conditions, exhaustively test near bugs, and keep tests fast.

## Try it

Pick five smells from this list and search your project for each. Fix one per day, using the Boy Scout Rule.
