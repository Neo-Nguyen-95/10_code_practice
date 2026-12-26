---
title: Protect it: write tests for what it does today
section: acquire-codebase
chapter: 5
step_name: Protect
minutes: 90
summary: Try awkward inputs, record what really happens, and prove your tests can fail.
---

## Goal

**Build a safety net around the behaviour you care about, before you change anything.**

*Done when:* your tests pass, **and** they fail when you break the code on purpose.

## Why this step

You're about to change code you didn't write. Without tests, you find out what you broke when a user tells you.

These tests are a special kind. They don't say what the program *should* do. They record **what it does today**, good or bad. (They're often called *characterisation tests*.) If a change alters that behaviour, you want to know, even if the old behaviour was odd: someone may depend on it.

## Watch it done

### 1. See what's already protected

```bash
python -m pytest -q                  # 25 passed
grep '^def test_' tests/*.py         # the names show what is covered
```

There are tests for most options. I didn't see any for accents, leading zeros, empty files or loading twice.

### 2. Try awkward inputs

I made one tiny file for each idea and ran them all. Nothing here is a test yet. I'm just looking.

| Input | You might expect | What happened |
|---|---|---|
| Completely empty file | An error | Message "No columns to parse from file", but **exit code 0** and an empty database |
| Header but no rows | Empty table | Empty table, every column `TEXT` |
| Missing values | `NULL` | `NULL`. But the **text `NA` also became `NULL`** |
| Two columns called `amount` | An error | Loaded as `amount` and `amount.1` |
| Vietnamese text | Works | Works, in values and in column names |
| Phone `0912345678` | Kept as it is | **Stored as `912345678`** |
| `03/04/2026` with `-d day` | 3 April? 4 March? | `2026-03-04`, so **4 March** |

No crashes at all. The important results are the three where it "worked" and the data was wrong:

