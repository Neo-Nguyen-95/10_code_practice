# Learning app roadmap

This is the plan for improving the learning app (`cs-foundation/tracker/`). Pick one item at a time, build it, and tick it off here.

**Related files**
- App: [tracker README](../cs-foundation/tracker/README.md)
- Lesson format: [lessons README](../cs-foundation/lessons/README.md)
- Clean Code roadmap: [clean-code README](../cs-foundation/lessons/clean-code/README.md)

## Where things stand (2026-12-05)

| Area | Status |
|---|---|
| **CS Foundation** sidebar section | The dated learning path: Dashboard, This week, Plan, Learn (SQL lessons), Review, Journal |
| **Deep Concepts** sidebar section | Clean Code page. Built for more intensive, self-paced skills |
| Python exercise engine (`pybox.py`) | Runs code against `test_*` functions in a separate process with a 3 s limit. There are 13 smell checks, which analyse the code without running it |
| Clean Code chapters | **3 of 17 interactive** (ch. 2, 3, 4). Ch. 1, 5–13 and 17 are outlines (reading only). Ch. 14–16 are summarised in ch. 17 |

## Done

- [x] **AI tutor (floating chat).** A *Tutor* button on every page opens a chat answered by the local `claude` CLI, on the subscription and not the API. You can pick the model per question, it sees the open lesson and exercise, and chats are saved in `tutor_chats.json`. Code: `tracker/tutor.py`.

## 1. Quick fixes (small, do first)

- [ ] **The "Outline: exercises coming" badge is confusing.** Rename it to "Reading only" or "Outline (no exercises yet)" in `lesson_list` in `tracker/learn.py`.
- [ ] **The Tab key doesn't indent in the code editor.** It moves focus instead, so you have to type 4 spaces. Options:
  - (a) Add the `streamlit-code-editor` package (syntax highlighting, Tab, line numbers). The run command becomes `uv run --with streamlit --with streamlit-code-editor …`.
  - (b) Keep the text area and add a caption "Use 4 spaces to indent".
  - Option (a) is recommended once you write a lot of code here.
- [ ] Show a **"x / 17 chapters interactive"** progress line at the top of the Clean Code page.

## 2. Clean Code: next chapters to make interactive

Turning an outline into an interactive lesson takes four steps:
1. Add `quiz` and `py-exercise` blocks to its `cc-XX-*.md` file.
2. Remove `draft: true`.
3. Open the lesson. Red errors at the top mean a solution or starter is wrong.
4. Update the roadmap table in the clean-code README.

Each chapter below lists ideas for quizzes and exercises, and any **new check** the engine needs. "Refactor" exercises must keep the public function names, so the tests pass on the starter too.

### Ch. 7 Error Handling (do first: it builds on ch. 3)

- **Quizzes:**
  - Which exception message gives useful context?
  - `return None` vs. an empty list vs. raising.
  - Is a bare `except:` ever OK?
- **Exercises:**
  - *Refactor*: a function that returns `None` for "no results", and callers that check for it. Change it to return `[]`. The tests call the caller.
  - *Spec*: wrap a fake third-party client that raises three different errors into **one** `StorageError`, chained with `raise … from err`. The tests check `__cause__`.
  - *Spec*: the Special Case pattern. `expenses_for(employee)` returns a `PerDiem` object instead of raising when nothing has been filed.
  - *Refactor*: replace `except Exception: pass` with a specific exception.
- **New checks:**
  - `no_bare_except`: a bare `except:` or `except Exception:` that only does `pass`.
  - `no_return_none`: an explicit `return None` in a function that also returns values.

### Ch. 6 Objects and Data Structures

- **Quizzes:**
  - Is this an object or a data structure?
  - Which line breaks the Law of Demeter?
  - Adding a new type vs. adding a new function: which design makes each one easy?
- **Exercises:**
  - *Refactor*: a train wreck `ctx.options.scratch_dir.absolute_path` used to build a file path. Move the behaviour into `Context.create_scratch_file(name)`. The tests call the top-level function.
  - *Spec*: hide the data. `Vehicle` exposes `fuel_percent_remaining()` (a `@property` is fine) instead of `gallons` and `capacity`.
  - *Spec*: a frozen `@dataclass` DTO for an API response, plus a function that turns a dict into the DTO.
