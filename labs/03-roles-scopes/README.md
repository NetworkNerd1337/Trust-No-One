# Lab 03 — Roles and scopes

Give Alice an admin page she must not have, and learn
the difference between who you are and what you may do.

## Goal

Prove the admin pages refuse a logged-in user who is not
an admin — and prove an admin still gets in.

## The concept, in plain language

Being logged in and being allowed are two different
things. Authentication is who you are: Alice proved it
with her password. Authorization is what you may do: the
admin pages are for the `gatehouse-admin` role, and Alice
does not have it. Bob does.

Keycloak carries the roles inside the access token, in
`realm_access.roles`. The portal reads them on every
request to an admin page — it does not ask Keycloak again,
and it does not trust a role the token does not carry.

Roles and scopes answer different questions:

- **A role says what you are.** `gatehouse-admin`,
  `employee`. Roles change rarely, and they are about the
  person (or the service).
- **A scope says what this token may do.** `openid`,
  `sync`. Scopes change per login — the same person gets
  different scopes from different clients — and they are
  about the token.

Confusing them is the classic mistake: checking "is this
token valid" when the question was "may this token do
this", or checking a scope when the question was a role.
Lab 05 is the scope version of this lab.

The admin check lives in `gatehouse/api.py`, in
`_require_admin`. Every admin route uses it.

## Break it

```bash
python labs/03-roles-scopes/break_it.py
```

The script changes one thing in `gatehouse/api.py`: the
admin check stops checking the role. Any logged-in user
is treated as an admin.

Prove it on the live stack. Log in as Alice and ask for
the admin dashboard:

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8080/realms/gatehouse/protocol/openid-connect/token \
  -d 'grant_type=password&client_id=gatehouse-web&username=alice&password=alice-demo' \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
curl -s http://127.0.0.1:8000/admin -H "Authorization: Bearer $TOKEN"
```

It answers 200, with the admin dashboard — and
`/admin/secrets` answers too, with the database password.
Alice never had the admin role; the portal just stopped
asking. In Keycloak's admin console, Alice still has only
the employee role — the identity provider was never the
problem. The API was.

## Fix it

Open `gatehouse/api.py` and find `_require_admin`. Put
the role check back:

```python
def _require_admin(request: Request) -> dict:
    claims = _require_auth(request)
    if not tokens.has_role(claims, config.ADMIN_ROLE):
        raise HTTPException(
            status_code=403,
            detail="insufficient role: gatehouse-admin required",
        )
    return claims
```

The rule: **authentication is not authorization — check
the role on every privileged route, every time.** Restart
the API and ask as Alice again: 403. Log in as Bob and
ask: 200. The same token, the same endpoint — the role is
the difference.

## Check your work

```bash
python labs/03-roles-scopes/verify.py
```

The checks run against the in-memory identity stand-in:
Alice is refused the admin pages, Bob gets in, and no
token at all is refused. If you get stuck,
`python labs/03-roles-scopes/fix_it.py` applies the fix
for you.

## What you learned

- A valid token proves identity, not permission.
- Roles live in the token; the API reads them on every
  privileged request.
- Roles are about the person; scopes are about the token.
  Lab 05 is the scope version of this.
