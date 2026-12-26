---
title: Question it: find out what the code doesn't say
section: acquire-codebase
chapter: 2
step_name: Question
minutes: 60
summary: Write 10 questions for the author, then answer them from history, issues and docs, or mark them unknown.
---

## Goal

**Turn "I don't understand this" into a list of specific questions, and answer as many as you can with evidence.**

*Done when:* you have 10 questions, and each one has an answer with its source or is marked *unknown*.

## Why this step

Code tells you **what** happens. It rarely tells you **why**. If you miss the why, you'll "fix" something that was there for a reason.

The author's time also runs out first. Asking "how does it work?" wastes it. Asking "why does line 278 open a second database?" gets a real answer in a minute.

## Watch it done

### 1. Write the questions before looking for answers

I filled five groups, two questions each, from the README, step 1 and a quick skim of the files:

| Group | What it covers |
|---|---|
| **Purpose** | Who uses it? What matters most to them? |
| **Failure** | What breaks? What happens then? |
| **Strange things** | What looks odd but might be on purpose? |
| **Limits** | How big, how fast, what isn't supported? |
| **Operation** | How is it released? Who has access? |

### 2. Know where answers live

```diagram
title: Where to look, from quickest to slowest
digraph {
  rankdir=LR; ranksep=0.35;
  q [label="A question", fillcolor="#fde3cf", color="#c0703a"];
  docs [label="README, changelog\ncode comments"];
  try_ [label="Try it\nand see"];
  issues [label="Issues and\npull requests"];
  git [label="Commit history\ngit log, git blame"];
  author [label="The author\n(ask once, in a batch)"];
  unknown [label="Mark it unknown", fillcolor="#eceff4", color="#8a93a3"];
  q -> docs -> try_ -> issues -> git -> author -> unknown;
}
```

Four Git commands do most of the work:

```bash
git log --oneline -20                          # what happened recently
git log -S'latin-1' -- csvs_to_sqlite          # which commits added or removed this text
git blame -L 202,205 csvs_to_sqlite/cli.py     # who last changed these lines, and when
git show 2347d6a                               # the full commit, with its message
```

### 3. Follow one question all the way

**"Why does the loop change `shape` while it's still using it?"** (`cli.py:202-205`)

```python
if filename_column:
    df[filename_column] = name
    if shape:
        shape += ",{}".format(filename_column)
```

It looked odd, because `shape` is one of the user's options and this loop runs once per file. The history shows two commits from the same evening:

| Commit | Time (UTC) | Message | What it did |
|---|---|---|---|
| `2347d6a` | 26 Dec 2017, 21:44 | `--filename-column` is now compatible with `--shape` | Started adding the new column to `shape` |
| `2c119b3` | 26 Dec 2017, 21:51 | Use usecols when loading CSV if shape specified | Started using `shape` to choose which columns to read |

Each commit makes sense alone. Together, the first file adds a column to `shape`, and the second file is then asked for a column it never had. The first commit came with a test, **but the test uses only one file**.

So the answer isn't "it's on purpose". It's "probably a bug, and here's how it got in". I marked it to check in step 4.

### 4. Answer all ten

| # | Question | Answer | Source |
|---|---|---|---|
| 1 | Should people still use this? | For most cases the author suggests `sqlite-utils` | README |
| 2 | Is a version 2 coming? | It was planned in 2020, to stop using pandas. **Unknown** if that's still the plan | Issue #69, still open |
| 3 | What happens if one file can't be read? | It's skipped with a message, but the exit code is still 0 | Tried it; issue #105 |
| 4 | Is doubling rows on a re-run intended? | Adding to an existing table is what the code does (`cli.py:250-251`). Someone asked for other options | Issue #91, still open |
| 5 | Why open a second database in memory? | To let pandas write the `CREATE TABLE` text, then edit it | Comment at `utils.py:274-277` |
| 6 | Why change `shape` in the loop? | Two changes that clash. Probably a bug | `2347d6a`, `2c119b3` |
| 7 | Can it load a file bigger than memory? | No. Files are read whole, and all of them are kept until writing starts | Issues #16, #21, #47; `cli.py:193-223` |
| 8 | Why try `latin-1` when `utf8` fails? | **Unknown.** It has been there since the first commit, with no reason given | `git log -S` finds only `f1dfe68` |
| 9 | How is it released? | Creating a GitHub release runs the tests, then publishes to PyPI | `.github/workflows/publish.yml` |
| 10 | Who can publish a release? | **Unknown.** The repository can't tell me | Ask the author |

**Three unknowns is a good result.** They're now three precise questions for the author, not a vague worry.

## What I wrote down

```markdown
## Questions
Known: 1, 3, 4, 5, 7, 9 (see table)
Probably: 6 -> bug, check in step 4

### For the author
- Is version 2 (#69) still planned?
- Was latin-1 chosen for a specific source of files?
- Who can publish to PyPI, and how do I get access?

## Known limits
- Everything is held in memory. Big files can kill the process (#47).
- A file that fails to load does not make the command fail (#105).
```

## On any codebase

1. Write 10 questions across the five groups **before** searching.
2. Search in order: docs, try it, issues, history, author.
3. Give every answer a source. No source means it's still a guess.
4. Send the author one short list, not ten messages.

If the author is available, these questions get the most out of one meeting:

- Which part are you afraid to touch, and why?
- What do you do by hand that isn't written down?
- What looks strange but is that way for a reason?
- Tell me about the last time it broke. How did you notice?
- What would you fix first if you had a week?

| If it's a… | Also ask |
|---|---|
| **Web app** | Where are the passwords and keys kept? Who gets the alerts? Which outside services do we pay for? |
| **Data pipeline** | Who uses each output table? What's the definition behind each key metric? How do we reload a past day? |
| **Dashboard or report** | Which decisions depend on it? Which numbers have been questioned before? |

## Using AI here

**Yourself first:** write the 10 questions. Choosing what to ask is the skill.

**Then ask:**

> Here are the commits that touched this function (`git log -p` output). For each one, say what problem it was solving. Quote the line or message you used. If the reason isn't stated, say "not stated". Don't guess.

That last part matters. AI will happily invent a sensible reason for any line of code, and a made-up "why" is worse than *unknown*.

## Your turn

```quiz
You find `time.sleep(2)` before an API call, with no comment. What should you do first?
- [ ] Delete it, because sleeping is bad practice
- [ ] Leave it forever, because someone must have had a reason
- [x] Find the commit that added it with `git log -S'time.sleep(2)'`, and read its message and issue
- [ ] Ask AI why it's there and write down the answer
> The commit often gives the reason, such as an API limit that rejects fast calls. If it doesn't, ask the author. If nobody knows, mark it *unknown* and test before removing it.
```

```challenge
title: Step 2 on csvs-to-sqlite
- [ ] Cover the table above and write your own 10 questions, two per group
- [ ] Use `git log -S` to find when `--just-strings` was added, and read that commit
- [ ] Find one open issue that affects something you saw in step 1
- [ ] Give every answer a source, and mark the rest *unknown*
- [ ] Write the unknowns as one short, polite message to the author (don't send it)
> Compare with the table. Questions I didn't think of are the most valuable ones on your list.
```
