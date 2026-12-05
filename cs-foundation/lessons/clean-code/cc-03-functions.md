---
title: Functions
section: clean-code
chapter: 3
minutes: 90
summary: Small functions that do one thing at one level of abstraction, with few arguments, no hidden side effects, and exceptions instead of error codes.
---

## How to use this lesson

Functions are the first unit of organisation in any program. This chapter's rules all serve one goal: **a reader should understand each function at a glance and trust that it does what its name says, and nothing else.**

The exercises are *refactor* (working code that smells: keep the tests green and make the checks pass) and *write to spec*. Plan in words before you type, use hints one at a time, and redo each exercise from the starter a week later.

## 1. Small! Do one thing

The first rule of functions is that they should be **small**. The second rule is that they should be **smaller than that**. There's no exact number, but most clean functions are a handful of lines. The body of an `if`, `else` or `while` is often a single line: a call to another, well-named function.

> **Functions should do one thing. They should do it well. They should do it only.**

How do you know a function does "one thing"? Two tests:

- You can describe it in one short sentence of the form "**To** *(function name)*, **we** *(steps one level below)*." For example: *To build the order report, we parse the valid orders, and we format a summary of them.*
- You **cannot** extract another function from it with a name that isn't just a restatement of its code.

A function that has **sections** (blocks separated by blank lines or comments like `# validate`, `# compute`, `# format`) is obviously doing more than one thing.

```py-exercise
title: Break up the report
kind: refactor
check: max_function_lines 6
check: max_nesting 1
check: min_functions 3
hint: List the "sections" of `order_report`: skipping blank lines, parsing a line, skipping bad quantities, totalling, formatting.
hint: A small `Order` dataclass (name, quantity, price) gives the parsed line a shape. Then write `parse_order(line) -> Order`.
hint: The top-level function can read like the "To … we …" sentence: parse the non-blank lines, keep the valid ones, return "No orders" or a formatted summary.
`order_report` gets lines like `"pen,2,1.50"` (name, quantity, unit price). It ignores blank lines and orders with a quantity of 0 or less. It returns `"No orders"`, or a summary like `"2 order(s), total 15.00"`.

Keep `order_report` and its behaviour. Split it so each function does one thing.
--- starter
def order_report(lines):
    total = 0
    count = 0
    for line in lines:
        line = line.strip()
        if not line:
            continue
        name, quantity, price = line.split(",")
        quantity = int(quantity)
        price = float(price)
        if quantity <= 0:
            continue
        total += quantity * price
        count += 1
    if count == 0:
        return "No orders"
    return f"{count} order(s), total {total:.2f}"
--- tests
def test_counts_and_totals():
    assert order_report(["pen,2,1.50", "book,1,12.00"]) == "2 order(s), total 15.00"


def test_skips_blank_lines():
    assert order_report(["", "pen,1,1.00", "   "]) == "1 order(s), total 1.00"


def test_skips_quantities_below_one():
    assert order_report(["pen,0,1.00", "ink,-1,3.00", "pad,3,2.00"]) == "1 order(s), total 6.00"


def test_no_orders():
    assert order_report([]) == "No orders"
    assert order_report(["pen,0,1.00"]) == "No orders"
--- solution
from dataclasses import dataclass


@dataclass
class Order:
    name: str
    quantity: int
    unit_price: float


def order_report(lines):
    orders = [parse_order(line) for line in lines if line.strip()]
    valid_orders = [order for order in orders if order.quantity > 0]
    if not valid_orders:
        return "No orders"
    return summary(valid_orders)


def parse_order(line):
    name, quantity, unit_price = line.strip().split(",")
    return Order(name, int(quantity), float(unit_price))


def summary(orders):
    total = sum(order.quantity * order.unit_price for order in orders)
    return f"{len(orders)} order(s), total {total:.2f}"
```

## 2. One level of abstraction, read top to bottom

Every statement in a function should be at the **same level of abstraction**. Mixing levels confuses readers: they can't tell whether a line is an essential idea or a detail.

```python
def render_invoice(invoice):
    html = "<h1>" + invoice.customer.name.strip().title() + "</h1>"   # low-level string details
    html += render_lines(invoice.lines)                                # high-level step
    if invoice.total > 0 and not invoice.paid:                          # business rule, spelled out
        html += "<p class='due'>Amount due</p>"
    return html
```

