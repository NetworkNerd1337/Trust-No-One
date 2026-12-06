# Lab 03 — Roles and scopes

Give Alice an admin page she must not have, and learn
the difference between who you are and what you may do.

## The concept

Being logged in and being allowed are two different
things. Authentication is who you are: Alice proved it
with her password. Authorization is what you may do: the
admin pages are for the `gatehouse-admin` role, and Alice
does not have it. Bob does.

Keycloak carries the roles inside the access token, in
`realm_access.roles`. The portal reads them on every
request to an admin page — it does not ask Keycloak again,
and it does not trust a role the token does not carry.

Roles and scopes answer different questions: a role says
what you are (`gatehouse-admin`, `employee`); a scope says
what this token may do (`openid`, `sync`). Confusing them
is the classic mistake. Lab 05 is the scope version of
this lab.

## Break it

```bash
python labs/03-roles-scopes/break_it.py
```

The admin check stops checking the role. Log in as Alice
and ask for the admin dashboard: it answers 200 — and
`/admin/secrets` answers too, with the database password.
In Keycloak's admin console, Alice still has only the
employee role. The identity provider was never the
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
the role on every privileged route, every time.**

## Check your work

```bash
python labs/03-roles-scopes/verify.py
```

Alice is refused the admin pages, Bob gets in, and no
token at all is refused. If you get stuck,
`python labs/03-roles-scopes/fix_it.py` applies the fix
for you.

Next: [Lab 04 — Secrets in Vault](Lab-04-Secrets-Vault)
