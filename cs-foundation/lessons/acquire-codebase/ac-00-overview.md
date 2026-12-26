---
title: Overview
section: acquire-codebase
chapter: 0
minutes: 10
summary: What it means to have control of a program, and the seven steps that get you there.
---

Someone hands you a program they wrote. It works, mostly. From today, you're the one people call when it breaks.

**You have control when you can do four things without calling the author:**

1. **Run it** from a clean setup
2. **Explain it**: what it does, and how data moves through it
3. **Change it** without breaking something else
4. **Recover it** when it does break

Reading every line is not on the list. You read the parts you need, when a step sends you there.

## The seven steps

```diagram
title: Each step produces something the next one needs
digraph {
  rankdir=LR; ranksep=0.3;
  use [label="1 Use\nit runs for me"];
  ask [label="2 Question\nwhat I don't know"];
  map [label="3 Map\nthe parts"];
  trace [label="4 Trace\none real path"];
  protect [label="5 Protect\ntests"];
  change [label="6 Change\none small fix"];
  recover [label="7 Recover\nfind and undo"];
  use -> ask -> map -> trace -> protect -> change -> recover;
}
```

| Step | The question it answers | You finish with |
|---|---|---|
| 1 Use | Does it run, and what is it for? | Setup steps you wrote and tested yourself |
| 2 Question | What don't I know yet? | 10 questions, each answered or marked *unknown* |
| 3 Map | What are the parts? | A one-page drawing |
| 4 Trace | How does data really move? | One path, with the data at each stop |
| 5 Protect | How will I know I broke it? | Tests that fail when they should |
| 6 Change | Can I change it safely? | One small, reviewed fix |
| 7 Recover | Can I get it back when it breaks? | A bug found, tested and undone |

The order matters most at two points. **Trace before you test**, because you can't protect behaviour you haven't seen. **Test before you change**, because otherwise you won't know what you broke.

## The example

Every step is shown on [csvs-to-sqlite](https://github.com/simonw/csvs-to-sqlite), a small Python command-line tool by Simon Willison. It loads CSV files into a SQLite database. It's a good one to learn on: a stranger wrote it, it's about 800 lines, and it's close to data work.

All of it uses version 1.3.1, commit `33b79ed`, so the line numbers match what you'll see. **The commands were really run and the output is real**, with folder paths shortened and long output trimmed. The bugs in steps 4 to 6 are in the real tool. The bug in step 7 was planted for practice.

## The one file you keep

From the first minute, keep a `HANDOVER.md`. Each step adds a section, and by step 7 it's the document you wish the author had given you. A blank one is in the **Cheat sheet**.

Three rules make it useful:

- **Write problems down when they happen.** After a week, the confusing parts look normal to you.
- **Separate what you know from what you guess.** Mark guesses with `?` until you've checked them.
- **Say how you know.** "It loads everything into memory (`cli.py:193-223`)" can be checked. "It's slow" can't.

## How to use this page

- **First time:** go through the steps in order and do each one on the example yourself. Plan 1-2 hours per step.
- **Next time, on your own codebase:** read only **Goal** and **On any codebase** in each step, with the Cheat sheet open.

```quiz
You inherit a 40,000-line application on Monday. What is the best first move?
- [ ] Read the code from the first file to the last
- [ ] Ask an AI tool to explain the whole repository
- [x] Get it running, use it, and write down every problem you hit
- [ ] Clean up the ugliest file, to learn by doing
> Using it tells you what the code is *for*, and that makes the code much easier to read later. An AI summary is useful from step 3 on, once you know enough to notice when it's wrong.
```
