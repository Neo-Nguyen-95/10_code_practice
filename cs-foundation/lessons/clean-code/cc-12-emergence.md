---
title: Emergence
section: clean-code
chapter: 12
minutes: 10
draft: true
summary: Kent Beck's four rules of simple design, in priority order. Good design emerges from following them.
---

## Key ideas

A design is "simple" if it follows these rules, **in order of priority**:

1. **Runs all the tests.** A system that can't be verified shouldn't be deployed. Making code testable also pushes it toward small, single-purpose classes and loose coupling.
2. **Contains no duplication.** Duplication is extra work, extra risk and extra complexity. That includes duplicated *ideas*, not just duplicated lines. The *Template Method* pattern is one tool for removing higher-level duplication.
3. **Expresses the intent of the programmer.** Good names, small functions and classes, standard pattern names, and well-written tests as documentation. Most of the cost of software is maintenance, so make the next reader's job easy.
4. **Minimises the number of classes and functions.** Don't take rules 2 and 3 too far: no class per tiny concept, and no interface for everything "just in case".

Tests make the rest possible: with them, you can **refactor** at every step without fear of breaking things.

## In Python

- Rule 1: `pytest` on every change, and CI on every push.
- Rule 2: helper functions, base classes and comprehensions. But don't merge code that only *looks* alike and changes for different reasons.
- Rule 3: type hints, docstrings for public APIs, and test names that read as specifications.
- Rule 4: YAGNI ("you aren't gonna need it"). A function beats a class with one method, and a module beats a class with only static methods.

## Try it

Look at your last pull request. Which of the four rules did it follow? Which one did it break?