- **New check:**
  - `max_chain N`: attribute or call chains longer than N (`a.b.c.d` or `a().b().c()`). This is the Law of Demeter.

### Ch. 10 Classes

- **Quizzes:**
  - How many reasons to change does this class have?
  - Which group of methods wants to be its own class (low cohesion)?
  - Open–Closed: what changes when a new report type is added?
- **Exercises:**
  - *Refactor*: split a `ReportManager` that loads data, computes stats and formats HTML into three classes. Keep `ReportManager.render()` as a thin facade so the tests still pass.
  - *Spec*: a `Portfolio` that receives a `StockExchange` (`typing.Protocol`) through `__init__`. The tests pass in a fake exchange (dependency injection).
  - *Refactor*: replace `if report_type == …` inside one class with one small class per type (Open–Closed).
- **New checks:**
  - `max_methods N`: methods per class.
  - `max_class_lines N`
  - Maybe `min_classes N`.

### Later chapters

| Chapter | Exercise idea | Engine need |
|---|---|---|
| 9 Unit Tests | **You write the tests**: the learner writes `test_*` functions for a given function. Check them against **mutants** (deliberately broken versions). Good tests must fail on every mutant | New exercise kind `kind: tests` (tests ↔ code roles swapped) |
| 1 Clean Code, 5 Formatting | Quizzes only. Ch. 5 could have one "format this" exercise | A `max_line_length N` check |
| 8 Boundaries | Wrap a fake library behind your own small class, plus a "learning test" | none |
| 11 Systems, 12 Emergence | Quizzes, plus one dependency-injection exercise (move construction to `main()`) | none |
| 13 Concurrency | Quizzes. Possibly a `ThreadPoolExecutor` exercise | Check that the 3 s limit is enough |
| 17 Smells | A **mixed review**: random smelly snippets from every chapter | A "random quiz" mode |

## 3. App features to consider

- [ ] **Spaced repetition for lessons.** Show "Redo from starter" reminders 1 week, then 1 month, after an exercise is solved. Feed them into the **Review** page next to the journal flashcards.
- [ ] **Python sandbox** (`py-sandbox` block): a free editor that runs code without grading, like `sql-sandbox`.
- [ ] **Solved without the solution** badge. Progress already records `viewed_solution`; show it on the card ("solved on your own").
- [ ] **A Deep Concepts overview page** when there is more than one skill: one card per skill, with its progress.
- [ ] **Tests for the app itself**:
  - `pybox` (timeouts, smell rules)
  - `lessons` (parsing)
  - an author check that every lesson's `check_lesson()` returns no problems
  - Run them with `uv run --with pytest --with streamlit pytest cs-foundation/tracker`.

## 4. New Deep Concepts sections (ideas)

Each one reuses the same lesson engine. To add one:
1. Create a `lessons/<section>/` folder with `section: <section>` in the front matter.
2. Add an entry to `SECTIONS` and a page function in `tracker/learn.py`.
3. Add a `st.Page` under `"Deep Concepts"` in `tracker/app.py`.

| Section | Source to follow | Fits the engine? |
|---|---|---|
| Refactoring (Martin Fowler) | Catalogue of refactorings | ✅ Refactor exercises |
| Design patterns in Python | Strategy, Factory, Adapter, Observer… | ✅ Spec exercises + quizzes |
| Pythonic Python | Iterators, generators, context managers, decorators, dataclasses | ✅ Spec exercises |
| Data structures and algorithms | Complexity, hashing, trees, graphs | ✅ Spec exercises (add a performance check later) |
| Testing with pytest | Fixtures, parametrize, mocking | Needs `kind: tests` (see ch. 9) |
| SQL performance | Indexes, query plans | Uses the existing SQL engine |

## How to ask Claude to continue

Use prompts like:
- "Make Clean Code chapter 7 interactive, following `docs/learning-app-roadmap.md`."
- "Do the quick fixes in section 1 of the roadmap."

After each item, tick its box here and update the [clean-code README](../cs-foundation/lessons/clean-code/README.md) roadmap table.
