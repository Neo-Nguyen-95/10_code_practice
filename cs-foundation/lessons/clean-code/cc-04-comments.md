---
title: Comments
section: clean-code
chapter: 4
minutes: 60
summary: Express yourself in code first. Know the few comments worth writing (intent, warnings, docstrings) and delete the rest.
---

## How to use this lesson

A comment is not "good documentation" by default. At best it fills a gap: the code couldn't say something by itself. At worst it **lies**. Code changes and gets moved, but comments are rarely updated with it, so the older a comment is, the more likely it is wrong.

So the rule of this chapter is: **before writing a comment, try to say the same thing in code.** Write the comment only if you can't.

As before: plan first, use hints one at a time, and redo the exercises from the starter later.

## 1. Explain yourself in code

The most common reason to write a comment is bad code. "This is confusing, let me add a comment" should be "this is confusing, let me **clean it up**".

```python
# Check whether the employee is eligible for full benefits
if employee.flags & HOURLY_FLAG and employee.age > 65:
    ...
```

```python
if employee.is_eligible_for_full_benefits():
    ...
```

The second version needs no comment: the **function name** is the comment, and unlike a comment, it gets used, tested and kept up to date. Often all it takes is a function or an **explaining variable** with the name the comment would have used.

```py-exercise
title: Turn the comment into names
kind: refactor
check: no_comments
check: no_magic_numbers
check: max_function_lines 2
hint: The comment lists three rules. Each rule can be a small function with a question-style name: `is_old_enough(customer)`, ...
hint: 21 and 2 need names too: `MINIMUM_AGE = 21` at module level. (0 is fine: "no unpaid fines" reads naturally.)
hint: `can_rent_car` then becomes one line: `return rule_a(customer) and rule_b(customer) and rule_c(customer)`.
`can_rent_car(customer)` decides whether a customer may rent a car. `customer` is a dict with `"age"`, `"licence_years"` and `"unpaid_fines"`.

Keep the function and its behaviour. Delete the comment, and make the code say everything the comment said.
--- starter
def can_rent_car(customer):
    # customer must be at least 21, have had a licence for 2+ years, and have no unpaid fines
    if customer["age"] >= 21 and customer["licence_years"] >= 2 and customer["unpaid_fines"] == 0:
        return True
    return False
--- tests
def test_eligible_customer():
    assert can_rent_car({"age": 30, "licence_years": 5, "unpaid_fines": 0}) is True


def test_exactly_at_the_limits():
    assert can_rent_car({"age": 21, "licence_years": 2, "unpaid_fines": 0}) is True


def test_too_young():
    assert can_rent_car({"age": 20, "licence_years": 3, "unpaid_fines": 0}) is False


def test_new_driver():
    assert can_rent_car({"age": 40, "licence_years": 1, "unpaid_fines": 0}) is False


def test_unpaid_fines():
    assert can_rent_car({"age": 40, "licence_years": 10, "unpaid_fines": 1}) is False
--- solution
MINIMUM_AGE = 21
MINIMUM_LICENCE_YEARS = 2


def can_rent_car(customer):
    return is_old_enough(customer) and is_experienced_driver(customer) and has_no_unpaid_fines(customer)


def is_old_enough(customer):
    return customer["age"] >= MINIMUM_AGE


def is_experienced_driver(customer):
    return customer["licence_years"] >= MINIMUM_LICENCE_YEARS


def has_no_unpaid_fines(customer):
    return customer["unpaid_fines"] == 0
```

## 2. Good comments

Some comments are worth having. Even so, the best comment is the one you found a way not to write.

| Kind | Example | Why it's good |
|---|---|---|
| **Legal** | `# Copyright (c) 2026 Example Ltd. MIT License.` | Required. Keep it short, or refer to a LICENSE file |
| **Informative** | `# Matches times like 13:45:00 or 9:05` above a regex | A regex can't explain itself. (A well-named constant may also do the job) |
| **Explanation of intent** | `# Sort by score first, so ties keep their original order (sort is stable)` | Says *why* a decision was made, which the code can't |
| **Clarification** | `assert a < b  # "a" sorts before "b"` | Turns an obscure value you can't change into something readable |
| **Warning of consequences** | `# Takes ~10 minutes: don't run it in the normal test suite` | Stops a colleague from making a costly mistake |
| **TODO** | `# TODO: remove once all clients send ISO dates` | Notes work that can't be done yet. Review them regularly, so they don't become an excuse for bad code |
| **Amplification** | `name = raw.strip()  # the trailing space breaks the lookup` | Stresses that something looks small but matters |
| **Docstrings for public APIs** | `"""Return the minutes in a duration like '1h30m'."""` | A public function's contract: what it takes, returns and raises. In Python that's a docstring (PEP 257), not a `#` comment |

