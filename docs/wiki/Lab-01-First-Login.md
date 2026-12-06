# Lab 01 — First login

Log in through the browser flow, and learn the one check
that keeps someone else from logging in as you.

## The concept

Logging in through a browser has three steps:

1. **The portal sends you to Keycloak.** `GET
   /auth/login-url` builds an authorization URL — the
   client id, the redirect back to the portal, the scopes —
   and one extra value: `state`, a random string the portal
   remembers.
2. **You log in at Keycloak.** Keycloak checks your
   password and sends your browser back to the portal with
   a `code` — and the same `state` it was given.
3. **The portal swaps the code for tokens.** `POST
   /auth/callback` hands the code to Keycloak's token
   endpoint and gets an access token, an ID token, and a
   refresh token back.

The `state` is the whole security of step 3. Without it,
an attacker can start a login of their own, get a code for
*their* account, and trick *your* browser into finishing
the login — and you are now logged in as the attacker.
That is a login CSRF attack, and it works on any callback
that does not check the state.

A code is single-use: use it once and it is gone. The ID
token says who you are; the access token says what you
may do.

## Break it

```bash
python labs/01-first-login/break_it.py
```

The callback stops checking the state. Get a login URL,
open it, log in as Alice — then do it again, but change
the state in the URL to `forged-state` before you open it.
The callback still succeeds: the portal never checked
whether the login was one it started.

## Fix it

Open `gatehouse/api.py` and find `callback`. Put the
state check back at the top:

```python
if body.state not in request.app.state.login_states:
    return _envelope(
        400,
        "invalid_state",
        "The state does not match a login this portal started",
    )
request.app.state.login_states.discard(body.state)
```

The rule: **a callback is only trusted when its state
matches a login this portal started.**

## Check your work

```bash
python labs/01-first-login/verify.py
```

A callback with the issued state returns tokens, a
callback with a forged state is refused, and a code used
twice is rejected. If you get stuck,
`python labs/01-first-login/fix_it.py` applies the fix
for you.

Next: [Lab 02 — Tokens and expiry](Lab-02-Tokens-Expiry)
