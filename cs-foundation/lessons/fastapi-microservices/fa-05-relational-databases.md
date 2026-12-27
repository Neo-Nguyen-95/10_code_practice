---
title: Relational databases
section: fastapi-microservices
chapter: 5
minutes: 120
summary: Replace the dict with a real database. One engine per process, one session per request, all-or-nothing transfers, safe simultaneous withdrawals, and no hidden queries.
---

## How to use this lesson

So far your bank forgot everything at each restart. In this chapter it gets a database. For a bank this is the most important chapter of the book, because most of the mistakes here lose money.

- **In the book:** chapter 5, *Connecting to a Relational Database* (pages 107–160). It shows four ORMs. Read the SQLAlchemy part and the CQRS part, and skim the rest.
- **From earlier chapters:** the repository layer and `yield` dependencies (chapter 3).
- **The database in the exercises is SQLite**, in a temporary file. It needs no server. The challenge moves the bank to PostgreSQL.

Before you start, make sure you can read a simple `SELECT`, `UPDATE` and `JOIN`. An ORM writes the SQL for you, but you answer for it.

## 1. Engine, model, session

An **ORM** (object-relational mapper) turns rows into objects and changes to objects into SQL. **SQLAlchemy** is the one to learn. It has three parts:

```python
from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///bank.db")          # 1. the engine

class Base(DeclarativeBase):
    pass

class Card(Base):                                    # 2. a model = a table
    __tablename__ = "cards"
    id: Mapped[int] = mapped_column(primary_key=True)
    holder: Mapped[str]
    nickname: Mapped[str | None]                     # this one may be NULL
    monthly_limit: Mapped[int] = mapped_column(default=0)

with Session(engine) as session:                     # 3. a session
    session.add(Card(holder="Lan"))
    session.commit()
    cards = session.scalars(select(Card).where(Card.monthly_limit == 0)).all()
```

| Part | What it is | How many |
|---|---|---|
| **Engine** | A pool of database connections | One per process |
| **Session** | One unit of work: the objects you loaded, the changes you made, one transaction at a time | One per request |
| **Model** | A class for a table | One per table |

These four calls cover most of the reading and writing:

- `session.get(Card, 7)`: one row by its primary key, or `None`
- `session.scalars(select(Card).where(...)).all()`: a list of objects
- `session.add(card)`: a new row, written at the next commit
- `session.commit()`: make everything permanent

To change a row, change the object: `card.monthly_limit = 500`, then `commit()`. The session noticed the change and writes the `UPDATE` itself.

```quiz
Your service handles 50 requests at the same moment, in one process. How many engines and sessions should it have?
- [ ] 50 engines, 50 sessions
- [ ] 1 engine, 1 session
- [x] 1 engine, 50 sessions
- [ ] 1 engine, and one session for each `APIRouter`
> The engine is made for sharing: it lends connections from its pool. A session belongs to **one** request. If two requests share a session, then one customer's `rollback()` also cancels the other customer's changes. The last answer is what the book recommends, and it has exactly this problem.
```

Money is stored as a **whole number** in the smallest unit (đồng, cents), or as `Numeric`. Never as `float`: `0.1 + 0.2` isn't `0.3` there.

