---
title: Map it: draw the parts on one page
section: acquire-codebase
chapter: 3
step_name: Map
minutes: 75
summary: Four drawings, from a single box to a map with risks on it.
---

## Goal

**Draw the whole program on one page: its parts, and how data moves between them.**

*Done when:* you can explain the drawing to someone in two minutes without looking at the code.

## Why this step

Without a map, every file looks equally important. With one, you know where a problem probably lives before you open anything.

**Drawing it yourself is the point.** When you can't decide where an arrow goes, you've found something you don't understand. If AI draws it for you, you never get that signal.

## Watch it done

You don't draw the final map in one go. You draw four, and each one takes a few minutes. Pen and paper is best for the first three.

### Drawing 1: the outside

Pretend the program is a closed box. What goes in, and what comes out? Step 1 already told me.

```text
   CSV files, folders, URLs  --->  [ csvs-to-sqlite ]  --->  one SQLite file
```

It looks too simple to bother with. But it sets the limits: anything that isn't on the way from left to right is a side topic.

### Find the front door and measure

Before going inside, I need to know where the program starts and how big it is.

```text
$ grep -A3 console_scripts setup.py
        [console_scripts]
        csvs-to-sqlite=csvs_to_sqlite.cli:cli

$ wc -l csvs_to_sqlite/*.py
       0 csvs_to_sqlite/__init__.py
     298 csvs_to_sqlite/cli.py
     518 csvs_to_sqlite/utils.py
     816 total
```

So typing `csvs-to-sqlite` runs the function `cli` in `cli.py`. Two files matter. In `cli.py`, lines 24-172 only define the options, so the part to read is about 120 lines.

### Drawing 2: the raw list

I read `cli()` from top to bottom and wrote down **every helper it calls, in order**. I didn't open any of them. This is what my paper looked like:

```text
  cli()  cli.py:149
    |
    connect to database                 191
    csvs_from_paths                     194    finds files?
    LOOP over files                     196
    |   load_csv                        198    -> df
    |   add filename / fixed columns    202    changes shape?!
    |   apply_shape                     221
    |   apply_dates_and_datetimes       222
    build foreign_keys                  230
    refactor_dataframes                 242    ??? refactor what
    LOOP over dataframes                245
    |   drop_table         if replace   249
    |   append             if exists    251
    |   to_sql_with_foreign_keys  else  253
    |   add_index          if -i        265
    generate_and_populate_fts  if -f    283
    close, print message                285
```

It's ugly, and that's fine. The two question marks are the useful part: they tell me which functions to open. I read only those, for a minute each:

- `refactor_dataframes` replaces text such as `Hanoi` with an id, and stores the text in a **lookup table**. The name wasn't helpful, so on my map I'll call it *Extract*.
- `apply_shape` keeps and renames columns.

### Drawing 3: group by purpose

That list is too long to remember. I asked of each one, *what job is this part of?* and drew a circle around the ones that belong together:

```text
   FIND       csvs_from_paths
   ----------------------------------------------
   LOAD       load_csv, extra columns,
              apply_shape, apply_dates             (once per file)
   ----------------------------------------------
   EXTRACT    refactor_dataframes                  (only with -c)
   ----------------------------------------------
   WRITE      drop / append / create, add_index    (once per table)
   ----------------------------------------------
   SEARCH     generate_and_populate_fts            (only with -f)
```

**This is the moment the program makes sense.** Five jobs, in my own words. Aim for 4-7 groups. If you have more, some of them belong together.

### Drawing 4: the map you keep

Now I added what moves along each arrow, where data is stored, and the risks in orange.

```diagram
title: csvs-to-sqlite 1.3.1 on one page
digraph {
  rankdir=TB; ranksep=0.35; nodesep=0.5;
  input [label="CSV files, folders, URLs", shape=note, fillcolor="#eceff4", color="#8a93a3"];
  find [label="1 FIND\ncsvs_from_paths"];
  load [label="2 LOAD   (once per file)\nload_csv, apply_shape, apply_dates..."];
  extract [label="3 EXTRACT   (only with -c)\nrefactor_dataframes"];
  write [label="4 WRITE   (once per table)\nappend, or create and insert, add_index"];
  search [label="5 SEARCH   (only with -f)\ngenerate_and_populate_fts"];
  db [label="SQLite file", shape=cylinder, fillcolor="#d5f0e3", color="#3f8f6b"];
  r1 [label="shape changes\nbetween files", fillcolor="#fde3cf", color="#c0703a"];
  r2 [label="every file is\nheld in memory", fillcolor="#fde3cf", color="#c0703a"];
  r3 [label="re-run adds\nrows again", fillcolor="#fde3cf", color="#c0703a"];
  input -> find;
  find -> load [label="  {name: path}"];
  load -> extract [label="  list of DataFrames"];
  extract -> write [label="  text replaced by ids"];
  write -> search [label="  names of new tables"];
  extract -> db [label="lookup tables"];
  write -> db [label="main tables"];
  search -> db [label="search tables"];
  {rank=same; r1 -> load [style=dashed, arrowhead=none];}
  {rank=same; r2 -> extract [style=dashed, arrowhead=none];}
  {rank=same; r3 -> write [style=dashed, arrowhead=none];}
}
```

