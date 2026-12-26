---
title: Change it: make one small, safe improvement
section: acquire-codebase
chapter: 6
step_name: Change
minutes: 75
summary: Fix a real bug with a failing test, a small diff and an honest review.
---

## Goal

**Take one small change all the way from problem to merged, and be able to defend every line.**

*Done when:* it's merged into your own branch, all tests pass, and you can explain each changed line.

## Why this step

Until you change something, you only *think* you understand the program. A small change tests everything at once: your setup, your map, your tests and your Git habits.

It's small on purpose. You're practising the **route**, so that a big change later travels a road you know.

## Watch it done

### 1. Choose the change

I had several candidates in my notes:

| Candidate | Useful? | Small? | Clear right answer? |
|---|---|---|---|
| **Files skipped with `--shape` and `--filename-column`** | Yes, data goes missing | Yes, one loop | Yes, every file should load |
| Exit code 0 when a file fails | Yes | Yes | Not quite: what if 1 of 10 files fails? |
| Leading zeros lost | Yes | Unsure | No, people may rely on it |
| Files bigger than memory | Yes | No, a redesign | Yes |

The first one wins. A good first change has a **clear right answer**, so that you learn the route and don't get stuck debating.

### 2. Write the failing test first

On a new branch, so that `learning` stays clean:

```bash
git switch -c fix-shape-leak
```

```python
def test_filename_column_with_shape_and_two_files():
    runner = CliRunner()
    with runner.isolated_filesystem():
        open("jan.csv", "w").write("name,amount\nAn,10\n")
        open("feb.csv", "w").write("name,amount\nDung,40\n")
        result = runner.invoke(
            cli.cli,
            [
                "jan.csv",
                "feb.csv",
                "test.db",
                "--shape",
                "name,amount",
                "--filename-column",
                "source",
            ],
        )
        assert result.exit_code == 0
        conn = sqlite3.connect("test.db")
        assert [("An", 10, "jan")] == conn.execute("select * from jan").fetchall()
        assert [("Dung", 40, "feb")] == conn.execute("select * from feb").fetchall()
```

I put it next to the existing one-file test and copied that file's style, not mine.

```text
E           sqlite3.OperationalError: no such table: feb
1 failed, 28 passed
```

**Read the failure.** It fails because `feb` is missing, which is exactly the bug. A test that fails because of a typo proves nothing.

### 3. Make the smallest fix

The cause, from step 4: `shape` is the user's option, but the loop adds columns to it and carries them over to the next file.

```diagram
title: Why the second file failed, and what the fix changes
digraph {
  rankdir=TB; nodesep=0.4; ranksep=0.35;
  subgraph cluster_before {
    label="Before: one shared shape"; style="rounded,dashed";
    b1 [label="jan.csv\nreads: name, amount"];
    b2 [label="shape is now\nname, amount, src"];
    b3 [label="feb.csv\nreads: name, amount, src\nno src column: skipped", fillcolor="#fde3cf", color="#c0703a"];
    b1 -> b2 -> b3;
  }
  subgraph cluster_after {
    label="After: a copy per file"; style="rounded,dashed";
    a1 [label="jan.csv\nreads: name, amount\ncopy gets src"];
    a2 [label="shape is still\nname, amount"];
    a3 [label="feb.csv\nreads: name, amount\ncopy gets src", fillcolor="#d5f0e3", color="#3f8f6b"];
    a1 -> a2 -> a3;
  }
}
```

So each file gets its own copy:

```diff
             df.table_name = table or name
+            table_shape = shape  # a copy per file: added columns are not in the CSVs
             if filename_column:
                 df[filename_column] = name
-                if shape:
-                    shape += ",{}".format(filename_column)
+                if table_shape:
+                    table_shape += ",{}".format(filename_column)
```

The three `--fixed-column` blocks below have the same pattern and got the same edit. The last line becomes `apply_shape(df, table_shape)`.

```text
29 passed, 26 warnings in 0.28s
```

### 4. Review it as if someone else wrote it

```text
$ git diff --stat
 csvs_to_sqlite/cli.py        | 19 ++++++++++---------
 tests/test_csvs_to_sqlite.py | 23 +++++++++++++++++++++++
```

| Question | Answer |
|---|---|
| Why does each line change? | `shape` now only means *what the user asked for*. `table_shape` means *what this table will have* |
| Is `table_shape = shape` really a copy? | Yes, because it's text. In Python, `+=` on text makes a new value. **With a list, this would still be broken**, and I'd need `list(shape)` |
| Did I touch anything unrelated? | No. The three repeated blocks are ugly, but cleaning them is a different change |
| What behaviour changed? | Only the broken case. The other 28 tests still pass |