```py-exercise
title: Accounts that survive a restart
kind: spec
packages: fastapi httpx2 sqlalchemy
hint: The model has four columns: `id: Mapped[int] = mapped_column(primary_key=True)`, `owner: Mapped[str]`, `pin: Mapped[str]` and `balance: Mapped[int] = mapped_column(default=0)`. Call `Base.metadata.create_all(engine)` **after** the class.
hint: `get_session` is short, because `with` closes the session in every case: `with Session(engine) as session: yield session`.
hint: Wire the layers as in chapter 3: `get_repository(session: Annotated[Session, Depends(get_session)])` returns `AccountRepository(session)`.
hint: `add` creates an `Account`, calls `session.add(account)` and `session.commit()`, then returns the account. Its `id` is filled in by the database.
hint: For the list: `session.scalars(select(Account).order_by(Account.owner)).all()`.
The accounts live in a dict. Move them to the database:

- A model `Account` for the table `accounts`, with `id`, `owner`, `pin` and `balance` (starts at 0)
- `get_session()`: one session per request, always closed
- `AccountRepository(session)` with `add(owner, pin)`, `get(account_id)` (returns `None` if there is none) and `list_all()` (sorted by owner)
- The three endpoints use the repository, and an unknown account is a 404

`AccountOut` already has `from_attributes=True`, so FastAPI can read your `Account` objects. It also keeps the PIN out of the answers. (A real bank stores only a **hash** of the PIN. That's chapter 7.)
--- starter
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///bank.db")


class Base(DeclarativeBase):
    pass


class AccountIn(BaseModel):
    owner: str
    pin: str


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner: str
    balance: int


app = FastAPI()
accounts = {}


@app.post("/accounts", status_code=201)
def create_account(account: AccountIn) -> AccountOut:
    new_id = len(accounts) + 1
    accounts[new_id] = AccountOut(id=new_id, owner=account.owner, balance=0)
    return accounts[new_id]


@app.get("/accounts")
def list_accounts() -> list[AccountOut]:
    return list(accounts.values())


@app.get("/accounts/{account_id}")
def read_account(account_id: int) -> AccountOut:
    return accounts[account_id]
--- tests
from fastapi.testclient import TestClient
from sqlalchemy import text


def new_client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    return TestClient(app)


def create(client, owner):
    return client.post("/accounts", json={"owner": owner, "pin": "1234"})


def test_create_and_read():
    client = new_client()
    created = create(client, "Lan")
    assert created.status_code == 201
    assert created.json() == {"id": 1, "owner": "Lan", "balance": 0}
    assert client.get("/accounts/1").json() == {"id": 1, "owner": "Lan", "balance": 0}


def test_the_account_is_in_the_database():
    create(new_client(), "Lan")
    with engine.connect() as connection:
        rows = connection.execute(text("SELECT owner, pin, balance FROM accounts")).all()
    assert [tuple(row) for row in rows] == [("Lan", "1234", 0)]


def test_the_list_is_sorted_by_owner():
    client = new_client()
    for owner in ("Minh", "An", "Lan"):
        create(client, owner)
    assert [account["owner"] for account in client.get("/accounts").json()] == ["An", "Lan", "Minh"]


def test_unknown_account_is_404():
    assert new_client().get("/accounts/99").status_code == 404


def test_the_repository_works_without_fastapi():
    new_client()
    with Session(engine) as session:
        repository = AccountRepository(session)
        assert repository.get(1) is None
        assert repository.add("Lan", "1234").id == 1
        assert repository.get(1).owner == "Lan"


def test_every_connection_goes_back_to_the_pool():
    client = new_client()
    create(client, "Lan")
    for _ in range(3):
        client.get("/accounts/1")
        client.get("/accounts/99")
    assert engine.pool.checkedout() == 0, "a session was not closed"


def test_the_session_is_a_dependency():
    session = next(get_session())
    assert isinstance(session, Session)
--- solution
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///bank.db")


class Base(DeclarativeBase):
    pass


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner: Mapped[str]
    pin: Mapped[str]
    balance: Mapped[int] = mapped_column(default=0)


Base.metadata.create_all(engine)


class AccountRepository:
    def __init__(self, session):
        self.session = session

    def add(self, owner, pin):
        account = Account(owner=owner, pin=pin)
        self.session.add(account)
        self.session.commit()
        return account

    def get(self, account_id):
        return self.session.get(Account, account_id)

    def list_all(self):
        return self.session.scalars(select(Account).order_by(Account.owner)).all()


def get_session():
    with Session(engine) as session:
        yield session


def get_repository(session: Annotated[Session, Depends(get_session)]):
    return AccountRepository(session)


Repository = Annotated[AccountRepository, Depends(get_repository)]


class AccountIn(BaseModel):
    owner: str
    pin: str


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner: str
    balance: int


app = FastAPI()


@app.post("/accounts", status_code=201)
def create_account(account: AccountIn, repository: Repository) -> AccountOut:
    return repository.add(account.owner, account.pin)


@app.get("/accounts")
def list_accounts(repository: Repository) -> list[AccountOut]:
    return repository.list_all()


@app.get("/accounts/{account_id}")
def read_account(account_id: int, repository: Repository) -> AccountOut:
    account = repository.get(account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return account
```

