---
title: Linked lists, stacks, queues and hash tables
phase: 1
week: 4
minutes: 180
summary: Build a linked list, use a stack and a queue for what they're good at, and write your own hash map with chaining and resizing, so you know why a dict lookup is O(1) on average.
---

## How to use this lesson

Last week was about algorithms. This week is about the **data structures** they run on, and the trade-off each one makes. An array (Python `list`) is great at "give me item 5" and bad at "insert at the front". A linked list is the opposite. A hash table gives you lookup by key in O(1) on average, which is the reason `dict` and `set` are everywhere in Python, and the reason your project's search index (week 5 of the project track) will be fast.

You build each structure yourself once. After that you'll use the built-ins (`list`, `collections.deque`, `dict`, `set`) and know what they cost.

Work in this order: **read and watch**, do **Problem Set 5** and the **Grokking** exercises, work through the **concept sections**, then the **challenges**.

## Read and watch

| Resource | What to focus on |
|---|---|
| [CS50x 2026, Week 5: Data Structures](https://cs50.harvard.edu/x/weeks/5/) | Abstract data types, stacks and queues, linked lists (`struct node` with a `next` pointer), trees and binary search trees, hash tables, tries. Shorts: *Singly-Linked Lists*, *Stacks*, *Queues*, *Hash Tables*, *Tries* |
| *Grokking Algorithms*, 2nd ed., ch. 5 (and ch. 2 again) | Hash functions, use cases (lookups, removing duplicates, caching), collisions, load factor, what makes a good hash function. Re-read ch. 2's arrays vs linked lists |

> CS50's trees and tries are only a preview here. Next week (trees, tries, heaps) goes deep on them.

## The material's own exercises

```challenge
title: CS50x Problem Set 5 (C)
From [Problem Set 5](https://cs50.harvard.edu/x/psets/5/), on [cs50.dev](https://cs50.dev):
- [ ] [Inheritance](https://cs50.harvard.edu/x/psets/5/inheritance/): a family tree of `struct`s with pointers, allocated and freed recursively
- [ ] [Speller](https://cs50.harvard.edu/x/psets/5/speller/): load a dictionary into **your own hash table** and spell-check texts
- [ ] Speller tuning: try at least two hash functions and two bucket counts, and note the `TIME IN check` for each
- [ ] Run `valgrind` on Speller and get no leaks
> Speller is this lesson's hash map exercise in C. Watch how `TIME IN check` changes with the number of buckets: that's the load factor (section 4) measured.
```

```challenge
title: Grokking Algorithms ch. 5 exercises
*Grokking* ch. 5 has short exercises, with answers at the back of the book. Do them on paper first.
- [ ] Which of the given hash functions are **consistent** (same input, same output every time)?
- [ ] Which hash functions give a **good distribution** for the given keys?
> A hash function that isn't consistent makes lookups fail, and one with a bad distribution makes every lookup O(n). Those are the two properties you rely on when you write `__hash__` (section 5).
```

## 1. Arrays vs linked lists

An **array** stores items next to each other in memory. Item *i* is at `start + i × size`, so indexing is O(1). But inserting at the front means shifting every item one place along: O(n). A Python `list` is a **dynamic array** of pointers to objects.

A **linked list** stores each item in its own **node**, with a pointer to the next node. Adding or removing at the front only changes a pointer: O(1). But to reach item *i* you have to walk *i* nodes: O(n).

| Operation | Array (`list`) | Singly linked list (with head and tail) |
|---|---|---|
| Read item *i* | O(1) | O(n) |
| Add / remove at the front | O(n) | O(1) |
| Add at the end | O(1) amortized | O(1) |
| Remove at the end | O(1) | O(n) (you need the node *before* the tail) |
| Find a value | O(n) | O(n) |

```quiz
Why is `items.append(x)` on a Python list "O(1) **amortized**", not just O(1)?
- [ ] Because Python checks the type of `x` first
- [x] The list keeps spare room. When it's full, it moves everything into a bigger block (O(n)), but it grows by a fraction of its size each time, so this is rare and the average cost per append stays constant
- [ ] Because appends are sometimes skipped
- [ ] It's really O(log n)
> "Amortized" means averaged over many operations. You'll see the same idea in your hash map's resize: one expensive step now and then, cheap on average.
```

```quiz
Arrays also win on modern CPUs even where Big-O says it's a tie (for example, walking all items: O(n) for both). Why?
- [x] Array items sit next to each other in memory, so the CPU cache loads many at once; linked-list nodes are scattered, so each step can be a cache miss
- [ ] Linked lists use more instructions per item in Big-O terms
- [ ] Arrays are stored on the stack
- [ ] The CPU can't follow pointers
> Big-O ignores constants, and memory access is the biggest constant there is. This is also why columnar formats (Parquet, Phase 5) are fast: one column's values sit together.
```

```py-exercise
title: Build a linked list
hint: `Node` just stores `value` and `next` (default `None`). `LinkedList` keeps `head`, `tail` and a `size` counter.
hint: `append` must be O(1): link the new node after `self.tail`. Remember the empty-list case, where the new node is both head and tail.
hint: `remove`: walk with two names, `previous` and `current`. To unlink, set `previous.next = current.next` (or move `head` if it's the first node). If you removed the last node, `tail` must move back to `previous`.
Write a singly linked list. Don't store the items in a Python `list`: the tests look at the nodes.

- `Node(value)` has the attributes `value` and `next`.
- `LinkedList()` has `head` (the first `Node`, or `None`) and these methods:
  - `push_front(value)` and `append(value)`, both O(1)
  - `pop_front()` removes and returns the first value, or raises `IndexError` if the list is empty
  - `remove(value)` removes the first node holding `value` and returns `True`, or returns `False` if there's none
  - `len(linked)` and `for value in linked` work (`__len__` and `__iter__`)
--- starter
class Node:
    def __init__(self, value, next=None):
        ...


class LinkedList:
    def __init__(self):
        ...
--- tests
def test_append_and_iterate():
    linked = LinkedList()
    for value in (1, 2, 3):
        linked.append(value)
    assert list(linked) == [1, 2, 3]
    assert len(linked) == 3


def test_it_is_made_of_nodes():
    linked = LinkedList()
    linked.append("a")
    linked.append("b")
    assert linked.head.value == "a"
    assert linked.head.next.value == "b"
    assert linked.head.next.next is None


def test_push_and_pop_front():
    linked = LinkedList()
    linked.push_front(2)
    linked.push_front(1)
    assert linked.pop_front() == 1
    assert list(linked) == [2]


def test_pop_from_empty():
    try:
        LinkedList().pop_front()
    except IndexError:
        return
    raise AssertionError("pop_front() on an empty list should raise IndexError")


def test_remove():
    linked = LinkedList()
    for value in (1, 2, 3, 2):
        linked.append(value)
    assert linked.remove(2) is True
    assert list(linked) == [1, 3, 2]
    assert linked.remove(9) is False
    assert len(linked) == 3


def test_tail_is_kept_right_after_removing_the_last_node():
    linked = LinkedList()
    linked.append(1)
    linked.append(2)
    linked.remove(2)
    linked.append(3)
    assert list(linked) == [1, 3]
    linked.pop_front()
    linked.pop_front()
    linked.append(4)
    assert list(linked) == [4]
--- solution
class Node:
    def __init__(self, value, next=None):
        self.value = value
        self.next = next


class LinkedList:
    def __init__(self):
        self.head = None
        self.tail = None
        self.size = 0

    def push_front(self, value):
        self.head = Node(value, self.head)
        if self.tail is None:
            self.tail = self.head
        self.size += 1

    def append(self, value):
        node = Node(value)
        if self.tail is None:
            self.head = node
        else:
            self.tail.next = node
        self.tail = node
        self.size += 1

    def pop_front(self):
        if self.head is None:
            raise IndexError("pop from an empty linked list")
        node = self.head
        self.head = node.next
        if self.head is None:
            self.tail = None
        self.size -= 1
        return node.value

    def remove(self, value):
        previous, current = None, self.head
        while current is not None and current.value != value:
            previous, current = current, current.next
        if current is None:
            return False
        if previous is None:
            self.head = current.next
        else:
            previous.next = current.next
        if current is self.tail:
            self.tail = previous
        self.size -= 1
        return True

    def __len__(self):
        return self.size

    def __iter__(self):
        node = self.head
        while node is not None:
            yield node.value
            node = node.next
```

## 2. Stacks: last in, first out

A **stack** only lets you add and remove at one end (the top): `push` and `pop`. In Python, a `list` with `append` and `pop()` is a perfect stack, since both are O(1) at the end. You've already met two stacks: the **call stack**, and the **undo** history in an editor. A stack is the right tool whenever the most recent thing must be dealt with first, like matching brackets.

```py-exercise
title: Balanced brackets with a stack
hint: Push every opening bracket. On a closing bracket, the top of the stack must be its matching opener: pop it and compare.
hint: A module-level dict `PAIRS = {")": "(", "]": "[", "}": "{"}` maps each closer to its opener. Its `.values()` are the openers.
hint: Two ways to fail: a closer arrives when the stack is empty, or there are openers left on the stack at the end.
Write `is_balanced(text)`, which returns `True` if every `(`, `[` and `{` in `text` is closed by the matching bracket in the right order. Other characters are ignored.

This is what your editor does to colour brackets, and what a parser does with code or JSON.
--- starter
def is_balanced(text):
    ...
--- tests
def test_simple_pairs():
    assert is_balanced("()")
    assert is_balanced("([]{})")
    assert is_balanced("")


def test_nesting():
    assert is_balanced("{[()()]}")
    assert is_balanced("print(items[0], {'a': [1, 2]})")


def test_wrong_order():
    assert not is_balanced("(]")
    assert not is_balanced("([)]")


def test_left_open_or_closed_too_early():
    assert not is_balanced("((")
    assert not is_balanced("())")
    assert not is_balanced(")(")
--- solution
PAIRS = {")": "(", "]": "[", "}": "{"}
OPENERS = set(PAIRS.values())


def is_balanced(text):
    stack = []
    for char in text:
        if char in OPENERS:
            stack.append(char)
        elif char in PAIRS:
            if not stack or stack.pop() != PAIRS[char]:
                return False
    return not stack
```

## 3. Queues: first in, first out

A **queue** adds at the back and removes at the front, like a line at a shop. Background jobs, print jobs, BFS (week 6), and every message broker (Phase 3 and 5) are queues.

A `list` is a bad queue: `items.pop(0)` shifts every remaining item, so it's O(n). Use `collections.deque`: `append` and `popleft` are both O(1). Or build a queue from two stacks, a classic interview question with a nice amortized argument.

```quiz
A job runner takes the next job with `jobs.pop(0)` from a `list` of 1,000,000 waiting jobs. What's the problem, and the fix?
- [ ] No problem; `pop` is O(1)
- [x] `pop(0)` moves every other item one place, so each call is O(n); use `collections.deque` and `popleft()`
- [ ] Lists can't hold a million items; use a database
- [ ] Use `jobs.pop()` instead; the order doesn't matter
> `pop()` with no argument (from the end) is O(1), but taking from the front of an array always shifts. `deque` is a linked structure of blocks with O(1) at both ends.
```

```py-exercise
title: A queue made of two stacks
check: forbid deque
check: forbid insert
timeout_message: The big test queues 300,000 items. If the small tests pass, your dequeue is probably O(n), like `pop(0)`. Move items from the in-stack to the out-stack only when the out-stack is empty.
hint: Keep two lists: `inbox` for new items and `outbox` for items ready to leave. `enqueue` appends to `inbox`.
hint: `dequeue` pops from the end of `outbox`. Only when `outbox` is empty, move **everything** from `inbox` to `outbox` by popping one at a time. That reverses the order, so the oldest item ends up on top.
hint: Each item is moved at most once, so `dequeue` is O(1) amortized, even though one call may move many items.
Write a `Queue` class with `enqueue(item)`, `dequeue()` and `len(queue)`. `dequeue` returns the **oldest** item and raises `IndexError` when the queue is empty.

Use two Python lists as stacks, only with `append` and `pop()` (no index). One test queues 300,000 items, which `pop(0)` can't handle in time.
--- starter
class Queue:
    def __init__(self):
        ...

    def enqueue(self, item):
        ...

    def dequeue(self):
        ...

    def __len__(self):
        ...
--- tests
def test_first_in_first_out():
    queue = Queue()
    for job in ("a", "b", "c"):
        queue.enqueue(job)
    assert [queue.dequeue() for _ in range(3)] == ["a", "b", "c"]


def test_mixed_operations_keep_the_order():
    queue = Queue()
    queue.enqueue(1)
    queue.enqueue(2)
    assert queue.dequeue() == 1
    queue.enqueue(3)
    assert len(queue) == 2
    assert queue.dequeue() == 2
    assert queue.dequeue() == 3


def test_empty_queue():
    try:
        Queue().dequeue()
    except IndexError:
        return
    raise AssertionError("dequeue() on an empty queue should raise IndexError")


def test_big_queue_is_fast():
    queue = Queue()
    for number in range(300_000):
        queue.enqueue(number)
    assert all(queue.dequeue() == number for number in range(300_000))
    assert len(queue) == 0
--- solution
class Queue:
    def __init__(self):
        self.inbox = []
        self.outbox = []

    def enqueue(self, item):
        self.inbox.append(item)

    def dequeue(self):
        if not self.outbox:
            while self.inbox:
                self.outbox.append(self.inbox.pop())
        if not self.outbox:
            raise IndexError("dequeue from an empty queue")
        return self.outbox.pop()

    def __len__(self):
        return len(self.inbox) + len(self.outbox)
```

## 4. Hash tables

A **hash table** is an array of **buckets**. To store a key, a **hash function** turns the key into a number, and `number % bucket_count` picks the bucket. Finding the key later repeats the same calculation, and you go straight to the right bucket, without searching the whole table.

- **Collisions**: two keys can land in the same bucket. With **chaining**, each bucket is a small list of `(key, value)` pairs, and you search only that list.
- **Load factor** = items ÷ buckets. If it gets high, chains get long and lookups slow down. So when it passes a limit (Python's `dict` uses about ⅔), the table **resizes**: it allocates about twice the buckets and re-inserts every item, because `hash % bucket_count` changes.
- With a good hash function and a bounded load factor, chains stay short: lookup, insert and delete are **O(1) on average**. In the worst case, when every key collides, they're O(n).

(Python's own `dict` uses *open addressing* instead of chaining: on a collision it tries another slot in the same array. The ideas of hashing, load factor and resizing are the same.)

```quiz
Why does a hash table have to **re-insert** every item when it resizes, instead of copying the buckets over?
- [ ] To sort the items
- [x] An item's bucket is `hash(key) % bucket_count`; when the bucket count changes, most items belong in a different bucket
- [ ] To free memory from deleted items
- [ ] It doesn't; it copies the buckets
> That's why a resize is O(n). Doubling makes it rare, so inserts stay O(1) amortized, the same argument as `list.append`.
```

```py-exercise
title: Your own hash map with chaining
check: forbid dict
timeout_message: The big test stores 50,000 keys. If it times out, your map probably doesn't resize, so the chains get long and every lookup is O(n). Double the buckets when the load factor passes 0.75.
hint: `self.buckets = [[] for _ in range(INITIAL_CAPACITY)]`. The bucket for a key is `self.buckets[hash(key) % len(self.buckets)]`, and each bucket is a list of `(key, value)` tuples.
hint: `put`: if the key is already in its bucket, replace that pair (the size doesn't change). Otherwise append the pair, add 1 to the size, and resize if `size / capacity > MAX_LOAD_FACTOR`.
hint: `_resize`: keep the old buckets, make twice as many new empty ones, and put every old pair into its **new** bucket.
Write a `HashMap` class. Don't use a Python `dict` (or `{}`) inside it: the buckets are lists of `(key, value)` pairs.

- `put(key, value)` adds or replaces. `get(key)` returns the value, or `None` if the key is missing.
- `delete(key)` removes the key, or raises `KeyError` if it's missing.
- `key in hash_map` and `len(hash_map)` work (`__contains__`, `__len__`).
- `capacity` (an attribute or a `@property`) is the number of buckets. It starts at **8**, and doubles as soon as the load factor (`len / capacity`) goes **above 0.75**.
--- starter
INITIAL_CAPACITY = 8
MAX_LOAD_FACTOR = 0.75


class HashMap:
    def __init__(self):
        ...
--- tests
class SameHash:
    """A key whose hash always collides, to test chaining."""

    def __init__(self, name):
        self.name = name

    def __hash__(self):
        return 42

    def __eq__(self, other):
        return isinstance(other, SameHash) and self.name == other.name


def test_put_and_get():
    hash_map = HashMap()
    hash_map.put("physics", 12)
    hash_map.put("chemistry", 7)
    assert hash_map.get("physics") == 12
    assert hash_map.get("chemistry") == 7
    assert hash_map.get("biology") is None


def test_put_replaces_without_growing():
    hash_map = HashMap()
    hash_map.put("a", 1)
    hash_map.put("a", 2)
    assert hash_map.get("a") == 2
    assert len(hash_map) == 1


def test_contains_and_delete():
    hash_map = HashMap()
    hash_map.put((1, 2), "tuple keys work")
    assert (1, 2) in hash_map
    hash_map.delete((1, 2))
    assert (1, 2) not in hash_map
    assert len(hash_map) == 0
    try:
        hash_map.delete((1, 2))
    except KeyError:
        return
    raise AssertionError("deleting a missing key should raise KeyError")


def test_collisions_are_chained():
    hash_map = HashMap()
    for name in ("x", "y", "z"):
        hash_map.put(SameHash(name), name.upper())
    assert hash_map.get(SameHash("y")) == "Y"
    hash_map.delete(SameHash("x"))
    assert hash_map.get(SameHash("z")) == "Z"
    assert len(hash_map) == 2


def test_resizes_above_the_load_factor():
    hash_map = HashMap()
    assert hash_map.capacity == 8
    for number in range(6):
        hash_map.put(number, number)
    assert hash_map.capacity == 8
    hash_map.put(6, 6)
    assert hash_map.capacity == 16
    assert all(hash_map.get(number) == number for number in range(7))


def test_many_keys_stay_fast():
    hash_map = HashMap()
    for number in range(50_000):
        hash_map.put(f"q{number}", number)
    assert len(hash_map) == 50_000
    assert hash_map.capacity >= 50_000 / 0.75
    assert all(hash_map.get(f"q{number}") == number for number in range(0, 50_000, 7))
--- solution
INITIAL_CAPACITY = 8
MAX_LOAD_FACTOR = 0.75


class HashMap:
    def __init__(self):
        self.buckets = [[] for _ in range(INITIAL_CAPACITY)]
        self.size = 0

    @property
    def capacity(self):
        return len(self.buckets)

    def _bucket(self, key):
        return self.buckets[hash(key) % len(self.buckets)]

    def put(self, key, value):
        bucket = self._bucket(key)
        for index, (existing, _) in enumerate(bucket):
            if existing == key:
                bucket[index] = (key, value)
                return
        bucket.append((key, value))
        self.size += 1
        if self.size / self.capacity > MAX_LOAD_FACTOR:
            self._resize()

    def get(self, key):
        for existing, value in self._bucket(key):
            if existing == key:
                return value
        return None

    def delete(self, key):
        bucket = self._bucket(key)
        for index, (existing, _) in enumerate(bucket):
            if existing == key:
                del bucket[index]
                self.size -= 1
                return
        raise KeyError(key)

    def __contains__(self, key):
        return any(existing == key for existing, _ in self._bucket(key))

    def __len__(self):
        return self.size

    def _resize(self):
        old_buckets = self.buckets
        self.buckets = [[] for _ in range(2 * len(old_buckets))]
        for bucket in old_buckets:
            for key, value in bucket:
                self._bucket(key).append((key, value))
```

> `get` returns `None` for a missing key, so it can't tell a missing key from a key whose value is `None`. Python's `dict` solves that with `d[key]` raising `KeyError` and `d.get(key, default)`. The same trade-off came up in Clean Code ch. 7 (returning `None` vs raising).

## 5. Hashable keys

A key's hash must **never change** while it's in the table. Otherwise the table looks in the wrong bucket and can't find it. That's why `dict` keys and `set` members must be **hashable**: immutable built-ins (`str`, `int`, `tuple` of hashables, `frozenset`) are, and `list`, `dict` and `set` aren't.

```quiz
What does `{["physics", 10]: "A"}` do?
- [ ] Creates a dict with a list key
- [x] Raises `TypeError: unhashable type: 'list'`
- [ ] Converts the list to a tuple automatically
- [ ] Creates an empty dict
> A list can change after it's used as a key, so Python refuses to hash it. Use a tuple: `{("physics", 10): "A"}`.
```

```quiz
You write a class with `__eq__` that compares `subject` and `grade`, and a `__hash__` that hashes `(self.subject, self.grade)`. You put an object in a `set`, then change its `grade`. What happens to `obj in that_set`?
- [ ] `True`; sets track changes
- [x] Usually `False`: the object's hash changed, so the set looks in a different bucket, even though the object is still stored inside
- [ ] It raises `TypeError`
- [ ] The set updates the bucket automatically
> Objects used as keys must be immutable, at least in the fields that go into the hash. A `@dataclass(frozen=True)` gives you a safe `__hash__` and `__eq__` for free. Keep that in mind for the `quizlab` domain models.
```

```quiz
All 10,000 keys in a hash table end up in the same bucket. What does a lookup cost?
- [ ] O(1): hash tables are always O(1)
- [ ] O(log n)
- [x] O(n): the table has become one long chain
- [ ] It fails with an error
> "O(1) on average" assumes a hash function that spreads keys out. A bad `__hash__` (like `SameHash` in the tests) or an attacker choosing colliding keys gets you the worst case. That's why Python randomises string hashes on each run (`PYTHONHASHSEED`).
```

## Challenges

```challenge
title: Why is dict lookup O(1) on average?
This is the week's theory **Output**: an explanation of at most one page, in your own words, as if to a junior developer.
- [ ] Explain hashing a key to a bucket, with one small worked example (say 8 buckets and three string keys)
- [ ] Explain collisions and the load factor, and why resizing keeps lookups O(1) **on average** while each resize is O(n)
- [ ] Say when lookups become O(n), and what "hashable" has to do with it
- [ ] Add your Speller timings from Problem Set 5 as real evidence
> If you can explain "on average" and "amortized" without hand-waving, you've got this week. Both words come back in every system design interview.
```

```challenge
title: This week's project track
From the [Phase 1 project track](../phases/01-cs-foundations.md), week 4, in the `quizlab` repo:
- [ ] A `tests/` folder with pytest **fixtures** (a sample question bank) and **parametrized** tests for the domain models and the CSV repository
- [ ] A temporary Postgres for the Postgres repository's tests, from Docker Compose
- [ ] Coverage of 80% or more: `uv run pytest --cov=quizlab`, with the report committed or in the README
- [ ] Commit from the terminal
```

```challenge
title: DSA thread and logging
- [ ] 2 [NeetCode 150](https://neetcode.io/practice) problems, one from *Stack* and one from *Linked List*, saved in `python/`
- [ ] Log this week's study sessions in the tracker
```

## Recall questions

Answer these without notes on Sunday, and again next week:

1. Compare an array and a linked list for reading item *i* and inserting at the front.
2. What does "amortized O(1)" mean for `list.append`?
3. Why is `list.pop(0)` a bad queue, and what do you use instead?
4. Walk through what happens inside a hash table on `put` and on `get`.
5. What is the load factor, and why does the table resize?
6. Why must dict keys be hashable, and when does a lookup become O(n)?
