# Lab 06 — Sessions and logout

Log out, and learn why the token you just abandoned is
still a key.

## Goal

Prove that after logout, the old access token and the old
refresh token are both dead — and a fresh login still
works.

## The concept, in plain language

Logging out feels final, but a token does not know you
logged out. An access token is a signed statement that
expires in five minutes; nothing about logging out
changes the signature, the expiry, or the claims. Until
it expires, it is still a key — and anyone holding a copy
can use it.

So a real logout has to do three things, and this lab is
about the one that is easy to forget:

1. **Revoke the refresh token.** The refresh token is
   what keeps the login alive past five minutes. Keycloak
   revokes it when the session ends — and in this portal,
   the logout endpoint asks Keycloak to revoke it.
2. **End the session at the identity provider.** Keycloak
   tracks sessions; ending one kills every refresh token
   that session issued. That is the back-channel logout.
3. **Refuse the access token anyway.** Keycloak cannot
   revoke an individual access token — there is no such
   operation. So the API keeps its own revocation list:
   the `jti` of every access token handed back at logout
   goes on it, and `_require_auth` checks the list on
   every request.

Skip any one of those and the logout is theatre: the
refresh token buys a new access token, or the old access
token works until it expires on its own. The revocation
list is the only one of the three that lives in the API —
and it is the one this lab breaks.

The logout lives in `gatehouse/api.py`, in `logout`. The
revocation list lives in `gatehouse/tokens.py`, in
`RevocationList`.

## Break it

```bash
python labs/06-sessions-logout/break_it.py
```

The script changes one thing in `gatehouse/api.py`: the
logout stops revoking anything. It answers "logged out"
and does nothing.

Prove it on the live stack. Log in as Alice, keep the
tokens, and log out:

```bash
RESP=$(curl -s -X POST http://127.0.0.1:8080/realms/gatehouse/protocol/openid-connect/token \
  -d 'grant_type=password&client_id=gatehouse-web&username=alice&password=alice-demo')
TOKEN=$(echo "$RESP" | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
REFRESH=$(echo "$RESP" | python3 -c "import json,sys; print(json.load(sys.stdin)['refresh_token'])")
curl -s -X POST http://127.0.0.1:8000/auth/logout \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d "{\"refresh_token\": \"$REFRESH\"}"
```

Then use the old token:

```bash
curl -s http://127.0.0.1:8000/me -H "Authorization: Bearer $TOKEN"
```

It answers 200, with Alice's name, after she logged out.
And the refresh token still trades for a new access token
too. The logout changed nothing — the session is still
alive at Keycloak, and the API never wrote the token's id
on its list. A token copied before logout works until it
expires, and the refresh token works until the session
times out.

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
session — or it is not a logout.** Restart the API and
log out again: the old token answers 401, the old refresh
token is refused, and a fresh login works.

## Check your work

```bash
python labs/06-sessions-logout/verify.py
```

The checks run against the in-memory identity stand-in:
after logout the old access token is refused, the old
refresh token is refused, and a fresh login still works.
If you get stuck, `python labs/06-sessions-logout/fix_it.py`
applies the fix for you.

## What you learned

- An access token does not know you logged out — it is
  valid until it expires.
- A real logout revokes the refresh token, ends the
  session, and refuses the access token's id.
- Keycloak cannot revoke an individual access token, so
  the API keeps its own revocation list — and must check
  it on every request.