Compare your endpoints with the ones from chapter 3. They look the same, although everything below them has changed. That's what the repository layer is for.

## 2. All or nothing

A transfer has at least two steps: take money from one account, add it to another. If the program stops between them, the money is gone. A **transaction** makes both steps one: either everything is saved, or nothing is.

```python
session.add(...)          # a transaction starts by itself with the first statement
card.monthly_limit = 0
session.commit()          # everything since the start becomes permanent
session.rollback()        # or: everything since the start is undone
```

If the session is closed without a commit, the changes are thrown away as well. So the safe result is the default.

The book's repositories do something different. Every method ends like this:

```python
    def update_card(self, card_id, details):
        try:
            ...
            self.sess.commit()
        except:
            return False
        return True
```

One method looks fine. But call two of them in a row and you have **two transactions**, and the first can't be undone when the second fails.

**So: the repository changes things, and the one who knows the whole job commits.** That's the service layer, once, at the end. (In exercise 1 `add` was the whole job, so it could commit itself.)

```quiz
A loan payment does three things: lower the debt, add a history row, and send an email to the customer. Where does the `commit()` belong?
- [ ] After each of the three steps
- [x] After the first two, and the email comes after the commit
- [ ] After all three, so the email is part of the transaction
- [ ] In `get_session`, after the `yield`
> The two database changes belong together. An email can't be rolled back, so send it only when the payment is certain. If you send it first and the commit fails, the customer has a confirmation for a payment that never happened. (Then the email itself can still fail after the commit. Chapter 8 deals with that.) A commit after the `yield` runs after the response has been sent, as you saw in chapter 3.
```

### The same request twice

Remember the timeout from chapter 4: the client doesn't know whether its transfer went through, so it sends it again. To make that safe, the client puts a unique **reference** on each transfer, and the database refuses a second row with the same one:

```python
reference: Mapped[str] = mapped_column(unique=True)
```

The second attempt then raises `sqlalchemy.exc.IntegrityError` when the row is written. Because everything is one transaction, the money doesn't move a second time either.

