---
title: Securing the API
section: fastapi-microservices
chapter: 7
minutes: 120
summary: Store passwords so that a thief can't use them, issue tokens that can't be forged, limit what each token may do, and check whose account it is.
---

## How to use this lesson

So far, anyone who can reach your bank API can empty any account. This chapter closes that hole in four steps, one exercise each.

- **In the book:** chapter 7, *Securing the REST APIs* (pages 213–252). This chapter has aged the most. **Don't copy its code** before you've read *Book vs today* below. Several of its recipes are now considered attacks waiting to happen.
- **From earlier chapters:** dependencies (chapter 3), settings and secrets (chapter 4), hidden fields in response models (chapter 1).

As before: read the tests first, use hints one at a time, and redo each exercise from the starter a week later.

## 1. Three questions

Every protected request has to answer three questions, in this order:

| Question | Name | If the answer is no |
|---|---|---|
| **Who are you?** | Authentication | **401** Unauthorized: "I don't know you, log in" |
| **May you do this kind of thing?** | Authorization, by role or scope | **403** Forbidden: "I know you, and you may not" |
| **Is this one yours?** | Authorization, per object | **404** or 403 |

Most tutorials stop after the first question. Most real break-ins into APIs use the **third**: it's number one on the OWASP list of API security risks (*Broken Object Level Authorization*).

FastAPI has a small class for each way of sending a credential. They only **read** the request and answer 401 if there's nothing to read. Checking the credential is your job:

| Class | Reads | Used for |
|---|---|---|
| `APIKeyHeader` | A header you name | Programs calling programs (chapter 3) |
| `HTTPBasic` | `Authorization: Basic ...` | Small internal tools |
| `HTTPBearer`, `OAuth2PasswordBearer` | `Authorization: Bearer ...` | Tokens, which is most APIs |

The names in the header are easy to mix up with protection:

```quiz
A colleague finds this line in a log file. What can they do with it?

~~~text
Authorization: Basic bGFuOnN1bmZsb3dlcg==
~~~
- [ ] Nothing: the password is encrypted
- [ ] Nothing, unless they also have the server's key
- [x] Read Lan's password, and log in as Lan until it's changed
- [ ] Log in as Lan, but only for a few minutes
> Base64 is an alphabet, not a lock: `base64 -d` turns it back into `lan:sunflower`. Basic authentication sends the password itself, with **every** request. So it needs HTTPS, and it needs logs without headers. The book's "Digest" example sends the same Base64 text under another name, so it's no safer.
```

## 2. Store passwords that a thief can't use

Databases leak: a lost backup, one SQL injection, one angry employee. So you store only a **hash** of each password, something you can compute from the password but not turn back into it.

Not every hash will do. SHA-256 is made to be **fast**, and that helps the wrong person: a thief with a few graphics cards tries billions of guesses per second. A password hash must be:

- **Slow**, and hungry for memory. 30 milliseconds don't matter for a login, but they ruin a billion guesses.
- **Salted.** A random value goes into every hash, so two people with the same password get different hashes. One guess then can't be checked against the whole table.

The current first choice is **Argon2**. `pwdlib` does all of it:

```python
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()

stored = password_hash.hash("correct horse battery")   # '$argon2id$v=19$m=65536,t=3,p=4$...'
password_hash.verify("correct horse battery", stored)  # True
password_hash.verify("Correct horse battery", stored)  # False
```

The algorithm, its settings and the salt are all inside the stored text. You need one column, and you can't compare two hashes with `==`: use `verify`.

```quiz
The book picks SHA-256 and MD5 for its passwords, because bcrypt is "slower". What's wrong with that reason?
- [ ] Nothing: a login should be as fast as possible
- [x] The slowness is the protection. It costs you milliseconds, and it costs the thief years
- [ ] bcrypt is actually faster than MD5
- [ ] MD5 is fine as long as it's salted
> A thief has your whole table and unlimited time, so the only thing that counts is the price of one guess. Salt helps, but it doesn't make a guess slower. `passlib`'s `sha256_crypt` does repeat its hash many times, so it's better than plain SHA-256. `md5_crypt` is hopeless today.
```

### Don't say which half was wrong

"Unknown user" and "Wrong password" are friendly messages, and they also tell a stranger **who has an account at your bank**. Answer the same for both.

The **time** can tell the same story. If you return at once for an unknown name, but need 30 ms to check a real one, a stopwatch is enough to list your customers. So do the slow check for unknown names too, against a dummy hash.

