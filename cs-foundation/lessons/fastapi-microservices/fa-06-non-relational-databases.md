---
title: Non-relational databases
section: fastapi-microservices
chapter: 6
minutes: 110
summary: Store documents in MongoDB. Decide what to embed, change documents safely, let the database do the counting, and keep ids, money and dates correct on the way in and out.
---

## How to use this lesson

Not all data fits neatly into tables. In this chapter you store **documents** in MongoDB, and learn when that's a good idea, and when a bank should stay with PostgreSQL.

- **In the book:** chapter 6, *Using a Non-Relational Database* (pages 161–212). It shows six libraries. Read the PyMongo and Beanie parts, and skim the rest.
- **From earlier chapters:** response models (chapter 1), dependencies (chapter 3), and the race between two requests (chapter 5).
- **You don't need a MongoDB server for the exercises.** The tests use `mongomock`, a Python package that behaves like a small MongoDB in memory. The challenge uses the real one.

## 1. Documents instead of rows

A **document** is a JSON-like object. Documents live in **collections**, and two documents in one collection don't need the same fields:

```python
from pymongo import MongoClient

loans = MongoClient("mongodb://localhost:27017").bank.loans     # client → database → collection

loans.insert_one({"holder": "Lan", "amount": 5000, "guarantors": ["Minh"]})

loans.find_one({"holder": "Lan"})                               # a dict, or None
loans.find({"amount": {"$gte": 1000}}).sort("amount", -1)       # all matching ones, largest first
loans.update_one({"holder": "Lan"}, {"$set": {"amount": 4000}}) # change one field
```

| Relational | MongoDB |
|---|---|
| Table, row, column | Collection, document, field |
| Primary key `id` | `_id`, created for you as an `ObjectId` |
| `JOIN` | Embed the data, or `$lookup` |
| The database checks the structure | **Your code** checks the structure |

MongoDB is one of four families that are called *NoSQL*: **key–value** (Redis), **document** (MongoDB), **wide-column** (Cassandra) and **graph** (Neo4j, chapter 10).

Like the engine in chapter 5, the `MongoClient` holds a pool of connections. Create **one per process** and share it. The book opens and closes one for every request.

### The id at the edge

An `ObjectId` isn't a string, and FastAPI can't turn it into JSON. If you return a raw document, the client gets a 500. So convert at the edge of your app:

```python
from bson import ObjectId

str(document["_id"])            # out: "6b305b8793e5363ff7b20ac2"
ObjectId(text)                  # in: raises bson.errors.InvalidId for a text like "abc"
ObjectId.is_valid(text)         # True or False, without an exception
```

A Pydantic response model is a good place for the way out. It also keeps fields private that clients shouldn't see, and fills in what older documents don't have:

```python
class LoanOut(BaseModel):
    id: Annotated[str, BeforeValidator(str)] = Field(validation_alias="_id")
    holder: str
    purpose: str | None = None      # loans from before 2025 don't have it
```

`BeforeValidator(str)` calls `str()` on the value before Pydantic checks it. `validation_alias="_id"` means: read it from `_id`, but call it `id` in the answer.