Then I checked by hand, with the command from step 4:

```text
$ csvs-to-sqlite jan.csv feb.csv b.db --shape 'name,amount' --filename-column src
Loaded 2 dataframes
Created b.db from 2 CSV files
```

### 5. Commit and merge

```bash
git add -A
git commit -m "Load every file when --shape is used with added columns"
git switch learning
git merge --no-ff fix-shape-leak
```

The message says what is better **for the user**. "Fix bug" or "update cli.py" won't help anyone in a year.

### 6. Compare with other people's work

Only after finishing, I looked for an existing fix. There was one: [pull request #111](https://github.com/simonw/csvs-to-sqlite/pull/111), opened a week earlier. It fixes the same loop in the same way, which was good to see.

But it also mentions something **I had missed**. I checked, and it's real:

```text
$ csvs-to-sqlite jan.csv feb.csv two.db --table sales --replace-tables
Loaded 2 dataframes
Created two.db from 2 CSV files

$ sqlite3 two.db 'select * from sales'
Dung|Hue|40
```

January is gone. Both files go into `sales`, and before writing the second one, the tool drops the table it has just created.

I did **not** add that to my fix. It's a separate bug, so it needs its own test and its own commit. It went into my notes.

In real work, search the issues and pull requests **before** you start, so that you don't repeat someone's work. I did it afterwards here because the practice was the point.

## What I wrote down

```markdown
## Changes
- Fixed bug 1 (files skipped with --shape + --filename-column).
  Branch fix-shape-leak. Test: test_filename_column_with_shape_and_two_files
  Same idea as upstream PR #111, not merged there yet.

## Confirmed bug 2 (not fixed)
--table X --replace-tables with several files keeps only the last file.
cli.py:248-249 drops the table once per file.
```

## On any codebase

1. Pick something **useful, small, with a clear right answer**.
2. Check whether someone is already on it.
3. Branch, then write a test that fails for the right reason.
4. Make the smallest change that turns it green.
5. Read your own diff line by line. Remove anything unrelated.
6. Check by hand, commit with a message about the effect, and merge.
7. Write down what you noticed but didn't fix.

Good first changes: a clearer error message, a missing check on input, a wrong label, a small bug you can reproduce. Bad first changes: a rewrite, new formatting everywhere, upgrading every library.

| If it's a… | Be extra careful with |
|---|---|
| **Web app** | Changes to the database structure. Know how to undo them before you run them |
| **Data pipeline** | Past data. Does the fix apply only from today, or do you have to reload history? |
| **Report** | Numbers that change. Tell the people who use them **before** they notice |

## Using AI here

**Yourself first:** write this fix yourself. It's about ten lines, and it's the test of steps 1 to 5.

**Then ask:**

> Review this diff as a strict maintainer. What input would still break it? What changed that I didn't mention? Don't suggest style changes.

In normal work, AI can write the fix. The rule stays the same: **if you can't explain a line, don't merge it.**

## Your turn

```quiz
While fixing a bug, you notice the same function has terrible variable names. What do you do?
- [ ] Rename them in the same commit, since you're there
- [x] Finish the bug fix alone, then rename in a separate commit
- [ ] Leave them and tell nobody
- [ ] Rename first, then mix in the fix so the diff looks cleaner
> A reviewer has to find the one line that changes behaviour among fifty that don't. And if the fix has to be undone, the renaming would go with it.
```

```quiz
In the fix, suppose `shape` were a Python list and the code said `table_shape = shape`, then `table_shape.append("src")`. What would happen?
- [ ] It works, because table_shape is a new variable
- [x] The bug is still there, because both names point to the same list
- [ ] Python raises an error
- [ ] Only the first file fails
> `=` never copies a list. It gives the same list a second name. You'd need `table_shape = list(shape)`. Text is safe because it can't be changed in place.
```

```challenge
title: Step 6 on csvs-to-sqlite
- [ ] From your `learning` branch, create `fix-shape-leak` and write the failing test
- [ ] Read the failure and check that it's about the missing table
- [ ] Fix it without looking at the diff above
- [ ] Review your own diff line by line, out loud
- [ ] Merge it into your fork
- [ ] Extra: write a failing test for bug 2 (`--table` with `--replace-tables`), and fix it as a separate change
> For bug 2, ask yourself *when* the table should be dropped: once per run, or once per file?
```
