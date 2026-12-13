---
title: Memory — addresses, pointers, the stack and the heap
phase: 1
week: 2
minutes: 150
summary: What a pointer is, how the call stack and the heap work, why C leaks and overflows, and what Python's names, references and garbage collection do with the same ideas.
---

## How to use this lesson

Memory is one long row of numbered bytes. A **pointer** is the number (the address) of one of those bytes. C makes you manage that row yourself: you ask for memory with `malloc`, give it back with `free`, and nothing stops you from writing in the wrong place. Python does all of that for you, but the model underneath is the same. Every Python variable is a reference to an object somewhere on the heap.

That one idea explains the most common Python bugs: a list changing "by itself", a default argument that remembers old calls, a copied grid where every row moves together. It also explains much of Phase 1 and later: a linked list is nodes pointing at nodes, a hash table is an array of pointers, and a "memory leak" in a long-running API is a reference you forgot to drop.

Work in this order: **read and watch**, do **Problem Set 4** in C, work through the **concept sections**, then the **challenges**.

## Read and watch

[CS50x 2026, Week 4: Memory](https://cs50.harvard.edu/x/weeks/4/):

| Part | What to focus on |
|---|---|
| Lecture | Addresses and `&` / `*`, strings as `char *`, comparing and copying strings, `malloc` / `free`, `valgrind`, garbage values, swapping with pointers, the stack and the heap, overflows, file I/O with `fopen` / `fread` / `fwrite` |
| Shorts | *Hexadecimal*, *Pointers*, *Dynamic Memory Allocation*, *Call Stacks*, *File Pointers* |

> Last week's hex is used all through this lecture: addresses are printed as `0x7ffc…`. If hex still feels slow, redo the base conversion exercise from week 1 first.

Optional but very useful: paste the small Python examples from this lesson into [Python Tutor](https://pythontutor.com/python-compiler.html#mode=edit). It draws the frames (stack) and the objects (heap) with arrows, step by step.

## The material's own exercises

```challenge
title: CS50x Problem Set 4 (C)
From [Problem Set 4](https://cs50.harvard.edu/x/psets/4/), on [cs50.dev](https://cs50.dev). Run `check50` and `valgrind` before you tick each one.
- [ ] [Volume](https://cs50.harvard.edu/x/psets/4/volume/): bytes of a WAV file, read and written with `fread` / `fwrite`
- [ ] Filter: [less comfortable](https://cs50.harvard.edu/x/psets/4/filter/less/) or [more comfortable](https://cs50.harvard.edu/x/psets/4/filter/more/) (an image is a 2-D array of RGB bytes)
- [ ] [Recover](https://cs50.harvard.edu/x/psets/4/recover/): find JPEGs in a raw memory-card image
- [ ] Run `valgrind ./recover card.raw` and get "All heap blocks were freed"
> Recover is the same idea as section 6 below. If you're stuck on it in C, do the Python exercise first: the logic is the same, only the file handling is different.
```

## 1. Addresses and pointers

Every byte of memory has an address. `&n` means "the address of `n`", and a **pointer** is a variable that stores an address. `*p` means "go to the address in `p`" (dereference).

```c
int n = 50;
int *p = &n;     // p holds n's address, e.g. 0x7ffc3a9c
*p = 51;         // go to that address and write 51: n is now 51
```

A pointer is just a number, 8 bytes on a 64-bit machine. The type (`int *`) only tells the compiler how to read what's at the address.

```quiz
In C, `int a = 1; int b = 2; int *p = &a; p = &b; *p = 5;`. What are `a` and `b` now?
- [ ] `a` = 5, `b` = 2
- [x] `a` = 1, `b` = 5
- [ ] `a` = 5, `b` = 5
- [ ] It doesn't compile
> `p = &b` changes where `p` points, not the value of `a`. Then `*p = 5` writes into `b`. This is the difference between changing the pointer and changing what it points to. Python has the same difference: `x = [...]` re-points a name, while `x.append(...)` changes the object.
```

```quiz
Why does CS50's `swap(int a, int b)` fail to swap two variables in `main`, and why does `swap(int *a, int *b)` work?
- [ ] C can't return two values
- [x] C passes **copies** of the values into the new stack frame; with pointers, the function gets the *addresses* and can write into `main`'s variables
- [ ] The variables must be global
- [ ] `swap` needs `malloc`
> Each call gets its own frame on the stack, with its own copies of the arguments. When `swap` returns, its frame is gone, and so are the swapped copies.
```

## 2. Strings are pointers

A C `string` (CS50's name) is really a `char *`: the address of the first character. That's why two classic mistakes happen:

- `if (s == t)` compares two **addresses**, so two equal words typed separately are "different". Use `strcmp(s, t) == 0`.
- `t = s` copies the **address**, not the characters. Changing `t[0]` changes `s` too. To copy, `malloc` space for `strlen(s) + 1` bytes and `strcpy`.

Python has the same two ideas with friendlier names: `==` compares **values**, `is` compares **identity** (same object, same address).

```quiz
Which Python comparison matches C's `s == t` for two `char *` strings?
- [ ] `s == t`
- [x] `s is t`
- [ ] `s.equals(t)`
- [ ] `id(s) == hash(t)`
> `is` asks "same object?", like comparing addresses. Use `==` to compare values. The only common place for `is` is `x is None`.
```

## 3. The stack and the heap

A running program's memory has a few regions. The two that matter most:

- **The stack** holds one **frame** per function call that hasn't returned yet. A frame has the function's arguments and local variables. Calling a function pushes a frame, and returning pops it. That's fast and automatic, but the stack is small (often 8 MB), and the memory disappears when the function returns.
- **The heap** holds memory you ask for explicitly (`malloc` in C) or that the runtime allocates for you (every object in Python). It lives until it's freed (`free`) or garbage-collected.

```c
char *make_greeting(void)
{
    char greeting[6] = "hello";   // lives in make_greeting's frame
    return greeting;              // BUG
}
```

```quiz
What's wrong with `make_greeting` above?
- [ ] Nothing; it returns "hello"
- [x] `greeting` lives in the function's stack frame, which is gone after `return`; the caller gets a **dangling pointer** to memory that will be reused
- [ ] Strings can't be returned in C
- [ ] It leaks memory
> To return memory that outlives the call, `malloc` it on the heap (and the caller must `free` it). Python never has this bug: the list or string object is on the heap, and it stays alive as long as something refers to it.
```

```quiz
A C program calls `malloc` in a loop and never calls `free`. A long-running Python API adds every request to a module-level list `seen = []` and never removes them. What do they have in common?
- [ ] Nothing: Python can't leak memory
- [x] Both **leak**: memory that is no longer needed is never given back, so the process keeps growing until it's killed
- [ ] Both crash immediately with a segmentation fault
- [ ] Both are fine because the OS frees memory at exit
> Python frees an object when nothing refers to it any more. A global list that keeps growing still refers to everything, so nothing is freed. Unbounded caches are the most common Python "memory leak". Phase 3 fixes it with an LRU cache.
```

**Recursion uses the stack.** Each recursive call is one more frame. C keeps going until the stack runs out and crashes (stack overflow, often a segmentation fault). Python stops earlier, on purpose: `RecursionError` after about 1000 frames (`sys.getrecursionlimit()`).

```py-exercise
title: Simulate the call stack
hint: `self.frames` can be a plain list: `call` appends a frame, `ret` pops one. The top of the stack is the end of the list.
hint: A frame can be a dict `{"function": name, "locals": local_variables}`. `backtrace()` lists function names from the top (innermost) to the bottom: `reversed(self.frames)`.
hint: In `simulate_factorial`, call `stack.call("factorial", {"n": n})` first, compute the result (recursively for n > 1), then `stack.ret()` before you return it. Update `max_depth` in `call`.
Build a tiny model of the call stack.

`CallStack(limit)` has:

- `call(function, local_variables)`: push a frame. If the stack already holds `limit` frames, raise `StackOverflowError` instead (the class is in the starter).
- `ret()`: pop the top frame and return its `local_variables` dict. Popping an empty stack raises `IndexError`.
- `backtrace()`: the function names, **innermost first**, like the last lines of a Python traceback reversed.
- `depth()`: how many frames are on the stack now, and the attribute `max_depth`: the most there have ever been.

Then write `simulate_factorial(n, stack)`, which computes `n!` recursively, pushing one `"factorial"` frame with `{"n": n}` per call and popping it before returning.
--- starter
class StackOverflowError(Exception):
    pass


class CallStack:
    def __init__(self, limit):
        ...

    def call(self, function, local_variables):
        ...

    def ret(self):
        ...

    def backtrace(self):
        ...

    def depth(self):
        ...


def simulate_factorial(n, stack):
    ...
--- tests
def test_call_and_return():
    stack = CallStack(10)
    stack.call("main", {})
    stack.call("swap", {"a": 1, "b": 2})
    assert stack.backtrace() == ["swap", "main"]
    assert stack.ret() == {"a": 1, "b": 2}
    assert stack.backtrace() == ["main"]
    assert stack.depth() == 1


def test_return_from_an_empty_stack():
    stack = CallStack(10)
    try:
        stack.ret()
    except IndexError:
        return
    raise AssertionError("ret() on an empty stack should raise IndexError")


def test_overflow():
    stack = CallStack(2)
    stack.call("main", {})
    stack.call("f", {})
    try:
        stack.call("g", {})
    except StackOverflowError:
        return
    raise AssertionError("the third frame should overflow a stack with limit 2")


def test_factorial_pushes_one_frame_per_call():
    stack = CallStack(100)
    assert simulate_factorial(5, stack) == 120
    assert stack.max_depth == 5
    assert stack.depth() == 0


def test_deep_recursion_overflows():
    stack = CallStack(10)
    try:
        simulate_factorial(20, stack)
    except StackOverflowError:
        return
    raise AssertionError("20 nested calls should overflow a stack with limit 10")
--- solution
class StackOverflowError(Exception):
    pass


class CallStack:
    def __init__(self, limit):
        self.limit = limit
        self.frames = []
        self.max_depth = 0

    def call(self, function, local_variables):
        if len(self.frames) >= self.limit:
            raise StackOverflowError(f"more than {self.limit} frames")
        self.frames.append({"function": function, "locals": local_variables})
        self.max_depth = max(self.max_depth, len(self.frames))

    def ret(self):
        return self.frames.pop()["locals"]

    def backtrace(self):
        return [frame["function"] for frame in reversed(self.frames)]

    def depth(self):
        return len(self.frames)


def simulate_factorial(n, stack):
    stack.call("factorial", {"n": n})
    result = 1 if n <= 1 else n * simulate_factorial(n - 1, stack)
    stack.ret()
    return result
```

## 4. Python: names are references

In Python, **every object lives on the heap**. A variable is a **name** in a frame that *refers* to an object. Assignment never copies an object; it makes one more name refer to the same object.

```python
a = [1, 2]
b = a          # one list, two names
b.append(3)
print(a)       # [1, 2, 3]
```

Passing an argument works the same way: the parameter becomes another name for the caller's object. So a function can **change** a mutable argument (`items.append(x)`), but **rebinding** the parameter (`items = [...]`) only changes the function's own name.

```quiz
What does this print?

~~~python
def add(items):
    items.append(4)
    items = [0]

numbers = [1, 2, 3]
add(numbers)
print(numbers)
~~~
- [ ] `[1, 2, 3]`
- [x] `[1, 2, 3, 4]`
- [ ] `[0]`
- [ ] `[0, 4]`
> `items.append(4)` changes the one list both names refer to. `items = [0]` then points the *local* name at a new list. `numbers` still refers to the original, now `[1, 2, 3, 4]`.
```

```quiz
`grid = [[0] * 3] * 3`, then `grid[0][0] = 1`. What is `grid`?
- [ ] `[[1, 0, 0], [0, 0, 0], [0, 0, 0]]`
- [x] `[[1, 0, 0], [1, 0, 0], [1, 0, 0]]`
- [ ] An error
- [ ] `[[1, 1, 1], [0, 0, 0], [0, 0, 0]]`
> `[row] * 3` makes a list of three references to the **same** inner list. `[[0] * 3 for _ in range(3)]` builds three separate rows. (`[0] * 3` itself is fine: ints are immutable.)
```

```py-exercise
title: Fix two aliasing bugs
hint: `make_grid`: build a new row for every row, with a list comprehension: `[[fill] * cols for _ in range(rows)]`.
hint: `add_tag`: a default value is created **once**, when the `def` runs, and shared by every call. Use `tags=None` and create a new list inside the function when it's `None`.
The starter has two classic bugs. Both come from two names referring to one object. Fix them, keeping the names and parameters.

- `make_grid(rows, cols, fill)` must return `rows` **independent** rows of `cols` values.
- `add_tag(tag, tags)` appends `tag` to `tags` and returns it. When no list is given, it must start from a **fresh** empty list every time.
--- starter
def make_grid(rows, cols, fill=0):
    return [[fill] * cols] * rows


def add_tag(tag, tags=[]):
    tags.append(tag)
    return tags
--- tests
def test_grid_shape():
    assert make_grid(2, 3, 0) == [[0, 0, 0], [0, 0, 0]]


def test_grid_rows_are_independent():
    grid = make_grid(3, 3, 0)
    grid[0][0] = 1
    assert grid == [[1, 0, 0], [0, 0, 0], [0, 0, 0]]


def test_add_tag_to_a_given_list():
    tags = ["sql"]
    assert add_tag("joins", tags) == ["sql", "joins"]
    assert tags == ["sql", "joins"]


def test_default_list_is_fresh_each_call():
    assert add_tag("physics") == ["physics"]
    assert add_tag("chemistry") == ["chemistry"]
--- solution
def make_grid(rows, cols, fill=0):
    return [[fill] * cols for _ in range(rows)]


def add_tag(tag, tags=None):
    if tags is None:
        tags = []
    tags.append(tag)
    return tags
```

```py-exercise
title: Write your own deep copy
check: forbid copy
check: forbid deepcopy
hint: Recursion: a list becomes a new list of deep copies of its items; a dict becomes a new dict with the same keys and deep copies of its values.
hint: Anything else (ints, strings, `None`, tuples of immutables) is immutable here, so return it unchanged.
`copy.copy` makes a **shallow** copy: a new outer list whose items are the same objects. `copy.deepcopy` copies everything inside too.

Write `deep_copy(value)` for data made of lists, dicts and immutable values (numbers, strings, `None`). The result must be equal to the input and share **no** list or dict with it. Don't use the `copy` module or `.copy()`.
--- starter
def deep_copy(value):
    ...
--- tests
def test_equal_but_not_the_same_list():
    original = [1, [2, 3], [4, [5]]]
    clone = deep_copy(original)
    assert clone == original
    assert clone is not original
    assert clone[1] is not original[1]
    assert clone[2][1] is not original[2][1]


def test_changing_the_copy_leaves_the_original():
    question = {"id": 7, "tags": ["sql", "joins"], "meta": {"grade": 10}}
    clone = deep_copy(question)
    clone["tags"].append("windows")
    clone["meta"]["grade"] = 11
    assert question == {"id": 7, "tags": ["sql", "joins"], "meta": {"grade": 10}}


def test_immutable_values_come_back_as_they_are():
    assert deep_copy(5) == 5
    assert deep_copy("text") == "text"
    assert deep_copy(None) is None
--- solution
def deep_copy(value):
    if isinstance(value, list):
        return [deep_copy(item) for item in value]
    if isinstance(value, dict):
        return {key: deep_copy(item) for key, item in value.items()}
    return value
```

## 5. Who frees Python's memory?

C has `free`. CPython uses **reference counting**: every object counts how many references point at it (that's the counter in the object header from week 1). When the count drops to 0, the object is freed immediately. A separate **garbage collector** (`gc`) finds groups of objects that refer only to each other (cycles), which counting alone can't free.

```quiz
When is the list freed?

~~~python
def load():
    rows = [1, 2, 3]
    return len(rows)

total = load()
~~~
- [ ] When the program exits
- [x] When `load` returns: its frame is gone, so nothing refers to the list any more and its reference count drops to 0
- [ ] Never; Python doesn't free lists
- [ ] When the garbage collector runs a few seconds later
> The list object lived on the heap, but the only reference to it was the name `rows` in `load`'s frame. If `load` had returned `rows` itself, the caller's reference would keep it alive.
```

## 6. Bytes in files: Recover in Python

A file is bytes too. A JPEG always starts with the bytes `FF D8 FF`, followed by a fourth byte from `E0` to `EF` (its first four bits are `1110`). A camera's memory card stores files in **blocks** of 512 bytes, one file after another, so a new JPEG can only start at the beginning of a block. That's how CS50's Recover finds the photos.

In Python, indexing a `bytes` object gives an **int**: `b"\xff\xd8"[0] == 255`.

```py-exercise
title: Find where the JPEGs start
hint: Loop over block offsets: `range(0, len(data), block_size)`, and slice each block with `data[offset:offset + block_size]`.
hint: The first three bytes must equal `b"\xff\xd8\xff"`. For the fourth, `block[3] & 0xF0 == 0xE0` keeps the top four bits and checks they're `1110`.
hint: Return the block **number** (offset divided by the block size), not the byte offset.
Write `jpeg_starts(data, block_size)`. `data` is the raw `bytes` of a memory card. Return the list of block numbers (0, 1, 2 …) whose block begins with a JPEG signature: `FF D8 FF`, then a byte from `E0` to `EF`.

Ignore signatures that don't start at the beginning of a block, and a last block that is too short.
--- starter
def jpeg_starts(data, block_size):
    ...
--- tests
EMPTY = bytes(512)


def block(fourth_byte):
    return bytes([0xFF, 0xD8, 0xFF, fourth_byte]) + bytes(508)


def test_no_jpegs():
    assert jpeg_starts(EMPTY * 4, 512) == []


def test_finds_block_numbers():
    card = EMPTY + block(0xE0) + EMPTY + block(0xEF) + EMPTY
    assert jpeg_starts(card, 512) == [1, 3]


def test_fourth_byte_must_be_e0_to_ef():
    card = block(0xD0) + block(0xF0) + block(0xE7)
    assert jpeg_starts(card, 512) == [2]


def test_signature_must_start_the_block():
    shifted = bytes(10) + bytes([0xFF, 0xD8, 0xFF, 0xE0]) + bytes(498)
    assert jpeg_starts(shifted + block(0xE1), 512) == [1]


def test_short_last_block_and_other_block_size():
    card = bytes([0xFF, 0xD8, 0xFF, 0xE0]) + bytes(4) + bytes([0xFF, 0xD8])
    assert jpeg_starts(card, 8) == [0]
--- solution
SIGNATURE = b"\xff\xd8\xff"
TOP_FOUR_BITS = 0xF0
JPEG_MARKER = 0xE0


def jpeg_starts(data, block_size):
    return [offset // block_size for offset in range(0, len(data), block_size)
            if starts_jpeg(data[offset:offset + block_size])]


def starts_jpeg(block):
    if len(block) <= len(SIGNATURE):
        return False
    return block.startswith(SIGNATURE) and block[len(SIGNATURE)] & TOP_FOUR_BITS == JPEG_MARKER
```

## 7. Buffer overflows: why C is dangerous

C doesn't check array bounds. `int scores[3]; scores[5] = 99;` compiles and runs. It just writes into whatever memory comes after the array, which may be another variable or the return address of the function. That's a **buffer overflow**, behind decades of security holes.

```quiz
`char name[8]; scanf("%s", name);` and the user types a 20-letter name. What can happen? And in Python?
- [ ] C cuts the input to 8 characters automatically; Python does too
- [x] C writes past the end of `name` into nearby memory (a crash, wrong values, or an exploit); Python strings and lists grow or raise `IndexError`, so memory is never overwritten
- [ ] Both raise an error
- [ ] C raises `IndexError`; Python silently overwrites memory
> Bounds checks and automatic memory are a big reason languages like Python, Java, Go and Rust are called "memory-safe". The price is some speed and less control.
```

## Challenges

```challenge
title: Stack vs heap diagram
This is the week's theory **Output**: a diagram of the stack and the heap for a small program, on paper or in Excalidraw.
- [ ] Draw CS50's `swap` with pointers: `main`'s frame with `x` and `y`, `swap`'s frame with `a` and `b` pointing into `main`'s frame, before and after the swap
- [ ] Draw a C program that `malloc`s an array of 3 ints: the pointer on the stack, the array on the heap, and what changes after `free`
- [ ] Draw the Python version of section 4's `add(numbers)`: the two frames, the names, the one list object on the heap. Check it against [Python Tutor](https://pythontutor.com/python-compiler.html#mode=edit)
- [ ] Add one sentence under each: what is freed when, and by whom
> If your Python drawing matches Python Tutor's arrows, you've got the reference model. This is the picture to keep in mind for every "why did my list change?" bug.
```

```challenge
title: This week's project track
From the [Phase 1 project track](../phases/01-cs-foundations.md), week 2, in the `quizlab` repo:
- [ ] Add [Typer](https://typer.tiangolo.com/) and a `[project.scripts]` entry point, so `uv run quizlab --help` works
- [ ] `quizlab list`, `quizlab show <id>` and `quizlab add`, using last week's `domain.py` loader
- [ ] A missing id prints an error to stderr and exits with code 1 (Phase 0's exit-code lesson)
- [ ] Commit from the terminal
```

```challenge
title: DSA thread and logging
- [ ] 2 [NeetCode 150](https://neetcode.io/practice) problems from *Two Pointers*, saved in `python/`
- [ ] Log this week's study sessions in the tracker
```

## Recall questions

Answer these without notes on Sunday, and again next week:

1. What do `&n` and `*p` mean in C?
2. Why doesn't `swap(int a, int b)` work, and why does the pointer version?
3. What lives on the stack, what lives on the heap, and when is each freed?
4. Why does `[[0] * 3] * 3` give a grid whose rows change together?
5. Why is `def f(items=[])` a bug, and what's the fix?
6. How does CPython decide when to free an object? What does the `gc` module add?