```py-exercise
title: An id the client can use
kind: spec
packages: fastapi httpx2 pymongo mongomock
hint: The response model is `CustomerOut` with `id: Annotated[str, BeforeValidator(str)] = Field(validation_alias="_id")`, `name: str` and `phone: str | None = None`.
hint: With `-> CustomerOut` on the endpoint you can return the document (a dict) as it is. The model picks its fields and leaves out the rest.
hint: After `insert_one(document)`, the dict has an `_id`: PyMongo adds it to the dict that you passed in.
hint: For reading: if `ObjectId.is_valid(customer_id)` is false, there can't be such a customer. That's the same 404 as for an unknown id.
Both endpoints return raw documents, so both answer 500. Fix them:

- The answer has `id` (a string), `name` and `phone`. Nothing else, and certainly not `risk_score`.
- Customers from before 2020 have no `phone` in their document. Return `null` for them.
- An unknown id is a 404. So is a text that isn't an id at all, like `abc`.
--- starter
from typing import Annotated

from bson import ObjectId
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, BeforeValidator, Field
from pymongo import MongoClient

app = FastAPI()


def get_customers():
    return MongoClient("mongodb://localhost:27017").bank.customers


class CustomerIn(BaseModel):
    name: str
    phone: str


@app.post("/customers", status_code=201)
def create_customer(customer: CustomerIn, customers: Annotated[object, Depends(get_customers)]):
    document = {**customer.model_dump(), "risk_score": 50}
    customers.insert_one(document)
    return document


@app.get("/customers/{customer_id}")
def read_customer(customer_id: str, customers: Annotated[object, Depends(get_customers)]):
    return customers.find_one({"_id": customer_id})
--- tests
import mongomock
from bson import ObjectId
from fastapi.testclient import TestClient


def new_bank():
    customers = mongomock.MongoClient().bank.customers
    app.dependency_overrides[get_customers] = lambda: customers
    return TestClient(app, raise_server_exceptions=False), customers


def test_create_returns_a_text_id():
    client, customers = new_bank()
    response = client.post("/customers", json={"name": "Lan", "phone": "0901"})
    assert response.status_code == 201
    saved = customers.find_one({"name": "Lan"})
    assert response.json() == {"id": str(saved["_id"]), "name": "Lan", "phone": "0901"}


def test_the_id_can_be_used_to_read():
    client, _ = new_bank()
    created = client.post("/customers", json={"name": "Lan", "phone": "0901"}).json()
    response = client.get(f"/customers/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_the_document_keeps_a_real_object_id():
    client, customers = new_bank()
    client.post("/customers", json={"name": "Lan", "phone": "0901"})
    saved = customers.find_one({})
    assert isinstance(saved["_id"], ObjectId)
    assert saved["risk_score"] == 50, "the risk score must still be stored"


def test_old_documents_have_no_phone():
    client, customers = new_bank()
    old = customers.insert_one({"name": "Minh", "risk_score": 10}).inserted_id
    assert client.get(f"/customers/{old}").json() == {"id": str(old), "name": "Minh", "phone": None}


def test_unknown_id_is_404():
    client, _ = new_bank()
    assert client.get(f"/customers/{ObjectId()}").status_code == 404


def test_a_text_that_is_no_id_is_404():
    client, _ = new_bank()
    for text in ("abc", "1", "zzzzzzzzzzzzzzzzzzzzzzzz"):
        assert client.get(f"/customers/{text}").status_code == 404, f"{text} was not a 404"
--- solution
from typing import Annotated

from bson import ObjectId
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, BeforeValidator, Field
from pymongo import MongoClient

app = FastAPI()


def get_customers():
    return MongoClient("mongodb://localhost:27017").bank.customers


class CustomerIn(BaseModel):
    name: str
    phone: str


class CustomerOut(BaseModel):
    id: Annotated[str, BeforeValidator(str)] = Field(validation_alias="_id")
    name: str
    phone: str | None = None


@app.post("/customers", status_code=201)
def create_customer(
    customer: CustomerIn, customers: Annotated[object, Depends(get_customers)]
) -> CustomerOut:
    document = {**customer.model_dump(), "risk_score": 50}
    customers.insert_one(document)
    return document


@app.get("/customers/{customer_id}")
def read_customer(
    customer_id: str, customers: Annotated[object, Depends(get_customers)]
) -> CustomerOut:
    document = None
    if ObjectId.is_valid(customer_id):
        document = customers.find_one({"_id": ObjectId(customer_id)})
    if document is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return document
```

In a real app, `get_customers` would use one shared client (`@lru_cache`, or a lifespan dependency). The tests replace the whole function, so it doesn't matter here.

## 2. Embed or reference?

In a relational database, you design from the **data**: one table per thing, joined when needed. In a document database, you design from the **questions** that your app asks. The main decision is always the same:

