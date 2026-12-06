# Lab 04 — Secrets in Vault

Find the password sitting in the code, move it to Vault,
and learn why deleting it from the code is not enough.

## The concept

A secret in the code is not a secret. It is in every
checkout, every copy of the repo, every backup, every
contractor's laptop — and in the git history, where it
stays forever. Deleting the line does not delete it from
history: `git log -p` shows it to anyone who looks. The
only fix for a leaked secret is to rotate it — make the
old value worthless — and then stop putting secrets in
code.

Vault is the other side of that deal. The secret lives in
one place, behind a policy, and the app asks for it at
startup with its own identity — an AppRole role id plus a
secret id, a machine's username and password. The token
Vault hands back is bound to a policy: read-only on the
gatehouse secrets, nothing else.

A secret's value is not the secret — the access to it is.
And rotation is the fix for a leak, not deletion.

## Break it

```bash
python labs/04-secrets-vault/break_it.py
```

The app stops reading the password from Vault and uses a
hardcoded one instead. Rotate the password in Vault, restart
the API, and ask the portal what password it is using:

```bash
export VAULT_TOKEN=root-demo-token
vault kv put secret/gatehouse/db password="db-rotated-password" host="gatehouse-db" port="5432"
docker compose restart api
```

It still answers the old password — the one in the code.
Vault has the new one, and the portal never asked.

## Fix it

Open `gatehouse/api.py` and find `create_app`. Put the
Vault read back:

```python
db_secret = vault_client.read_secret(
    config.VAULT_DB_SECRET_PATH, token=vault_token
)
if db_secret is None:
    raise RuntimeError(
        f"Vault has no secret at {config.VAULT_DB_SECRET_PATH}"
    )
app.state.db_password = db_secret["password"]
```

The rule: **a secret lives in exactly one place, and the
code is never that place.**

## Check your work

```bash
python labs/04-secrets-vault/verify.py
```

The secret is rotated before the app starts, the portal
shows the rotated value, and the code contains no
hardcoded database password. If you get stuck,
`python labs/04-secrets-vault/fix_it.py` applies the fix
for you.

Next: [Lab 05 — Service-to-service auth](Lab-05-Service-Auth)
