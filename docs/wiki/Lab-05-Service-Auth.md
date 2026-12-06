# Lab 05 — Service-to-service auth

Let a machine log in as itself, and learn why a person's
token must never open a machine's door.

## The concept

People log in with a username and a password. Machines
log in with a client id and a client secret — the client
credentials grant — and the token they get has no human
behind it. Its subject is the client itself: `sub` and
`azp` are the same client id, and there is no username in
it at all.

`/internal/sync` is a machine-only endpoint: the directory
sync job calls it, and no person should. The portal checks
two things: is this a service token (`sub` equals `azp`),
and does it carry the `sync` scope. Scopes are the machine
version of Lab 03's roles: a scope says what this token
may do, and the token's scope is decided at login, not at
the endpoint.

## Break it

```bash
python labs/05-service-auth/break_it.py
```

The service check stops checking. Log in as Alice — an
ordinary employee, not even an admin — and call the sync
endpoint with her token: it answers 200, and the sync
runs. Any stolen user token is now a service token.

## Fix it

Open `gatehouse/api.py` and find `_require_service`. Put
the service check back:

```python
def _require_service(request: Request) -> dict:
    claims = _require_auth(request)
    if not tokens.is_service_token(claims):
        raise HTTPException(
            status_code=403,
            detail="a person's token cannot call a machine endpoint",
        )
    if not tokens.has_scope(claims, config.SYNC_SCOPE):
        raise HTTPException(
            status_code=403, detail="insufficient scope: sync required"
        )
    return claims
```

The rule: **a machine endpoint checks that the caller is
a machine, and that it carries the scope — not just that
it is logged in.** Get a service token with the client
credentials grant and try again: 200 — the machine gets
through, and only the machine.

## Check your work

```bash
python labs/05-service-auth/verify.py
```

Alice's token is refused, Bob's token is refused too, a
service token without the sync scope is refused, and a
service token with it gets through. If you get stuck,
`python labs/05-service-auth/fix_it.py` applies the fix
for you.

Next: [Lab 06 — Sessions and logout](Lab-06-Sessions-Logout)