```py-exercise
title: A transfer that can't lose money
kind: spec
packages: fastapi httpx2 sqlalchemy
hint: Remove every `commit()` from the repository, and the `try` / `except` with them. A repository method only changes objects or calls `session.add`.
hint: Check everything before you change anything: does the sender exist, does the receiver exist, is there enough money?
hint: One `session.commit()` at the end of the endpoint (or of a service function that it calls).
hint: Put `try` / `except IntegrityError` around the commit. In the `except`: `session.rollback()`, then raise the 409.
This endpoint follows the book: each repository method commits, and returns `False` when anything goes wrong. Nobody looks at the `False`. Make the transfer **one** transaction:

| Situation | Answer | Effect |
|---|---|---|
| Everything is fine | 201 | The money moves, and there is one row in `transfers` |
| Sender or receiver doesn't exist | 404 | Nothing changes |
| Not enough money | 409 | Nothing changes |
| The `reference` was used before | 409 | Nothing changes |

You may change everything except the models and the URL.
--- starter
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import ForeignKey, create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///bank.db")


class Base(DeclarativeBase):
    pass


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    balance: Mapped[int]


class Transfer(Base):
    __tablename__ = "transfers"

    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(unique=True)
    from_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    to_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    amount: Mapped[int]


class BankRepository:
    def __init__(self, session):
        self.session = session

    def change_balance(self, account_id, change):
        try:
            account = self.session.get(Account, account_id)
            account.balance += change
            self.session.commit()
        except Exception:
            return False
        return True

    def add_transfer(self, transfer):
        try:
            self.session.add(transfer)
            self.session.commit()
        except Exception:
            return False
        return True


class TransferIn(BaseModel):
    reference: str
    from_id: int
    to_id: int
    amount: int = Field(gt=0)


def get_session():
    with Session(engine) as session:
        yield session


app = FastAPI()


@app.post("/transfers", status_code=201)
def create_transfer(body: TransferIn, session: Annotated[Session, Depends(get_session)]):
    repository = BankRepository(session)
    repository.change_balance(body.from_id, -body.amount)
    repository.change_balance(body.to_id, body.amount)
    repository.add_transfer(Transfer(**body.model_dump()))
    return {"reference": body.reference}
--- tests
from fastapi.testclient import TestClient
from sqlalchemy import select


def new_bank():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([Account(id=1, balance=100), Account(id=2, balance=0)])
        session.commit()
    return TestClient(app, raise_server_exceptions=False)


def send(client, reference="r-1", from_id=1, to_id=2, amount=40):
    body = {"reference": reference, "from_id": from_id, "to_id": to_id, "amount": amount}
    return client.post("/transfers", json=body).status_code


def state():
    """Both balances, and the references of all saved transfers."""
    with Session(engine) as session:
        balances = [session.get(Account, 1).balance, session.get(Account, 2).balance]
        return balances, list(session.scalars(select(Transfer.reference)))


def test_the_money_moves_and_leaves_a_trace():
    client = new_bank()
    assert send(client) == 201
    assert state() == ([60, 40], ["r-1"])


def test_unknown_receiver_changes_nothing():
    client = new_bank()
    assert send(client, to_id=99) == 404
    assert state() == ([100, 0], [])


def test_unknown_sender_changes_nothing():
    client = new_bank()
    assert send(client, from_id=99) == 404
    assert state() == ([100, 0], [])


def test_not_enough_money_changes_nothing():
    client = new_bank()
    assert send(client, amount=101) == 409
    assert state() == ([100, 0], [])


def test_the_whole_balance_can_be_sent():
    client = new_bank()
    assert send(client, amount=100) == 201
    assert state() == ([0, 100], ["r-1"])


def test_the_same_reference_moves_the_money_once():
    client = new_bank()
    assert send(client) == 201
    assert send(client) == 409
    assert state() == ([60, 40], ["r-1"])


def test_the_service_still_works_after_a_refused_transfer():
    client = new_bank()
    send(client)
    send(client)
    assert send(client, reference="r-2") == 201
    assert state() == ([20, 80], ["r-1", "r-2"])
--- solution
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import ForeignKey, create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///bank.db")


class Base(DeclarativeBase):
    pass


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    balance: Mapped[int]


class Transfer(Base):
    __tablename__ = "transfers"

    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(unique=True)
    from_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    to_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    amount: Mapped[int]


class BankRepository:
    def __init__(self, session):
        self.session = session

    def get_account(self, account_id):
        return self.session.get(Account, account_id)

    def add_transfer(self, transfer):
        self.session.add(transfer)


class TransferIn(BaseModel):
    reference: str
    from_id: int
    to_id: int
    amount: int = Field(gt=0)


def get_session():
    with Session(engine) as session:
        yield session


app = FastAPI()


@app.post("/transfers", status_code=201)
def create_transfer(body: TransferIn, session: Annotated[Session, Depends(get_session)]):
    repository = BankRepository(session)
    sender = repository.get_account(body.from_id)
    receiver = repository.get_account(body.to_id)
    if sender is None or receiver is None:
        raise HTTPException(status_code=404, detail="Account not found")
    if sender.balance < body.amount:
        raise HTTPException(status_code=409, detail="Not enough money")

    sender.balance -= body.amount
    receiver.balance += body.amount
    repository.add_transfer(Transfer(**body.model_dump()))
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=409, detail="This reference was used before")
    return {"reference": body.reference}
```

The solution keeps everything in the endpoint so you can see it in one place. In your own service, the rules move to a service function that raises `InsufficientFunds` and `AccountNotFound`, as in chapter 3.

## 3. Two customers at the same moment

The transfer above is correct when requests come one after another. Now two withdrawals of 80 arrive together, for an account with 100:

| Step | Request A | Request B | Balance |
|---|---|---|---|
| 1 | reads 100 | | 100 |
| 2 | | reads 100 | 100 |
| 3 | 100 ≥ 80, writes 20 | | 20 |
| 4 | | 100 ≥ 80, writes 20 | 20 |