```py-exercise
title: Log in without storing a password
kind: spec
packages: fastapi httpx2 pwdlib argon2
hint: Store `password_hash.hash(new.password)`. Raise the 409 **before** you store anything, or a stranger can replace somebody's password by signing up again.
hint: Both failures need the same status code and the same `detail`, so write one `if` that covers both.
hint: Make a constant at the top: `DUMMY_HASH = password_hash.hash("nobody has this password")`. Then `stored = USERS.get(attempt.username, DUMMY_HASH)`.
hint: Verify first, then check that the user exists: `if not password_hash.verify(attempt.password, stored) or attempt.username not in USERS`. Without the second part, the dummy's password would let anyone in.
This sign-up stores the password as it is, sends it back, and lets a second sign-up take over the name. The login tells strangers who is a customer. Fix both endpoints:

- `POST /signup` stores an Argon2 hash in `USERS` and answers 201 with `{"username": ...}` only. A name that's taken is a 409, and nothing changes.
- `POST /login` answers 200 with `{"username": ...}`, or **401** with the same body for a wrong password and an unknown name.
- An unknown name takes as long as a wrong password: check a dummy hash.

Keep the names `USERS` and `password_hash`.
--- starter
from fastapi import FastAPI, HTTPException
from pwdlib import PasswordHash
from pydantic import BaseModel, Field

password_hash = PasswordHash.recommended()
USERS = {}

app = FastAPI()


class Credentials(BaseModel):
    username: str
    password: str


class NewUser(Credentials):
    password: str = Field(min_length=12)


@app.post("/signup", status_code=201)
def sign_up(new: NewUser):
    USERS[new.username] = new.password
    return new


@app.post("/login")
def log_in(attempt: Credentials):
    if attempt.username not in USERS:
        raise HTTPException(status_code=404, detail="Unknown user")
    if USERS[attempt.username] != attempt.password:
        raise HTTPException(status_code=401, detail="Wrong password")
    return {"username": attempt.username}
--- tests
from fastapi.testclient import TestClient

client = TestClient(app)
PASSWORD = "correct horse battery"


def sign_up_as(username, password=PASSWORD):
    return client.post("/signup", json={"username": username, "password": password})


def log_in_as(username, password=PASSWORD):
    return client.post("/login", json={"username": username, "password": password})


def count_checks(action):
    """How often `action` lets Argon2 check a password."""
    checks = []
    real_verify = password_hash.verify

    def counting_verify(*args, **kwargs):
        checks.append(args)
        return real_verify(*args, **kwargs)

    password_hash.verify = counting_verify
    try:
        action()
    finally:
        password_hash.verify = real_verify
    return len(checks)


def test_sign_up_and_log_in():
    USERS.clear()
    assert sign_up_as("lan").status_code == 201
    response = log_in_as("lan")
    assert response.status_code == 200
    assert response.json() == {"username": "lan"}


def test_the_password_is_never_sent_back():
    USERS.clear()
    assert sign_up_as("lan").json() == {"username": "lan"}


def test_only_a_hash_is_stored():
    USERS.clear()
    sign_up_as("lan")
    assert PASSWORD not in str(USERS), "a thief can read the password"
    assert "$argon2" in str(USERS), "this isn't an Argon2 hash"


def test_equal_passwords_are_stored_differently():
    USERS.clear()
    sign_up_as("lan")
    sign_up_as("minh")
    assert USERS["lan"] != USERS["minh"]


def test_a_taken_name_stays_with_its_owner():
    USERS.clear()
    sign_up_as("lan")
    assert sign_up_as("lan", "another long password").status_code == 409
    assert log_in_as("lan").status_code == 200, "the second sign-up changed Lan's password"
    assert log_in_as("lan", "another long password").status_code == 401


def test_both_failures_look_the_same():
    USERS.clear()
    sign_up_as("lan")
    wrong_password = log_in_as("lan", "wrong")
    unknown_name = log_in_as("nobody")
    assert wrong_password.status_code == unknown_name.status_code == 401
    assert wrong_password.json() == unknown_name.json()


def test_both_failures_take_the_same_time():
    USERS.clear()
    sign_up_as("lan")
    assert count_checks(lambda: log_in_as("lan", "wrong")) == 1
    assert count_checks(lambda: log_in_as("nobody")) == 1, "the answer for an unknown name comes too quickly"
--- solution
from fastapi import FastAPI, HTTPException
from pwdlib import PasswordHash
from pydantic import BaseModel, Field

password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash("nobody has this password")
USERS = {}

app = FastAPI()


class Credentials(BaseModel):
    username: str
    password: str


class NewUser(Credentials):
    password: str = Field(min_length=12)


class UserOut(BaseModel):
    username: str


@app.post("/signup", status_code=201)
def sign_up(new: NewUser) -> UserOut:
    if new.username in USERS:
        raise HTTPException(status_code=409, detail="This name is taken")
    USERS[new.username] = password_hash.hash(new.password)
    return UserOut(username=new.username)


@app.post("/login")
def log_in(attempt: Credentials) -> UserOut:
    stored = USERS.get(attempt.username, DUMMY_HASH)
    if not password_hash.verify(attempt.password, stored) or attempt.username not in USERS:
        raise HTTPException(status_code=401, detail="Wrong username or password")
    return UserOut(username=attempt.username)
```

Three things a real login also needs:

- **A limit on attempts.** After a few failures, answer 429 Too Many Requests for a while. A hash slows down a thief who has the table, not a stranger who tries `123456` on your login page.
- **`def`, not `async def`.** 30 ms of pure computation would block the event loop (chapter 2).
- **The sign-up has the same leak.** A 409 also says "this name exists". Banks avoid it by answering the same to everybody and sending an email.

