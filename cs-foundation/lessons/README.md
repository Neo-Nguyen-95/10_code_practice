# Lessons

Interactive lessons for the **Learn** and **Clean Code** pages of the [tracker](../tracker/README.md). Each lesson is one Markdown file. The app turns special code blocks into quizzes, SQL exercises and Python exercises.

- **Learn** lessons live in this folder: `p<phase>-w<week>-<topic>.md`, for example `p2-w2-sql-joins-groupby-windows.md`.
- **Clean Code** lessons live in [clean-code/](clean-code/README.md): `cc-<chapter>-<topic>.md`, for example `cc-03-functions.md`.

Files in subfolders are read too. Files whose name starts with `_`, and every `README.md`, are ignored. The file name (without `.md`) is the lesson's id, so keep it unique across folders.

## Front matter (required)

```markdown
---
title: Querying the question bank — JOIN, GROUP BY and window functions
phase: 2          # links the lesson to that week of the plan
week: 2           # week inside the phase; the "This week" page shows a button to open it
minutes: 60
summary: One sentence shown on the lesson card.
---
```

Optional keys:

| Key | Meaning |
|---|---|
| `section: clean-code` | Show the lesson on the **Clean Code** page instead of **Learn** (default: `main`) |
| `chapter: 3` | The book chapter. The card shows "Chapter 3", and lessons are sorted by it |
| `draft: true` | An outline: readable, marked "Outline", no graded items yet |

Everything else is normal Markdown: headings, lists, tables, `code`. Normal code blocks (` ```sql `, ` ```python `) are shown as code.

## Special blocks

### `quiz`: multiple choice with explanation

````markdown
```quiz
Which clause filters groups after GROUP BY?
- [ ] WHERE
- [x] HAVING
- [ ] ORDER BY
> `HAVING` runs after grouping, so it can use aggregates like COUNT(*).
```
````

- The lines before the options are the question (Markdown is allowed).
- `- [x]` marks a correct option. **More than one `[x]`** turns it into "select all that apply".
- Lines starting with `> ` are the explanation, shown after checking.

### `sql-setup`: the lesson's database

````markdown
```sql-setup
CREATE TABLE subjects (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
INSERT INTO subjects VALUES (1, 'Physics'), (2, 'Chemistry');
```
````

The block is not displayed. Its SQL builds a fresh in-memory **SQLite** database for every query run in the lesson, so learners can't break anything. One setup block per lesson; it applies to all exercises. The app shows the tables under *Tables in this lesson*.

### `sql-exercise`: write a query, auto-checked

````markdown
```sql-exercise
title: Questions per subject
Show each subject's `name` and its number of questions, most first.
hint: JOIN subjects to questions, then GROUP BY the subject.
hint: A second, more specific hint.
order: true
---
SELECT s.name, COUNT(*) AS questions
FROM subjects s JOIN questions q ON q.subject_id = s.id
GROUP BY s.id, s.name
ORDER BY questions DESC, s.name;
```
````

- `title:` the exercise name. Other lines before `---` (except `hint:` and `order:`) are the task, in Markdown.
- `hint:` lines are revealed one at a time.
- `order: true` means row order matters (the task asks for ORDER BY). Without it, rows can come back in any order.
- After `---` comes the **solution**. The app runs it to produce the *expected output* and compares the learner's result with it: same number of columns, same values (column **names** don't matter), same order if `order: true`.
- The app checks every solution when the lesson loads and shows an error if one fails.

### `sql-sandbox`: free query box

````markdown
```sql-sandbox
title: Free practice
SELECT * FROM questions LIMIT 5;
```
````

The SQL is the starting query. Nothing is graded.

### `py-exercise`: Python, checked by tests and smell checks

````markdown
```py-exercise
title: Make it searchable
kind: refactor
check: no_magic_numbers
check: min_name_length 3
hint: What do 8 and 20 mean? Give each a name.
The task, in Markdown. Say which names the tests call, and that they must stay.
--- starter
def weekly_pay(h):
    return sum(min(d, 8) * 20 for d in h)
--- tests
def test_regular_week():
    assert weekly_pay([8, 8]) == 320
--- solution
REGULAR_HOURS_PER_DAY = 8
HOURLY_RATE = 20


def weekly_pay(hours_per_day):
    return sum(min(hours, REGULAR_HOURS_PER_DAY) * HOURLY_RATE for hours in hours_per_day)
```
````

- `title:`, `hint:` (shown one at a time) and other lines before `--- starter` are like an `sql-exercise`.
- `kind: refactor` means the starter **works but smells**: the learner keeps the tests green and makes the checks pass. `kind: spec` (the default) means the learner writes the code from the description, and the starter is a stub.
- `--- starter` is the code put in the editor. `--- tests` are plain functions named `test_*` that use `assert`. They can use every name the learner's code defines, and the learner sees them (they're the spec). For "should raise", use `try` / `except` / `raise AssertionError(...)`. pytest isn't available. `--- solution` is a model answer.
- **Tests call names, so keep the public names stable** in a refactor (the tests must pass on the starter too). Pass arguments by position, so the learner can rename parameters.
- `check:` lines turn on smell checks (static, using `ast`; the code isn't run for them):

| Check | Fails when |
|---|---|
| `max_function_lines N` | a function body has more than N lines (not counting the docstring, blank lines or comments) |
| `max_args N` | a function takes more than N arguments (not counting `self` / `cls`) |
| `no_flag_args` | a parameter is annotated `bool` or has a `True` / `False` default |
| `min_name_length N` | a function, class, argument or assigned name is shorter than N (`i`, `j`, `k`, `_` are fine as loop variables) |
| `max_nesting N` | `if` / `for` / `while` / `with` / `try` / `match` blocks are nested more than N deep inside a function |
| `max_branches N` | a function has more than N `if` / `elif` / `case` branches |
| `no_comments`, `max_comments N` | the code has `#` comments (more than N). Docstrings don't count |
| `no_magic_numbers` | a number other than 0, 1, 2 or -1 appears inside a function body (module-level constants and parameter defaults are fine) |
| `no_encoded_names` | a name starts with a type code like `str_`, `lst_`, `i_`, `f_`, `m_` |
| `forbid NAME` | the code uses the name or attribute `NAME` (`forbid print`, `forbid global`) |
| `require_docstring` | a public function or class has no docstring |
| `min_functions N` | the code defines fewer than N functions |

- When a lesson opens, the app checks that every **solution** passes its tests and checks. For `kind: refactor`, it also checks that the **starter** passes the tests (the same behaviour) but fails at least one check (there's something to fix). Problems are shown in red at the top of the lesson.
- The code runs with the app's Python in a separate process: isolated mode, an empty temporary folder, a 3-second limit. Use only the standard library.

## Progress

Quiz and exercise results are saved in `tracker/progress.json` under `lessons` (`quiz`, `sql` and `py` for Python exercises, which also keep your last code), keyed by the lesson's file name and each block's title or question text. Like plan tasks, **rewording** a quiz question or exercise title resets that item's progress.