Both got their 80, and the bank gave out 160. This is called a **lost update**. A transaction alone doesn't prevent it: with the default settings of PostgreSQL, exactly this can happen.

The mistake is always the same shape: **read, decide in Python, write**. Between the read and the write, the value can change. Three ways to close the gap:

1. **Let the database decide, in one statement.** The `WHERE` is checked at the moment of the write:

   ```python
   result = session.execute(
       update(Card)
       .where(Card.id == card_id, Card.uses_left >= 1)
       .values(uses_left=Card.uses_left - 1)
   )
   result.rowcount     # 1: it worked. 0: there were none left
   ```

2. **Lock the row while you think:** `select(Card).where(...).with_for_update()`, which is `SELECT … FOR UPDATE` in SQL. The second request waits until the first has committed. It's the best choice when the rules are too complex for a `WHERE`. If you lock several rows, always lock them in the same order (for example by id), or two transfers can wait for each other forever.
3. **Add a constraint as the last line of defence:** `CheckConstraint("balance >= 0")`. No bug in any program can then save a negative balance.

```py-exercise
title: Two withdrawals at the same moment
kind: spec
packages: sqlalchemy
hint: Don't read the balance at all. Write one `update(Account)` with two conditions in its `where`: the right id, and enough money.
hint: The new value is calculated by the database, not by Python: `.values(balance=Account.balance - amount)`.
hint: `result.rowcount` is the number of changed rows. Commit, then return `result.rowcount == 1`.
`withdraw(session, account_id, amount)` returns `True` if it took the money, and `False` if there wasn't enough. It passes every simple test. But the last test sends a second withdrawal at the worst moment: just before the first one writes.

Make it safe. `SELECT … FOR UPDATE` isn't available here, because SQLite ignores it. Let one `UPDATE` do the whole job.
--- starter
from sqlalchemy import create_engine, update
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///bank.db")


class Base(DeclarativeBase):
    pass


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    balance: Mapped[int]


def withdraw(session, account_id, amount):
    account = session.get(Account, account_id)
    if account is None or account.balance < amount:
        return False
    account.balance -= amount
    session.commit()
    return True
--- tests
from sqlalchemy import event


def new_account(balance):
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Account(id=1, balance=balance))
        session.commit()


def take(amount, account_id=1):
    with Session(engine) as session:
        return withdraw(session, account_id, amount)


def balance():
    with Session(engine) as session:
        return session.get(Account, 1).balance


def test_takes_the_money():
    new_account(100)
    assert take(80) is True
    assert balance() == 20


def test_can_take_everything():
    new_account(100)
    assert take(100) is True
    assert balance() == 0


def test_not_enough_money():
    new_account(100)
    assert take(101) is False
    assert balance() == 100


def test_unknown_account():
    new_account(100)
    assert take(10, account_id=99) is False
    assert balance() == 100


def run_with_a_rival(amount):
    """Withdraw, while a second withdrawal slips in just before the first UPDATE."""
    results = []

    def rival(connection, cursor, statement, *_):
        if statement.upper().startswith("UPDATE") and not results:
            results.append(None)   # only once
            results[0] = take(amount)

    event.listen(engine, "before_cursor_execute", rival)
    try:
        results.append(take(amount))
    finally:
        event.remove(engine, "before_cursor_execute", rival)
    return results


def test_two_at_once_when_there_is_enough_for_both():
    new_account(100)
    assert run_with_a_rival(30) == [True, True]
    assert balance() == 40, f"60 went out, but the balance is {balance()}"


def test_two_at_once_when_there_is_only_enough_for_one():
    new_account(100)
    results = run_with_a_rival(80)
    assert results.count(True) == 1, f"the bank paid out {results.count(True) * 80} from an account with 100"
    assert balance() == 20
--- solution
from sqlalchemy import create_engine, update
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

engine = create_engine("sqlite:///bank.db")


class Base(DeclarativeBase):
    pass


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    balance: Mapped[int]


def withdraw(session, account_id, amount):
    result = session.execute(
        update(Account)
        .where(Account.id == account_id, Account.balance >= amount)
        .values(balance=Account.balance - amount)
    )
    session.commit()
    return result.rowcount == 1
```

