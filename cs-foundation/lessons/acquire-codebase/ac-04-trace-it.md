---
title: Trace it: follow one real piece of data
section: acquire-codebase
chapter: 4
step_name: Trace
minutes: 75
summary: Watch one CSV travel from the command to the table, and check the map against what really happens.
---

## Goal

**Follow one small input through the running program, and see the data at every stop.**

*Done when:* you can list each step, what the data looks like there, and where your map was wrong.

## Why this step

The map came from **reading**, so it's still a theory. Code often does something other than what it appears to do: a branch you missed, a value that isn't what you assumed. Tracing replaces "I think" with "I saw".

## Watch it done

### 1. Choose the input and predict

I used `jan.csv` with `-c city`, because that goes through boxes 1 to 4 of the map. Before running anything, I wrote what I expected:

```text
FIND     {'jan': 'jan.csv'}
LOAD     3 rows. name text, city text, amount number
EXTRACT  city becomes 1, 2, 1. A new table holds 1=Hanoi, 2=Hue
WRITE    table jan with 3 rows, city stored as a number
```

Writing it down matters. Otherwise, whatever appears on screen will feel like what you expected.

### 2. Stop the program and look inside

The simplest tool is one temporary line. I put it at the border between two boxes of the map, just after EXTRACT:

```python
    refactored = refactor_dataframes(
        conn, dataframes, foreign_keys, not no_fulltext_fks
    )
    breakpoint()          # temporary: remove it afterwards
    for df in refactored:
```

Now the program pauses there and waits for me:

```text
$ csvs-to-sqlite jan.csv t3.db -c city
extract_columns=('city',)
Loaded 1 dataframes
-> breakpoint()
(Pdb) p foreign_keys
{'city': ('city', 'value')}
(Pdb) p refactored[0]
   name  city  amount
0    An     1      10
1  Binh     2      20
2   Chi     1      30
(Pdb) c
Created t3.db from 1 CSV file
```

Five commands are enough: `p x` prints a value, `n` runs the next line, `s` steps into a function, `c` continues, `q` quits.

When you finish, run `git restore csvs_to_sqlite/cli.py` and check that `git status` is clean. A forgotten `breakpoint()` makes the program stop and wait forever.

### 3. See every stop in one run

Stopping by hand at each step is slow. So I wrote a small script **outside the project** that prints what each function returns, without changing the tool's code:

```python
"""trace_cli.py: print what each step returns."""
import sys
from csvs_to_sqlite import cli as c

def wrap(name):
    original = getattr(c, name)
    def wrapper(*args, **kwargs):
        result = original(*args, **kwargs)
        print(f"{name}\n   -> {result!r}")
        return result
    setattr(c, name, wrapper)

for name in ["csvs_from_paths", "load_csv", "refactor_dataframes",
             "table_exists", "to_sql_with_foreign_keys"]:
    wrap(name)
c.cli(sys.argv[1:])
```

Run it with `python trace_cli.py jan.csv t.db -c city`. The output, with the tables shortened to lists:

```text
csvs_from_paths
   -> {'jan': 'jan.csv'}
load_csv
   -> [['An', 'Hanoi', 10], ['Binh', 'Hue', 20], ['Chi', 'Hanoi', 30]]
refactor_dataframes
   -> [['An', 1, 10], ['Binh', 2, 20], ['Chi', 1, 30]]
table_exists
   -> 0
to_sql_with_foreign_keys
   -> None
```

### 4. Draw the trace

A map shows **parts**. A trace shows **one piece of data changing**. I followed Chi's row:

```diagram
title: One row, from file to table
digraph {
  rankdir=TB; ranksep=0.3;
  a [label="jan.csv, line 4\nChi,Hanoi,30", shape=note, fillcolor="#eceff4", color="#8a93a3"];
  b [label="DataFrame row\n'Chi' | 'Hanoi' | 30"];
  c [label="DataFrame row\n'Chi' | 1 | 30"];
  d [label="table jan\nChi | 1 | 30", shape=cylinder, fillcolor="#d5f0e3", color="#3f8f6b"];
  e [label="table city\n1 | Hanoi", shape=cylinder, fillcolor="#d5f0e3", color="#3f8f6b"];
  a -> b [label="  load_csv: text becomes typed values"];
  b -> c [label="  refactor_dataframes: Hanoi becomes 1"];
  b -> e [label="  same step stores the text"];
  c -> d [label="  to_sql_with_foreign_keys"];
  d -> e [style=dashed, label="  city points to id", constraint=false];
}
```