A 4-digit **PIN** needs even more care: a thief who has the hashes tries all 10,000 in minutes, however slow the hash is. A PIN is only safe behind a strict limit on attempts, and banks check it in special hardware.

## 3. Tokens

You don't want to send the password with every request. So the client logs in once and gets a **token**, and sends that instead. The usual format is a **JWT** (JSON Web Token), which has three parts with dots between them:

```text
eyJhbGciOiJIUzI1NiIs...  .  eyJzdWIiOiJsYW4iLCJleHAi...  .  4X9dKcq0Yb1mVh...
header (which algorithm)    claims: {"sub": "lan", "exp": 1798380000}    signature
```

The server computes the signature from the first two parts and a **secret key**. If anyone changes a single character, the signature no longer fits. So the server can trust the claims without looking anything up.

```python
import jwt                       # the package is called pyjwt

token = jwt.encode({"sub": "7", "exp": datetime.now(UTC) + timedelta(minutes=15)}, SECRET_KEY, algorithm="HS256")

claims = jwt.decode(token, SECRET_KEY, algorithms=["HS256"], options={"require": ["exp", "sub"]})
```

`decode` raises a subclass of `jwt.InvalidTokenError` when anything is wrong. Three details matter:

- **`algorithms` is your list, not the token's.** The token's header names its own algorithm, and an attacker writes the header. Once, libraries believed a header that said `"alg": "none"`.
- **`exp` is only checked if it's there.** A token without it is valid **forever**, unless you *require* it.
- **The secret** comes from the settings (chapter 4). Create it with `openssl rand -hex 32`. Whoever has it can be anyone.

```quiz
Lan's app holds a JWT with `{"sub": "lan", "exp": ...}`, signed by your server. Which statements are true? Select all that apply.
- [x] Lan can read what's in the token
- [ ] Lan can change `exp` to next year, because the claims are only Base64
- [x] A thief who copies the token can use it until it expires
- [x] If you delete Lan's user, the token still has a valid signature
- [ ] The server must keep a list of all the tokens it has issued
> Signed isn't encrypted: everyone can read it, nobody can change it. And nothing about a JWT can be taken back. That's why access tokens live for minutes, not months, and why the exercise below also looks the user up. For longer sessions, there's a second, long-lived **refresh token** that the server does keep a list of, so it can be cancelled.
```

```py-exercise
title: A token that can't be forged
kind: spec
packages: fastapi httpx2 jwt
hint: `jwt.encode({"sub": username, "exp": datetime.now(UTC) + timedelta(minutes=minutes)}, SECRET_KEY, algorithm="HS256")`
hint: Prepare the answer once: `HTTPException(status_code=401, detail="Invalid token", headers={"WWW-Authenticate": "Bearer"})`. Every failure raises the same one.
hint: `jwt.InvalidTokenError` is the parent of all of PyJWT's token errors: expired, wrong signature, not a token at all. Catch that one, not `Exception`.
hint: Two checks are easy to forget: `options={"require": ["exp", "sub"]}` in `decode`, and whether `claims["sub"]` is still in `USERS`.
As in the book's first version, the "token" here is just the username. Anyone who knows a name is logged in. Replace it with a real one:

- `create_token(username, minutes=15)` returns a JWT with `sub` and `exp`, signed with `SECRET_KEY` and `HS256`.
- `get_current_user` returns the username from a valid token. **Everything** else is a 401 with the header `WWW-Authenticate: Bearer`: expired, signed with another key, changed, without `exp`, not a token, or for a user who no longer exists.
--- starter
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer

SECRET_KEY = "only-for-this-exercise-real-ones-come-from-the-settings"
USERS = {"lan", "minh"}

read_token = OAuth2PasswordBearer(tokenUrl="token")

app = FastAPI()


def create_token(username, minutes=15):
    return username


def get_current_user(token: Annotated[str, Depends(read_token)]):
    if token not in USERS:
        raise HTTPException(status_code=400, detail="Unknown user")
    return token


@app.get("/me")
def read_me(username: Annotated[str, Depends(get_current_user)]):
    return {"username": username}
--- tests
import base64
import json

from fastapi.testclient import TestClient


def get_me(token):
    client = TestClient(app, raise_server_exceptions=False)
    return client.get("/me", headers={"Authorization": f"Bearer {token}"})


def check_refused(token, why):
    response = get_me(token)
    assert response.status_code == 401, f"{why}: got {response.status_code}, not 401"
    assert response.headers.get("WWW-Authenticate") == "Bearer"


def in_an_hour():
    return datetime.now(UTC) + timedelta(hours=1)


def encode_part(data):
    return base64.urlsafe_b64encode(json.dumps(data).encode()).rstrip(b"=").decode()


def test_a_good_token():
    response = get_me(create_token("lan"))
    assert response.status_code == 200
    assert response.json() == {"username": "lan"}


def test_the_name_alone_is_not_enough():
    check_refused("lan", "the username as a token")


def test_the_token_runs_out_after_15_minutes():
    claims = jwt.decode(create_token("lan"), options={"verify_signature": False})
    minutes_left = (claims["exp"] - datetime.now(UTC).timestamp()) / 60
    assert 14 < minutes_left <= 15, f"valid for {minutes_left:.0f} minutes"


def test_an_expired_token():
    check_refused(create_token("lan", minutes=-1), "an expired token")


def test_a_token_signed_by_somebody_else():
    claims = {"sub": "lan", "exp": in_an_hour()}
    forged = jwt.encode(claims, "a-key-that-the-attacker-made-up-at-home", algorithm="HS256")
    check_refused(forged, "a token signed with another key")


def test_a_changed_token():
    header, _, signature = create_token("lan").split(".")
    claims = encode_part({"sub": "minh", "exp": int(in_an_hour().timestamp())})
    check_refused(f"{header}.{claims}.{signature}", "Lan's token, changed to Minh")


def test_a_token_without_a_signature():
    unsigned = jwt.encode({"sub": "lan", "exp": in_an_hour()}, None, algorithm="none")
    check_refused(unsigned, 'a token that says "alg": "none"')


def test_a_token_that_never_expires():
    check_refused(jwt.encode({"sub": "lan"}, SECRET_KEY, algorithm="HS256"), "a token without exp")


def test_a_user_who_left_the_bank():
    token = create_token("minh")
    USERS.remove("minh")
    try:
        check_refused(token, "a user who no longer exists")
    finally:
        USERS.add("minh")


def test_no_token_at_all():
    assert TestClient(app).get("/me").status_code == 401
--- solution
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer

SECRET_KEY = "only-for-this-exercise-real-ones-come-from-the-settings"
ALGORITHM = "HS256"
USERS = {"lan", "minh"}

read_token = OAuth2PasswordBearer(tokenUrl="token")

app = FastAPI()


def create_token(username, minutes=15):
    claims = {"sub": username, "exp": datetime.now(UTC) + timedelta(minutes=minutes)}
    return jwt.encode(claims, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: Annotated[str, Depends(read_token)]):
    invalid = HTTPException(
        status_code=401, detail="Invalid token", headers={"WWW-Authenticate": "Bearer"}
    )
    try:
        claims = jwt.decode(
            token, SECRET_KEY, algorithms=[ALGORITHM], options={"require": ["exp", "sub"]}
        )
    except jwt.InvalidTokenError as error:
        raise invalid from error
    if claims["sub"] not in USERS:
        raise invalid
    return claims["sub"]


@app.get("/me")
def read_me(username: Annotated[str, Depends(get_current_user)]):
    return {"username": username}
```

