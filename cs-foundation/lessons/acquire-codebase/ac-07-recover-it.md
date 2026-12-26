---
title: Recover it: find a bug you didn't write, and undo it
section: acquire-codebase
chapter: 7
step_name: Recover
minutes: 75
summary: From a vague complaint to the exact commit, a test and a clean undo.
---

## Goal

**When it breaks, get it working again calmly, and know why it broke.**

*Done when:* the program works, a test covers the problem, and you can name the commit that caused it.

## Why this step

It will break, probably at a bad time. If the first time you use `git bisect` or `git revert` is during a real failure, you'll be learning and panicking at once. So practise on a bug that doesn't matter.

This is also the final exam. You can only do it if steps 1 to 6 worked.

## Watch it done

For practice, five commits were added on a new branch, one of them with a **planted bug**. The commits and the bug are artificial. The commands and output are real.

### 1. Start from the complaint

> "I loaded sales from both shops, but only the south shop is there. Last week it was fine."

Real reports sound like this: a symptom, no cause. But there's a gift in it: **"last week it was fine"**. Something changed.

### 2. Reproduce it with the smallest example

```text
$ cat north/sales.csv        $ cat south/sales.csv
name,amount                  name,amount
An,10                        Dung,40
Binh,20

$ csvs-to-sqlite north/sales.csv south/sales.csv shops.db
Loaded 1 dataframes
Created shops.db from 1 CSV file

$ sqlite3 shops.db 'select * from sales'
Dung|40
```

It's reproduced, and the message is already a clue. I gave it **two** files and it says **1**. And the test suite?

```text
29 passed
```

Everything is green, and the program is losing data. The tests cover what someone thought of, and nobody had thought of this.

### 3. Use the map to narrow it down

"Loaded 1 dataframes" with no error means the second file wasn't *rejected*. The program never knew about it.

```diagram
title: Which box can lose a file without an error?
digraph {
  rankdir=LR; ranksep=0.35;
  find [label="1 FIND\n2 files in, 1 out?", fillcolor="#fde3cf", color="#c0703a"];
  load [label="2 LOAD\nwould print an error", fillcolor="#eceff4", color="#8a93a3"];
  extract [label="3 EXTRACT\nnot used", fillcolor="#eceff4", color="#8a93a3"];
  write [label="4 WRITE\ntoo late: already 1", fillcolor="#eceff4", color="#8a93a3"];
  find -> load -> extract -> write;
}
```

That's a **theory**: the problem is in FIND, and both files have the same name. It took a minute, because the map existed.

### 4. Check that it really used to work

```text
$ git switch --detach 9d999b5          # last week's version
$ csvs-to-sqlite north/sales.csv south/sales.csv old.db
$ sqlite3 old.db .tables
sales    sales-1
```

Last week there were two tables, `sales` and `sales-1`. Now I have a **good** commit and a **bad** one, and that's all Git needs.

### 5. Let Git find the commit

`git bisect` tries the commit in the middle, then the middle of the half that's left, and so on. For 1,000 commits it needs about 10 tries. I wrote a script that answers one question: *is this version good?*

```bash
#!/bin/sh
# check.sh: exit 0 = good commit, exit 1 = bad commit
rm -f /tmp/check.db
csvs-to-sqlite ../shops/north/sales.csv ../shops/south/sales.csv /tmp/check.db > /dev/null
test "$(sqlite3 /tmp/check.db "select count(*) from sqlite_master where type = 'table'")" = 2
```

Keep it **outside** the repository, because the files inside change as Git moves between commits.

```text
$ git bisect start HEAD 9d999b5
$ git bisect run sh ../check.sh
...
7af138c50e09f32d9e27c66e792a8ac3c0dd35d8 is the first bad commit
    Simplify add_item

$ git bisect reset
```

### 6. Understand it before you fix it

```diff
     def add_item(filepath, full_path=None):
         name = os.path.splitext(os.path.basename(filepath))[0]
-        if name in csvs:
-            i = 1
-            while True:
-                name_plus_suffix = "{}-{}".format(name, i)
-                if name_plus_suffix not in csvs:
-                    name = name_plus_suffix
-                    break
-                else:
-                    i += 1
-        if full_path is None:
-            csvs[name] = filepath
-        else:
-            csvs[name] = full_path
+        csvs[name] = full_path or filepath
```

Someone saw 13 clumsy lines and made them 1. It looks like an improvement. But the loop had a job: when a name is taken, it uses `sales-1`. Without it, the second `sales` **replaces** the first in the dictionary, and no error appears.

This is the "strange for a reason" code from step 2. One comment or one test would have saved it.

### 7. Write the test, then undo

First the test, so the bug can't come back:

```python
def test_files_with_the_same_name_get_separate_tables(tmp_path):
    for folder, name in (("north", "An"), ("south", "Dung")):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "sales.csv").write_text("name\n{}\n".format(name))
    db = tmp_path / "out.db"

    run_tool([tmp_path / "north" / "sales.csv", tmp_path / "south" / "sales.csv", db])

    assert rows(db, "select name from sales") == [("An",)]
    assert rows(db, 'select name from "sales-1"') == [("Dung",)]
```

