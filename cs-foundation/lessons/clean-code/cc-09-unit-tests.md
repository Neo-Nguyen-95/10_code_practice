---
title: Unit tests
section: clean-code
chapter: 9
minutes: 20
draft: true
summary: The three laws of TDD, tests kept as clean as production code, one concept per test, and the F.I.R.S.T. properties.
---

## Key ideas

- **The three laws of TDD:**
  1. Don't write production code until you have a failing test.
  2. Don't write more of a test than is enough to fail (not compiling counts as failing).
  3. Don't write more production code than is enough to pass the failing test.
- **Keep tests clean.** Dirty tests become harder to change than the code, then get abandoned, and then the code rots because nobody dares change it. **Tests make change possible.**
- **Readability is everything in a test.** Use the *Build–Operate–Check* (Arrange–Act–Assert) pattern, and build a small domain-specific testing language of helper functions.
- **One concept per test.** Keep asserts few, and all about one idea. The test name says which idea.
- **F.I.R.S.T.:**
  - **F**ast
  - **I**ndependent (no test depends on another's result)
  - **R**epeatable (in any environment, even offline)
  - **S**elf-validating (pass or fail, no log reading)
  - **T**imely (written just before the code)

## In Python

- Use **pytest**: plain `assert`, clear failure messages, **fixtures** for setup, and `@pytest.mark.parametrize` for many cases of one concept.
- Arrange–Act–Assert, with a name that reads as a sentence:

```python
def test_withdraw_more_than_balance_raises_and_keeps_balance():
    account = Account(balance=20)                 # arrange

    with pytest.raises(InsufficientFunds):        # act + assert
        account.withdraw(50)

    assert account.balance == 20
```

- Use `tmp_path` for files, and fakes or `monkeypatch` for the network and the clock. Tests must be repeatable.
- The *refactor* exercises in these lessons work like this: the tests are what let you change the code without fear.

## Try it

Write a test in the shape above for one function in your project. Then break the function on purpose and check that the test fails with a clear message.