`OAuth2PasswordBearer(tokenUrl="token")` does two small things: it takes the token out of the `Authorization` header, and it adds the **Authorize** button to `/docs`. The button sends the username and password to your `/token` endpoint. You'll build that one in the challenge.

## 4. Scopes: what this token may do

A **scope** is a permission written into the token: `accounts:read`, `transfers:write`. An app that only shows balances asks for a token with only the first. If that token is stolen, nobody can move money with it.

FastAPI connects scopes and endpoints with `Security`, a `Depends` that also carries a list of scopes:

```python
def get_current_user(needed: SecurityScopes, token: Annotated[str, Depends(read_token)]):
    ...                                     # needed.scopes == ["cards:block"]

@app.post("/cards/{card_id}/block")
def block_card(card_id: int, user: Annotated[str, Security(get_current_user, scopes=["cards:block"])]):
    ...
```

`SecurityScopes` collects the scopes of the endpoint, and of every dependency on the way to it. In the token, they're usually one text with spaces: `"scope": "accounts:read transfers:write"`.

The important part happens earlier, when the token is made:

```quiz
This is how the book's login fills the token (`form.scopes` comes from the login form). What's wrong?

~~~python
@app.post("/token")
def log_in(form: Annotated[OAuth2PasswordRequestForm, Depends()]):
    user = authenticate(form.username, form.password)    # raises a 401 if it fails
    return {"access_token": create_token(user.name, scopes=form.scopes), "token_type": "bearer"}
~~~
- [ ] Nothing: the user has proved who they are
- [x] Every customer can ask for `admin_write`, and gets it
- [ ] Scopes must not be stored in a JWT
- [ ] `form.scopes` is always empty
> The form says what the client **wants**. Only your database knows what this user **may have**. Give out the overlap of the two. After that, all the endpoint checks can be perfect and it doesn't help, because the token says the customer is an admin, with your own signature on it.
```

