# Acquire a Codebase

Lessons for the **Acquire a Codebase** page of the [tracker](../../tracker/README.md): how to take over a program someone else wrote, in seven steps, each shown on a real project.

| File | Step |
|---|---|
| `ac-00-overview.md` | Overview |
| `ac-01-use-it.md` | 1 Use |
| `ac-02-question-it.md` | 2 Question |
| `ac-03-map-it.md` | 3 Map |
| `ac-04-trace-it.md` | 4 Trace |
| `ac-05-protect-it.md` | 5 Protect |
| `ac-06-change-it.md` | 6 Change |
| `ac-07-recover-it.md` | 7 Recover |
| `ac-08-cheat-sheet.md` | Cheat sheet, with a blank `HANDOVER.md` |

## Shape of a step

Goal → Why this step → Watch it done → What I wrote down → On any codebase → Using AI here → Your turn.

The page shows the files as a row of steps, sorted by `chapter:`. `step_name:` is the short name in that row. The Overview and the Cheat sheet have none, so they show their title. The format is in the [lessons README](../README.md).

## The example

[csvs-to-sqlite](https://github.com/simonw/csvs-to-sqlite) by Simon Willison (Apache License 2.0), version 1.3.1, commit `33b79ed`. Line numbers refer to that commit. The commands were run on 2026-12-26 with Python 3.13 and pandas 3.1.2. Paths are shortened and long output is trimmed.

- The bugs in steps 4 to 6 are in the real tool. On that date, pull request #111 proposed a fix for the first one and wasn't merged.
- The commits and the bug in step 7 were made for practice. Your commit ids will differ.

If you move the example to a newer version, run every command again: line numbers, output and open issues will have changed.