```quiz
Which of these comments are worth keeping? Select all that apply.
- [x] `# Uses a stable sort so earlier submissions win ties`
- [ ] `# increment i` above `i += 1`
- [x] `# WARNING: not thread-safe; create one parser per thread`
- [ ] `# Added by A.B. on 2026-03-02`
- [x] `# TODO: drop the v1 fallback when the mobile app stops sending it`
> Explaining *why* (stable sort), warning about consequences, and a TODO that names a real future change are all useful. `# increment i` repeats the code. Who changed what and when belongs to **git** (`git blame`, `git log`), not a comment.
```

## 3. Bad comments

Most comments are bad. Recognise them so you can delete them:

- **Mumbling**: a comment that only makes sense to its author (`# load defaults if needed`, but which defaults? when are they needed?).
- **Redundant**: it says exactly what the code says, only more slowly. `# return the total` above `return total`.
- **Misleading**: almost right, which is worse than absent. `# returns when the connection closes` when it really returns after a timeout too.
- **Mandated**: "every function must have a docstring" produces `"""The name. :param name: the name"""`. That's clutter.
- **Journal**: a change log at the top of the file. Version control does this.
- **Noise**: `# default constructor`, `# the day of the month`. Your eyes learn to skip them, and then they skip the one that matters.
- **Position markers / banners**: `# ======== helpers ========`. A file that needs them is often doing too much: split it into modules.
- **Attributions**: `# added by Rick`. Again, that's what git is for.
- **Commented-out code**: others are afraid to delete it ("maybe it matters?"), so it piles up forever. **Delete it. Git remembers.**
- **Nonlocal information**: a comment about a default port set in some *other* file. When that file changes, this comment becomes a lie.
- **Too much information**: history, RFC discussions, or a story in a comment. Link to it instead.

```py-exercise
title: Clean out the noise
kind: refactor
check: no_comments
hint: Go through the comments one by one and ask "does this tell me anything the code doesn't?". Here the answer is always no.
hint: The commented-out code and the change log go too: git remembers both.
`final_price(price, discount_percent)` returns the price after the discount, rounded to cents.

Keep the function and its behaviour. Remove every comment that doesn't earn its place. (Here, that's all of them.)
--- starter
# ======================= pricing =======================
# 2026-11-02 A.B.: added discount
# 2026-11-09 C.D.: fixed rounding


def final_price(price, discount_percent):
    # compute the discount
    discount = price * discount_percent / 100  # divide by 100 for percent
    # old way:
    # discount = price * 0.1
    # return the price minus the discount
    return round(price - discount, 2)
--- tests
def test_ten_percent_off():
    assert final_price(50, 10) == 45


def test_no_discount():
    assert final_price(19.99, 0) == 19.99


def test_rounds_to_cents():
    assert final_price(10, 33) == 6.7
--- solution
def final_price(price, discount_percent):
    discount = price * discount_percent / 100
    return round(price - discount, 2)
```

```quiz
A file starts with 40 lines of commented-out functions "in case we need them again". What should you do?
- [ ] Keep them: deleting code is risky
- [ ] Move them into a `# DEPRECATED` section at the bottom
- [x] Delete them: they're in the git history if anyone ever needs them
- [ ] Add a comment explaining why they're commented out
> Commented-out code rots: it isn't run or tested, and it stops matching the code around it. Everyone is afraid to remove it, so it stays forever. Version control already keeps every old version.
```

## 4. Docstrings: the comment Python wants

For **public** functions, classes and modules, a docstring is the right place for the contract: what it does, what goes in, what comes out, and what it raises. Tools show it (`help()`, your editor's hover, documentation generators). Keep it:

- **Short and true.** One summary line in the imperative ("Return…", "Parse…"), then details only if needed.
- **About the contract, not the implementation.** How it works is the code's job.
- **Without repeating the type hints.** `def parse(text: str) -> int` already says the types.

Private helpers (`_name`) with a good name usually need no docstring at all.

```py-exercise
title: Write the public API, with a docstring
kind: spec
check: require_docstring
check: max_comments 1
check: no_magic_numbers
hint: A regex with two optional groups matches the format: `re.compile(r"(?:(\d+)h)?(?:(\d+)m)?")`. Use `fullmatch` so nothing else is allowed.
hint: That regex also matches the empty string, so reject empty text yourself.
hint: 60 is a magic number here. `MINUTES_PER_HOUR = 60`. One `#` comment is allowed, for example to explain the regex.
Write `parse_duration(text)`. It turns a duration like `"1h30m"`, `"2h"` or `"45m"` into a number of **minutes** (`90`, `120`, `45`). Surrounding spaces are ignored. Anything else, including an empty string, raises `ValueError`.

It's a public function, so give it a docstring that states this contract.
--- starter
def parse_duration(text):
    ...
--- tests
def test_hours_and_minutes():
    assert parse_duration("1h30m") == 90


def test_hours_only():
    assert parse_duration("2h") == 120


def test_minutes_only():
    assert parse_duration(" 45m ") == 45


def raises_value_error(text):
    try:
        parse_duration(text)
    except ValueError:
        return True
    return False


def test_rejects_bad_input():
    assert raises_value_error("abc"), "abc"
    assert raises_value_error("10"), "a number without a unit"
    assert raises_value_error(""), "the empty string"
--- solution
import re

# hours then minutes, each part optional: "1h30m", "2h", "45m"
DURATION = re.compile(r"(?:(\d+)h)?(?:(\d+)m)?")
MINUTES_PER_HOUR = 60


def parse_duration(text: str) -> int:
    """Return the number of minutes in a duration like "1h30m", "2h" or "45m".

    Surrounding spaces are ignored. Raise ValueError for anything else,
    including an empty string.
    """
    match = DURATION.fullmatch(text.strip())
    if not text.strip() or match is None:
        raise ValueError(f"not a duration: {text!r}")
    hours, minutes = (int(part or 0) for part in match.groups())
    return hours * MINUTES_PER_HOUR + minutes
```

## Recap

- Comments don't make up for bad code. Clean the code instead.
- Say it in code first: a well-named function or explaining variable beats a comment.
- Good comments explain **why**, warn of consequences, mark real TODOs, or clarify something you can't change. Public APIs get docstrings.
- Delete redundant, noisy, misleading and journal comments, banners, attributions and **commented-out code**. Git remembers.

**Next time:** redo the exercises from the starter. Then search your own project for `#` and delete or replace three comments.