Better: each line is one step, and the details live one level down.

```python
def render_invoice(invoice):
    return render_header(invoice.customer) + render_lines(invoice.lines) + render_due_notice(invoice)
```

**The stepdown rule:** order the code so it reads like a top-down story. Each function is followed by the ones it calls, one level of abstraction lower. In a Python module, put the high-level public function first and its helpers below it (Python looks names up when the function is *called*, so the order doesn't matter to the interpreter).

```quiz
Which line is at a *different* level of abstraction from the others?

`def enroll(student, course):` → `check_prerequisites(student, course)`, `reserve_seat(course)`, `student.courses.append(course.id) if course.id not in student.courses else None`, `send_welcome_email(student, course)`
- [ ] `check_prerequisites(student, course)`
- [ ] `reserve_seat(course)`
- [x] the `student.courses.append(...)` line
- [ ] `send_welcome_email(student, course)`
> Three lines are named steps. The `append` line spells out low-level list handling in the middle of them. Extract it as `add_course(student, course)` and the function reads like a story.
```

## 3. Replace `if/elif` type switches

A long `if/elif` chain on a "type" field breaks several rules at once. It's long, it does more than one thing, and it has to change every time a new type is added. Worse, the same chain tends to be **copied** into every function that depends on the type (`calculate_pay`, `is_payday`, `deliver_pay`…).

The book's answer is **polymorphism**: one class per type, each with its own `calculate_pay()`, created in a single factory. The `if` chain then exists in only one place. In Python you have a lighter option too: a **dict that maps the type to a function**.

```python
class HourlyEmployee(Employee):
    def calculate_pay(self):
        return self.hours * self.rate
```

```py-exercise
title: Replace the if/elif chain
kind: refactor
check: max_branches 1
check: max_function_lines 4
hint: Write one small function per employee type: `commissioned_pay(employee)`, `hourly_pay(employee)`, `salaried_pay(employee)`.
hint: A module-level dict maps the type string to its function: `PAY_CALCULATORS = {"hourly": hourly_pay, ...}`.
hint: `calculate_pay` looks up the function with `.get()`. If it gets `None`, it raises the `ValueError`, which is the one `if` it still needs.
`calculate_pay(employee)` gets a dict with a `"type"` key and returns the pay. An unknown type must raise `ValueError`.

Keep `calculate_pay` and its behaviour, but get rid of the `if/elif` chain.
--- starter
def calculate_pay(employee):
    if employee["type"] == "commissioned":
        return employee["base"] + employee["sales"] * employee["rate"]
    elif employee["type"] == "hourly":
        return employee["hours"] * employee["rate"]
    elif employee["type"] == "salaried":
        return employee["base"]
    else:
        raise ValueError(f"unknown employee type: {employee['type']}")
--- tests
def test_commissioned():
    assert calculate_pay({"type": "commissioned", "base": 1000, "sales": 5000, "rate": 0.1}) == 1500


def test_hourly():
    assert calculate_pay({"type": "hourly", "hours": 40, "rate": 25}) == 1000


def test_salaried():
    assert calculate_pay({"type": "salaried", "base": 3000}) == 3000


def test_unknown_type_raises_value_error():
    try:
        calculate_pay({"type": "intern"})
    except ValueError:
        return
    raise AssertionError("expected ValueError for an unknown employee type")
--- solution
def commissioned_pay(employee):
    return employee["base"] + employee["sales"] * employee["rate"]


def hourly_pay(employee):
    return employee["hours"] * employee["rate"]


def salaried_pay(employee):
    return employee["base"]


PAY_CALCULATORS = {
    "commissioned": commissioned_pay,
    "hourly": hourly_pay,
    "salaried": salaried_pay,
}


def calculate_pay(employee):
    calculator = PAY_CALCULATORS.get(employee["type"])
    if calculator is None:
        raise ValueError(f"unknown employee type: {employee['type']}")
    return calculator(employee)
```

## 4. Function arguments

The ideal number of arguments is **zero**, then one, then two. Three needs a good reason, and more than three needs a very good one. Every argument is something the reader must understand, and every combination is something a test must cover.

- **One argument, two common forms:** asking a question about it (`file_exists(path)`) or transforming it into something else (`open_file(path)` returns a file). A third form is an **event**: `password_attempt_failed_n_times(attempts)` changes state and returns nothing.
- **Flag arguments are ugly.** `render(page, True)` loudly says the function does two things: one when the flag is true and one when it is false. Write two functions instead.
- **Two arguments** are fine when they are natural parts of one value (`Point(x, y)`). Watch the order: in `assert_equal(expected, actual)` people mix the two up all the time.
- **Argument objects:** when a function needs three or more values that belong together, they're probably a concept with a name. `make_circle(x, y, radius)` becomes `make_circle(center: Point, radius)`. In Python that's a small `@dataclass`.
- **Python helps:** keyword-only arguments (`def connect(host, *, timeout, retries)`) make call sites read clearly: `connect("db", timeout=5, retries=3)`.
- **Verbs and keywords:** the name and the argument should read as a phrase. `write(name)` is OK, but `write_field(name)` says more.

```py-exercise
title: Kill the flag argument
kind: spec
check: no_flag_args
check: no_magic_numbers
hint: The two behaviours become two functions. The tax version can call the plain one.
hint: The `1.1` hides a tax rate. Name it at module level, e.g. `TAX_RATE = 0.1`, and multiply by `(1 + TAX_RATE)`.
This function uses a flag argument:

`def price_label(amount, include_tax=False)` returns `"$5.00"` when the flag is off, and `"$5.50 (incl. tax)"` (10 % tax) when it's on.

Replace it with **two** functions without a flag:

- `price_label(amount)` → `"$5.00"`
- `price_label_with_tax(amount)` → `"$5.50 (incl. tax)"`
--- starter
def price_label(amount, include_tax=False):
    if include_tax:
        return f"${amount * 1.1:.2f} (incl. tax)"
    return f"${amount:.2f}"
--- tests
def test_plain_label():
    assert price_label(5) == "$5.00"
    assert price_label(12.5) == "$12.50"


def test_label_with_tax():
    assert price_label_with_tax(5) == "$5.50 (incl. tax)"
    assert price_label_with_tax(10) == "$11.00 (incl. tax)"
--- solution
TAX_RATE = 0.1


def price_label(amount):
    return f"${amount:.2f}"


def price_label_with_tax(amount):
    return f"{price_label(amount * (1 + TAX_RATE))} (incl. tax)"
```

```quiz
`def schedule_meeting(title, day, start_hour, end_hour, room_name, room_floor):` Which change helps the most?
- [ ] Shorten the argument names
- [ ] Give every argument a default value
- [x] Group related values into objects, e.g. `TimeSlot(day, start_hour, end_hour)` and `Room(name, floor)`
- [ ] Turn it into `schedule_meeting(*args)`
> Six positional values are easy to pass in the wrong order. `start_hour` and `end_hour` belong together, and so do the room's name and floor. With argument objects the call becomes `schedule_meeting(title, slot, room)`, and those objects can be reused and validated in one place.
```

## 5. No side effects, and command–query separation

A **side effect** is a lie: the function promises to do one thing but secretly does another.

```python
def check_password(user, password):
    if hash_password(password) == user.password_hash:
        session.initialize()          # surprise!
        return True
    return False
```

The name says "check". Anyone who calls it just to check a password will also wipe the current session. That's a **temporal coupling**: it is only safe to call at one moment. If you really need both, say so in the name (`check_password_and_initialize_session`), though that also shows it does two things.

**Command–query separation:** a function should either **do** something (a command, which changes state and returns `None`) or **answer** something (a query, which returns a value and changes nothing). Not both.

- `def set_attribute(name, value) -> bool` (sets it, and returns whether it existed?) leads to puzzles like `if set_attribute("user", "bob"):`.
- Split it: `if attribute_exists("user"): set_attribute("user", "bob")`.
- Also watch out for **output arguments**: a function that changes the list or dict you pass in. Prefer returning a new value, or make it a method on the object being changed (`report.append_footer()`).

```quiz
Which of these functions follow command–query separation? Select all that apply.
- [x] `def total(cart) -> float` that sums the prices and changes nothing
- [ ] `def pop_and_count(stack) -> int` that removes the top item and returns how many are left
- [x] `def add_item(cart, item) -> None` that appends the item
- [ ] `def is_valid(form) -> bool` that also fixes the email's capitalisation in `form`
> `total` is a pure query and `add_item` is a pure command. `pop_and_count` both changes the stack and answers a question. `is_valid` sounds like a query but secretly changes `form`, which is a side effect.
```

## 6. Prefer exceptions to error codes

Returning error codes (`-1`, `None`, `"ERR"`) from a command forces every caller to check them **right away**, which leads to deeply nested `if`s. It's also easy to forget a check. Raising an **exception** separates the error handling from the happy path:

```python
try:
    delete_page(page)
    registry.delete_reference(page.name)
    config_keys.delete_key(page.name.make_key())
except PageError as error:
    logger.error(error)
```

Two more rules from the book:

- **Extract the `try` body** into its own function. Error handling is one thing, so a function that handles errors should do nothing else.
- **Don't repeat yourself (DRY).** Duplication is the root of many problems: the same rule written in three places will eventually disagree with itself. Pull it into one function.

```py-exercise
title: Raise, don't return codes
kind: spec
check: max_nesting 1
hint: Define two exception classes: `class UnknownAccount(Exception): pass`, and the same for `InsufficientFunds`.
hint: Check each problem and raise straight away (a "guard clause"). Then the happy path runs without any nesting.
This function reports problems with return codes:

- `-1`: unknown account
- `-2`: not enough money
- `0`: success

Write `withdraw(balances, account_id, amount)`, where `balances` is a dict like `{"acc-1": 100}`. It takes the money out and returns `None`: it's a command. For problems it raises an exception instead of returning a code:

- `UnknownAccount` if `account_id` is not in `balances`
- `InsufficientFunds` if the balance is less than `amount`. The balance must stay unchanged.

Define both exception classes, subclassing `Exception`.
--- starter
def withdraw(balances, account_id, amount):
    if account_id not in balances:
        return -1
    else:
        if balances[account_id] < amount:
            return -2
        else:
            balances[account_id] -= amount
            return 0
--- tests
def test_withdraw_takes_the_money_out():
    balances = {"acc-1": 100}
    assert withdraw(balances, "acc-1", 30) is None
    assert balances == {"acc-1": 70}


def test_unknown_account_raises():
    try:
        withdraw({"acc-1": 100}, "acc-9", 10)
    except UnknownAccount:
        return
    raise AssertionError("expected UnknownAccount")


def test_insufficient_funds_raises_and_keeps_the_balance():
    balances = {"acc-1": 20}
    try:
        withdraw(balances, "acc-1", 50)
    except InsufficientFunds:
        assert balances == {"acc-1": 20}
        return
    raise AssertionError("expected InsufficientFunds")


def test_exceptions_are_exceptions():
    assert issubclass(UnknownAccount, Exception) and issubclass(InsufficientFunds, Exception)
--- solution
class UnknownAccount(Exception):
    pass


class InsufficientFunds(Exception):
    pass


def withdraw(balances, account_id, amount):
    if account_id not in balances:
        raise UnknownAccount(account_id)
    if balances[account_id] < amount:
        raise InsufficientFunds(f"{account_id} has {balances[account_id]}, needs {amount}")
    balances[account_id] -= amount
```

## 7. How do you write functions like this?

Nobody writes clean functions on the first try. Writing code is like writing an essay: **first draft, then edit**.

1. Get it working first. The first draft can be long, nested, and full of bad names.
2. Write **tests** that cover it, so you can change it safely.
3. Then refine: rename, extract functions, remove duplication, reorder by the stepdown rule, and run the tests after every small step.

That's exactly what the *refactor* exercises train: the tests are the safety net, and the checks are the editor's notes.

## Recap

- Small, then smaller. One thing, at one level of abstraction, read top-down.
- Replace type switches with a dict of functions or polymorphism, written in only one place.
- Few arguments. No flag arguments. Group related values into objects, and use keyword-only arguments for clarity.
- No hidden side effects. A function either does something or answers something, not both.
- Raise exceptions instead of returning error codes. Keep the error handling in its own function.
- Don't repeat yourself. Draft, test, then refine.

**Next time:** redo the exercises from the starter. Then pick the longest function in your own project and apply the "To … we …" test to it.