```py-exercise
title: A token with limits
kind: spec
packages: fastapi httpx2 jwt
hint: In `issue_token`, keep only what is allowed: `granted = [scope for scope in wanted.scopes if scope in USERS[wanted.username]]`.
hint: `get_current_user` gets a first parameter `needed: SecurityScopes`. The scopes that the endpoint asks for are in `needed.scopes`.
hint: Turn the text into a set first: `set(claims["scope"].split())`. With `in` on the text itself, `accounts:read` would also be "found" inside `accounts:read_names`.
hint: In the endpoints, write `Annotated[str, Security(get_current_user, scopes=["accounts:read"])]`.
Every token can do everything here, because nobody looks at its scopes. Finish the four parts:

- `POST /token` grants the scopes that were asked for **and** that `USERS` allows. The rest is left out silently, as in OAuth2.
- `get_current_user` compares the scopes of the token with those the endpoint needs. If one is missing, that's a **403**. A bad or missing token stays a 401.
- `GET /accounts` needs `accounts:read`.
- `POST /transfers` needs `transfers:write`.

(The password check is left out, because you've already written one.)
--- starter
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.security import OAuth2PasswordBearer, SecurityScopes
from pydantic import BaseModel

SECRET_KEY = "only-for-this-exercise-real-ones-come-from-the-settings"
USERS = {
    "lan": {"accounts:read", "transfers:write"},
    "auditor": {"accounts:read"},
    "kiosk": {"accounts:read_names"},
}

read_token = OAuth2PasswordBearer(tokenUrl="token")

app = FastAPI()


class TokenRequest(BaseModel):
    username: str
    scopes: list[str]


@app.post("/token")
def issue_token(wanted: TokenRequest):
    claims = {
        "sub": wanted.username,
        "scope": " ".join(wanted.scopes),
        "exp": datetime.now(UTC) + timedelta(minutes=15),
    }
    return {"access_token": jwt.encode(claims, SECRET_KEY, algorithm="HS256"), "token_type": "bearer"}


def get_current_user(token: Annotated[str, Depends(read_token)]):
    try:
        claims = jwt.decode(
            token, SECRET_KEY, algorithms=["HS256"], options={"require": ["exp", "sub"]}
        )
    except jwt.InvalidTokenError as error:
        raise HTTPException(
            status_code=401, detail="Invalid token", headers={"WWW-Authenticate": "Bearer"}
        ) from error
    return claims["sub"]


@app.get("/accounts")
def list_accounts(username: Annotated[str, Depends(get_current_user)]):
    return [{"id": 1, "balance": 100}]


@app.post("/transfers", status_code=201)
def create_transfer(username: Annotated[str, Depends(get_current_user)]):
    return {"by": username}
--- tests
from fastapi.testclient import TestClient

client = TestClient(app)


def token_for(username, *scopes):
    response = client.post("/token", json={"username": username, "scopes": list(scopes)})
    assert response.status_code == 200
    return response.json()["access_token"]


def scopes_in(token):
    claims = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    return set(claims.get("scope", "").split())


def status_of(method, path, token):
    return client.request(method, path, headers={"Authorization": f"Bearer {token}"}).status_code


def test_lan_can_read_and_transfer():
    token = token_for("lan", "accounts:read", "transfers:write")
    assert status_of("GET", "/accounts", token) == 200
    assert status_of("POST", "/transfers", token) == 201


def test_a_token_gets_only_what_was_asked_for():
    token = token_for("lan", "accounts:read")
    assert scopes_in(token) == {"accounts:read"}
    assert status_of("GET", "/accounts", token) == 200
    assert status_of("POST", "/transfers", token) == 403


def test_asking_is_not_enough():
    token = token_for("auditor", "accounts:read", "transfers:write", "admin")
    assert scopes_in(token) == {"accounts:read"}, "the auditor got more than they may have"
    assert status_of("POST", "/transfers", token) == 403


def test_a_token_without_scopes():
    token = token_for("lan")
    assert status_of("GET", "/accounts", token) == 403
    assert status_of("POST", "/transfers", token) == 403


def test_a_similar_name_is_another_scope():
    token = token_for("kiosk", "accounts:read_names")
    assert scopes_in(token) == {"accounts:read_names"}
    assert status_of("GET", "/accounts", token) == 403, "accounts:read_names is not accounts:read"


def test_a_bad_token_is_still_401():
    assert status_of("GET", "/accounts", "nonsense") == 401
    assert client.get("/accounts").status_code == 401
--- solution
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.security import OAuth2PasswordBearer, SecurityScopes
from pydantic import BaseModel

SECRET_KEY = "only-for-this-exercise-real-ones-come-from-the-settings"
USERS = {
    "lan": {"accounts:read", "transfers:write"},
    "auditor": {"accounts:read"},
    "kiosk": {"accounts:read_names"},
}

read_token = OAuth2PasswordBearer(tokenUrl="token")

app = FastAPI()


class TokenRequest(BaseModel):
    username: str
    scopes: list[str]


@app.post("/token")
def issue_token(wanted: TokenRequest):
    granted = [scope for scope in wanted.scopes if scope in USERS[wanted.username]]
    claims = {
        "sub": wanted.username,
        "scope": " ".join(granted),
        "exp": datetime.now(UTC) + timedelta(minutes=15),
    }
    return {"access_token": jwt.encode(claims, SECRET_KEY, algorithm="HS256"), "token_type": "bearer"}


def get_current_user(needed: SecurityScopes, token: Annotated[str, Depends(read_token)]):
    try:
        claims = jwt.decode(
            token, SECRET_KEY, algorithms=["HS256"], options={"require": ["exp", "sub"]}
        )
    except jwt.InvalidTokenError as error:
        raise HTTPException(
            status_code=401, detail="Invalid token", headers={"WWW-Authenticate": "Bearer"}
        ) from error
    granted = set(claims.get("scope", "").split())
    if not granted.issuperset(needed.scopes):
        raise HTTPException(status_code=403, detail="This token may not do that")
    return claims["sub"]


@app.get("/accounts")
def list_accounts(username: Annotated[str, Security(get_current_user, scopes=["accounts:read"])]):
    return [{"id": 1, "balance": 100}]


@app.post("/transfers", status_code=201)
def create_transfer(username: Annotated[str, Security(get_current_user, scopes=["transfers:write"])]):
    return {"by": username}
```

