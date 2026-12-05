# Clean Code in Python

Interactive lessons for the **Clean Code** page of the [tracker](../../tracker/README.md). They follow *Clean Code: A Handbook of Agile Software Craftsmanship* by Robert C. Martin (the PDF is in `docs/books/`), one chapter at a time.

The book's examples are in **Java**. Here every idea is shown with **Python** examples, and translated into Python's own idioms where they differ: PEP 8 names, type hints instead of type codes, `@dataclass` for argument objects and DTOs, `Enum`, exceptions and context managers, `typing.Protocol` for interfaces, and pytest for tests. The prose and the code are written for these lessons. Read the book for the full arguments.

## Three kinds of practice

| Kind | What you do | When it counts as solved |
|---|---|---|
| **Quick check** | Read a short example and spot the smell | The right answer |
| **Refactor** | The code works and its tests pass, but it smells. Clean it up | All tests still pass **and** all checks pass |
| **Write to spec** | Write a function or class from a description | All tests pass **and** all checks pass |

The *checks* are simple automatic smell detectors (function length, number of arguments, flag arguments, short names, nesting, comments, magic numbers, type-coded names…). They're a guide, not a judge. The real question is always *would a colleague understand this at a glance?*

Your code runs in a separate Python process on your computer, with a 3-second time limit. Nothing you type can break the app or your progress.

## How to study a chapter

1. Read the chapter in the book (or at least its headings), then open the lesson here.
2. For each exercise: read the tests first (they're the spec), plan in plain words, then refactor in small steps, pressing **Run tests** often.
3. Use **Hint** one at a time. **Show solution** unlocks after your first run. Compare it with yours: there is more than one clean answer.
4. A week later, press **Reset to starter** and redo the exercise without hints.
5. Apply one idea to your own code (each lesson ends with a suggestion).

## Roadmap

| Chapter | Lesson | Status |
|---|---|---|
| 1. Clean Code | `cc-01-clean-code.md` | Outline |
| 2. Meaningful Names | `cc-02-meaningful-names.md` | **Interactive**: 4 quizzes, 4 exercises |
| 3. Functions | `cc-03-functions.md` | **Interactive**: 3 quizzes, 4 exercises |
| 4. Comments | `cc-04-comments.md` | **Interactive**: 2 quizzes, 3 exercises |
| 5. Formatting | `cc-05-formatting.md` | Outline |
| 6. Objects and Data Structures | `cc-06-objects-and-data-structures.md` | Outline |
| 7. Error Handling | `cc-07-error-handling.md` | Outline |
| 8. Boundaries | `cc-08-boundaries.md` | Outline |
| 9. Unit Tests | `cc-09-unit-tests.md` | Outline |
| 10. Classes | `cc-10-classes.md` | Outline |
| 11. Systems | `cc-11-systems.md` | Outline |
| 12. Emergence | `cc-12-emergence.md` | Outline |
| 13. Concurrency | `cc-13-concurrency.md` | Outline |
| 14–16. Case studies (Java) | folded into ch. 17 | Outline |
| 17. Smells and Heuristics | `cc-17-smells-and-heuristics.md` | Outline |

**Outline** lessons have the key ideas and their Python versions, but no exercises yet. To turn one into an interactive lesson, add `quiz` and `py-exercise` blocks and remove `draft: true` from the front matter. The format is in the [lessons README](../README.md).
