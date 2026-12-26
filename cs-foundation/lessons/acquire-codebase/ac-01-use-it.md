---
title: Use it: get it running and see what it does
section: acquire-codebase
chapter: 1
step_name: Use
minutes: 60
summary: Install the program from nothing, use it like its users do, and log every problem.
---

## Goal

**Run the program on your own machine and use it for its real purpose.**

*Done when:* you can write the setup steps from scratch, and they work in an empty folder.

## Why this step

If you can't run it, everything later is guesswork: you can't check a map, a test or a fix. Setup is also where undocumented knowledge hides. Whatever the author did once and forgot, you're about to discover.

Read **only the README** for now. If you open the code first, you'll study details before you know which ones matter.

## Watch it done

### 1. Read the README and say what it's for

> Loads CSV files into a SQLite database: one table per file. It can also move repeated text into lookup tables, and add full-text search.

There's also a warning near the top: the tool is **"infrequently maintained"**, and the author suggests `sqlite-utils` for most cases. That's worth knowing on day one, and it goes in the notes.

### 2. Get the code and pin a version

```bash
git clone https://github.com/simonw/csvs-to-sqlite
cd csvs-to-sqlite
git switch -c learning 33b79ed
```

The last line makes my own branch from one exact commit, so nothing changes under me while I learn.

### 3. Install it in its own environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
```

`-e` means *editable*: when I change the code, the installed command changes too. `[test]` adds the test tools. The README only explains installing the published version, so I found this line in `.github/workflows/test.yml`.

**The CI file is often the best setup guide in a repository.** A machine follows it on every push, so it has to work.

### 4. Check that it's healthy before touching anything

```text
$ python -m pytest -q
25 passed, 25 warnings in 9.02s
```

This is my **baseline**. If a test fails later, I'll know it wasn't already failing.

### 5. Use it with data small enough to check by eye

```bash
mkdir ../play && cd ../play
printf 'name,city,amount\nAn,Hanoi,10\nBinh,Hue,20\nChi,Hanoi,30\n' > jan.csv
```

```text
$ csvs-to-sqlite jan.csv first.db
Loaded 1 dataframes
Created first.db from 1 CSV file

$ sqlite3 first.db '.schema' 'select * from jan'
CREATE TABLE IF NOT EXISTS "jan" (
"name" TEXT,
  "city" TEXT,
  "amount" INTEGER
);
An|Hanoi|10
Binh|Hue|20
Chi|Hanoi|30
```

Three rows in, three rows out. It also worked out by itself that `amount` is a number.

### 6. Do what a real user would do next

Users run things twice, and they mistype:

```text
$ csvs-to-sqlite jan.csv first.db          # the same command again
Added 1 CSV file to first.db
$ sqlite3 first.db 'select count(*) from jan'
6

$ csvs-to-sqlite nope.csv x.db             # a file that doesn't exist
Error: Invalid value for 'PATHS...': Path 'nope.csv' does not exist.
```

A missing file gives a clear error. But running the same command twice **doubled the rows without a warning**. If a daily job retried after a failure, the totals would be wrong. That's the most important thing I learned today, and I haven't opened the code yet.

## What I wrote down

```markdown
# HANDOVER: csvs-to-sqlite (v1.3.1, commit 33b79ed)

## What it is
Loads CSV files into a SQLite database, one table per file.
Users: people who want to query or publish CSV data.
Status: infrequently maintained. Author suggests sqlite-utils instead.

## Setup (tested in an empty folder, Python 3.13)
1. git clone https://github.com/simonw/csvs-to-sqlite && cd csvs-to-sqlite
2. python3 -m venv .venv && source .venv/bin/activate
3. pip install -e '.[test]'
4. python -m pytest -q          -> 25 passed

## Problem log
- README has no developer setup. Found it in .github/workflows/test.yml.
- Running the same import twice doubles the rows. No warning.
  --replace-tables gives 3 rows again.
- 25 warnings in the tests. The ones I looked at are about a
  deprecated test helper. Not urgent.
```

Then I opened a **new empty folder** and followed my own steps. They worked. Until you've done that, they're notes, not instructions.

## On any codebase

1. Read the README and write one sentence: *it does X for Y*.
2. Find the real setup steps: README, then CI files, `Dockerfile`, `Makefile`, `package.json`.
3. Pin a commit and install in isolation.
4. Run the existing tests and record the result, **even if some fail**.
5. Use it for its main purpose with tiny data.
6. Run it twice, give it something wrong, and stop it halfway.
7. Repeat your setup steps in an empty folder.

| If it's a… | Also do this |
|---|---|
| **Web app** | Find out which database and services it needs. Create a user and complete the main task. **Never point your local copy at the production database** |
| **Data pipeline** | Run one small date, into a test schema. Find out who reads the output and by when. Ask what happens on a re-run |
| **Dashboard or report** | Pick one number and reproduce it with your own query |

## Using AI here

**Yourself first:** the README and the first run. You need your own first impression.

**Then ask:**

> Here is the full error from step 3 of my setup, plus my OS and Python version. Give me the likely causes in order, and one command to confirm each. Don't suggest a fix until we know the cause.

Never paste passwords, keys or customer data into a prompt. For company code, check that you're allowed to share it at all.

## Your turn

```quiz
The README's install steps fail, but the project's automated tests pass on GitHub every week. Where do you look first?
- [ ] An older version of the README
- [x] The CI workflow file, because a machine follows those steps successfully on every run
- [ ] The source code, to see which packages are imported
- [ ] A new environment with every package upgraded
> Documentation can go out of date without anyone noticing. A CI file can't: if it stops working, the build turns red.
```

```challenge
title: Step 1 on csvs-to-sqlite
- [ ] Fork the repository on GitHub, then clone your fork (`git clone https://github.com/<you>/csvs-to-sqlite`)
- [ ] Create `HANDOVER.md` and write what the tool is for in one sentence
- [ ] Install it in a virtual environment and record the test result
- [ ] Load a small CSV of your own, and check the result with `sqlite3`
- [ ] Try two things a careless user would do, and log what happens
- [ ] Follow your own setup steps in an empty folder
> If your steps failed the second time, that's the exercise working: you found something you did without noticing.
```
