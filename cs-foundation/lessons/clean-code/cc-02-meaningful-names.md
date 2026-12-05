---
title: Meaningful names
section: clean-code
chapter: 2
minutes: 60
summary: Names that reveal intent, can be searched, carry no type codes, and give each concept one word. The cheapest way to make code readable.
---

## How to use this lesson

Names are everywhere in code: variables, functions, arguments, classes, modules. A good name answers three questions: **why it exists, what it does, and how it is used**. If a name needs a comment to explain it, the name is not good enough yet.

This lesson has three kinds of practice:

- **Quick checks**: spot the smell in a short example.
- **Refactor**: the code already works and the tests already pass, but it smells. Change the names and structure until every check is green, **without breaking a test**.
- **Write to spec**: write the code yourself from a description.

Follow your [practice loop](../../../docs/how-to-practice-coding.md): plan first, attempt, ask for the smallest hint, review, and later redo it from a blank editor. Your code runs in a separate Python process on your machine, so you can't break anything.

## 1. Use intention-revealing names

This function works. Can you tell what it is for?

```python
def get_them(the_list):
    list1 = []
    for x in the_list:
        if x[0] == 3:
            list1.append(x)
    return list1
```

The code is simple, yet you can't tell what it does without knowing the context: what is in `the_list`? Why does item `0` matter? What does `3` mean? What is the result used for? The answers aren't in the code, but they could be:

```python
SHIPPED = 3
STATUS = 0


def shipped_orders(orders):
    return [order for order in orders if order[STATUS] == SHIPPED]
```

The logic is exactly the same. Only the names changed, and now the code explains itself. (Going one step further, an `Order` class with an `is_shipped()` method would hide the index too.)

```quiz
A variable holds the number of days since a file was last changed. Which name is best?
- [ ] `d`
- [ ] `days`
- [x] `days_since_modified`
- [ ] `int_days`
> `d` says nothing, and `days` says *what unit* but not *what it measures*. `int_days` adds a type code, which the type hint already gives you. `days_since_modified` tells you what it means and its unit.
```

```py-exercise
title: Reveal the intent
kind: refactor
check: min_name_length 3
check: no_magic_numbers
hint: Start with the names: what is `b`? What is each `c`? What is `l` for?
hint: Give the 0 index and the status code 2 names as module-level constants, e.g. `STATUS = 0` and `CANCELLED = 2`.
hint: A list comprehension removes the temporary list completely.
`pending_refunds` gets a list of orders. Each order is a list `[status_code, order_id]`, and the status code `2` means *cancelled*. It returns the cancelled orders, because those need a refund.

Keep the function name `pending_refunds`. Rename everything else so the code reads like the sentence above.
--- starter
def pending_refunds(b):
    l = []
    for c in b:
        if c[0] == 2:
            l.append(c)
    return l
--- tests
def test_returns_only_cancelled_orders():
    orders = [[2, "A-17"], [1, "A-18"], [2, "B-03"], [3, "B-04"]]
    assert pending_refunds(orders) == [[2, "A-17"], [2, "B-03"]]


def test_no_orders():
    assert pending_refunds([]) == []


def test_nothing_cancelled():
    assert pending_refunds([[1, "A-1"], [3, "A-2"]]) == []
--- solution
STATUS = 0
CANCELLED = 2


def pending_refunds(orders):
    return [order for order in orders if order[STATUS] == CANCELLED]
```

## 2. Avoid disinformation, make meaningful distinctions

A name should not give **false clues**:

- `account_list` for something that is a `dict` or a `set` makes the reader think it's a list. Call it `accounts`.
- `l` and `O` look like `1` and `0`. Never use them as names.
- Two names that differ only slightly (`controller_for_efficient_handling_of_strings` and `controller_for_efficient_storage_of_strings`) are easy to mix up.

A name should also make a **real distinction**. If two things must have different names, the names should say how they differ:

- `a1, a2` say nothing. `source, destination` say everything.
- **Noise words** add letters but no meaning: `product_info` vs `product_data`, `the_customer` vs `customer`, `name_string` vs `name`, `money_amount` vs `money`. Which one should you call?
- In Python you can't have two functions with the same name, so people "fix" a clash by adding a noise word or a number. Rename both instead.

```quiz
A module has `get_active_account()`, `get_active_accounts()` and `get_active_account_info()`. What is the problem?
- [ ] The names are too long
- [x] The reader can't tell which one to call: the differences are noise, not meaning
- [ ] They should start with `fetch_` instead of `get_`
- [ ] Nothing: they are different functions
> The names differ in ways that carry no meaning. A caller has to read all three bodies to choose. Names like `active_account_for(user)`, `all_active_accounts()` and `account_summary(account)` would make the difference clear.
```

## 3. Pronounceable and searchable names