This kind of bug doesn't show up when you test by hand, because you can't click twice within a millisecond. On payday, with thousands of customers, it happens. So whenever you see *read, decide, write*, ask: what if somebody else gets in between?

## 4. Relationships, and the queries you don't see

A customer has accounts. The `ForeignKey` stores the link, and `relationship` lets you walk along it in Python:

```python
class Holder(Base):
    __tablename__ = "holders"
    id: Mapped[int] = mapped_column(primary_key=True)
    cards: Mapped[list["Card"]] = relationship(back_populates="holder")

class Card(Base):
    __tablename__ = "cards"
    id: Mapped[int] = mapped_column(primary_key=True)
    holder_id: Mapped[int] = mapped_column(ForeignKey("holders.id"))
    holder: Mapped[Holder] = relationship(back_populates="cards")
```

By default, `holder.cards` is loaded at the moment you first touch it. This is called **lazy loading**. It's handy for one holder, and expensive in a loop:

```python
for holder in session.scalars(select(Holder)):    # 1 query
    print(len(holder.cards))                      # + 1 query for each holder
```

This is the **N+1 problem**. Nothing looks wrong in the code, and with 5 test rows it's fast. If you know in advance that you need the cards, say so:

```python
select(Holder).options(selectinload(Holder.cards))
```

`selectinload` makes one extra query that fetches the cards of all holders at once. To see what your code really sends, use `create_engine(url, echo=True)`, which prints every statement.

```quiz
An endpoint lists 200 customers, each with the names of their accounts. The accounts are lazy-loaded, and one round trip to the database takes 2 ms. How long does the endpoint wait for the database?
- [ ] About 2 ms: the ORM combines the queries
- [ ] About 4 ms: one query for each table
- [x] About 400 ms: 201 queries
- [ ] It depends on the number of accounts
> One query for the customers and one for each customer's accounts. With `selectinload` it's two queries, about 4 ms. The number of accounts hardly matters: what costs time is the number of round trips.
```

```py-exercise
title: From 31 queries to 2
kind: spec
packages: fastapi httpx2 sqlalchemy
hint: Look at where the extra queries come from: the response model reads `customer.accounts` for every customer.
hint: Import `selectinload` from `sqlalchemy.orm`.
hint: `select(Customer).options(selectinload(Customer.accounts)).order_by(Customer.id)`.
`GET /customers` returns each customer with their accounts. The answer is right, but with 30 customers it takes 31 queries. Bring it down to 2, without changing the answer. Customers without an account must stay in the list.

The tests count the `SELECT` statements that reach the database.
--- starter
from typing import Annotated

from fastapi import Depends, FastAPI
from pydantic import BaseModel, ConfigDict
from sqlalchemy import ForeignKey, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

engine = create_engine("sqlite:///bank.db")


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    accounts: Mapped[list["Account"]] = relationship(back_populates="customer", order_by="Account.id")


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    balance: Mapped[int]
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    customer: Mapped[Customer] = relationship(back_populates="accounts")


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    balance: int


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    accounts: list[AccountOut]


def get_session():
    with Session(engine) as session:
        yield session


app = FastAPI()


@app.get("/customers")
def list_customers(session: Annotated[Session, Depends(get_session)]) -> list[CustomerOut]:
    return session.scalars(select(Customer).order_by(Customer.id)).all()
--- tests
from fastapi.testclient import TestClient
from sqlalchemy import event


def new_bank(customers):
    """`customers` is a list of (name, balances)."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        for name, balances in customers:
            session.add(Customer(name=name, accounts=[Account(balance=balance) for balance in balances]))
            session.flush()
        session.commit()


def get_customers():
    """The answer, and the number of SELECT statements it took."""
    selects = []

    def count(connection, cursor, statement, *_):
        if statement.upper().startswith("SELECT"):
            selects.append(statement)

    event.listen(engine, "before_cursor_execute", count)
    try:
        response = TestClient(app).get("/customers")
    finally:
        event.remove(engine, "before_cursor_execute", count)
    assert response.status_code == 200
    return response.json(), len(selects)


def test_customers_with_their_accounts():
    new_bank([("Lan", [100, 250]), ("Minh", [70])])
    customers, _ = get_customers()
    assert customers == [
        {"name": "Lan", "accounts": [{"id": 1, "balance": 100}, {"id": 2, "balance": 250}]},
        {"name": "Minh", "accounts": [{"id": 3, "balance": 70}]},
    ]


def test_customers_without_accounts_stay_in_the_list():
    new_bank([("Lan", [100]), ("An", [])])
    customers, _ = get_customers()
    assert customers[1] == {"name": "An", "accounts": []}


def test_an_empty_bank():
    new_bank([])
    assert get_customers()[0] == []


def test_thirty_customers_need_two_queries():
    new_bank([(f"customer-{number}", [10, 20]) for number in range(30)])
    customers, queries = get_customers()
    assert len(customers) == 30
    assert queries <= 2, f"{queries} queries for 30 customers"
--- solution
from typing import Annotated

from fastapi import Depends, FastAPI
from pydantic import BaseModel, ConfigDict
from sqlalchemy import ForeignKey, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, selectinload

engine = create_engine("sqlite:///bank.db")


class Base(DeclarativeBase):
    pass


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    accounts: Mapped[list["Account"]] = relationship(back_populates="customer", order_by="Account.id")


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    balance: Mapped[int]
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    customer: Mapped[Customer] = relationship(back_populates="accounts")


class AccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    balance: int


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    accounts: list[AccountOut]


def get_session():
    with Session(engine) as session:
        yield session


app = FastAPI()


@app.get("/customers")
def list_customers(session: Annotated[Session, Depends(get_session)]) -> list[CustomerOut]:
    customers = select(Customer).options(selectinload(Customer.accounts)).order_by(Customer.id)
    return session.scalars(customers).all()
```