**How to read it:** solid arrows are data moving. Dashed lines attach a warning to a part. Green is where data is stored.

**What I left out on purpose:** small helpers, most options, error messages. A map with everything on it is just the code again.

### Say it out loud

> "It **finds** the CSVs, **loads** each one into memory, can **extract** repeated text into lookup tables, **writes** everything to SQLite, and can add **search**."

One breath, five verbs, matching the five boxes. If you can't do this, go back to drawing 3.

## What I wrote down

```markdown
## Map
Front door: setup.py -> csvs_to_sqlite/cli.py:149  cli()
Files: cli.py (order of work), utils.py (the work itself)

1 FIND     csvs_from_paths              utils.py:58
2 LOAD     load_csv, apply_shape, ...   cli.py:196-225
3 EXTRACT  refactor_dataframes          utils.py:238
4 WRITE    to_sql_with_foreign_keys     utils.py:321
5 SEARCH   generate_and_populate_fts    utils.py:374

Outside libraries: click (options), pandas (reading and writing),
dateparser (dates), sqlite3 (database)

## Risks
- shape changes between files      cli.py:202-220   ? check in step 4
- all files held in memory         cli.py:193-223
- re-run adds rows again           cli.py:250-251   confirmed in step 1
```

Line numbers are what make this useful in six months.

## On any codebase

1. **Outside:** one box, with inputs and outputs.
2. **Front door:** find where it starts, and measure the files.
3. **Raw list:** follow one main action and write down each call, without opening them.
4. **Group:** 4-7 jobs, named in your own words.
5. **Final map:** data on the arrows, storage, risks, line numbers.
6. Say it in one breath.

| If it's a… | The front door is | Draw the boxes as |
|---|---|---|
| **Command-line tool** | `console_scripts`, `main()` | Stages of the work |
| **Web app** | The list of routes or URLs | Page → handler → logic → database |
| **Data pipeline** | The scheduler or DAG file | Source → raw → clean → report tables |
| **dbt or SQL project** | The final tables people query | Work **backwards** from the output |

For a big system, draw one map of the whole and one map of the part you'll change first. Don't map all of it in detail.

## Using AI here

**Yourself first:** drawings 1 to 3.

**Then ask it to attack your map:**

> Here is my map of this program, and here is the code. Don't redraw it. List what is wrong, what is missing that would matter to someone maintaining it, and which arrow you're least sure about. Give a file and line for each point.

Check each point against the code before you change the map.

## Your turn

```quiz
Your map of a small tool has 23 boxes and takes ten minutes to explain. What's the best next step?
- [ ] Split it over several pages so that every box has space
- [x] Group the boxes by the job they do, until you have about 4-7
- [ ] Remove the boxes you don't understand
- [ ] Add line numbers so that people can look things up
> A map helps because it leaves things out. But don't remove a box because it's confusing: put a question mark on it. Those are the parts to open next.
```

```challenge
title: Step 3: zoom into box 4, WRITE
Draw one box from the map in more detail. Read `to_sql_with_foreign_keys` and `get_create_table_sql` in `utils.py` (lines 271-359).
- [ ] Write the raw list of what happens, in order, on paper
- [ ] Group it into 4-6 boxes named in your own words
- [ ] Mark where a second, temporary database appears, and write why it's there
- [ ] Say your drawing out loud in one breath
- [ ] Only now, ask the Tutor to find mistakes in it
> A good answer: **fix number types** → **let pandas create a sample table in a temporary in-memory database** → **copy its `CREATE TABLE` text** → **add primary and foreign keys to the text** → **run it on the real database** → **insert the rows**. The temporary database is only there to get that text.
```
