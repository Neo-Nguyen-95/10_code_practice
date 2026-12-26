---
title: Cheat sheet
section: acquire-codebase
chapter: 8
minutes: 5
summary: The whole method on one page, with a blank HANDOVER.md to copy.
---

Open this page when you take over a new codebase.

## The method on one page

| Step | Do | Done when |
|---|---|---|
| **1 Use** | README only. Pin a commit, install in isolation, run the tests, use it with tiny data, run it twice, give it something wrong | Your setup steps work in an empty folder |
| **2 Question** | 10 questions: purpose, failure, strange things, limits, operation. Look in docs, try it, issues, history, author | Each one has a source or says *unknown* |
| **3 Map** | Outside → front door → raw list → group into 4-7 → final map with risks | You explain it in two minutes |
| **4 Trace** | Predict, then follow one small input. Look at the data between the boxes | You know the data at each stop, and the map is corrected |
| **5 Protect** | Try awkward inputs. Write 3-5 tests for today's behaviour. Break the code to see them fail | Green, and red when it should be |
| **6 Change** | One small, useful change with a clear right answer. Failing test, smallest fix, own review | You can explain every changed line |
| **7 Recover** | Reproduce, use the map, bisect, test, revert, repair the data | It works, and you know why it failed |

**Short on time?** For a small script, do 1, 3 and 5 in one afternoon. For something people depend on, start with the access list below, then do 1 and the undo practice from 7 **before** anything else.

## If the author is leaving: access first

The example is a command-line tool, so it couldn't show this part. For a live system it comes **first**, because it's the hardest to fix later.

```challenge
title: Access and ownership checklist
Use it for a real handover. *Done* means you have logged in and tried it, not that someone told you it's fine.
- [ ] Code repository: admin access, including settings and secrets
- [ ] Hosting or cloud account, and the page where the bill is paid
- [ ] Database: you can connect, and you know which one is production
- [ ] Backups: where they are, and you have restored one into a test database
- [ ] Domain names and certificates: who owns them, and when they expire
- [ ] Outside services: email, payments, APIs, and which account pays
- [ ] Scheduled jobs: the full list, including any that run on someone's laptop
- [ ] Alerts: they reach you, not the person who left
- [ ] Passwords and keys: moved to a shared, safe place, then changed
- [ ] Old access: removed, once nothing depends on it
- [ ] You have released a harmless change and undone it
> Change passwords and remove old access **last**. Jobs that use the author's personal account will stop, so find those first.
```

## Questions for the author

Ask for one hour, with their screen shared. Record it if they agree.

1. What does it do, who depends on it, and what matters most to them?
2. Show me one normal use, one release, and what you do when it fails.
3. Which part are you afraid to touch, and why?
4. What do you do by hand that isn't written down?
5. What looks strange but is that way for a reason?
6. What breaks most often? How do you find out?
7. What would you fix first if you had a week?
8. Who else knows something about this?

## HANDOVER.md to copy

```markdown
# HANDOVER: <name> (version, commit)

## What it is
It does ... for ...
Status:                      Owner:

## Setup (tested in an empty folder on <date>)
1.
2.
Tests: <command>  ->  <result>

## Questions
| # | Question | Answer | Source |
|---|---|---|---|
### For the author
-

## Map
Front door:
1.
2.
Stored in:
Outside services:

## Trace: <one normal action>
1.   data here:
2.   data here:

## Risks and known bugs
-            file:line       ? or confirmed

## Safety net
Run:
Protected:
Not protected:

## Changes I made
-

## Release and undo
Release:
Undo:
Restore data:

## Incidents
Symptom / Since / Cause / Fix / Damage / Lesson
```

## Commands worth remembering

```bash
# Where does it start, and how big is it?
grep -rn "console_scripts\|__main__" --include=*.py .
git ls-files | xargs wc -l | sort -rn | head

# Which files change most? Bugs often gather there
git log --format= --name-only | sort | uniq -c | sort -rn | head

# Why is this line here?
git log -S'text to find' -- path/
git blame -L 10,20 path/file.py

# Which commit broke it?
git bisect start <bad> <good>
git bisect run sh ../check.sh
git bisect reset

# Undo one commit, keep the rest
git revert <commit>
```

## Using AI without losing control

| Step | You first | Then AI |
|---|---|---|
| 1 Use | First run and first impression | Explain errors, and suggest how to confirm the cause |
| 2 Question | Write the 10 questions | Summarise history, quoting its source |
| 3 Map | Drawings 1 to 3 | Attack your map |
| 4 Trace | Predict and run | Point to the lines that explain a surprise |
| 5 Protect | Decide what matters | Suggest awkward inputs, draft tests **you then break** |
| 6 Change | The first fix, by hand | Review your diff |
| 7 Recover | Reproduce, and form a theory | Look for evidence against it |

**The rule behind the table:** AI can do the work, but you have to be able to tell when it's wrong.
