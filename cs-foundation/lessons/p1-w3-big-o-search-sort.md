---
title: Big-O, binary search and sorting
phase: 1
week: 3
minutes: 180
summary: Read the growth rate of code, search a sorted list in log n steps, see why merge sort beats selection sort, and count the comparisons to prove it.
---

## How to use this lesson

**Big-O** answers one question: *when the input gets 10× bigger, how much slower does this get?* It ignores constants and small inputs on purpose, because at real data sizes the growth rate is what matters. A function that is O(n²) is fine on 100 questions and unusable on 100,000.

This week you learn to read the Big-O of code, then see it in two classic algorithms: **binary search** (O(log n)) and **merge sort** (O(n log n)). Two exercises here have a large test that only the fast version finishes within the app's 3-second limit, so you'll *feel* the difference.

Work in this order: **read and watch**, do the **material's exercises** (CS50 in C, Grokking on paper), work through the **concept sections**, then the **challenges**.

## Read and watch

| Resource | What to focus on |
|---|---|
| [CS50x 2026, Week 3: Algorithms](https://cs50.harvard.edu/x/weeks/3/) | Linear vs binary search, bubble / selection / merge sort, O, Ω and Θ, recursion. Shorts: *Binary Search*, *Selection Sort*, *Merge Sort*, *Recursion*, *Call Stacks* |
| *Grokking Algorithms*, 2nd ed., ch. 1–4 | Ch. 1: binary search and Big-O, ch. 2: memory, arrays vs linked lists and selection sort, ch. 3: recursion and the call stack, ch. 4: divide and conquer, quicksort, merge sort vs quicksort, average vs worst case |

> Grokking's ch. 2 also covers arrays vs linked lists. You'll build a linked list next week, so read it now for the idea and come back to it then.

## The material's own exercises

```challenge
title: CS50x Problem Set 3 (C)
From [Problem Set 3](https://cs50.harvard.edu/x/psets/3/), on [cs50.dev](https://cs50.dev):
- [ ] [Sort](https://cs50.harvard.edu/x/psets/3/sort/): time three mystery programs on different inputs and work out which sort each one is. This is Big-O measured, not calculated
- [ ] [Plurality](https://cs50.harvard.edu/x/psets/3/plurality/)
- [ ] [Runoff](https://cs50.harvard.edu/x/psets/3/runoff/), or [Tideman](https://cs50.harvard.edu/x/psets/3/tideman/) if you want a hard one (it uses a graph and cycle detection, which comes back in week 6)
> For Sort, the trick is input that is already sorted. Which sort has a best case of Ω(n), and which is Θ(n²) no matter what?
```

```challenge
title: Grokking Algorithms ch. 1–4 exercises
*Grokking* has short exercises inside each chapter, with answers at the back of the book. Do them on paper before you check.
- [ ] Ch. 1: how many steps binary search needs for a given list size, and the Big-O of phone-book tasks
- [ ] Ch. 2: arrays vs linked lists for given workloads (lots of inserts? lots of reads?)
- [ ] Ch. 3: the call stack exercise
- [ ] Ch. 4: the recursive functions (sum, count, maximum, binary search) and the Big-O questions at the end
> If the exercise numbering in your copy is different, just do every exercise in ch. 1–4. Write the ch. 4 recursive functions in Python and keep them in `python/`.
```

## 1. Reading the Big-O of code

You count the **steps as a function of n** (the input size), keep the fastest-growing term, and drop constants:

| Big-O | Name | Example | n = 1,000 → n = 1,000,000 |
|---|---|---|---|
| O(1) | constant | `d[key]`, `items[i]`, `items.append(x)` | same time |
| O(log n) | logarithmic | binary search | 10 steps → 20 steps |
| O(n) | linear | one loop over the data, `x in some_list` | 1,000× slower |
| O(n log n) | n log n | good sorts (`sorted`, merge sort) | ~2,000× slower |
| O(n²) | quadratic | a loop inside a loop over the same data | 1,000,000× slower |

CS50 adds two more symbols. **O** is an upper bound (the worst case is at most this), **Ω** is a lower bound (even the best case takes at least this), and **Θ** means both are the same. In practice, "Big-O" usually means the worst case.

```quiz
What is the Big-O of this function?

~~~python
def has_duplicates(items):
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[i] == items[j]:
                return True
    return False
~~~
- [ ] O(n)
- [ ] O(n log n)
- [x] O(n²)
- [ ] O(2ⁿ)
> The inner loop runs n−1, n−2, … 1 times: about n²/2 comparisons in total. Dropping the ½ gives O(n²). Using a set (`len(set(items)) != len(items)`) makes it O(n).
```

```quiz
What is the Big-O of this loop?

~~~python
steps = 0
while n > 1:
    n = n // 2
    steps += 1
~~~
- [x] O(log n)
- [ ] O(n)
- [ ] O(n / 2)
- [ ] O(1)
> Halving n each time reaches 1 after about log₂ n steps. Anything that cuts the problem in half each step is logarithmic: binary search, balanced trees, B-tree indexes in Postgres.
```

```quiz
`seen` is a **list**. What does this cost for n questions, and what's the fix?

~~~python
unique = []
for question in questions:
    if question.id not in seen:
        unique.append(question)
        seen.append(question.id)
~~~
- [ ] O(n): one loop
- [x] O(n²): `not in seen` scans the whole list each time; make `seen` a **set** for O(n) overall
- [ ] O(n log n): lists are sorted
- [ ] O(1): `append` is constant
> Hidden loops count. `in` on a list is O(n), so it's a loop inside the loop. `in` on a set or dict is O(1) on average (next week's lesson explains why).
```

```quiz
Which of these is O(n)?
- [ ] 3n² + n
- [x] 5n + 1000
- [ ] n log n
- [x] n + n/2 + 7
> Drop constants and keep the biggest term: 5n + 1000 → O(n) and n + n/2 + 7 → O(n). 3n² + n → O(n²). n log n grows faster than n.
```

## 2. Binary search

To find a value in a **sorted** list, look at the middle item. If it's too small, the answer can only be in the right half; if it's too big, only in the left half. Each step throws away half of what's left, so a million items need at most 20 steps.

The hard part is the boundaries. Keep `low` and `high` as the first and last index that could still hold the target, and stop when `low > high`.

```py-exercise
title: Binary search, and how many steps it needs
timeout_message: If the small tests pass, your search is probably correct but O(n). The big test needs O(log n): halve the range each step instead of walking through the list.
check: forbid bisect
check: forbid index
hint: `low, high = 0, len(items) - 1`, and loop `while low <= high`. The middle is `(low + high) // 2`.
hint: If `items[middle] < target`, the answer is to the right: `low = middle + 1`. If it's bigger, `high = middle - 1`. The `± 1` is what stops the loop from running forever.
hint: `max_steps(n)`: count how many times you can halve n (with `//`) before it reaches 0.
Write two functions:

- `binary_search(items, target)` returns the index of `target` in the **sorted** list `items`, or `-1` if it's not there. It must be O(log n). One test searches a list of a million numbers 20,000 times, and a linear scan won't finish in time.
- `max_steps(n)` returns the most items binary search ever has to look at for a list of length `n`.

Don't use `bisect` or `list.index`.
--- starter
def binary_search(items, target):
    ...


def max_steps(n):
    ...
--- tests
def test_finds_items():
    items = [2, 3, 5, 7, 11, 13, 17]
    for position, value in enumerate(items):
        assert binary_search(items, value) == position


def test_missing_items():
    items = [2, 3, 5, 7, 11]
    assert binary_search(items, 1) == -1
    assert binary_search(items, 4) == -1
    assert binary_search(items, 12) == -1
    assert binary_search([], 5) == -1


def test_max_steps():
    assert max_steps(0) == 0
    assert max_steps(1) == 1
    assert max_steps(8) == 4
    assert max_steps(1000) == 10
    assert max_steps(1_000_000) == 20


def test_fast_on_a_million_items():
    items = list(range(0, 2_000_000, 2))
    for target in range(0, 2_000_000, 100):
        expected = target // 2 if target % 2 == 0 else -1
        assert binary_search(items, target) == expected
--- solution
def binary_search(items, target):
    low, high = 0, len(items) - 1
    while low <= high:
        middle = (low + high) // 2
        if items[middle] == target:
            return middle
        if items[middle] < target:
            low = middle + 1
        else:
            high = middle - 1
    return -1


def max_steps(n):
    steps = 0
    while n > 0:
        n //= 2
        steps += 1
    return steps
```

> Binary search needs sorted data, and sorting costs O(n log n). It pays off when you sort once and search many times. That's exactly what a database index does: it keeps the data sorted (in a B-tree) so every lookup is O(log n).

## 3. Recursion and the call stack

A recursive function calls itself on a **smaller** problem, and needs a **base case** that stops. Each call is a new frame on the call stack (last week), so recursion depth costs memory. Python stops at about 1,000 frames with `RecursionError`.

```quiz
`def total(items): return 0 if not items else items[0] + total(items[1:])`. What happens with a list of 10,000 numbers?
- [ ] It returns the sum, just slowly
- [x] `RecursionError`: it needs 10,000 nested frames, more than Python's default limit of about 1,000
- [ ] It returns 0
- [ ] It loops forever
> The depth is n here. Merge sort is also recursive but only goes log₂ n deep (17 levels for 100,000 items), so it's safe. Also, `items[1:]` copies the list each time, which makes this O(n²). Use a loop or `sum()` in real code.
```

## 4. Sorting: selection sort vs merge sort

**Selection sort** finds the smallest remaining item and swaps it to the front, again and again. It always makes n(n−1)/2 comparisons, even if the list is already sorted: Θ(n²).

**Merge sort** splits the list in half, sorts each half (recursively), then **merges** the two sorted halves by repeatedly taking the smaller front item. There are log₂ n levels of splitting, and each level does O(n) work merging, so O(n log n) in every case. The cost is a second list of n items.

**Quicksort** (Grokking ch. 4) picks a *pivot*, puts smaller items on the left and bigger ones on the right, and recurses. It's O(n log n) on average and needs no extra list, but its worst case is O(n²).

```quiz
Quicksort always picks the **first** item as the pivot. Which input gives its worst case?
- [ ] Random numbers
- [x] A list that is already sorted
- [ ] A list with all different numbers
- [ ] A very short list
> On sorted input the first item is the smallest, so one side of every split is empty: n levels instead of log n, which is O(n²). Real implementations pick a random pivot or the median of three to avoid this.
```

```quiz
Which sort can finish in **Ω(n)** on input that is already sorted?
- [ ] Selection sort
- [x] Bubble sort that stops when a pass makes no swaps
- [ ] Merge sort
- [ ] None of them; sorting is always at least n log n
> One pass with no swaps proves the list is sorted. Selection sort still scans for the minimum every time (Θ(n²)), and merge sort still splits and merges (Θ(n log n)). Python's own sort (Timsort) also detects sorted runs, so it's O(n) on sorted data.
```

```py-exercise
title: Merge sort that beats the clock
timeout_message: The big test sorts 100,000 numbers. An O(n²) sort (selection, insertion, bubble) can't finish in 3 s. Split, sort each half recursively, and merge.
check: forbid sorted
check: forbid sort
hint: Base case: a list of 0 or 1 items is already sorted, so return a copy of it.
hint: Otherwise split at `middle = len(items) // 2`, sort `items[:middle]` and `items[middle:]` recursively, and merge them.
hint: `merge(left, right)`: keep an index into each list. Append the smaller front item and move that index on. When one list runs out, add the rest of the other with `extend`.
Write `merge_sort(items)`, which returns a **new** sorted list and leaves `items` unchanged, and a helper `merge(left, right)` that merges two sorted lists into one sorted list.

Don't use `sorted` or `.sort()`. One test sorts 100,000 numbers. Merge sort does that in well under a second; selection sort would need about 5 billion comparisons and get stopped after 3 s.
--- starter
def merge(left, right):
    ...


def merge_sort(items):
    ...
--- tests
import random


def test_merge():
    assert merge([1, 4, 9], [2, 3, 10, 11]) == [1, 2, 3, 4, 9, 10, 11]
    assert merge([], [5]) == [5]


def test_small_lists():
    assert merge_sort([]) == []
    assert merge_sort([3]) == [3]
    assert merge_sort([5, 2, 4, 6, 1, 3]) == [1, 2, 3, 4, 5, 6]


def test_duplicates_and_negatives():
    assert merge_sort([3, -1, 3, 0, -1]) == [-1, -1, 0, 3, 3]


def test_input_is_not_changed():
    items = [3, 1, 2]
    merge_sort(items)
    assert items == [3, 1, 2]


def test_sorts_100_000_numbers_fast():
    rng = random.Random(7)
    items = [rng.randint(0, 1_000_000) for _ in range(100_000)]
    assert merge_sort(items) == sorted(items)
--- solution
def merge(left, right):
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def merge_sort(items):
    if len(items) <= 1:
        return list(items)
    middle = len(items) // 2
    return merge(merge_sort(items[:middle]), merge_sort(items[middle:]))
```

## 5. Counting instead of timing

Timing depends on your laptop. **Counting operations** doesn't, so that's how algorithms are compared on paper. Here you make both sorts count their comparisons, so you can watch n² and n log n pull apart.

```py-exercise
title: Count the comparisons
check: forbid sorted
check: forbid sort
hint: In selection sort, the comparisons are the `items[j] < items[smallest]` checks in the inner loop. Add 1 each time one runs.
hint: For merge sort, make the recursive helper return `(sorted_list, comparisons)`, and count one comparison each time `merge` compares two front items.
hint: Work on a copy (`list(items)`) so the caller's list isn't changed.
Write two functions that **sort a copy** of `items` and return **how many times two items were compared**:

- `selection_sort_comparisons(items)`: selection sort.
- `merge_sort_comparisons(items)`: merge sort (count the comparisons inside `merge`).

The tests check exact counts on small lists, the n(n−1)/2 formula for selection sort, and that merge sort stays under n·log₂ n.
--- starter
def selection_sort_comparisons(items):
    ...


def merge_sort_comparisons(items):
    ...
--- tests
import math
import random


def test_tiny_lists():
    assert selection_sort_comparisons([]) == 0
    assert merge_sort_comparisons([]) == 0
    assert selection_sort_comparisons([2, 1]) == 1
    assert merge_sort_comparisons([2, 1]) == 1


def test_selection_sort_is_always_n_squared_over_two():
    already_sorted = list(range(1000))
    assert selection_sort_comparisons(already_sorted) == 1000 * 999 // 2


def test_merge_sort_on_four_items():
    assert merge_sort_comparisons([4, 3, 2, 1]) == 4


def test_merge_sort_stays_under_n_log_n():
    rng = random.Random(1)
    items = [rng.random() for _ in range(2048)]
    assert merge_sort_comparisons(items) <= 2048 * math.log2(2048)


def test_the_gap_at_2048_items():
    rng = random.Random(2)
    items = [rng.random() for _ in range(2048)]
    ratio = selection_sort_comparisons(items) / merge_sort_comparisons(items)
    assert ratio > 90, ratio
--- solution
def selection_sort_comparisons(items):
    items = list(items)
    comparisons = 0
    for start in range(len(items)):
        smallest = start
        for j in range(start + 1, len(items)):
            comparisons += 1
            if items[j] < items[smallest]:
                smallest = j
        items[start], items[smallest] = items[smallest], items[start]
    return comparisons


def merge_sort_comparisons(items):
    return sort_and_count(list(items))[1]


def sort_and_count(items):
    if len(items) <= 1:
        return items, 0
    middle = len(items) // 2
    left, left_count = sort_and_count(items[:middle])
    right, right_count = sort_and_count(items[middle:])
    merged, merge_count = merge_and_count(left, right)
    return merged, left_count + right_count + merge_count


def merge_and_count(left, right):
    merged, comparisons = [], 0
    i = j = 0
    while i < len(left) and j < len(right):
        comparisons += 1
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    return merged + left[i:] + right[j:], comparisons
```

> At 2,048 items, selection sort makes 2,096,128 comparisons and merge sort about 20,000. At a million items the gap is about 25,000×. That's the whole point of Big-O.

## 6. Sorting in real Python

Use the built-in. `sorted(items)` returns a new list, and `items.sort()` sorts in place. Both use **Timsort**: O(n log n) in the worst case, O(n) on data that's already sorted, and **stable** (equal items keep their order). Sort by a field with `key=`: `sorted(questions, key=lambda q: (q.subject, -q.grade))`.

```quiz
Questions are already sorted by `grade`. You now run `sorted(questions, key=lambda q: q.subject)`. Within each subject, what order are the questions in?
- [ ] Random
- [x] Still by grade, because Python's sort is stable
- [ ] Reversed by grade
- [ ] By id
> Stability means items with equal keys keep their previous relative order. So you can sort by the minor key first, then by the major key. Or sort once with a tuple key: `key=lambda q: (q.subject, q.grade)`.
```

## Challenges

```challenge
title: Big-O table for list, dict and set
This is the week's theory **Output**: a table you can reproduce without notes, backed by your own measurements.
- [ ] Make a table for `list`, `dict` and `set`, with the Big-O of: index or lookup, `x in …`, append or add, insert at the front, delete, iterate, sort
- [ ] Write a script with `timeit` that measures `x in a_list` vs `x in a_set` for n = 1,000, 10,000, 100,000 and 1,000,000 (search for a value that isn't there)
- [ ] Add your numbers under the table, and one sentence on what grows and what doesn't
- [ ] Also time `a_list.insert(0, x)` vs `a_list.append(x)` for n = 100,000 and explain the difference
> Your `in`-on-list times should grow about 10× per row, and your set times should stay flat. If they don't, check that you search for a value that's missing: a value near the front ends a list scan early.
```

```challenge
title: This week's project track
From the [Phase 1 project track](../phases/01-cs-foundations.md), week 3, in the `quizlab` repo:
- [ ] Define one storage interface (a `typing.Protocol` with methods like `get`, `list`, `add`)
- [ ] Implement it twice in `src/quizlab/storage/`: a CSV repository and a Postgres repository (psycopg, reusing the `database/` code)
- [ ] The CLI receives the repository from outside (dependency injection), so switching storage is one line
- [ ] Commit from the terminal
```

```challenge
title: DSA thread and logging
- [ ] 2 [NeetCode 150](https://neetcode.io/practice) problems from *Binary Search*, saved in `python/`
- [ ] Log this week's study sessions in the tracker
```

## Recall questions

Answer these without notes on Sunday, and again next week:

1. What does O(n²) tell you about what happens when n grows 10×?
2. Why is binary search O(log n), and what does it need from the data?
3. How do you find the hidden loop in `if x not in some_list`?
4. Explain merge sort in three sentences, and why it's O(n log n).
5. What's quicksort's worst case, and how do real implementations avoid it?
6. What does it mean that Python's sort is stable, and why is it useful?