You talk about code with other people, so you need to be able to **say** the names. `gen_ymd_hms` (a generation timestamp) is awful in a code review; `generated_at` is easy.

You also **search** for names. Searching for `7` finds every 7 in the code base. Searching for `MAX_CLASSES_PER_STUDENT` finds exactly what you want. So:

- Give numbers and strings that mean something a **named constant** (Python convention: `UPPER_CASE` at module level).
- Single-letter names are fine only in a tiny scope, like `i` in a short loop. The longer the scope, the longer and more searchable the name should be.

```py-exercise
title: Make it searchable
kind: refactor
check: no_magic_numbers
check: min_name_length 3
check: max_function_lines 4
hint: What do 8, 20 and 30 mean? Give each one a name, at module level.
hint: Pull "pay for one day" into its own function. Then the weekly total is a `sum(...)` over the days.
`weekly_pay` gets the hours worked on each day of a week. The first 8 hours of a day pay 20 per hour, and every hour above 8 pays 30.

Keep the function name `weekly_pay` and its behaviour. Make the numbers searchable and the names pronounceable.
--- starter
def weekly_pay(h):
    t = 0
    for d in h:
        t += min(d, 8) * 20 + max(d - 8, 0) * 30
    return t
--- tests
def test_regular_week():
    assert weekly_pay([8, 8, 8, 8, 8]) == 800


def test_overtime_day():
    assert weekly_pay([10]) == 8 * 20 + 2 * 30


def test_short_day():
    assert weekly_pay([4]) == 80


def test_no_days():
    assert weekly_pay([]) == 0
--- solution
REGULAR_HOURS_PER_DAY = 8
HOURLY_RATE = 20
OVERTIME_HOURLY_RATE = 30


def weekly_pay(hours_per_day):
    return sum(pay_for_day(hours) for hours in hours_per_day)


def pay_for_day(hours):
    regular_hours = min(hours, REGULAR_HOURS_PER_DAY)
    overtime_hours = max(hours - REGULAR_HOURS_PER_DAY, 0)
    return regular_hours * HOURLY_RATE + overtime_hours * OVERTIME_HOURLY_RATE
```

## 4. Avoid encodings

Old code often put the **type** or **scope** inside a name: `str_name`, `i_count`, `lst_users` (Hungarian notation), `m_description` (a member variable), `IShapeFactory` (an interface). It made sense when compilers didn't check types and editors didn't color code.

In Python you don't need any of these:

- **Type hints** say the type: `name: str` rather than `str_name`. If the type changes, a hint is updated in one place. An encoded name keeps lying until someone renames it everywhere.
- **`self.`** already shows a member: `self.description`, not `self.m_description`.
- An interface is a `Protocol` or an abstract base class, and it gets the clean name: `ShapeFactory`. If something has to be encoded, encode the implementation: `ShapeFactoryImpl` (or better, a real name like `SvgShapeFactory`).

**Avoid mental mapping** too: a reader shouldn't have to translate `r` into "the URL with the host and scheme removed" in their head. Clarity beats cleverness.

```py-exercise
title: Drop the encodings
kind: refactor
check: no_encoded_names
hint: Remove the `lst_`, `i_` and `f_` prefixes. What is left is the real name.
hint: Add type hints to the signature so the type information isn't lost: `scores: list[float]`.
hint: Python's built-in `sum()` replaces the manual total.
`average_score` returns the average of the scores, or `None` when there are fewer scores than `min_count`.

Keep the function name and the order of the arguments.
--- starter
def average_score(lst_scores, i_min_count):
    f_total = 0.0
    for i_score in lst_scores:
        f_total += i_score
    if len(lst_scores) < i_min_count:
        return None
    return f_total / len(lst_scores)
--- tests
def test_average():
    assert average_score([80, 90], 2) == 85


def test_too_few_scores():
    assert average_score([80], 2) is None


def test_three_scores():
    assert average_score([70, 80, 90], 1) == 80
--- solution
def average_score(scores: list[float], min_count: int) -> float | None:
    if len(scores) < min_count:
        return None
    return sum(scores) / len(scores)
```

## 5. Class names, function names, one word per concept

Python has strong naming conventions (PEP 8). Following them is part of "meaningful":

| Thing | Convention | Good | Avoid |
|---|---|---|---|
| Class | `CapWords` **noun** | `Customer`, `WikiPage`, `AddressParser` | `Manager`, `Processor`, `Data`, `Info` (vague) |
| Function / method | `snake_case` **verb** | `post_payment()`, `delete_page()`, `save()` | `payment()`, `page_stuff()` |
| Boolean | reads as a question | `is_posted`, `has_children`, `can_retry` | `posted_flag`, `status` |
| Constant | `UPPER_CASE` | `MAX_RETRIES` | `max_retries` (looks changeable) |

