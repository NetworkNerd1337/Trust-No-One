# Lab 01 — First login

Log in through the browser flow, and learn the one check
that keeps someone else from logging in as you.

## Goal

Complete a login through the authorization code flow, and
prove the portal refuses a callback it did not start.

## The concept, in plain language

Logging in through a browser has three steps, and the
redirects are the point:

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
the login — and you are now logged in as the attacker,
handing them everything you do next. That is a login CSRF
attack, and it works on any callback that does not check
the state.

Two facts that matter everywhere in this series:

- **A code is single-use.** Use it once and it is gone.
  A code used twice, or by the wrong client, is rejected.
- **The ID token says who you are; the access token says
  what you may do.** The portal reads your name from the
  ID token and your roles from the access token.

The callback lives in `gatehouse/api.py`, in `callback`.
The state check is the first thing it does.

## Break it

```bash
python labs/01-first-login/break_it.py
```

The script changes one thing in `gatehouse/api.py`: the
callback stops checking the state. Any callback is
accepted, whatever state it carries.

Prove it on the live stack. Get a login URL, open it in a
browser, and log in as Alice:

```bash
curl -s "http://127.0.0.1:8000/auth/login-url?redirect_uri=http://127.0.0.1:8000/auth/callback&state=real-state"
```

Open the URL it returns, log in, and Keycloak sends you
back to `/auth/callback?code=...&state=real-state` — the
portal swaps the code and shows you Alice's tokens. Now
do it again, but change the state in the URL to
`forged-state` before you open it. The callback still
succeeds: the portal never checked whether the login was
one it started. An attacker who can get you to click a
link can log you in as them.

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
matches a login this portal started.** Restart the API
and try the forged state again: the callback answers 400,
and the real state still works.

## Check your work

```bash
python labs/01-first-login/verify.py
```

The checks run against the in-memory identity stand-in: a
login URL names the realm and the client, a callback with
the right state returns tokens, a callback with a forged
state is refused, and a code used twice is rejected. If
you get stuck, `python labs/01-first-login/fix_it.py`
applies the fix for you.

## What you learned

- The authorization code flow: redirect out, log in,
  code back, tokens out.
- `state` is the callback's proof that the login is one
  the portal started — without it, login CSRF works.
- Codes are single-use, client-bound, and short-lived.
