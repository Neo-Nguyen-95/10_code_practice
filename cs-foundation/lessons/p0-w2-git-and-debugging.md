---
title: Git from the inside, debugging and profiling
phase: 0
week: 2
minutes: 120
summary: See what commits, branches and HEAD really are by rebuilding Git's data model in Python, then find bugs and slow code with a method instead of guessing.
---

## How to use this lesson

Most Git confusion comes from learning commands before the model. The model is small: **Git is a key-value store of content-addressed objects, plus a few named pointers into it.** Once you can draw it, `merge`, `rebase`, `reset` and "detached HEAD" stop being scary. This week you rebuild that model in Python, and you check your code against the real `git`.

The second half is about **debugging and profiling**: finding why code is wrong, and why it is slow, with evidence instead of guesses.

Order: read → the material's exercises → concept sections (checks + Python) → challenges.

## Read and watch

| Resource | What to focus on |
|---|---|
| [Missing Semester 2026, lecture 5: Version control and Git](https://missing.csail.mit.edu/2026/version-control/) | The data model section (blobs, trees, commits, references). Watch it before Pro Git |
| [Pro Git, ch. 1–3](https://git-scm.com/book/en/v2) | Ch. 1.3 *What is Git?*; ch. 2 (basics: staging, `log`, undoing things, remotes); ch. 3 (branching, merging, **3.6 Rebasing**, including "The Perils of Rebasing") |
| [Missing Semester 2026, lecture 4: Debugging and profiling](https://missing.csail.mit.edu/2026/debugging-profiling/) | Printf debugging vs logging, debuggers, static analysis, profilers, benchmarking |

> In the 2026 edition, Git is lecture 5 and debugging is lecture 4. The plan's old "lectures 6–7" numbering was from the 2020 edition. The [2020 debugging lecture](https://missing.csail.mit.edu/2020/debugging-profiling/) has Python-specific profiling exercises, used below.

**Pro Git has no exercises.** That's what the Git sections and challenges of this lesson are for.

## The material's own exercises

```challenge
title: Missing Semester Git exercises
From the *Exercises* in [lecture 5](https://missing.csail.mit.edu/2026/version-control/):
- [ ] 2: clone the class repo and explore its history: the graph, who last changed `README.md`, and the commit message for the `collections:` line in `_config.yml` (hint: `git log -p`, `git blame`)
- [ ] 3: commit a "secret" file, then remove it from the history completely
- [ ] 4: `git stash`, then look at `git log --all --oneline`. Where did the stash go?
- [ ] 5–6: add a `git graph` alias and a global gitignore (`.DS_Store`, `.venv/`, `__pycache__/`)
- [ ] 8: create the salty/sweet merge conflict and resolve it
> Exercise 3 is why committing a password is serious: removing it from history means rewriting every later commit, and anyone who cloned before still has it. Rotate the secret instead of only deleting it.
```

```challenge
title: Missing Semester debugging and profiling exercises
Some 2026 exercises need Linux or C tools, so on a Mac do these:
- [ ] 2026 debugging 1: find the bug in the merge sort with a debugger. Write it in Python and use `breakpoint()` / `pdb`
- [ ] 2026 debugging 5: paste a cryptic error into an LLM and **check** its explanation against the docs
- [ ] 2026 profiling 3: benchmark two implementations with `hyperfine` (`brew install hyperfine`)
- [ ] 2026 profiling 5: start `python -m http.server 4444`, then from another terminal find it with `lsof -i :4444` and stop it with `kill`
- [ ] 2020 debugging 2 + profiling 5–6: the `pdb` tutorial, then `python -m cProfile -s cumtime` on insertion sort vs quicksort, and recursive Fibonacci with and without `functools.cache`
```

## 1. Objects: Git stores snapshots, addressed by their content

Git's database (`.git/objects`) holds three kinds of objects:

- **blob**: the contents of one file (no name, no permissions)
- **tree**: a folder, as a list of `(mode, name, object id)` entries pointing to blobs and other trees
- **commit**: a pointer to one top-level tree (the **snapshot**), plus the **parent** commit(s), the author, the date and the message

Every object's id is the **SHA-1 hash of its content**. For a blob, Git hashes a small header plus the bytes:

```
sha1( b"blob " + <number of bytes> + b"\0" + <file bytes> )
```

Consequences you can rely on:

- **The same content gives the same id**, on every machine. Ten copies of a file are stored once.
- **Changing anything changes the id**: the file's blob, so its tree, so the commit. A commit id therefore pins down the *entire* history behind it, and you can't change an old commit quietly.
- A commit is a **snapshot, not a diff**. `git show` computes the diff when you ask for it.

```quiz
You rename `notes.txt` to `todo.txt` without changing its contents, and commit. What happens in the object database?
- [ ] A new blob is stored, because the file name changed
- [x] The blob is reused (same content, same id); a new tree records the new name, and a new commit points to that tree
- [ ] Git stores a "rename" diff
- [ ] Nothing changes, so Git refuses to commit
> Names live in **trees**, not blobs. That's also why Git "detects" renames afterwards, by noticing that the same blob moved, instead of recording them.
```

```quiz
Why can't someone change an old commit's message without everyone noticing?
- [ ] Git locks old commits
- [x] The message is part of the commit's content, so the commit gets a new id, and so does every commit after it (their parent ids change)
- [ ] GitHub keeps a backup of the original
- [ ] Commit messages are stored outside the object database
> Each commit contains its parent's id, so ids form a hash chain, the same idea as a blockchain. `git commit --amend` and `rebase` don't edit commits. They create new ones and move a pointer.
```

```py-exercise
title: Compute a blob id like Git
hint: Encode the text first: `data = text.encode("utf-8")`.
hint: The header is `b"blob " + str(len(data)).encode() + b"\0"`. The length is the number of **bytes**, not characters.
hint: `hashlib.sha1(header + data).hexdigest()`
Write `blob_id(text)`. It returns the 40-character hex id that `git hash-object` gives a file containing `text` (encoded as UTF-8).

The expected values in the tests come from the real `git`. After solving it, check one yourself: `printf 'hello\n' | git hash-object --stdin`.
--- starter
import hashlib


def blob_id(text):
    ...
--- tests
def test_hello():
    assert blob_id("hello\n") == "ce013625030ba8dba906f756967f9e9ca394464a"


def test_empty_file():
    assert blob_id("") == "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"


def test_a_question():
    assert blob_id("What is the basic unit of life?") == "ad0da8b296bd8c2860efe48c8eea5b73bb06ed86"


def test_length_counts_bytes_not_characters():
    assert blob_id("Điện trở") == "0bd2079cf9dc324431757590b6bb79ff59955619"
--- solution
import hashlib


def blob_id(text):
    data = text.encode("utf-8")
    header = b"blob " + str(len(data)).encode() + b"\0"
    return hashlib.sha1(header + data).hexdigest()
```

## 2. References: branches and HEAD are just pointers

Objects are immutable. What changes are **references**: small files holding a commit id.

- A **branch** (`refs/heads/main`) is a movable pointer to a commit. Committing on a branch creates a new commit whose parent is the old tip, then moves the branch to it. That's all a branch is: creating one costs 41 bytes.
- **HEAD** says "where you are". Normally it points to a *branch* (`ref: refs/heads/main`), and that branch moves when you commit.
- **Detached HEAD**: HEAD points straight to a *commit* (after `git checkout <id>` or a tag). New commits there belong to no branch. Once you switch away, nothing refers to them, unless you create a branch first (`git switch -c rescue`).
- The **staging area** (index) is the tree for your *next* commit, being built up: `git add` copies a file's current contents into it.

History is a **DAG** (directed acyclic graph): each commit points to its parent(s). A merge commit has two parents. The first parent is the branch you were on.

The next three exercises use this history, written as `{commit: [parents]}`, first parent first:

```
A --- B --- C ------- M      main  (M = merge of feature into main)
             \       /
              D --- E        feature
```

```quiz
You run `git checkout C` (a commit id, not a branch), make a commit `X`, then `git switch main`. What happened to `X`?
- [ ] It was added to `main`
- [ ] Git deleted it immediately
- [x] It still exists in the object database, but no branch points to it; you can find it with `git reflog` and save it with `git branch rescue <id>`
- [ ] It was merged into `feature`
> In detached HEAD nothing moves a branch when you commit. Unreachable commits stay for a while (about 30 days by default) before garbage collection, and `git reflog` lists everywhere HEAD has been.
```

```quiz
What is the difference between `git add` and `git commit`?
- [ ] `add` uploads to GitHub, and `commit` saves locally
- [x] `add` puts the file's current contents (a blob) into the staging area; `commit` turns the staging area into a tree, writes a commit pointing to it, and moves the branch
- [ ] `add` is only needed for new files
- [ ] There's no difference; `commit -a` proves it
> That's why editing a file *after* `git add` leaves the old version staged: `git status` then shows the file as both staged and modified. Nothing goes over the network until `git push`.
```

```py-exercise
title: Walk the history like `git log --first-parent`
hint: Start at `head`. While the current commit exists, append it, then move to its first parent.
hint: A root commit has no parents (`[]`): that's where the loop ends.
Write `first_parent_log(commits, head)`. `commits` maps each commit id to its list of parent ids (first parent first). Return the list of ids from `head` back to the root, following only **first** parents. That is the history of the branch itself, the way `git log --first-parent` shows it.
--- starter
def first_parent_log(commits, head):
    ...
--- tests
COMMITS = {"A": [], "B": ["A"], "C": ["B"], "D": ["B"], "E": ["D"], "M": ["C", "E"]}


def test_main_after_the_merge():
    assert first_parent_log(COMMITS, "M") == ["M", "C", "B", "A"]


def test_feature_branch():
    assert first_parent_log(COMMITS, "E") == ["E", "D", "B", "A"]


def test_root_commit():
    assert first_parent_log(COMMITS, "A") == ["A"]
--- solution
def first_parent_log(commits, head):
    history = []
    current = head
    while current is not None:
        history.append(current)
        parents = commits[current]
        current = parents[0] if parents else None
    return history
```

## 3. Merge, fast-forward and rebase

When you merge branch `other` into your current branch:

- **Fast-forward**: if your current commit is an **ancestor** of `other`, nothing needs combining. Git just moves your branch pointer forward. No new commit.
- **Three-way merge**: otherwise, Git finds the **merge base** (the nearest common ancestor) and combines the two sets of changes made since then into a new merge commit with two parents. A **conflict** happens when both sides changed the same lines.
- **Rebase** replays your commits, one by one, on top of the other branch. It makes *new* commits (new ids) and gives a straight history. The rule from Pro Git: **don't rebase commits that others already have.** Their copies keep the old ids.

```quiz
`main` is at `C`, and `feature` is at `E` (see the drawing above). Which merges are fast-forwards?
- [ ] Merging `feature` into `main`
- [x] Merging `main` into a branch that is still at `B`
- [ ] Both
- [ ] Neither; Git always creates a merge commit
> `B` is an ancestor of `C`, so a branch at `B` can just move forward to `C`. `C` is *not* an ancestor of `E` (they split at `B`), so merging `feature` into `main` needs a real merge (or a rebase first). `git merge --no-ff` creates a merge commit even when a fast-forward is possible.
```

```quiz
You rebased `feature` onto `main`, and `git push` is now rejected. Why, and what's the safe fix?
- [ ] The remote is down; try again
- [x] Rebase created new commits, so the remote branch has commits yours no longer contains; if **only you** use the branch, `git push --force-with-lease` is safe
- [ ] You must merge `main` into `feature` again
- [ ] Delete the remote repo
> `--force-with-lease` overwrites the remote branch only if it is still where you last saw it, so you can't wipe out a colleague's push. On a shared branch, merge instead of rebasing.
```

```py-exercise
title: Can it fast-forward?
hint: Collect every commit reachable from `descendant` by following *all* parents, not only the first one.
hint: Use a stack (or a queue) and a `seen` set, so a commit reachable two ways is visited once.
hint: Then `ancestor in seen`. A commit counts as its own ancestor, like `git merge-base --is-ancestor`.
Write two functions:

- `reachable(commits, start)` returns the **set** of every commit reachable from `start`, following all parents. It includes `start`.
- `is_ancestor(commits, ancestor, descendant)` returns `True` if `ancestor` is reachable from `descendant`. That's exactly the condition for fast-forwarding a branch at `ancestor` to `descendant`.
--- starter
def reachable(commits, start):
    ...


def is_ancestor(commits, ancestor, descendant):
    ...
--- tests
COMMITS = {"A": [], "B": ["A"], "C": ["B"], "D": ["B"], "E": ["D"], "M": ["C", "E"]}


def test_reachable_follows_both_parents_of_a_merge():
    assert reachable(COMMITS, "M") == {"M", "C", "B", "A", "D", "E"}
    assert reachable(COMMITS, "E") == {"E", "D", "B", "A"}


def test_fast_forward_possible():
    assert is_ancestor(COMMITS, "B", "C")
    assert is_ancestor(COMMITS, "E", "M")


def test_diverged_branches():
    assert not is_ancestor(COMMITS, "C", "E")
    assert not is_ancestor(COMMITS, "M", "A")


def test_commit_is_its_own_ancestor():
    assert is_ancestor(COMMITS, "C", "C")
--- solution
def reachable(commits, start):
    seen = set()
    stack = [start]
    while stack:
        commit = stack.pop()
        if commit not in seen:
            seen.add(commit)
            stack.extend(commits[commit])
    return seen


def is_ancestor(commits, ancestor, descendant):
    return ancestor in reachable(commits, descendant)
```

```py-exercise
title: Find the merge base
hint: The common ancestors are `reachable(commits, a) & reachable(commits, b)`.
hint: The *best* one isn't an ancestor of any other common ancestor: no other common commit has it in its history.
hint: For each candidate, check `any(candidate in reachable(commits, other) for other in common if other != candidate)`.
Write `merge_base(commits, a, b)`. It returns the nearest common ancestor of `a` and `b`, the commit `git merge-base a b` prints. You can assume there is exactly one best answer. Define `reachable` again (or copy it from the last exercise): each exercise runs on its own.
--- starter
def reachable(commits, start):
    ...


def merge_base(commits, a, b):
    ...
--- tests
COMMITS = {"A": [], "B": ["A"], "C": ["B"], "D": ["B"], "E": ["D"], "M": ["C", "E"]}


def test_where_the_branches_split():
    assert merge_base(COMMITS, "C", "E") == "B"


def test_after_the_merge():
    assert merge_base(COMMITS, "M", "E") == "E"


def test_same_commit():
    assert merge_base(COMMITS, "A", "A") == "A"


def test_order_does_not_matter():
    assert merge_base(COMMITS, "E", "C") == merge_base(COMMITS, "C", "E")
--- solution
def reachable(commits, start):
    seen = set()
    stack = [start]
    while stack:
        commit = stack.pop()
        if commit not in seen:
            seen.add(commit)
            stack.extend(commits[commit])
    return seen


def merge_base(commits, a, b):
    common = reachable(commits, a) & reachable(commits, b)
    for candidate in sorted(common):
        others = common - {candidate}
        if not any(candidate in reachable(commits, other) for other in others):
            return candidate
    return None
```

## 4. Debugging with a method

Guessing and editing at random is slow. Use a loop instead:

1. **Reproduce** the bug with the smallest input you can, ideally as a failing test.
2. **Form a hypothesis**: "the list isn't sorted when we take the middle".
3. **Test the hypothesis** with evidence: a `print`, a `logging.debug`, or a breakpoint. Put `breakpoint()` in the code, run it, then use `p values` (print), `n` (next line), `s` (step into), `c` (continue) and `q` (quit). In VS Code, click in the margin to set a breakpoint and press F5.
4. **Fix**, then rerun the test, and keep it so the bug can't come back.

- `print` is fine for a quick look, but remove it afterwards. `logging` is for messages you want to keep, with levels (`DEBUG`, `INFO`, `WARNING`) you can turn on and off.
- **Static analysis** finds bugs without running the code: `ruff` (lint), `mypy` (types), `shellcheck` (shell scripts).
- **`git bisect`** finds the commit that introduced a bug by binary search over history. In 1 000 commits, that's about 10 tests. Your Phase 1 Big-O lessons in action.

```quiz
A function works for every input you tried but fails in production for one user. What's the best first step?
- [ ] Add `try/except` around it so it stops crashing
- [x] Reproduce it: get that user's input and write a failing test with it
- [ ] Rewrite the function from scratch
- [ ] Add print statements everywhere
> Without a reproduction you can't know whether a change fixed anything. A failing test is a reproduction you keep forever. `try/except` only hides the symptom.
```

```py-exercise
title: Fix the median
hint: Run the tests first and read which ones fail, and with what values. Which inputs break it: odd length, even length, unsorted?
hint: The median is the middle of the **sorted** values.
hint: For an even number of values, it's the average of the two middle ones. For `[1, 2, 3, 4]` the middle indexes are 1 and 2.
This `median` has bugs. Run the tests, read the failures, form a hypothesis, then fix it. Copy the code into a file and use `breakpoint()` if you want to practise with `pdb`. An empty list should raise `ValueError`.
--- starter
def median(values):
    middle = len(values) // 2
    if len(values) % 2 == 0:
        return (values[middle] + values[middle + 1]) / 2
    return values[middle]
--- tests
def test_odd_sorted():
    assert median([1, 2, 3]) == 2


def test_odd_unsorted():
    assert median([9, 1, 5]) == 5


def test_even():
    assert median([1, 2, 3, 4]) == 2.5
    assert median([10, 0]) == 5


def test_does_not_change_the_input():
    scores = [3, 1, 2]
    median(scores)
    assert scores == [3, 1, 2]


def test_empty_raises():
    try:
        median([])
    except ValueError:
        return
    raise AssertionError("median([]) should raise ValueError")
--- solution
def median(values):
    if not values:
        raise ValueError("median of an empty list")
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2 == 0:
        return (ordered[middle - 1] + ordered[middle]) / 2
    return ordered[middle]
```

## 5. Profiling: measure before you optimise

Your intuition about *where* time goes is usually wrong. Measure:

- `python -m cProfile -s cumtime script.py` shows the time spent in each function (and everything it calls).
- `python -m timeit "sorted(range(1000))"` times a small snippet many times. `hyperfine 'cmd1' 'cmd2'` does the same for whole commands.
- `tracemalloc` (Phase 1, week 9) measures memory.

The usual culprit isn't a slow line. It's the wrong **algorithm or data structure**: `x in some_list` checks every item (O(n)), but `x in some_set` is a hash lookup (O(1) on average). Inside a loop, that's the difference between O(n²) and O(n).

```quiz
`cProfile` says 95% of the run time is in `list.count`, called from `find_duplicates`. What do you do?
- [ ] Rewrite the program in C
- [ ] Add more CPU cores
- [x] Change the algorithm so it doesn't scan the whole list for every item, for example by counting in one pass with a dict or set
- [ ] Nothing; profilers are often wrong
> `list.count` scans the whole list, so calling it once per item is O(n²). Counting once in a dict (or `collections.Counter`) is O(n). Fix the algorithm first; micro-tuning comes last, if ever.
```

```py-exercise
title: Make find_duplicates fast
hint: Run the tests. If you see "Stopped after 3 s", that's the O(n²) version timing out on the big input.
hint: Walk the list once. Keep a set of ids you've `seen` and a set of `duplicates`.
hint: Return `sorted(duplicates)`.
`find_duplicates(ids)` returns the sorted list of ids that appear more than once. It's correct, but far too slow: it takes minutes for 50 000 ids. Find out why (try `cProfile` on your machine), then rewrite it so the tests, including the big one, finish within the 3-second limit.
--- starter
def find_duplicates(ids):
    duplicates = []
    for question_id in ids:
        if ids.count(question_id) > 1 and question_id not in duplicates:
            duplicates.append(question_id)
    return sorted(duplicates)
--- tests
def test_small():
    assert find_duplicates([3, 1, 3, 2, 1]) == [1, 3]


def test_no_duplicates():
    assert find_duplicates([1, 2, 3]) == []
    assert find_duplicates([]) == []


def test_big_input_is_fast():
    ids = list(range(50_000)) + [7, 42, 49_999]
    assert find_duplicates(ids) == [7, 42, 49_999]
--- solution
def find_duplicates(ids):
    seen, duplicates = set(), set()
    for question_id in ids:
        if question_id in seen:
            duplicates.add(question_id)
        seen.add(question_id)
    return sorted(duplicates)
```

## Challenges

```challenge
title: Git by hand: look inside .git
Prove the model to yourself in a throwaway repo.
- [ ] `cd $(mktemp -d) && git init`, then `printf 'hello\n' > a.txt && git add a.txt`. Run `find .git/objects -type f`: one object already exists. Which one, and why before any commit?
- [ ] Check that its id equals your `blob_id("hello\n")` from the exercise
- [ ] Commit, then follow the chain with `git cat-file -p`: from `HEAD` to the commit, then its `tree`, then the blob. Use `-t` to print each object's type
- [ ] `cat .git/HEAD` and `cat .git/refs/heads/main` (or `master`, if that's your Git's default branch name). Create a branch and look again: what is a branch, as a file?
- [ ] `git checkout <commit id>`, then `cat .git/HEAD` again: that's detached HEAD
> You've just seen the whole model: objects named by their hash, and refs that are text files containing a hash.
```

```challenge
title: Merge vs rebase, side by side
- [ ] In a throwaway repo, build the drawing from section 2: commits `A`, `B`, `C` on `main`, and `D`, `E` on a branch `feature` made from `B`. Edit different files, so there are no conflicts
- [ ] Copy the whole folder (`cp -r repo repo-rebase`)
- [ ] In the first copy, `git switch main && git merge feature`. In the second, `git switch feature && git rebase main`, then `git switch main && git merge feature` (a fast-forward)
- [ ] Compare `git log --graph --oneline --all` in both. Which commit ids changed in the rebase copy, and why?
- [ ] Run `git merge-base main feature` *before* merging. Does it match your `merge_base` function?
```

```challenge
title: Find a bug with git bisect
- [ ] In a throwaway repo, make about 20 commits that each append a line to `numbers.txt`. In one commit around the middle, append the word `oops` instead of a number
- [ ] `git bisect start`, `git bisect bad` (now), `git bisect good <first commit>`
- [ ] At each step check with `grep -q oops numbers.txt` and answer `git bisect good` or `bad`, until Git names the commit. Then `git bisect reset`
- [ ] Bonus: let Git do it all with `git bisect run sh -c '! grep -q oops numbers.txt'` (the command must exit 0 for "good")
> How many steps did it take for 20 commits? About log₂(20) ≈ 5. That's binary search, from Phase 1 week 3.
```

```challenge
title: Explain commit, branch and HEAD in writing
This is the week's theory **Output**.
- [ ] Write a short note (½ page) in your own words: what a blob, tree and commit **are**, what a branch and HEAD **are**, and what happens to each when you run `git commit`
- [ ] Draw the A–M history from this lesson and mark where `main`, `feature` and `HEAD` point
- [ ] Explain detached HEAD and how to rescue a commit made there, without looking anything up
```

```challenge
title: This week's project track
From the [Phase 0 project track](../phases/00-setup.md), week 2, in `quizlab`:
- [ ] Add `pre-commit` with ruff (lint + format) and one trivial pytest test, and see `pytest` pass
- [ ] Add `compose.yaml` with Postgres 17, with the password in `.env` (git-ignored) and an `.env.example` committed instead
- [ ] Do the above on a **branch**, open a PR to yourself on GitHub, read your own diff, and merge it
- [ ] Check that no secret is in the history: `git log -p | grep -i password` shows only the placeholder from `.env.example`
- [ ] Log this week's sessions and write your Sunday review in the tracker
```

## Recall questions

1. What are the three kinds of Git objects, and what does each contain?
2. Why does a commit id pin down the entire history behind it?
3. What is a branch, physically? What is HEAD? What is detached HEAD?
4. When is a merge a fast-forward? What is a merge base used for?
5. Why shouldn't you rebase commits others already have?
6. What are the four steps of debugging with a method, and what does `git bisect` add?
7. `cProfile` points at a function called in a loop. What's the first question to ask about it?