```text
1 failed, 29 passed          <- red: it catches the bug
```

Then the undo:

```text
$ git revert --no-edit 7af138c
[recover-practice 36beac6] Revert "Simplify add_item"
 1 file changed, 13 insertions(+), 1 deletion(-)

$ python -m pytest -q
30 passed

$ csvs-to-sqlite north/sales.csv south/sales.csv shops.db && sqlite3 shops.db .tables
sales    sales-1
```

`git revert` adds a **new** commit that does the opposite of the bad one. The two good commits made after it stay in place, and the history shows what happened. That's why it's the right tool for shared branches. `git reset --hard` would have thrown the later commits away too.

### Undo first, or fix first?

In the example, nobody was waiting. In a real failure, the order changes:

```diagram
title: When people are affected right now
digraph {
  rankdir=LR; ranksep=0.35;
  notice [label="It's broken", fillcolor="#fde3cf", color="#c0703a"];
  undo [label="1 Undo\nback to the last\ngood version"];
  tell [label="2 Tell people\nwhat, since when,\nwhat to do"];
  data [label="3 Check the data\nwhat is already wrong?"];
  why [label="4 Find the cause\nreproduce, bisect"];
  test_ [label="5 Test and fix", fillcolor="#d5f0e3", color="#3f8f6b"];
  notice -> undo -> tell -> data -> why -> test_;
}
```

**Undoing the code doesn't undo the data.** Every database loaded with the broken version is still missing a shop. Someone has to find those and load them again.

## What I wrote down

```markdown
## Incident: second file missing when names match
Symptom   north/sales.csv + south/sales.csv -> only south loaded
Since     7af138c "Simplify add_item"
Cause     removed the code that adds -1, -2 to repeated names
Fix       git revert 7af138c, plus a test
Damage    any database loaded since then from same-named files: reload
Lesson    code that looks clumsy may have a job. Test it before simplifying.

## How to recover
Undo a change:       git revert <commit>, run the tests
Find a bad commit:   git bisect start <bad> <good>, git bisect run sh ../check.sh
```

## On any codebase

1. Write down the symptom, and when it last worked.
2. If people are affected, **undo first**.
3. Reproduce it with the smallest input.
4. Use the map to choose the most likely part.
5. Find the commit: `git bisect`, or read recent changes to that part.
6. Explain the cause in one sentence.
7. Test (red), fix or revert (green), check by hand.
8. Find and repair the data that's already wrong.
9. Write five lines about it.

| If it's a… | Practise this before you need it |
|---|---|
| **Web app** | Going back to the previous release, and **restoring a backup** into a test database |
| **Data pipeline** | Reloading one past day without creating duplicates |
| **Report** | Finding out which version of a number was sent to whom |

A backup you've never restored is only a hope.

## Using AI here

**To set up the practice**, ask it to be the saboteur:

> On a new branch, make five small, realistic commits. Exactly one must contain a subtle bug that the existing tests don't catch. Don't tell me which one or give any hints. Then write me a one-sentence complaint from a user who hit it.

**While you search:** yourself first, for 30 minutes.

**Then ask:**

> Here's the symptom, my smallest example, and my theory. What evidence would prove my theory wrong?

That's better than "find the bug". It keeps you in charge, and it catches you when you're fixed on the wrong idea.

## Your turn

```quiz
A release from an hour ago is showing customers wrong balances. You think you see the cause. What do you do first?
- [ ] Write the fix, since you already know the cause
- [x] Go back to the previous release, then investigate
- [ ] Run git bisect to be sure
- [ ] Write a failing test
> Every minute adds more damage, and your first theory may be wrong. Going back is quick and needs no theory. The test, the bisect and the real fix come next.
```

```quiz
Why use `git revert` rather than `git reset --hard` to undo a bad commit on a shared branch?
- [ ] It's faster
- [ ] It deletes the bad commit from history
- [x] It adds a new commit that undoes the change, so later work and the history are kept
- [ ] It also repairs the data
> `reset --hard` moves the branch back and drops everything after that point, including other people's work. Neither command repairs data.
```

```challenge
title: Step 7 on csvs-to-sqlite
- [ ] Ask Claude Code to plant a bug, using the prompt above
- [ ] Reproduce the complaint with the smallest input you can
- [ ] Write your theory and the box of the map it's in, before looking at any commit
- [ ] Find the commit with `git bisect run`
- [ ] Explain the cause in one sentence, and write a test that fails
- [ ] `git revert` it, see all tests pass, and write the five-line incident note
> Compare the box you guessed with the box it was in. If you were wrong, correct your map: that's the most useful result of this exercise.
```

```challenge
title: Final test: a few days later, without AI or notes
- [ ] Set it up on a clean copy
- [ ] Draw the map from memory and explain it in two minutes
- [ ] Make another small change, with a test
- [ ] Undo it with `git revert`
> Wherever you got stuck is what to study next. If you got through it, this program is yours.
```
