# Lab 06 — Sessions and logout

Log out, and learn why the token you just abandoned is
still a key.

## The concept

Logging out feels final, but a token does not know you
logged out. An access token is a signed statement that
expires in five minutes; nothing about logging out
changes the signature, the expiry, or the claims. Until
it expires, it is still a key.

So a real logout has to do three things:

1. **Revoke the refresh token.** The refresh token is
   what keeps the login alive past five minutes.
2. **End the session at the identity provider.** Keycloak
   tracks sessions; ending one kills every refresh token
   that session issued. That is the back-channel logout.
3. **Refuse the access token anyway.** Keycloak cannot
   revoke an individual access token — there is no such
   operation. So the API keeps its own revocation list:
   the `jti` of every access token handed back at logout
   goes on it, and `_require_auth` checks the list on
   every request.

Skip any one of those and the logout is theatre.

## Break it

```bash
python labs/06-sessions-logout/break_it.py
```

The logout stops revoking anything. Log in as Alice,
keep the tokens, and log out — then use the old token:
it answers 200, with Alice's name, after she logged out.
And the refresh token still trades for a new access token
too.

## Fix it

Open `gatehouse/api.py` and find `logout`. Put the
revocation back:

```python
if body.refresh_token:
    try:
        idp_client.revoke_token(body.refresh_token)
    except (tokens.TokenError, IdentityError):
        pass
if access_claims is not None:
    app.state.denylist.revoke(access_claims["jti"])
if username is not None:
    idp_client.end_session(username)
```

The rule: **logout revokes everything the login issued
— the refresh token, the access token's id, and the
session — or it is not a logout.**

## Check your work

```bash
python labs/06-sessions-logout/verify.py
```

After logout the old access token is refused, the old
refresh token is refused, and a fresh login still works.
If you get stuck,
`python labs/06-sessions-logout/fix_it.py` applies the
fix for you.

Next: [Capstone — The breach](Capstone-The-Breach)