The test that counts queries is worth copying into your own projects. Without it, somebody adds a field to a response model a year from now, and the 31 queries are back.

## 5. Sync or async?

SQLAlchemy also works with `async def`:

```python
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

engine = create_async_engine("postgresql+psycopg://...")
SessionFactory = async_sessionmaker(engine, expire_on_commit=False)

async def get_session():
    async with SessionFactory() as session:
        yield session

@app.get("/cards/{card_id}")
async def read_card(card_id: int, session: Annotated[AsyncSession, Depends(get_session)]):
    return await session.get(Card, card_id)
```

**Start with sync.** With `def` endpoints, FastAPI runs each request in a thread (chapter 2), and the database is usually the limit anyway. Async pays off with very many connections that mostly wait. It also has two traps of its own:

- **Lazy loading doesn't work.** Touching `holder.cards` would need an `await` that you can't write there, so you get an error that mentions `MissingGreenlet`. Load everything you need with `selectinload`.
- **`expire_on_commit=False` is needed** for the same reason. Normally, objects are reloaded when you use them after a commit.

Whatever you choose, never call a **sync** session inside `async def`. It blocks every other request, as in chapter 2.

## 6. CQRS: when reading and writing drift apart

**CQRS** (command query responsibility segregation) means separate code for changing data (**commands**) and for reading it (**queries**). The idea behind it: the two sides often want different things.

- A **command** needs rules, transactions and locks. It works on a few rows.
- A **query** needs speed, and a shape that suits the screen. It may join six tables and use no ORM objects at all.

```python
def block_card(session, card_id): ...              # command: loads the object, checks the rules, commits

def monthly_statement(session, holder_id, month):  # query: only the columns it needs, as plain rows
    return session.execute(select(Card.id, func.sum(...)).group_by(Card.id)).all()
```

In small services, two modules or two groups of functions are enough. The book builds handler classes, command classes and query classes for one insert and one list. That's a lot of code to pass a dict along, and it doesn't make anything faster **by itself**. It becomes faster when the read side gets its own optimised queries, or even its own copy of the data. Then you also have to accept that the copy is a little behind.

## Book vs today

The book uses SQLAlchemy 1.4. Today it's 2.1.