- **Embed** what belongs to one parent and is read together with it. One read gets everything.
- **Reference** (store the other document's id) what is shared, or what grows without a limit.

```python
# One loan document
{
    "_id": ObjectId("..."),
    "holder_id": ObjectId("..."),                          # referenced: a holder has several loans
    "conditions": {"rate": 850, "months": 24},             # embedded: useless without the loan
    "guarantors": [{"name": "Minh", "phone": "0902"}],     # embedded: a few, always shown together
}
```

Two facts settle many discussions:

- **A document can't be larger than 16 MB.** A list that keeps growing gets there one day. Long before that, it's slow, because every read brings the whole list along.
- **A change to one document is atomic**: other requests see all of it or none of it. So data that must change together is a good candidate for one document.

```quiz
You store bank customers as documents. Which of these would you **embed** in the customer document? Select all that apply.
- [x] Their two or three addresses
- [ ] Their card payments
- [x] Their settings: language, notifications on or off
- [ ] The branch they belong to, with its address and opening hours
> Addresses and settings belong to one customer, stay small, and are shown with the customer. Payments grow forever, so they get their own collection with a `customer_id`. A branch is shared by thousands of customers: if you embed it, new opening hours mean thousands of updates. Store its id.
```

```quiz
A transfer takes money from one customer's document and adds it to another's. Why is this harder in MongoDB than in PostgreSQL?
- [ ] MongoDB can't store numbers exactly
- [x] Only a change to **one** document is atomic by itself. Two documents need a multi-document transaction, which you must ask for, and which needs a replica set
- [ ] MongoDB has no `UPDATE`
- [ ] It isn't harder: every operation in MongoDB is a transaction
> MongoDB does have transactions across documents. But they work only on a *replica set* (several servers with the same data), and the documentation itself advises you not to use them as a replacement for a good design. If most of your work is moving money between records, use a relational database. MongoDB fits better for the things around it: activity feeds, product catalogues, customer profiles, chat messages.
```

## 3. Change documents without losing anything

This is how the book adds a purchase to a buyer:

```python
buyer = self.buyers.find_one({"buyer_id": id})
buyer["purchase_history"].append(details)
self.buyers.update_one({"buyer_id": id}, {"$set": {"purchase_history": buyer["purchase_history"]}})
```

You know this shape from chapter 5: **read, change in Python, write back**. If two requests do it at the same time, both read the old list, and the second write wipes out the first.

MongoDB's answer is an **update operator**. You send the *change*, not the result:

| Operator | What it does |
|---|---|
| `{"$set": {"status": "paid"}}` | Sets a field |
| `{"$inc": {"views": 1}}` | Adds to a number (or subtracts) |
| `{"$push": {"guarantors": person}}` | Adds to a list |
| `{"$pull": {"guarantors": {"name": "Minh"}}}` | Removes from a list |

The **filter** can hold a condition, just like the `WHERE` in chapter 5:

```python
result = loans.update_one(
    {"_id": loan_id, "open_amount": {"$gte": payment}},     # only if enough is open
    {"$inc": {"open_amount": -payment}},
)
result.matched_count     # 0: no such loan, or not enough open
```

Filters also look inside lists. `{"guarantors.name": "Minh"}` finds loans where **any** guarantor is called Minh, and `{"guarantors.name": {"$ne": "Minh"}}` finds those where **none** is.

```py-exercise
title: Two new addresses at once
kind: spec
packages: pymongo mongomock
hint: One `update_one` with `{"$push": {"addresses": address}}` adds the address, and creates the list if the document doesn't have one.
hint: Put the rule about labels in the filter: `{"_id": customer_id, "addresses.label": {"$ne": address["label"]}}`.
hint: If `matched_count` is 1, you're done. If it's 0, there are two possible reasons. Only now use `find_one({"_id": customer_id})` to find out which.
`add_address(customers, customer_id, address)` reads the list, adds to it, and writes it back. Between the two, another request can add an address, which then disappears. Make it safe:

- The address is added in **one** update.
- A customer can't have two addresses with the same `label`: raise `DuplicateLabel`, and change nothing.
- If there's no such customer, raise `CustomerNotFound`.

Some old documents have no `addresses` field at all. That must work too.
--- starter
class CustomerNotFound(Exception):
    pass


class DuplicateLabel(Exception):
    pass


def add_address(customers, customer_id, address):
    customer = customers.find_one({"_id": customer_id})
    if customer is None:
        raise CustomerNotFound(customer_id)
    addresses = customer["addresses"]
    if any(existing["label"] == address["label"] for existing in addresses):
        raise DuplicateLabel(address["label"])
    addresses.append(address)
    customers.update_one({"_id": customer_id}, {"$set": {"addresses": addresses}})
--- tests
import mongomock

HOME = {"label": "home", "city": "Hanoi"}
WORK = {"label": "work", "city": "Da Nang"}


def new_customers(**fields):
    customers = mongomock.MongoClient().bank.customers
    customers.insert_one({"_id": 1, "name": "Lan", **fields})
    return customers


def addresses_of(customers):
    return customers.find_one({"_id": 1}).get("addresses", [])


def raises(error, *arguments):
    try:
        add_address(*arguments)
    except error:
        return True
    return False


def test_adds_an_address():
    customers = new_customers(addresses=[HOME])
    add_address(customers, 1, WORK)
    assert addresses_of(customers) == [HOME, WORK]


def test_works_for_old_documents_without_the_field():
    customers = new_customers()
    add_address(customers, 1, HOME)
    assert addresses_of(customers) == [HOME]


def test_a_label_is_used_only_once():
    customers = new_customers(addresses=[HOME])
    assert raises(DuplicateLabel, customers, 1, {"label": "home", "city": "Hue"})
    assert addresses_of(customers) == [HOME]


def test_unknown_customer():
    customers = new_customers(addresses=[])
    assert raises(CustomerNotFound, customers, 99, HOME)
    assert customers.count_documents({}) == 1, "a customer was created by accident"


class SomebodyElseIsFaster:
    """The real collection, but another request adds HOME right after the first read."""

    def __init__(self, customers):
        self.customers = customers
        self.done = False

    def add_home(self):
        if not self.done:
            self.done = True
            self.customers.update_one({"_id": 1}, {"$push": {"addresses": dict(HOME)}})

    def find_one(self, *args, **kwargs):
        document = self.customers.find_one(*args, **kwargs)
        self.add_home()
        return document

    def __getattr__(self, name):
        return getattr(self.customers, name)


def test_two_requests_at_once_keep_both_addresses():
    customers = new_customers(addresses=[])
    busy = SomebodyElseIsFaster(customers)
    add_address(busy, 1, WORK)
    busy.add_home()   # if nothing was read, the other request simply comes second
    labels = sorted(address["label"] for address in addresses_of(customers))
    assert labels == ["home", "work"], f"only {labels} left"
--- solution
class CustomerNotFound(Exception):
    pass


class DuplicateLabel(Exception):
    pass


def add_address(customers, customer_id, address):
    result = customers.update_one(
        {"_id": customer_id, "addresses.label": {"$ne": address["label"]}},
        {"$push": {"addresses": address}},
    )
    if result.matched_count == 1:
        return
    if customers.find_one({"_id": customer_id}) is None:
        raise CustomerNotFound(customer_id)
    raise DuplicateLabel(address["label"])
```

### Unique, for real

"Is this email already taken? No? Then insert" is the same race once more. Only the database can guarantee that a value is unique, with a **unique index**:

```python
customers.create_index("email", unique=True)
customers.insert_one({"name": "Lan", "email": "lan@example.com"})
customers.insert_one({"name": "Ly", "email": "lan@example.com"})   # raises pymongo.errors.DuplicateKeyError
```

Catch the `DuplicateKeyError` and answer 409. One surprise: a document **without** an email counts as `null`, so a second one without an email is refused too. If the field is optional, limit the index to documents that have it: `partialFilterExpression={"email": {"$exists": True}}`.

Indexes also make reading fast, as in a relational database. Without one, `find({"customer_id": 7})` reads the whole collection.

## 4. Let the database do the counting

"Who spent the most by card yesterday?" You could load all of yesterday's payments and add them up in Python. With ten million payments, that's a lot of data to send over the network, only to throw it away.

An **aggregation pipeline** does the work where the data is. It's a list of steps, and each one passes its documents to the next:

```python
loans.aggregate([
    {"$match": {"status": "open"}},                            # WHERE
    {"$group": {"_id": "$branch",                              # GROUP BY branch
                "loans": {"$sum": 1},                          # COUNT(*)
                "open": {"$sum": "$open_amount"}}},            # SUM(open_amount)
    {"$sort": {"open": -1, "_id": 1}},                         # ORDER BY open DESC, branch
    {"$limit": 3},                                             # LIMIT 3
])
```

- A `$` **before a field name inside a value** means "the content of this field": `"$branch"`. Without it, you'd group by the word *branch*.
- `$group` puts the group's key in `_id`. To give it a better name, add a step: `{"$project": {"_id": 0, "branch": "$_id", "open": 1}}`.
- Put `$match` **first**. It can use an index there, and all later steps get less to do.

```py-exercise
title: Yesterday's biggest spenders
kind: spec
packages: pymongo mongomock
hint: The steps, in order: `$match`, `$group`, `$sort`, `$limit`, `$project`.
hint: The match has two conditions: `{"kind": "card", "at": {"$gte": start, "$lt": end}}`.
hint: Group by customer: `{"_id": "$customer_id", "total": {"$sum": "$amount"}, "payments": {"$sum": 1}}`.
hint: Sort by two fields: `{"total": -1, "_id": 1}`. The last step renames: `{"$project": {"_id": 0, "customer_id": "$_id", "total": 1, "payments": 1}}`.
Write `top_spenders(transactions, start, end, limit)`. It returns the customers who spent the most by card, as a list like this:

~~~python
[{"customer_id": 7, "total": 900, "payments": 3}, ...]
~~~

- Only `kind == "card"`, from `start` (included) to `end` (not included)
- The largest total first. For equal totals, the smaller `customer_id` first
- At most `limit` customers

The starter gives the right answer, but it loads every document. In the tests, the collection offers only `aggregate`, and it must not return more than `limit` documents.
--- starter
def top_spenders(transactions, start, end, limit):
    totals = {}
    for transaction in transactions.find():
        if transaction["kind"] == "card" and start <= transaction["at"] < end:
            customer = totals.setdefault(
                transaction["customer_id"],
                {"customer_id": transaction["customer_id"], "total": 0, "payments": 0},
            )
            customer["total"] += transaction["amount"]
            customer["payments"] += 1
    ranking = sorted(totals.values(), key=lambda customer: (-customer["total"], customer["customer_id"]))
    return ranking[:limit]
--- tests
from datetime import datetime, timedelta

import mongomock

START = datetime(2026, 12, 26)
END = START + timedelta(days=1)


class OnlyAggregate:
    """A collection that offers only `aggregate`, and counts what comes back."""

    def __init__(self, documents):
        self.collection = mongomock.MongoClient().bank.transactions
        self.returned = 0
        if documents:
            self.collection.insert_many(documents)

    def aggregate(self, pipeline):
        documents = list(self.collection.aggregate(pipeline))
        self.returned += len(documents)
        return iter(documents)


def payment(customer_id, amount, at=START, kind="card"):
    return {"customer_id": customer_id, "amount": amount, "at": at, "kind": kind}


def top(documents, limit=10):
    transactions = OnlyAggregate(documents)
    result = list(top_spenders(transactions, START, END, limit))
    assert transactions.returned <= limit, f"{transactions.returned} documents left the database"
    return result


def test_adds_up_per_customer():
    assert top([payment(1, 100), payment(2, 500), payment(1, 50)]) == [
        {"customer_id": 2, "total": 500, "payments": 1},
        {"customer_id": 1, "total": 150, "payments": 2},
    ]


def test_only_card_payments_count():
    documents = [payment(1, 100), payment(1, 999, kind="transfer"), payment(2, 999, kind="fee")]
    assert top(documents) == [{"customer_id": 1, "total": 100, "payments": 1}]


def test_only_this_day():
    documents = [
        payment(1, 1, at=START - timedelta(seconds=1)),
        payment(1, 10, at=START),
        payment(1, 100, at=END - timedelta(seconds=1)),
        payment(1, 1000, at=END),
    ]
    assert top(documents) == [{"customer_id": 1, "total": 110, "payments": 2}]


def test_only_the_first_few():
    documents = [payment(customer, customer * 10) for customer in range(1, 51)]
    assert [customer["customer_id"] for customer in top(documents, limit=3)] == [50, 49, 48]


def test_equal_totals_are_sorted_by_customer():
    documents = [payment(3, 100), payment(1, 100), payment(2, 100)]
    assert [customer["customer_id"] for customer in top(documents, limit=2)] == [1, 2]


def test_a_quiet_day():
    assert top([]) == []
--- solution
def top_spenders(transactions, start, end, limit):
    return list(transactions.aggregate([
        {"$match": {"kind": "card", "at": {"$gte": start, "$lt": end}}},
        {"$group": {"_id": "$customer_id", "total": {"$sum": "$amount"}, "payments": {"$sum": 1}}},
        {"$sort": {"total": -1, "_id": 1}},
        {"$limit": limit},
        {"$project": {"_id": 0, "customer_id": "$_id", "total": 1, "payments": 1}},
    ]))
```

You've written this query before, in SQL. Look at the two side by side: which one is easier to read in a year? Many teams copy their MongoDB data to a warehouse, so that analysts can use SQL on it.

## 5. The schema is in your code now

"Schemaless" doesn't mean there's no schema. It means the database won't stop you from saving nonsense. Nothing complains if one part of your program writes `phone` and another reads `phone_number`. So the Pydantic models at the edge matter even more than before.

They also protect you from an attack:

```quiz
What does this login accept?

~~~python
@app.post("/login")
def login(body: dict):
    user = users.find_one({"name": body["name"], "pin": body["pin"]})
    if user is None:
        raise HTTPException(status_code=401)
    return {"welcome": user["name"]}
~~~
- [ ] Only the right name with the right PIN
- [x] Also `{"name": "lan", "pin": {"$ne": ""}}`, without knowing the PIN
- [ ] Nothing: a dict can't be used as a request body
- [ ] Any name, if the PIN is empty
> The PIN isn't a text here, but a piece of a **query**: "the PIN is not empty". That's true for every customer. This is called *NoSQL injection*. With a Pydantic model that says `pin: str`, FastAPI answers 422 before your code runs. (And a real login compares password hashes, which is chapter 7.)
```

### Money and dates

MongoDB stores **BSON**, a binary form of JSON with more types. Python has types that BSON doesn't know, and two of them matter in a bank:

| Python | BSON | What to do |
|---|---|---|
| `Decimal` | Refused with `InvalidDocument` | `Decimal128(amount)`, and `.to_decimal()` on the way back |
| `date` | Refused with `InvalidDocument` | Save a `datetime` at midnight UTC, and `.date()` on the way back |
| `datetime` with a time zone | Saved as UTC, to the millisecond | It comes back **without** its time zone: add UTC yourself, or use `MongoClient(tz_aware=True)` |

The book turns every date into a **text** before it saves it. Its texts happen to sort correctly, because they're in ISO format. But MongoDB can't calculate with a text until you convert it back, and the time zone is lost.

Never "solve" the `Decimal` problem with `float`. You'd get rounding errors in people's money.

```py-exercise
title: Money and dates that survive the trip
kind: spec
packages: pymongo
hint: On the way in: `Decimal128(payment.amount)`, and for the date `datetime.combine(payment.due, time(), tzinfo=UTC)`. The `created_at` can go in as it is.
hint: On the way out: `document["amount"].to_decimal()` and `document["due"].date()`.
hint: The `created_at` that comes back is UTC, but it doesn't say so. `document["created_at"].replace(tzinfo=UTC)` adds the label without changing the time.
`to_document` can't be saved: MongoDB refuses `Decimal` and `date`. Write both directions, so that a payment comes back exactly as it was:

- `to_document(payment)` returns a dict that BSON accepts. `amount` is stored as `Decimal128`, `due` and `created_at` as `datetime`.
- `to_payment(document)` turns what comes back into an equal `Payment`. Its `created_at` has a time zone.

The tests send your document through the real BSON encoder and decoder, which is what happens between PyMongo and the server.
--- starter
from datetime import UTC, date, datetime, time
from decimal import Decimal

from bson.decimal128 import Decimal128
from pydantic import AwareDatetime, BaseModel


class Payment(BaseModel):
    amount: Decimal
    currency: str
    due: date
    created_at: AwareDatetime


def to_document(payment):
    return payment.model_dump()


def to_payment(document):
    return Payment(**document)
--- tests
from datetime import timedelta, timezone

import bson

HANOI = timezone(timedelta(hours=7))


def payment(**changes):
    values = {
        "amount": Decimal("1250.10"),
        "currency": "USD",
        "due": date(2026, 12, 31),
        "created_at": datetime(2026, 12, 27, 6, 30, tzinfo=HANOI),
    }
    return Payment(**{**values, **changes})


def through_the_database(document):
    return bson.decode(bson.encode(document))


def round_trip(original):
    return to_payment(through_the_database(to_document(original)))


def test_it_can_be_saved():
    stored = through_the_database(to_document(payment()))
    assert isinstance(stored["amount"], Decimal128), f"amount is a {type(stored['amount']).__name__}"
    assert isinstance(stored["due"], datetime), f"due is a {type(stored['due']).__name__}"
    assert isinstance(stored["created_at"], datetime), f"created_at is a {type(stored['created_at']).__name__}"


def test_a_payment_comes_back_equal():
    assert round_trip(payment()) == payment()


def test_no_digit_of_the_money_is_lost():
    for text in ("0.10", "0.30", "99999999999999.99", "1250.10"):
        assert str(round_trip(payment(amount=Decimal(text))).amount) == text


def test_the_due_date_stays_on_its_day():
    for day in (date(2026, 1, 1), date(2026, 12, 31), date(2028, 2, 29)):
        assert round_trip(payment(due=day)).due == day


def test_the_moment_stays_the_same():
    returned = round_trip(payment()).created_at
    assert returned.tzinfo is not None
    assert returned == datetime(2026, 12, 26, 23, 30, tzinfo=UTC)


def test_the_payment_itself_is_not_changed():
    original = payment()
    to_document(original)
    assert original == payment()
--- solution
from datetime import UTC, date, datetime, time
from decimal import Decimal

from bson.decimal128 import Decimal128
from pydantic import AwareDatetime, BaseModel


class Payment(BaseModel):
    amount: Decimal
    currency: str
    due: date
    created_at: AwareDatetime


def to_document(payment):
    return {
        **payment.model_dump(),
        "amount": Decimal128(payment.amount),
        "due": datetime.combine(payment.due, time(), tzinfo=UTC),
    }


def to_payment(document):
    return Payment(**{
        **document,
        "amount": document["amount"].to_decimal(),
        "due": document["due"].date(),
        "created_at": document["created_at"].replace(tzinfo=UTC),
    })
```

In your own project, put these two functions in the repository. Then nothing above it needs to know that BSON exists.

## 6. Async, and an ODM

**PyMongo has its own async client.** The methods have the same names as the sync ones:

```python
from pymongo import AsyncMongoClient

loans = AsyncMongoClient("mongodb://localhost:27017").bank.loans

loan = await loans.find_one({"holder": "Lan"})
open_loans = await loans.find({"status": "open"}).to_list()    # find: no await, to_list: await
cursor = await loans.aggregate(pipeline)                       # aggregate: await as well
```

As in chapter 5: use the sync client in `def` endpoints, or the async client in `async def` endpoints. Never the sync client in `async def`.

**Beanie** is an **ODM** (object–document mapper), which does for documents what an ORM does for rows. Its documents are Pydantic models, so it fits FastAPI well:

```python
from beanie import Document, init_beanie

class Loan(Document):
    holder: str
    amount: int

    class Settings:
        name = "loans"          # the collection
        indexes = ["holder"]

await init_beanie(database=client.bank, document_models=[Loan])   # once, at startup

await Loan(holder="Lan", amount=5000).insert()
loans = await Loan.find(Loan.holder == "Lan").sort(-Loan.amount).to_list()
```

Learn PyMongo first. The filters and operators are the same underneath, and every error message speaks that language.

## Book vs today

| In the book | Today | Why |
|---|---|---|
| **Motor** for async | `AsyncMongoClient`, built into PyMongo | Motor was deprecated in May 2025. Moving is mostly renaming, but `aggregate()` now needs an `await` |
| `pip install bson` | Install only `pymongo` | PyMongo brings its own `bson` module, and the separate package clashes with it |
| A new `MongoClient` for every request | One shared client per process | It holds the connection pool |
| Read the list, append, `$set` it back | `$push` in one update | Two requests at once lose one change |
| `{'and': [...]}` in a filter | `{"$and": [...]}`, or just both fields in one dict | Without the `$`, it looks for a field called *and* |
| Dates saved as text | `datetime` in UTC | Real date calculations, and no lost time zone |
| `class Config: json_encoders = {ObjectId: str}` | `Annotated[str, BeforeValidator(str)]` | A type that you define once and reuse |
| `_id: ObjectId` in a Pydantic model | `id` with `validation_alias="_id"` | Pydantic treats names with a leading underscore as private and ignores them |
| `DBRef` for links | Store the plain `ObjectId` | Simpler, and it works with `$lookup` |
| Beanie on top of Motor | Beanie on top of PyMongo | Beanie 2 no longer needs Motor |

**The other libraries:** MongoEngine (sync only) and ODMantic had releases in 2026. MongoFrames' last one was in April 2025. For a new service, take PyMongo, or Beanie on top.

## Build it for real

```challenge
title: An activity feed next to the bank
Build a small service that remembers what customers did, in `practice/fastapi/activity_api/`. The accounts stay in PostgreSQL. You need Docker Desktop to be running.
- [ ] Before you write any code, write down three questions the service must answer, for example "the last 20 activities of one customer". Then sketch one document. What do you embed?
- [ ] Start MongoDB: `docker run --name activity-db -p 27017:27017 -d mongo:8`
- [ ] Create the project: `uv init --bare activity_api`, then `uv add "fastapi[standard]" pymongo pydantic-settings`
- [ ] `POST /activities` saves one activity: customer id, kind, a time in UTC, and a `details` dict that is different for each kind. `GET /customers/{customer_id}/activities` returns the last 20
- [ ] Share one `MongoClient` for the whole app, and read its address from the settings
- [ ] Fill it with 100,000 random activities, using `insert_many`
- [ ] Look at the data yourself: `docker exec -it activity-db mongosh bank`, then `db.activities.findOne()`
- [ ] Run your main query with `.explain("executionStats")` at the end. How many documents did it examine to return 20? Add an index on `customer_id` and the time, and look again
- [ ] Let `bank_api` send an activity after each transfer, with a timeout. Stop the activity service: do transfers still work? (They must.)
- [ ] Add one aggregation: the number of activities per kind and day
> Two services, two databases, each with the one that suits it. That's called *polyglot persistence*. Notice what you gave up: if the activity service is down, those activities are lost. Chapter 8 repairs that with a message queue. To clean up later: `docker rm -f -v activity-db`. That also deletes the data.
```

## Recap

- Design documents from the questions. Embed what belongs together and stays small, reference what is shared or keeps growing.
- One document changes atomically. For money between records, a relational database is the easier choice.
- Send the change (`$push`, `$inc`), not the new result. Put the rule in the filter.
- Only a unique index makes values unique.
- Let the pipeline do the counting, with `$match` first.
- Convert ids, money and dates at the edge, and let Pydantic check everything that comes in.

**Next time:** redo the exercises from the starter. Then take a table design you know and turn it into documents. Which question became easier to answer, and which one harder?