The book and FastAPI's own docs answer 401 for a missing scope. The standard for bearer tokens (RFC 6750) says **403**, and the difference is practical: many clients react to a 401 by logging in again, which wouldn't help here.

## 5. Is it yours?

Lan has a valid token with the scope `accounts:read`. Lan's own account is number 7. What happens when Lan types `/accounts/8`?

If the endpoint only checks the token, Lan sees Minh's balance. No tool warns you, because every request looks normal. **The check belongs to every endpoint that takes an id**, so put it in one place: a dependency, or the repository's query.

```python
def get_own_card(card_id: int, username: CurrentUser) -> Card:
    card = cards.get(card_id)
    if card is None or card.owner != username:
        raise HTTPException(status_code=404, detail="Unknown card")
    return card
```

Three rules:

- **The user comes from the token.** Never from the body, the query or the path, because the client writes those.
- **404 for something that isn't yours**, with exactly the answer for something that doesn't exist. A 403 would confirm that account 8 is real. (Inside a company, a clear 403 is often fine.)
- **Filter in the database:** `WHERE id = :id AND owner_id = :user_id`. Then the wrong row never even reaches your code.

```py-exercise
title: Whose account is it?
kind: spec
packages: fastapi httpx2
hint: Write `own_account(account_id, username)`: it returns the account, or raises the 404 when it's missing **or** belongs to someone else.
hint: In a transfer, only the account that pays must be yours. The one that receives only has to exist.
hint: What happens to the two balances when `amount` is -100? Use `Field(gt=0)`.
hint: The answer to a transfer may show your own new balance. The other one is none of your business.
Everybody is logged in here, and everybody can do everything. Lan can even **take** money from Minh, without touching Minh's account number in `from_account`. Fix it:

- `GET /accounts` lists only your own accounts.
- `GET /accounts/{account_id}` answers 404 for somebody else's account, exactly as for one that doesn't exist.
- `POST /transfers` only pays from your **own** account (otherwise the same 404), and only amounts above 0 (422). The other account just has to exist.
- The answer to a transfer is `{"from_account": ..., "balance": ...}`, with your own new balance.

`get_current_user` is finished. It knows two tokens.
--- starter
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

TOKENS = {"token-of-lan": "lan", "token-of-minh": "minh"}
ACCOUNTS = {
    7: {"id": 7, "owner": "lan", "balance": 100},
    8: {"id": 8, "owner": "minh", "balance": 900},
    9: {"id": 9, "owner": "lan", "balance": 50},
}

app = FastAPI()


def get_current_user(credentials: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())]):
    if credentials.credentials not in TOKENS:
        raise HTTPException(status_code=401, detail="Invalid token")
    return TOKENS[credentials.credentials]


CurrentUser = Annotated[str, Depends(get_current_user)]


class Transfer(BaseModel):
    from_account: int
    to_account: int
    amount: int


@app.get("/accounts")
def list_accounts(username: CurrentUser):
    return list(ACCOUNTS.values())


@app.get("/accounts/{account_id}")
def read_account(account_id: int, username: CurrentUser):
    if account_id not in ACCOUNTS:
        raise HTTPException(status_code=404, detail="Unknown account")
    return ACCOUNTS[account_id]


@app.post("/transfers", status_code=201)
def create_transfer(transfer: Transfer, username: CurrentUser):
    source = ACCOUNTS[transfer.from_account]
    target = ACCOUNTS[transfer.to_account]
    if source["balance"] < transfer.amount:
        raise HTTPException(status_code=409, detail="Not enough money")
    source["balance"] -= transfer.amount
    target["balance"] += transfer.amount
    return {"from": source, "to": target}
--- tests
from fastapi.testclient import TestClient


def reset_bank():
    for account_id, balance in {7: 100, 8: 900, 9: 50}.items():
        ACCOUNTS[account_id]["balance"] = balance


def balances():
    return {account_id: account["balance"] for account_id, account in ACCOUNTS.items()}


def call(method, path, user="lan", **options):
    client = TestClient(app, raise_server_exceptions=False)
    return client.request(method, path, headers={"Authorization": f"Bearer token-of-{user}"}, **options)


def transfer(from_account, to_account, amount, user="lan"):
    body = {"from_account": from_account, "to_account": to_account, "amount": amount}
    return call("POST", "/transfers", user, json=body)


def test_you_see_your_own_accounts():
    reset_bank()
    assert [account["id"] for account in call("GET", "/accounts").json()] == [7, 9]
    assert [account["id"] for account in call("GET", "/accounts", "minh").json()] == [8]
    assert call("GET", "/accounts/7").json()["balance"] == 100


def test_other_peoples_accounts_dont_exist_for_you():
    reset_bank()
    not_yours = call("GET", "/accounts/8")
    not_there = call("GET", "/accounts/999")
    assert not_yours.status_code == 404, f"Lan sees Minh's account: {not_yours.json()}"
    assert not_yours.json() == not_there.json(), "the two answers differ, so Lan knows that account 8 exists"


def test_a_transfer_from_your_account():
    reset_bank()
    response = transfer(7, 8, 30)
    assert response.status_code == 201
    assert balances() == {7: 70, 8: 930, 9: 50}


def test_a_transfer_shows_only_your_balance():
    reset_bank()
    assert transfer(7, 8, 30).json() == {"from_account": 7, "balance": 70}


def test_nobody_pays_from_your_account():
    reset_bank()
    response = transfer(8, 7, 500)
    assert response.status_code == 404
    assert balances() == {7: 100, 8: 900, 9: 50}, "Lan took money from Minh"


def test_a_negative_transfer_is_a_theft():
    reset_bank()
    for amount in (-500, 0):
        assert transfer(7, 8, amount).status_code == 422, f"accepted a transfer of {amount}"
    assert balances() == {7: 100, 8: 900, 9: 50}


def test_an_unknown_receiver():
    reset_bank()
    assert transfer(7, 999, 30).status_code == 404
    assert balances() == {7: 100, 8: 900, 9: 50}


def test_not_enough_money():
    reset_bank()
    assert transfer(7, 8, 101).status_code == 409
--- solution
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

TOKENS = {"token-of-lan": "lan", "token-of-minh": "minh"}
ACCOUNTS = {
    7: {"id": 7, "owner": "lan", "balance": 100},
    8: {"id": 8, "owner": "minh", "balance": 900},
    9: {"id": 9, "owner": "lan", "balance": 50},
}

app = FastAPI()


def get_current_user(credentials: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())]):
    if credentials.credentials not in TOKENS:
        raise HTTPException(status_code=401, detail="Invalid token")
    return TOKENS[credentials.credentials]


CurrentUser = Annotated[str, Depends(get_current_user)]


class Transfer(BaseModel):
    from_account: int
    to_account: int
    amount: int = Field(gt=0)


def find_account(account_id):
    if account_id not in ACCOUNTS:
        raise HTTPException(status_code=404, detail="Unknown account")
    return ACCOUNTS[account_id]


def own_account(account_id, username):
    account = find_account(account_id)
    if account["owner"] != username:
        raise HTTPException(status_code=404, detail="Unknown account")
    return account


@app.get("/accounts")
def list_accounts(username: CurrentUser):
    return [account for account in ACCOUNTS.values() if account["owner"] == username]


@app.get("/accounts/{account_id}")
def read_account(account_id: int, username: CurrentUser):
    return own_account(account_id, username)


@app.post("/transfers", status_code=201)
def create_transfer(transfer: Transfer, username: CurrentUser):
    source = own_account(transfer.from_account, username)
    target = find_account(transfer.to_account)
    if source["balance"] < transfer.amount:
        raise HTTPException(status_code=409, detail="Not enough money")
    source["balance"] -= transfer.amount
    target["balance"] += transfer.amount
    return {"from_account": source["id"], "balance": source["balance"]}
```