Two more rules:

- **Pick one word per concept.** If `fetch_user()`, `retrieve_order()` and `get_invoice()` all do the same kind of thing, a reader will wonder what the difference is. Choose one (say `get_`) and use it everywhere.
- **Don't pun.** Don't use the same word for two *different* ideas. If `add()` everywhere means "sum two values", a method that inserts into a collection should be `insert()` or `append()`, not `add()`.
- **Don't be cute.** `whack()` instead of `kill()`, or `eat_my_shorts()` for "abort", is funny once. After that it's a puzzle.

```quiz
Which names follow these rules? Select all that apply.
- [x] `class InvoiceRepository` with a method `find_by_customer()`
- [ ] `class ProcessData` with a method `invoice()`
- [x] `def is_overdue(invoice) -> bool`
- [ ] `def holy_hand_grenade(items)` that deletes the items
- [ ] A module where both `fetch_user()` and `retrieve_order()` read from the database
> A class should be a noun (`InvoiceRepository`), a method a verb phrase (`find_by_customer`), and a boolean function a question (`is_overdue`). `ProcessData` is a verb phrase used as a class name. `holy_hand_grenade` is cute but doesn't say "delete". Mixing `fetch` and `retrieve` for the same concept makes readers look for a difference that isn't there.
```

## 6. Use the domain, add meaningful context

- **Solution domain names**: your readers are programmers, so CS terms are fine: `job_queue`, `visitor`, `cache`, `parser`.
- **Problem domain names**: when there is no programmer term, use the business's word: `premium`, `invoice`, `refund`. A domain expert can then help explain the code.
- **Add meaningful context.** On its own, `state` could be a US state, an app state or a finite-state machine. Next to `street`, `city` and `zipcode` it is clearly part of an address. The best context is a class: put the variables that belong together into an `Address`.
- **Don't add gratuitous context.** Inside a `billing` package you don't need `BillingInvoice`, `BillingCustomer`, `BillingAddress`. The module name (`billing.Invoice`) already gives that context.

```quiz
Your app is called "Gas Station Deluxe". Should every class be named `GsdAccount`, `GsdCustomer`, `GsdAddress`…?
- [ ] Yes: it groups the app's classes together
- [x] No: the package already gives that context, and the prefix hides the real names
- [ ] Only the public classes
> Shorter names are better as long as they are clear. Your editor sorts and completes by the first letters, so a shared prefix makes every name start the same. Use packages and modules for that context: `gsd.accounts.Account`.
```

```py-exercise
title: Give the variables a home
kind: spec
check: require_docstring
check: min_name_length 3
hint: `from dataclasses import dataclass`, then four `str` fields under `@dataclass class Address:`.
hint: A method gets `self`, so it can read `self.street` and so on. Put a docstring on the class and on the method.
Some code passes around four loose variables: `street`, `city`, `state` and `zipcode`. Give them context.

Write a dataclass `Address` with those four `str` fields, in that order. Add a method `as_one_line()` that returns them as `"street, city, state zipcode"`, for example `"12 Elm St, Springfield, IL 62704"`.

Give the class and the method a short docstring (public API).
--- starter
from dataclasses import dataclass


@dataclass
class Address:
    ...
--- tests
def test_fields_by_position():
    home = Address("12 Elm St", "Springfield", "IL", "62704")
    assert (home.street, home.city, home.state, home.zipcode) == ("12 Elm St", "Springfield", "IL", "62704")


def test_one_line():
    home = Address("12 Elm St", "Springfield", "IL", "62704")
    assert home.as_one_line() == "12 Elm St, Springfield, IL 62704"


def test_fields_by_name():
    office = Address(street="1 Main Rd", city="Austin", state="TX", zipcode="73301")
    assert office.as_one_line() == "1 Main Rd, Austin, TX 73301"
--- solution
from dataclasses import dataclass


@dataclass
class Address:
    """A postal address in the US style."""

    street: str
    city: str
    state: str
    zipcode: str

    def as_one_line(self) -> str:
        """The address on one line, as printed on an envelope."""
        return f"{self.street}, {self.city}, {self.state} {self.zipcode}"
```

## Recap

- A name should say **why it exists, what it does and how it is used**. If it needs a comment, rename it.
- No false clues (`account_list` for a dict), no noise words (`info`, `data`, `the_`), no number series (`a1, a2`).
- Names you can **say** and **search for**. Named constants instead of bare numbers.
- No type or scope codes: type hints and `self.` do that job.
- Classes are nouns, functions are verbs, booleans are questions. One word per concept, and one concept per word.
- Group related variables into a class for context. Don't prefix everything with the app's name.

**Next time:** in a week, press *Reset to starter* on each exercise and redo it without hints. Then rename three things in your own project code.