Then I checked the last stop in the database itself, not in the program's messages:

```text
$ sqlite3 t.db 'select * from jan' 'select * from city'
An|1|10
Binh|2|20
Chi|1|30
1|Hanoi
2|Hue
```

My prediction held, but the trace taught me something about the order: the `city` table is filled during **EXTRACT**, before `jan` exists. If the program crashed between those steps, I'd want to check what was left behind.

### 5. Trace the thing you're suspicious about

Step 2 left a suspicion: `shape` changes between files. That needs **two** files and both options:

```text
$ csvs-to-sqlite jan.csv feb.csv b.db --shape 'name,amount' --filename-column src
Could not load feb.csv: Usecols do not match columns, columns expected but not found: ['src']
Loaded 1 dataframes
Created b.db from 2 CSV files

$ echo $?
0
```

The suspicion was right, and it's worse than I thought. February is missing, yet the last line says "from 2 CSV files" and the exit code is `0`, which means success. A scheduled job would carry on as if nothing had happened.

The `?` in my notes can now become *confirmed*.

### What went wrong while I did this

I also tried the debugger in one line: `python -m pdb $(which csvs-to-sqlite) jan.csv t.db -c city`. It failed with `NameError: name 'city' is not defined`. The debugger has its own `-c` option, so it took my `-c city` as an instruction for itself. Writing `--extract-column city` in full avoided the clash, but `breakpoint()` was simpler.

When a tool behaves strangely, check **who received your input** before you blame the code.

## What I wrote down

```markdown
## Trace: jan.csv with -c city
1. csvs_from_paths        {'jan': 'jan.csv'}
2. load_csv               3 rows, city = 'Hanoi'
3. refactor_dataframes    city = 1. Also fills table city NOW
4. to_sql_with_foreign... table jan created and filled

Learned: lookup tables are filled before the main table exists.

## Confirmed bug 1
Two files + --shape + --filename-column: every file after the first is skipped.
Exit code 0, and the message still says "from 2 CSV files".
Cause: shape is changed inside the loop, cli.py:202-220
```

## On any codebase

1. Pick **one** normal, important action and the smallest input for it.
2. Predict the data at each box of your map.
3. Stop at the borders between boxes and look.
4. Check the final result where it's stored, not in the success message.
5. Draw what changes. Correct your map.
6. Trace one thing you're suspicious about.

| If it's a… | Trace this | Look with |
|---|---|---|
| **Web app** | One click on "Save", until the row is in the database | Browser network tab, server log, SQL query |
| **Data pipeline** | One order id, from source to report | A query on the same id in every table |
| **dbt or SQL project** | One wrong or important number | Run each CTE on its own and count rows |

In a data pipeline, count rows at **every** join. Most wrong totals start where a row count grew or shrank and nobody noticed.

## Using AI here

**Yourself first:** the prediction, and the first run.

**Then ask:**

> Here is what I predicted at each step, and what I saw. They differ at step 3. Point me to the lines that explain the difference, but let me work out why.

## Your turn

```quiz
A program prints "Done, 1,000 rows imported". What does that prove?
- [ ] 1,000 rows are in the table
- [ ] The input had 1,000 rows
- [x] Only that the program reached the line that prints the message
- [ ] The import finished without errors
> In the example, "Created b.db from 2 CSV files" was printed after one file had been skipped. Check the result where it's stored.
```

```challenge
title: Step 4 on csvs-to-sqlite
- [ ] Write a prediction for `jan.csv` with `--shape 'name:customer,amount'` at each box
- [ ] Add a `breakpoint()` before `apply_shape` in `cli.py`, and use `p df` and `n` to watch the columns change
- [ ] Remove it, and check that `git status` is clean
- [ ] Draw the trace of one row, on paper
- [ ] Run the two-file example above, and see the bug yourself
> At `apply_shape`, `city` has already gone. `load_csv` was given the shape and never read that column. If you predicted that `apply_shape` drops it, you've just found the difference between reading and tracing.
```