Look at the test for the negative transfer again. The token was right, the scope was right, and the account was Lan's own. Validation is part of security too.

## 6. In a company: let somebody else do the login

Passwords, forgotten passwords, codes by phone, blocked users: that's a product of its own. So companies run **one** login server for all their apps, such as Keycloak, Okta or Microsoft Entra ID. The protocol is **OpenID Connect**, which adds "who is this person" on top of **OAuth2**. With the **authorization code flow with PKCE**, a login looks like this:

1. The app creates a random secret (the *verifier*) and sends the browser to the login server, with a hash of it (the *challenge*).
2. The person logs in **there**. The app never sees the password.
3. The login server sends the browser back with a **code**: random, usable once, valid for a minute or so.
4. The app exchanges the code **and** the verifier for the tokens. A thief who only saw the code has no verifier.
5. The app calls your API with the access token. **This is where your work starts.**

Your API no longer issues tokens. It checks them with the **public** key of the login server. This needs `pyjwt[crypto]`:

```python
ISSUER = "https://login.bank.test/realms/customers"
keys = jwt.PyJWKClient(f"{ISSUER}/protocol/openid-connect/certs")     # downloads the public keys, and caches them

def read_claims(token: str) -> dict:
    key = keys.get_signing_key_from_jwt(token)
    return jwt.decode(token, key, algorithms=["RS256"], audience="accounts-api", issuer=ISSUER,
                      options={"require": ["exp", "sub"]})
```