- **Phone numbers lost their leading zero.** The same would happen to any id that starts with 0. `--just-strings` keeps them. Declaring `--shape 'phone(TEXT),amount'` does **not**: the zero is already gone by then (issue #62).
- **A date in Vietnamese order was read in American order**, without a warning.
- **`NA` disappeared.** Someone whose name really is "Na" is safe, but the code `NA` isn't.

### 3. Turn the important ones into tests

I chose three: one thing that must keep working, one surprise, and one risk from step 1.

```python
"""What the tool does today, including things I would not have chosen."""
import sqlite3

from click.testing import CliRunner

from csvs_to_sqlite import cli


def run_tool(args):
    return CliRunner().invoke(cli.cli, [str(arg) for arg in args])


def rows(db_path, sql):
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()


def test_vietnamese_text_survives(tmp_path):
    csv = tmp_path / "viet.csv"
    csv.write_text("tên,thành phố\nNguyễn Văn An,Hà Nội\n", encoding="utf-8")
    db = tmp_path / "out.db"

    result = run_tool([csv, db])

    assert result.exit_code == 0
    assert rows(db, 'select "tên", "thành phố" from viet') == [
        ("Nguyễn Văn An", "Hà Nội")
    ]


def test_phone_numbers_lose_their_leading_zero_by_default(tmp_path):
    csv = tmp_path / "phone.csv"
    csv.write_text("phone\n0912345678\n")
    db = tmp_path / "out.db"

    run_tool([csv, db])

    assert rows(db, "select phone from phone") == [(912345678,)]


def test_loading_the_same_file_twice_doubles_the_rows(tmp_path):
    csv = tmp_path / "jan.csv"
    csv.write_text("name,amount\nAn,10\n")
    db = tmp_path / "out.db"

    run_tool([csv, db])
    run_tool([csv, db])

    assert rows(db, "select count(*) from jan") == [(2,)]
```

Look at the names. `test_phone_numbers_lose_their_leading_zero_by_default` says plainly that this is what happens, not what I'd like. The tests go through the real command and check the real database, so they'll survive changes to the code inside.

```text
$ python -m pytest -q
28 passed, 25 warnings in 0.28s
```

### 4. Prove the tests can fail

A test that can't fail protects nothing. So I broke the code on purpose, one line at a time, and restored it after each run:

| I changed | Result |
|---|---|
| `cli.py:251`: `if_exists="append"` to `"replace"` | `test_loading_the_same_file_twice…` **fails**: 1 row, expected 2 |
| `utils.py:28`: try `latin-1` before `utf8` | `test_vietnamese_text_survives` **fails** |

In both cases exactly **one** of the 28 tests failed: mine. The project's own 25 tests didn't notice either change. That's the proof that the new tests add something.

### What went wrong while I did this

After I restored the code, the Vietnamese test **still failed**. `git status` said the code was clean, so how could it be broken?

Python keeps a compiled copy of each file in `__pycache__`. By default, it decides whether that copy is out of date from the file's **modification time and size**. My edit swapped two words, so the size was the same, and a script made and undid it within the same second. Python kept using the broken copy.

```bash
find csvs_to_sqlite -name __pycache__ -exec rm -r {} +     # delete the compiled copies
export PYTHONDONTWRITEBYTECODE=1                           # don't create new ones
```

After that, all 28 passed. The general lesson: **when the result doesn't match the code you're looking at, you may not be running the code you're looking at.** Old caches, old builds and a different environment all look like this.

## What I wrote down

```markdown
## Safety net
Run: python -m pytest -q   -> 28 passed
Mine: tests/test_current_behaviour.py
Checked: each breaks when I break the code it protects

## Data traps (it "works", but the data changes)
- Leading zeros are lost: phone, ids. Use --just-strings
- 03/04/2026 is read as 4 March
- The text NA becomes NULL
- An empty or broken file: exit code still 0

## Not tested yet
- Search (-f) with Vietnamese text
- Files bigger than memory
```

Writing down what is **not** protected is just as useful.

## On any codebase

1. Run the existing tests and read their names.
2. List the behaviour that would hurt most if it changed.
3. Try awkward inputs by hand first: empty, missing, duplicate, very long, accents, twice.
4. Write 3-5 tests through the **outside** of the program (command, API, final table).
5. Break the code and watch each test fail. Restore, then check `git status`.
6. Commit the tests on their own, before any change.

| If it's a… | Protect first | How |
|---|---|---|
| **Web app** | Login, saving, paying, permissions | Requests to the running app, with a test database |
| **Data pipeline** | Row counts, unique keys, totals | Checks after each run: *no duplicate ids*, *total equals the source* |
| **Report** | The 3-5 numbers people act on | Compare with a saved, agreed result |
| **Anything with no tests** | The one path you traced in step 4 | Save today's output, and compare after each change |

## Using AI here

**Yourself first:** decide which behaviour matters. That depends on your users, and AI doesn't know them.

**Then ask:**

> Suggest 15 awkward inputs for this function, as a table: input, why it's risky, what you think happens. Don't write tests yet.

Run them, and compare with its predictions. When you let it write tests, **always do the "break it" check**. AI-written tests often pass whatever the code does.

## Your turn

```quiz
You find that the tool drops leading zeros from phone numbers. You haven't decided whether to change it. What should your test say?
- [ ] That the zero is kept, so the test fails until someone fixes it
- [x] That the zero is lost, with a name that makes it obvious
- [ ] Nothing, because it's a bug and bugs shouldn't be tested
- [ ] Nothing, until the author confirms it
> The net records today's behaviour. If you later fix it, this test fails and you update it on purpose. A test that's always red teaches people to ignore red.
```

```quiz
All your new tests pass on the first try. What do you do next?
- [ ] Commit them, because green means finished
- [ ] Write more tests until one fails
- [x] Break the code each test is about, and check that it goes red
- [ ] Ask AI to review the test names
> A test can pass because it checks nothing useful. Seeing it fail for the right reason is the only proof that it's connected to the behaviour.
```

```challenge
title: Step 5 on csvs-to-sqlite
- [ ] Try four awkward files of your own and record *expected* and *actual*
- [ ] Add `tests/test_current_behaviour.py` with at least two tests, one for something you didn't like
- [ ] Break the code for each test and see it fail
- [ ] Restore, check `git status`, and commit only the tests
- [ ] Add a *Data traps* section to `HANDOVER.md`
> Good ones to try: a column name with a space, a number like `1,000`, a file saved from Excel, a value with a line break inside quotes.
```
