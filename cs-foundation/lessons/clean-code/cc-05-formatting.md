---
title: Formatting
section: clean-code
chapter: 5
minutes: 15
draft: true
summary: Formatting is communication. Vertical layout like a newspaper, related code close together, and one team style enforced by a tool.
---

## Key ideas

- **Formatting is communication**, and communication is a professional developer's first job. Style and readability outlive the original code.
- **The newspaper metaphor:** a file reads top-down, with the headline first (the module's name and its public functions), then more and more detail lower down.
- **Vertical openness:** a blank line separates concepts (between functions, between groups of imports).
- **Vertical density:** lines that belong together stay together. Don't scatter them with blank lines or noise comments.
- **Vertical distance:** declare variables close to where they're used. A caller sits *above* the function it calls (the stepdown rule from chapter 3), and related functions sit near each other.
- **Horizontal formatting:** short lines. Use spaces to show precedence (`b*b - 4*a*c`), and don't align assignments in columns: it highlights the wrong thing.
- **Team rules beat personal taste.** A codebase should look like it was written by one person.

## In Python

- **Indentation is syntax in Python**, so part of this chapter is enforced for you.
- **Use a formatter and stop arguing:** `ruff format` (or `black`) with the default settings, run on save or in CI. Configure it once in `pyproject.toml`.
- PEP 8's layout rules: 2 blank lines between top-level definitions, 1 between methods, and imports grouped *standard library → third-party → local*.
- Line length: the common default is 88 (black/ruff). Short lines are easier to read side by side in a diff.

## Try it

Run `uv run --with ruff ruff format --diff your_file.py` on one of your files. Read the diff: which changes make it easier to read?