```quiz
The book checks Keycloak's tokens like this. The signature is verified. Which tokens get in that shouldn't? Select all that apply.

~~~python
jwt.decode(token, public_key, algorithms=["RS256"],
           options={"verify_aud": False, "verify_sub": False, "verify_exp": False})
~~~
- [x] A token that expired two years ago
- [x] A token that the same login server issued for the cafeteria's lunch app
- [ ] A token that an attacker signed with their own key
- [ ] A token whose claims were changed
> The signature only proves **who made** the token. `exp` says until when it counts, and `aud` (audience) says which API it's for. Without that check, any small app at the company that receives your token can pass it on to the bank API, and be you. When a check gets in your way, find out why it fails. Don't switch it off.
```

## Book vs today

| In the book | Today | Why |
|---|---|---|
| `passlib` with `sha256_crypt`, `md5_crypt` | `pwdlib` with **Argon2** | It's what FastAPI's docs use. Slow is the point |
| Compares the login with `compare_digest` **and** the hash with `verify` | Only `verify` | `verify` already compares safely. Use `compare_digest` for API keys |
| "Digest" authentication with Base64 | Bearer tokens over HTTPS | That's Basic authentication under another name |
| The username as the access token | A signed token that expires | Names aren't secret |
| `python-jose` | **PyJWT** (`import jwt`) | It's what the docs use. For RSA keys: `pyjwt[crypto]` |
| `datetime.utcnow()` | `datetime.now(UTC)` | `utcnow()` is deprecated |
| `SECRET_KEY = "..."` in the source | Settings (chapter 4) | Everyone with the code could issue tokens |
| Scopes copied from the login form | Only the scopes that the user may have | See the quiz |
| **400** for a wrong password, **401** for a missing scope | **401** and **403** | Clients act on these numbers |
| An authorization code made of username, password and scope | Random, short-lived, usable once. Better: don't write a login server | The book puts the password into the URL |
| `state` kept in one global variable | Per browser session | Two logins at the same time overwrite each other |
| Its own login form (password flow) | Authorization code with **PKCE** | The OAuth2 security guide (RFC 9700) says the password flow *MUST NOT* be used |
| `verify_exp=False`, `verify_aud=False` | Check both | See the quiz |
| Keycloak with `standalone.sh` and `/auth/realms/...` | `kc.sh start-dev` or Docker, and `/realms/...` | Keycloak 17 changed both |
| `AuthenticationMiddleware` and `@requires` | `Security(...)` | Dependencies show up in `/docs`, and tests can replace them |

One older change matters if you copy code from the internet: until late 2025, `HTTPBearer` answered **403** when the token was missing. Now it's 401.

FastAPI's tutorial still uses the password flow, and so does the challenge below, because it works without a second server. It's fine for learning and for a small internal tool. It isn't fine for a bank.

## Build it for real

```challenge
title: Logins for the bank API
Give `practice/fastapi/bank_api/` real users. PostgreSQL from chapter 5 should be running.
- [ ] Add the packages: `uv add pyjwt "pwdlib[argon2]"`. Create a secret with `openssl rand -hex 32` and put it in `.env` as `BANK_SECRET_KEY`. Make the setting required, as a `SecretStr`
- [ ] Add a `users` table with a name and a password hash, and give every account an owner. Let Alembic write the migration. What do you do with the accounts that already exist?
- [ ] Write `POST /signup`, and `POST /token` with `OAuth2PasswordRequestForm`. It must answer `{"access_token": ..., "token_type": "bearer"}`
- [ ] Open `/docs`, press **Authorize**, log in, and call a protected endpoint
- [ ] Read your own token: `echo "YOUR_TOKEN" | cut -d. -f2 | base64 -d`. (If the end is missing, that's only the padding.) Is there anything in it that a stranger shouldn't know?
- [ ] Put the owner into the repository's queries: `WHERE id = ... AND owner_id = ...`
- [ ] Write a test that finds forgotten endpoints: loop over `app.openapi()["paths"]`, call every method of every path without a token, and expect 401 for all of them, except for a short list of public ones
- [ ] Add a test that logs in as Lan and tries to use Minh's account in **every** endpoint that takes an account id
- [ ] Extend the Postman collection: the first request logs in and saves the token with `pm.collectionVariables.set(...)`, and the others send it. Then run it with the Postman CLI
- [ ] Change `BANK_SECRET_KEY` and restart. What happens to everyone who is logged in?
> Changing the key logs everybody out at once. That's your emergency brake if the key ever leaks. The test over all paths is the most valuable one in this chapter: it also protects the endpoint that somebody adds next year.
```

## Recap

- 401: I don't know you. 403: you may not. 404: that isn't yours, so it doesn't exist for you.
- Store Argon2 hashes, and answer the same, equally slowly, for a wrong name and a wrong password.
- A JWT is signed, not encrypted. Require `exp`, fix the algorithm, and keep its life short, because you can't take it back.
- Give a token the scopes that were asked for **and** allowed.
- Take the user from the token, and check the owner in every endpoint that takes an id.
- In a company, connect to the login server, and check the signature, `exp`, `aud` and `iss` of its tokens.

**Next time:** redo the exercises from the starter. Then pick a website you use and look at its requests in the browser's developer tools. Where is the token, how long does it live, and what happens if you change an id in the address?
