# Learning app roadmap

This is the plan for improving the learning app (`cs-foundation/tracker/`). Pick one item at a time, build it, and tick it off here.

**Related files**
- App: [tracker README](../cs-foundation/tracker/README.md)
- Lesson format: [lessons README](../cs-foundation/lessons/README.md)
- Clean Code roadmap: [clean-code README](../cs-foundation/lessons/clean-code/README.md)
- FastAPI Microservices roadmap: [fastapi-microservices README](../cs-foundation/lessons/fastapi-microservices/README.md)

## Where things stand (2026-12-27)

| Area | Status |
|---|---|
| **CS Foundation** sidebar section | The dated learning path: Dashboard, This week, Plan, Learn, Review, Journal |
| Learn lessons (one per path week) | **Phase 0 done** (weeks 1–2), **Phase 1 weeks 1–4 done** (round 2), plus the SQL lesson for Phase 2 week 2. The rest is planned in [section 5](#5-learning-path-lessons-cs-foundation--learn) |
| **Deep Concepts** sidebar section | Clean Code, FastAPI Microservices and Acquire a Codebase pages. Built for more intensive, self-paced skills |
| Python exercise engine (`pybox.py`) | Runs code against `test_*` functions in a separate process with a 3 s limit. There are 13 smell checks, which analyse the code without running it. A `timeout_message:` key explains performance-test timeouts. A `packages:` key allows third-party packages, with a 10 s limit |
| Clean Code chapters | **3 of 17 interactive** (ch. 2, 3, 4), shown at the top of the page. Ch. 1, 5–13 and 17 are outlines (reading only). Ch. 14–16 are summarised in ch. 17 |
| FastAPI Microservices chapters | **All 11 interactive**. Ideas for later are in [section 2b](#2b-fastapi-microservices-ideas-for-later) |

## Done

- [x] **Deep Concepts → FastAPI Microservices, round 4: complete** (2026-12-27). Ch. 10–11 are interactive (11 quizzes, 8 exercises, 2 challenges): importing files you can't trust, reports with gaps, a cache without stampedes, `WITH RECURSIVE` for fraud questions; Prometheus labels, trace ids by hand, liveness and readiness, `X-Forwarded-For`. The last challenge puts the bank API into Docker Compose with NGINX and Jaeger. New in the engine: packages are imported once before the time limit starts, because the first import of pandas takes over 10 seconds.
- [x] **Deep Concepts → FastAPI Microservices, round 3** (2026-12-27). Ch. 7–9 are interactive (14 quizzes, 12 exercises, 3 challenges): password hashes, JWTs, scopes and object ownership; `gather`, jobs with a worker, idempotent events and SSE; CORS, streamed CSV, OpenAPI and an exercise where **the learner writes the tests** (checked against broken versions, with no new engine feature). The chapter 8 challenge uses Kafka in Docker.
- [x] **Deep Concepts → FastAPI Microservices, round 2** (2026-12-27). Ch. 4–6 are interactive (10 quizzes, 12 exercises, 3 challenges): settings, calling other services, a gateway and logging; SQLAlchemy 2.1 with transactions, races and N+1; MongoDB with `mongomock` standing in for the server. The challenges use PostgreSQL and MongoDB in Docker.
- [x] **One start command** (2026-12-27). The packages are listed in `cs-foundation/tracker/requirements.txt`, so a new `packages:` name needs one line there and no new command.
- [x] **Deep Concepts → FastAPI Microservices, round 1** (2026-12-27). *Building Python Microservices with FastAPI*, updated from 2022 to today's FastAPI. Ch. 1–3 are interactive (10 quizzes, 12 exercises, 3 challenges that build one bank API), ch. 4–11 are outlines. Content: [lessons/fastapi-microservices/](../cs-foundation/lessons/fastapi-microservices/README.md).
- [x] **Engine: `packages:`** for `py-exercise` (2026-12-27). Exercises can use third-party packages that are installed in the app's own Python. A missing package shows the start command to use, instead of failed tests.
- [x] **Deep Concepts → Acquire a Codebase** (2026-12-26). Taking over someone else's program in seven steps, each demonstrated on a real project, plus a cheat sheet. Content: [lessons/acquire-codebase/](../cs-foundation/lessons/acquire-codebase/README.md). New in the engine: a `diagram` block (Graphviz) and sections shown as a row of steps (`STEP_SECTIONS`).
- [x] **Data Job section → Roadmap page** (2026-12-13). A new sidebar group with a market-demand tab (senior data/AI postings at Techcombank, FPT and bank AI teams, ITviec salaries) and a staged, tickable career roadmap (Stage 0 → Senior DA/AE → DE → AI engineer). Content: [cs-foundation/data-job/roadmap.md](../cs-foundation/data-job/roadmap.md). Code: `tracker/jobs.py`; ticks in `progress.json` under `jobs`.
- [x] **AI tutor (floating chat).** A *Tutor* button on every page opens a chat answered by the local `claude` CLI, on the subscription and not the API. You can pick the model per question, it sees the open lesson and exercise, and chats are saved in `tutor_chats.json`. Code: `tracker/tutor.py`.
- [x] **`challenge` block.** A checklist for work outside the app (terminal, Git, project tasks). The learner ticks each step, and the challenge counts toward lesson progress once every step is ticked. Format: [lessons README](../cs-foundation/lessons/README.md#challenge-work-outside-the-app-ticked-off-by-the-learner).
- [x] **Quick fixes** (2026-12-13):
  - The outline badge now reads **Reading only**.
  - **Tab / Shift+Tab** indent and dedent by 4 spaces in the code editors (Esc, then Tab, leaves the editor). This is a small script in `learn.py` (`EDITOR_JS`), with no new package.
  - The Clean Code page shows **"x / 17 chapters interactive"**.
- [x] **Round 2: Phase 1 weeks 1–4** (2026-12-13), each with its CS50x problem set as a `challenge`, 3–4 `py-exercise`s, quizzes, the theory Output, the project-track week and the NeetCode thread:
  - [p1-w1-data-representation.md](../cs-foundation/lessons/p1-w1-data-representation.md): base conversion, a 32-bit int simulator, a UTF-8 encoder, Caesar
  - [p1-w2-memory.md](../cs-foundation/lessons/p1-w2-memory.md): a call-stack simulator, two aliasing bugs, deep copy, Recover's JPEG finder
  - [p1-w3-big-o-search-sort.md](../cs-foundation/lessons/p1-w3-big-o-search-sort.md): binary search and merge sort with **performance tests** (only O(log n) / O(n log n) finish in 3 s), comparison counting
  - [p1-w4-linear-structures.md](../cs-foundation/lessons/p1-w4-linear-structures.md): linked list, balanced brackets (stack), a queue from two stacks (performance test), a hash map with chaining and resizing
- [x] **Engine: `timeout_message:`** for `py-exercise` (2026-12-13). It replaces "Is there an infinite loop?" when a correct but slow solution runs out of time.
- [x] **Code in quiz questions** (2026-12-13): fence multi-line snippets with `~~~python`, because a line of backticks ends the quiz block. Documented in the lessons README.
- [x] **Phase 0 lessons**: [p0-w1-shell-and-scripting.md](../cs-foundation/lessons/p0-w1-shell-and-scripting.md) and [p0-w2-git-and-debugging.md](../cs-foundation/lessons/p0-w2-git-and-debugging.md) (2026-12-05).

## 1. Quick fixes (small, do first)

All done (2026-12-13), see *Done* above.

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
| 9 Unit Tests | **You write the tests**: the learner writes `test_*` functions for a given function. Check them against **mutants** (deliberately broken versions). Good tests must fail on every mutant | None: copy the pattern of *You write the tests* in [fa-09](../cs-foundation/lessons/fastapi-microservices/fa-09-other-advanced-features.md) |
| 1 Clean Code, 5 Formatting | Quizzes only. Ch. 5 could have one "format this" exercise | A `max_line_length N` check |
| 8 Boundaries | Wrap a fake library behind your own small class, plus a "learning test" | none |
| 11 Systems, 12 Emergence | Quizzes, plus one dependency-injection exercise (move construction to `main()`) | none |
| 13 Concurrency | Quizzes. Possibly a `ThreadPoolExecutor` exercise | Check that the 3 s limit is enough |
| 17 Smells | A **mixed review**: random smelly snippets from every chapter | A "random quiz" mode |

## 2b. FastAPI Microservices: ideas for later

All 11 chapters are interactive. To keep them right:

- **Check the *Book vs today* tables about once a year.** The libraries change quickly. Read the FastAPI release notes since the last check (2026-12-27: FastAPI 0.168), and open every lesson once: red errors at the top mean that something has changed.
- **More exercises, if a topic needs practice:** a safe formula reader with `ast` (ch. 10), a GraphQL DataLoader with Strawberry (ch. 10), a circuit breaker (ch. 4).

## 3. App features to consider

- [ ] **Spaced repetition for lessons.** Show "Redo from starter" reminders 1 week, then 1 month, after an exercise is solved. Feed them into the **Review** page next to the journal flashcards.
- [ ] **Python sandbox** (`py-sandbox` block): a free editor that runs code without grading, like `sql-sandbox`.
- [ ] **Solved without the solution** badge. Progress already records `viewed_solution`; show it on the card ("solved on your own").
- [ ] **A Deep Concepts overview page** when there is more than one skill: one card per skill, with its progress.
- [ ] **Tests for the app itself**:
  - `pybox` (timeouts, smell rules)
  - `lessons` (parsing)
  - an author check that every lesson's `check_lesson()` returns no problems
  - Run them with `uv run --with pytest --with-requirements cs-foundation/tracker/requirements.txt pytest cs-foundation/tracker`.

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
| Testing with pytest | Fixtures, parametrize, mocking | Works today: use the pattern of *You write the tests* (see ch. 9) |
| SQL performance | Indexes, query plans | Uses the existing SQL engine |

## 5. Learning-path lessons (CS Foundation → Learn)

One interactive lesson per study week of the [learning path](../cs-foundation/learning-path.md), like the Clean Code lessons, so the Plan page isn't just a reading list. Buffer weeks get no lesson.

**How each lesson is built.** Follow "Anatomy of a path lesson" in the [lessons README](../cs-foundation/lessons/README.md#anatomy-of-a-path-lesson):
1. Read and watch: the exact chapters or sections to cover.
2. **The material's own exercises**: if the resource has exercises, pick the useful ones and list them in a `challenge`. If it has none, say so, and the lesson's own exercises fill the gap.
3. Concept sections with `quiz` blocks, plus `py-exercise` / `sql-exercise` wherever the idea can be rebuilt in code.
4. Challenges: off-app practice, the theory **Output**, and the week's **project-track** tasks.
5. Recall questions.

**Rules for every round:**
- **Write a few weeks ahead**, not a whole phase at once. Lessons stay in step with how the previous weeks went.
- **Check the resource's current edition first.** Missing Semester 2026 renumbered its lectures, and the plan pointed at the wrong ones.
- **Check every material-exercise note below** against the real resource. They are from memory and marked *(verify)*.
- **File name**: `p<phase>-w<week>-<topic>.md`, where `week` is the week inside the phase (so the *This week* page links to it).
- **Done when** the lesson opens with no red errors at the top, and `check_lesson()` returns no problems.

**What the exercise engines can and can't do today:**

| Engine | Good for | Limits (see "Engine work" below) |
|---|---|---|
| `py-exercise` | Rebuilding an idea in stdlib Python: algorithms, data structures, parsers, protocols, simulations | Stdlib by default. Other packages need a `packages:` line **and** a line in `cs-foundation/tracker/requirements.txt` (so far: FastAPI, `pydantic-settings`, SQLAlchemy, PyMongo, `mongomock`). One process, 3 s (10 s with packages), empty folder |
| `sql-exercise` | Queries over a small dataset | **SQLite**, not Postgres: no `EXPLAIN ANALYZE`, MVCC, roles or Postgres-only functions |
| `challenge` | Anything outside the app: terminal, Docker, AWS, Airflow, dbt, the `quizlab` repo | Self-reported, not checked |
| `quiz` | Concepts, trade-offs, reading output (plans, logs, `curl -v`) | none |

### Phase 1: CS foundations (W4–W15, 12 lessons). Next up.

Mostly `py-exercise`, which suits this phase well. CS50x problem sets are in C: the learner does them on cs50.dev, and the lesson rebuilds the same idea in Python.

**Checked 2026-12-13** for round 2:
- **CS50x 2026**: Week 1 C, 2 Arrays, 3 Algorithms, 4 Memory, 5 Data Structures. Psets: 1 = Hello, Me, Mario less/more, Cash/Credit; 2 = Scrabble, Readability, Caesar/Substitution; 3 = Sort, Plurality, Runoff/Tideman; 4 = Volume, Filter less/more, Recover; 5 = Inheritance, Speller.
- ***Grokking Algorithms*, 2nd ed. (2024)**: 1 Intro (binary search, Big O), 2 Selection sort, 3 Recursion, 4 Quicksort, 5 Hash tables, 6 BFS, **7 Trees, 8 Balanced trees (AVL, B-trees)**, 9 Dijkstra, 10 Greedy, 11 DP, 12 k-NN, 13 Where to go next. Every chapter has exercises (answers at the back), but the exact numbering wasn't checked, so lessons list them by topic.
- **For round 3:** the plan's "Grokking ch. 6–9" for week 6 now covers BFS, trees, balanced trees and Dijkstra. Move ch. 7–8 to week 5 (trees), and give week 6 ch. 6 and 9 plus DFS and topological sort from another source. Ch. 10–11 for week 7 is unchanged.

| Wk | Lesson file | Material's own exercises | In-app exercise ideas | Challenges |
|---|---|---|---|---|
| 1 | `p1-w1-data-representation.md` **(done)** | CS50x Week 1–2 problem sets (C) | Binary/hex conversion by hand; UTF-8 encoder for one code point; `sys.getsizeof` quiz on why ints are objects | One CS50 pset; the notes Output |
| 2 | `p1-w2-memory.md` **(done)** | CS50x Week 4 pset | Simulate a stack of frames (call/return); reference vs copy quizzes (`list` aliasing, `copy.deepcopy`) | Stack vs heap diagram |
| 3 | `p1-w3-big-o-search-sort.md` **(done)** | Grokking ch. 1–4 exercises; CS50x Week 3 pset | Binary search; merge sort; count comparisons to *show* O(n log n); "guess the Big-O" quizzes | Big-O table for list/dict/set |
| 4 | `p1-w4-linear-structures.md` **(done)** | CS50x Week 5 pset; Grokking ch. 5 | Linked list; a stack and a queue on top of it; **hash map with chaining** (resize when the load factor is too high) | Explain why `dict` lookup is O(1) on average |
| 5 | `p1-w5-trees-tries-heaps.md` | NeetCode roadmap problems (Trees, Tries, Heap); Grokking 2nd ed. ch. 7–8 (trees, balanced trees) | BST insert/search/in-order; trie autocomplete (reuse for project wk 6); binary heap push/pop | Hand-draw insert/delete |
| 6 | `p1-w6-graphs.md` | Grokking 2nd ed. ch. 6 and 9 exercises (BFS, Dijkstra) | BFS shortest path; DFS cycle detection; **topological sort of an Airflow-like DAG**; Dijkstra with `heapq` | Notes on where DAGs appear later |
| 7 | `p1-w7-greedy-dp.md` | Grokking ch. 10–11; NeetCode 1-D DP | One problem three ways (brute → memo → table), with a big test only the fast versions pass in 3 s | Solve 1 DP problem 3 ways |
| 8 | `p1-w8-processes.md` | **OSTEP homework** (simulators: `process-run.py`, `scheduler.py`) *(verify)* | FIFO/SJF/RR scheduler simulator (turnaround and response times); quizzes on `ps` output | `fork`/`exec` notes; run the OSTEP simulators |
| 9 | `p1-w9-virtual-memory-io.md` | OSTEP homework for ch. 13–15, 39–40 *(verify)* | Address translation (base/bounds, then paging); a chunked file reader with a generator | Measure memory with `tracemalloc` |
| 10 | `p1-w10-concurrency.md` | OSTEP ch. 26–28 homework (`x86.py` race simulator) *(verify)* | Fix a race with `threading.Lock`; a producer/consumer with `queue.Queue`; `asyncio.gather` vs sequential timing | Threads vs processes vs asyncio table |
| 11 | `p1-w11-networking.md` | HPBN has no exercises, so the lesson fills the gap | Parse a DNS answer from bytes (`struct`); TCP vs UDP quizzes; a "read this `dig` output" quiz | Trace `dig` and `curl -v` line by line |
| 12 | `p1-w12-http-tls-web.md` | none | Parse a raw HTTP request; build a response with the right headers (feeds project wk 11) | "What happens when I type a URL" in ≤ 1 page |

### Phase 2: Databases (W17–W24, 8 lessons)

`sql-exercise` on SQLite for querying and constraints. Postgres-only topics (plans, MVCC, roles) are quizzes on real output pasted into the lesson, plus challenges run in the learner's Docker Postgres.

| Wk | Lesson file | Material's own exercises | In-app exercise ideas | Challenges |
|---|---|---|---|---|
| 1 | `p2-w1-normalization.md` | CS50 SQL problem sets for lectures 2 and 4 | Spot the normal-form violation; `CREATE TABLE` with constraints, checked by inserts that must fail | Normalize a messy table; QuizLab ERD |
| 2 | `p2-w2-sql-joins-groupby-windows.md` **(exists)** | Postgres docs have none | Extend it with CTEs and a **recursive CTE** (topic tree) | 5 window patterns from memory |
| 3 | `p2-w3-indexes.md` | Use The Index, Luke has a 3-minute test *(verify)* | B-tree search in Python (sorted keys, `bisect`); quizzes on composite-index column order; SQLite `EXPLAIN QUERY PLAN` before and after an index | Composite index explanation |
| 4 | `p2-w4-query-plans.md` | none | "Predict the cost driver" quizzes on real `EXPLAIN ANALYZE` output; nested-loop vs hash join written in Python | Read a real plan from the 1M-row seed |
| 5 | `p2-w5-transactions.md` | CMU 15-445 homework (concurrency control) *(verify)* | Simulate the anomalies with two "sessions" in Python; quizzes mapping anomalies to isolation levels | Reproduce a lost update in two `psql` windows |
| 6 | `p2-w6-storage-internals.md` | CMU 15-445 homework (storage, buffer pool) *(verify)* | LRU buffer pool (hit/miss counts); a slotted page in `bytes` | Explain why Postgres needs `VACUUM` |
| 7 | `p2-w7-scaling-oltp-olap.md` | CS50 SQL lecture 6 problem set | Hash vs range partitioning functions; row vs column storage quiz | OLTP vs OLAP one-pager |
| 8 | `p2-w8-security-orms.md` | SQLAlchemy tutorial has none | **SQL injection**: break an f-string query in `sqlite3`, then fix it with parameters | Least-privilege role plan |

### Phase 3: Backend (W26–W35, 10 lessons)

FastAPI and SQLAlchemy run inside `pybox` (add `packages: fastapi httpx2 sqlalchemy`). Mix both: rebuild an idea in stdlib Python when that explains it better, and use the real library when the skill is using it. The **FastAPI Microservices** page already covers much of weeks 1 to 4, so link to its lessons instead of repeating them.

| Wk | Lesson file | Material's own exercises | In-app exercise ideas | Challenges |
|---|---|---|---|---|
| 1 | `p3-w1-http-rest.md` | none | Status-code and REST-design quizzes; a pagination helper (cursor vs offset) | API style rules |
| 2 | `p3-w2-fastapi-pydantic.md` | FastAPI tutorial is code-along, with no exercises | A tiny validator that does by hand what Pydantic does; a dependency-injection quiz | Skeleton app; Swagger UI working |
| 3 | `p3-w3-orm-n-plus-one.md` | none | Count queries: a fake DB that records calls, showing N+1 and then a batched load | Fix one N+1 with `selectinload` |
| 4 | `p3-w4-layers-uow.md` | **Cosmic Python** exercises (code-along repo with exercise branches) *(verify)* | Repository + fake repository; service-layer tests with the fake | Layers diagram |
| 5 | `p3-w5-auth.md` | none | Salted password hashing with `hashlib.scrypt`; **an HMAC-signed token** (a mini JWT) with expiry; RBAC check | JWT vs session cookie |
| 6 | `p3-w6-testing-strategy.md` | Postman docs have none | Write tests against a mutant (use the pattern of *You write the tests* in fa-09, see Clean Code ch. 9) | Postman collection + CLI run |
| 7 | `p3-w7-caching.md` | none | LRU cache with TTL; a cache-aside function with invalidation | Measure p50/p95 latency before and after |
| 8 | `p3-w8-events-outbox.md` | Cosmic Python ch. 8–9, 11 exercises *(verify)* | Idempotent consumer (dedupe by `event_id`); outbox relay simulation | Explain the outbox pattern |
| 9 | `p3-w9-api-security.md` | none | Token-bucket rate limiter; input validation; OWASP API quizzes | Run the OWASP checklist |
| 10 | `p3-w10-observability.md` | none | JSON log formatter with a request id; percentile calculation (p95) | Logs vs metrics vs traces |

### Phase 4: DevOps & AWS (W37–W46, 10 lessons)

Mostly challenges plus quizzes on reading real output. Use in-app code only where an idea can be simulated.

| Wk | Lesson file | Material's own exercises | In-app exercise ideas | Challenges |
|---|---|---|---|---|
| 1 | `p4-w1-linux-admin.md` | TLCL has none | Quizzes: read `ps`/`ss`/`journalctl` output; parse `/etc/passwd`-style lines | Cheat sheet; `systemd` unit in a container |
| 2 | `p4-w2-docker-deep-dive.md` | none | Layer-cache quiz (which line invalidates the cache?); Dockerfile ordering exercise | Image size before/after; Trivy scan |
| 3 | `p4-w3-ci-cd.md` | none | A pipeline-stage order quiz; YAML workflow reading | Green CI badge |
| 4 | `p4-w4-aws-iam.md` | **AWS Skill Builder** knowledge checks *(verify)* | Policy evaluation simulator (explicit deny wins); role vs user quizzes | Account hardening + budget alarm |
| 5 | `p4-w5-vpc-networking.md` | Skill Builder labs *(verify)* | CIDR math: subnet contains an IP, split a /16 into /24s (`ipaddress` is allowed, but write it by hand once) | Draw the QuizLab VPC |
| 6 | `p4-w6-terraform.md` | Terraform tutorials are hands-on | Plan diff quiz (create/update/replace); dependency order as a topo sort (reuse Phase 1) | Remote state + VPC module |
| 7 | `p4-w7-ecs-rds.md` | AWS getting-started guides | ECS concepts quiz (cluster/service/task) | Public URL serving `/docs` |
| 8 | `p4-w8-deployments-12factor.md` | none | Rolling vs blue/green quizzes; config from env vars | 12-factor audit |
| 9 | `p4-w9-sre-slos.md` | none | Error budget calculator; SLI from a log sample | 2 SLOs + CloudWatch alarm |
| 10 | `p4-w10-security-cost.md` | Well-Architected has none | Monthly cost estimator for the stack | Threat list + cost plan; destroy/apply drill |

### Phase 5: Data engineering ★ (W48–W61, 14 lessons)

Rebuild the core ideas (idempotency, SCD, windows, dedupe) in Python/SQL. Airflow, dbt, Spark and Kinesis are challenges.

| Wk | Lesson file | Material's own exercises | In-app exercise ideas | Challenges |
|---|---|---|---|---|
| 1 | `p5-w1-de-lifecycle.md` | FoDE has none | Lifecycle-stage quizzes with QuizLab examples | Lifecycle map |
| 2 | `p5-w2-storage-encoding.md` | DDIA has none | Row vs column scan cost simulation; schema evolution (backward/forward-compatible quiz) | Why columnar is fast |
| 3 | `p5-w3-ingestion.md` | none | **Incremental extract with a watermark**, re-run safe | Ingestion patterns table |
| 4 | `p5-w4-lakes-table-formats.md` | Iceberg docs have none | Hive-style partition paths; a snapshot/manifest model of a table format | Table format vs plain Parquet |
| 5 | `p5-w5-orchestration.md` | Airflow tutorial is hands-on | DAG runner with retries (reuse topo sort); **backfill** that doesn't duplicate | Idempotency rules |
| 6 | `p5-w6-dimensional-modeling.md` | Kimball has case studies, not exercises | `sql-exercise`: star-schema queries; grain quizzes | Bus matrix |
| 7 | `p5-w7-scd.md` | none | **SCD type 2 merge** in Python and in SQL | SCD 1/2/3 examples |
| 8 | `p5-w8-dbt.md` | **dbt Fundamentals** course has hands-on steps *(verify)* | `ref()` graph ordering; materialization quizzes | dbt project runs on DuckDB |
| 9 | `p5-w9-data-quality.md` | none | Write the dbt-style tests (unique, not_null, relationships) as Python checks | Data-quality checklist; data CI |
| 10 | `p5-w10-batch-spark.md` | **DE Zoomcamp** batch homework *(verify)* | MapReduce word count with an explicit shuffle step | Explain a shuffle |
| 11 | `p5-w11-spark-performance.md` | Learning Spark has none | Skew simulation (partition sizes); broadcast vs shuffle join cost | Spark tuning checklist |
| 12 | `p5-w12-streaming.md` | DE Zoomcamp streaming homework *(verify)* | Tumbling-window aggregation; dedupe by `event_id` with at-least-once delivery | At-least-once vs exactly-once |
| 13 | `p5-w13-distributed-data.md` | none | Consistent hashing ring; quorum read/write quiz (R + W > N) | Where these show up on AWS |
| 14 | `p5-w14-serving-governance.md` | none | Pseudonymize PII with a keyed hash (HMAC) | PII and access plan |

### Phase 6: Data science & ML (W63–W72, 10 lessons)

Phase 6 can use NumPy and pandas through `packages:` (see "Engine work" below). Without them, use stdlib (`random`, `statistics`, `math`), which is enough for the stats weeks.

| Wk | Lesson file | Material's own exercises | In-app exercise ideas | Challenges |
|---|---|---|---|---|
| 1 | `p6-w1-probability-clt.md` | **Think Stats** chapter exercises *(verify)* | Simulate the CLT with `random`; expectation quizzes | CLT notebook |
| 2 | `p6-w2-inference-bootstrap.md` | Think Stats exercises | **Bootstrap CI** from scratch; p-value by permutation test | Bootstrap vs formula |
| 3 | `p6-w3-ab-testing.md` | Kohavi has none | Sample size calculator; a "peeking" simulation that shows false positives growing | A/B test plan |
| 4 | `p6-w4-linalg-gradient-descent.md` | 3Blue1Brown has a few puzzles; **ISLP ch. 3 applied exercises** | Gradient descent for a line fit, in pure Python | Derive the logistic loss gradient |
| 5 | `p6-w5-logistic-irt.md` | ISLP ch. 4 exercises | **Rasch model** probability and log-likelihood; difficulty vs % correct quiz | IRT explanation |
| 6 | `p6-w6-evaluation-leakage.md` | ISLP ch. 5; Hands-On ML ch. 2–3 exercises | AUC by hand; GroupKFold split by student (no leakage) | Leakage traps list |
| 7 | `p6-w7-trees-boosting-bkt.md` | ISLP ch. 8; Hands-On ML ch. 6–7 | Gini impurity and the best split; a BKT update step | Boosting vs bagging |
| 8 | `p6-w8-ml-lifecycle.md` | none | Experiment-tracking quiz; reproducibility (seeds) | Model-versioning rules |
| 9 | `p6-w9-unsupervised.md` | ISLP ch. 12 exercises | k-means from scratch (2-D points) | When clustering is meaningless |
| 10 | `p6-w10-production-ml.md` | none | **PSI drift metric**; training/serving skew quiz | Drift monitoring plan |

### Phase 7: AI engineering (W74–W85, 12 lessons)

Karpathy's videos are code-alongs, so the lesson says "build it from a blank file" and checks small pieces. LLM calls are challenges, or could use the existing tutor plumbing later.

| Wk | Lesson file | Material's own exercises | In-app exercise ideas | Challenges |
|---|---|---|---|---|
| 1 | `p7-w1-backprop.md` | Zero to Hero video exercises *(verify)* | A `Value` class with `+`, `*`, `tanh` and `backward()` (micrograd core) | Backprop on a 3-node graph |
| 2 | `p7-w2-language-models.md` | makemore exercises in the video descriptions *(verify)* | Bigram counts → probabilities → sampling; negative log-likelihood | What an embedding *is* |
| 3 | `p7-w3-attention.md` | none | Scaled dot-product attention on small lists (softmax by hand) | Own attention diagram |
| 4 | `p7-w4-prompting.md` | **Anthropic courses** have exercises *(verify)* | Prompt-template quizzes; spot the ambiguous prompt | Prompt checklist |
| 5 | `p7-w5-embeddings-vector-search.md` | none | Cosine similarity + brute-force top-k; chunking with overlap | Chunking trade-offs |
| 6 | `p7-w6-rag.md` | none | **Hybrid score fusion** (BM25 + vector, reciprocal rank fusion) | RAG failure taxonomy |
| 7 | `p7-w7-evals.md` | none | recall@k and MRR; judge agreement (Cohen's kappa) | Tutor eval plan |
| 8 | `p7-w8-structured-output-tools.md` | Claude API docs have none | Validate tool-call JSON against a schema; a tool dispatcher | Tools vs plain prompts |
| 9 | `p7-w9-agents.md` | none | Agent loop with a step limit and fake tools | Workflow vs agent |
| 10 | `p7-w10-finetune-vs-rag.md` | none | Decision quizzes | Decision tree for QuizLab |
| 11 | `p7-w11-cost-latency.md` | none | Cost-per-request calculator; cache-hit savings | Cost model |
| 12 | `p7-w12-llm-safety.md` | OWASP LLM Top 10 has none | Prompt-injection detector heuristics + their limits; PII scrubber | Tutor threat model |

### Phase 8: Capstone (W87–W94, 8 lessons)

Mostly challenges and quizzes. Week 4 can be a big `sql-exercise` and `py-exercise` drill lesson.

| Wk | Lesson file | Material's own exercises | In-app ideas | Challenges |
|---|---|---|---|---|
| 1 | `p8-w1-system-design-method.md` | **System Design Primer** practice questions | Back-of-the-envelope estimate quizzes | 6-step design template |
| 2 | `p8-w2-data-system-design.md` | DDIA practice prompts | none | 3 written designs |
| 3 | `p8-w3-ml-system-design.md` | Chip Huyen's ML interviews book questions | none | 2 written designs |
| 4 | `p8-w4-interview-drills.md` | **DataLemur**, LeetCode SQL 50 | 10 timed `sql-exercise` + 5 `py-exercise` drills, mixed from earlier phases | 20 timed problems |
| 5 | `p8-w5-behavioral.md` | none | STAR structure quiz | Story bank (8 stories) |
| 6–8 | `p8-w6…w8-*.md` | none | none | Mock interviews, writing, job-search checklists |

### Engine work these phases need

Do these just before the phase that needs them, not now.

- [ ] **`kind: tests` exercise** (optional: [fa-09](../cs-foundation/lessons/fastapi-microservices/fa-09-other-advanced-features.md) already does this without it. A kind of its own would hide the broken versions from the learner) (Phase 3 wk 6, Clean Code ch. 9): the learner writes the tests, and they are graded against mutants.
- [x] **Allowed packages in `pybox`**: done 2026-12-27 as the `packages:` key, for the FastAPI lessons. For Phase 6–7, write `packages: numpy` and add `numpy` to `cs-foundation/tracker/requirements.txt`.
- [x] **Performance test helper** (Phase 1 wk 3, 7): done 2026-12-13 as the `timeout_message:` key. Used in weeks 3 and 4.
- [ ] **Optional Postgres engine for `sql-exercise`** (Phase 2 wk 4–5): run against the learner's Docker Postgres when it's up, and fall back to SQLite.
- [ ] **Tests for the app**, including the "every lesson passes `check_lesson()`" check from section 3, before the lesson count grows past ~20.

### Rounds

| Round | Lessons | Write before |
|---|---|---|
| ✅ 1 | Phase 0 (wk 1–2) | done 2026-12-05 |
| ✅ 2 | Phase 1 wk 1–4 | done 2026-12-13 |
| 3 | Phase 1 wk 5–8 | 2027-01-18 |
| 4 | Phase 1 wk 9–12 | 2027-02-15 |
| 5 | Phase 2 (8) | 2027-03-22 |
| 6 | Phase 3 (10) | 2027-05-24 |
| 7 | Phase 4 (10) | 2027-08-09 |
| 8 | Phase 5 (14, in 2–3 batches) | 2027-10-25 |
| 9 | Phase 6 (10) | 2028-02-07 |
| 10 | Phase 7 (12) | 2028-04-24 |
| 11 | Phase 8 (8) | 2028-07-24 |

## How to ask Claude to continue

Use prompts like:
- "Make Clean Code chapter 7 interactive, following `docs/learning-app-roadmap.md`."
- "Do the quick fixes in section 1 of the roadmap."
- "Write round 2 of the learning-path lessons (section 5 of the roadmap)."

After each item, tick its box here and update the [clean-code README](../cs-foundation/lessons/clean-code/README.md) roadmap table (Clean Code) or the **Rounds** table above (path lessons).
