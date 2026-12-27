---
title: Securing the API
section: fastapi-microservices
chapter: 7
minutes: 30
draft: true
summary: Who are you, what may you do, and which of the book's security recipes should no longer be used.
---

In the book: chapter 7, *Securing the REST APIs* (pages 213–252). This chapter has aged the most, so read the second section below **before** you copy any of its code.

## Key ideas

- **Authentication** asks *who are you?* (401 if we don't know). **Authorization** asks *may you do this?* (403 if not).
- **Basic authentication** sends the username and password with every request. Base64 is not encryption, so it's only acceptable over HTTPS, for small internal tools.
- **OAuth2** is a set of *flows* for getting an access token. The API then checks the token, not the password.
- **A JWT is signed, not encrypted.** Anyone can read what's in it, but nobody can change it without breaking the signature. Never put secrets in it, and always give it an expiry time.
- **Scopes** are permissions inside the token (`accounts:read`, `transfers:write`). `Security(get_current_user, scopes=[...])` checks them per endpoint.
- **OpenID Connect** adds identity on top of OAuth2. A separate server (Keycloak, Auth0, Okta) handles the logins, and your API only checks its tokens.
- **Checking the token isn't enough.** The user may be real, but is it *their* account? This check is forgotten more often than any other in APIs.

## Book vs today

- **Hash passwords with a slow algorithm.** The book uses SHA-256 and MD5 because bcrypt is "slower and prone to attacks". That is the wrong way round: slowness is the protection. FastAPI's docs now use **Argon2** through `pwdlib`.
- **JWT library:** the docs use **PyJWT** (`import jwt`) instead of `python-jose`.
- **The password flow is out.** The current OAuth2 security guide (RFC 9700) says it MUST NOT be used, and advises against the implicit flow. Use the **authorization code flow with PKCE**.
- **Never build the authorization code from the user's credentials**, as the book's example does. It must be random, short-lived and usable once.
- **Don't use the username as the token** (the book's first OAuth2 version does). Anyone who knows a name could log in.
- **Don't write your own login server.** In a company, you'll connect to Keycloak, Okta or something similar.

## Try it

Paste the example token from [jwt.io](https://jwt.io) and read its payload. Then change one character of the payload and watch the signature fail. Which claims would a bank API need to decide whether you may see account 7? Which of them must *not* come from the token?