| In the book | Today | Why |
|---|---|---|
| `declarative_base()`, `id = Column(Integer, ...)` | `class Base(DeclarativeBase)`, `id: Mapped[int] = mapped_column(...)` | Your editor knows the types |
| `session.query(Card).filter(...).all()` | `session.scalars(select(Card).where(...)).all()` | One style for sync and async. `query` still works, but it's called *legacy* |
| One session per `APIRouter` | One session per **request** | Shared sessions mix the transactions of different customers |
| `commit()` and `except: return False` in every method | One commit per job. Let exceptions out | See the transfer exercise |
| "`one_or_none()` raises an exception when there's no record" | It returns `None`. It raises when there are **several** | `one()` raises in both cases |
| `class Config: orm_mode = True` | `model_config = ConfigDict(from_attributes=True)` | The Pydantic 2 name |
| `SignupReq` with the password as response model | A separate output model without it | The book's `/signup/list` returns everybody's password |
| The driver `psycopg2`, or `aiopg` and `asyncpg` | `psycopg` 3, for sync **and** async | Since SQLAlchemy 2.1, it's the default for `postgresql://` |
| `pip install sqlalchemy` for async too | `uv add "sqlalchemy[asyncio]"` | Since 2.1, async needs this extra |
| The database password in the code | Settings (chapter 4) | Code is copied and shared |
| `create_all()` | **Alembic** migrations | `create_all()` never changes a table that already exists |

**The other ORMs:** GINO's last release was in 2020, so skip that section. Pony and Peewee are still maintained, and fine for small programs. If you like less typing, look at **SQLModel**, by the author of FastAPI: it's a layer on top of SQLAlchemy where one class can be both the table and the Pydantic model.

## Build it for real

```challenge
title: PostgreSQL, migrations, and a race you can see
Give `practice/fastapi/bank_api/` a real database. You need Docker Desktop to be running.
- [ ] Start PostgreSQL: `docker run --name bank-db -e POSTGRES_PASSWORD=bank -e POSTGRES_DB=bank -p 5432:5432 -d postgres:17-alpine`
- [ ] Add the packages: `uv add sqlalchemy "psycopg[binary]" alembic`, and put `BANK_DATABASE_URL=postgresql+psycopg://postgres:bank@localhost:5432/bank` in `.env`
- [ ] Write the models in `models.py`, with a `CheckConstraint` so a balance can't go below zero
- [ ] Set up migrations: `uv run alembic init migrations`. In `migrations/env.py`, import your `Base`, set `target_metadata = Base.metadata`, and set the URL from your settings
- [ ] Create and run the first one: `uv run alembic revision --autogenerate -m "accounts and transfers"`, **read the new file**, then `uv run alembic upgrade head`
- [ ] Replace the dict in `repository.py`. How many other files did you have to change? Run your tests and the Postman collection
- [ ] Look at the data yourself: `docker exec -it bank-db psql -U postgres -d bank`, then `SELECT * FROM accounts;`
- [ ] Write the unsafe `withdraw` (read, decide, write), with `time.sleep(0.5)` between the read and the write. Send two at once: `curl ... & curl ... & wait`. Watch the bank lose money
- [ ] Fix it with `with_for_update()`, and repeat. The second request now waits for the first. Then fix it with the single `UPDATE` instead. Which one do you prefer here, and why?
- [ ] Add a column to a model and let Alembic write the second migration. What happens to the rows that already exist?
> The service layer and the endpoints shouldn't have changed much. If they did, some database knowledge had leaked into them. To clean up later: `docker rm -f -v bank-db`. That deletes the database **and** its data (without `-v`, the data stays on your disk).
```

## Recap

- One engine per process, one session per request.
- The repository changes things. The one who knows the whole job commits, once.
- *Read, decide, write* is a race. Let one `UPDATE` with a `WHERE` decide, or lock the row.
- A unique reference makes a repeated request harmless.
- Lazy loading in a loop is N+1 queries. Use `selectinload`, and test the number of queries.
- Start with sync, change tables with migrations, and separate reading from writing when they really differ.

**Next time:** redo the exercises from the starter. Then take a query you wrote at work or for practice, and run it with `EXPLAIN` in front. Does it use an index?
