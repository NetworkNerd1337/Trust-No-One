# Lab 05 — Service-to-service auth

Let a machine log in as itself, and learn why a person's
token must never open a machine's door.

## Goal

Prove the machine-only endpoint refuses a person's token
— even an admin's — and accepts a service token with the
right scope.

## The concept, in plain language

People log in with a username and a password. Machines
log in with a client id and a client secret — the client
credentials grant — and the token they get has no human
behind it. Its subject is the client itself: `sub` and
`azp` are the same client id, and there is no username in
it at all.

That difference is the whole check. `/internal/sync` is a
machine-only endpoint: the directory sync job calls it,
and no person should. The portal checks two things:

1. **Is this a service token?** `sub` equals `azp` — the
   token was issued to a client for itself, not to a
   person through a client.
2. **Does it carry the scope?** The `sync` scope, and
   only that scope, is what the sync job asked for. A
   service token with any other scope is refused too.

Scopes are the machine version of Lab 03's roles: a
scope says what this token may do, and the token's scope
is decided at login, not at the endpoint. A service
account with the wrong scope is a person with the wrong
role — the same mistake, one lab over.

The service check lives in `gatehouse/api.py`, in
`_require_service`. The sync endpoint is the only route
that uses it.

## Break it

```bash
python labs/05-service-auth/break_it.py
```

The script changes one thing in `gatehouse/api.py`: the
service check stops checking. Any logged-in user can call
a machine endpoint.

Prove it on the live stack. Log in as Alice — an ordinary
employee, not even an admin — and call the sync endpoint
with her token:

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8080/realms/gatehouse/protocol/openid-connect/token \
  -d 'grant_type=password&client_id=gatehouse-web&username=alice&password=alice-demo' \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
curl -s -X POST http://127.0.0.1:8000/internal/sync -H "Authorization: Bearer $TOKEN"
```

It answers 200, and the sync runs. Alice's token was
issued for the web portal, for the `openid` scope — and
the portal let it through a door that was built for a
machine with the `sync` scope. Any stolen user token is
now a service token, and the sync job's authority is
whoever happens to be logged in.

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
it is logged in.** Restart the API and try as Alice
again: 403. Get a service token and try:

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8080/realms/gatehouse/protocol/openid-connect/token \
  -d 'grant_type=client_credentials&client_id=gatehouse-service&client_secret=service-demo-secret&scope=sync' \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
curl -s -X POST http://127.0.0.1:8000/internal/sync -H "Authorization: Bearer $TOKEN"
```

200 — the machine gets through, and only the machine.

## Check your work

```bash
python labs/05-service-auth/verify.py
```

The checks run against the in-memory identity stand-in:
Alice's token is refused, Bob's token is refused too, a
service token without the sync scope is refused, and a
service token with it gets through. If you get stuck,
`python labs/05-service-auth/fix_it.py` applies the fix
for you.

## What you learned

- Machines log in with client credentials; their tokens
  have no user behind them — `sub` is the client itself.
- A machine endpoint checks both: is the caller a
  machine, and does it carry the scope.
- A stolen user token is only as dangerous as the doors
  that accept it. This lab closes one of them.
