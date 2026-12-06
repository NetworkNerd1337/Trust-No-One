# Lab 04 — Secrets in Vault

Find the password sitting in the code, move it to Vault,
and learn why deleting it from the code is not enough.

## Goal

Prove the portal reads its database password from Vault
— and prove no copy of it is left in the code.

## The concept, in plain language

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
gatehouse secrets, nothing else. The app never sees the
root token, and the root token never leaves the seed
script.

Two facts that matter everywhere in this series:

- **A secret's value is not the secret — the access to
  it is.** Vault does not make a password stronger; it
  makes it reachable by one identity, through one policy,
  with an expiry.
- **Rotation is the fix for a leak, not deletion.**
  Deleting the line removes the copy; rotating the value
  removes the damage.

The password read lives in `gatehouse/api.py`, in
`create_app`. The Vault login lives in
`gatehouse/vault.py`, in `RealVault`.

## Break it

```bash
python labs/04-secrets-vault/break_it.py
```

The script changes one thing in `gatehouse/api.py`: the
app stops reading the password from Vault and uses a
hardcoded one instead.

Prove it on the live stack. Rotate the password in Vault
— the way you would after a leak:

```bash
export VAULT_TOKEN=root-demo-token
vault kv put secret/gatehouse/db password="db-rotated-password" host="gatehouse-db" port="5432"
docker compose restart api
```

Then ask the portal, as Bob, what password it is using:

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8080/realms/gatehouse/protocol/openid-connect/token \
  -d 'grant_type=password&client_id=gatehouse-web&username=bob&password=bob-demo' \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
curl -s http://127.0.0.1:8000/admin/secrets -H "Authorization: Bearer $TOKEN"
```

It still answers the old password — the one in the code.
Vault has the new one, and the portal never asked. The
rotation changed nothing, because the app does not read
from Vault at all. That is what "the secret is in the
code" costs you: rotation stops working.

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
code is never that place.** Restart the API and ask again:
`/admin/secrets` shows the rotated password, and a grep
for the old password in the code finds nothing.

## Check your work

```bash
python labs/04-secrets-vault/verify.py
```

The checks run against the in-memory Vault stand-in: the
secret is rotated before the app starts, the portal shows
the rotated value, and the code contains no hardcoded
database password. If you get stuck,
`python labs/04-secrets-vault/fix_it.py` applies the fix
for you.

## What you learned

- A secret in code is in every checkout and in git
  history forever — deletion does not undo a leak.
- Rotation is the fix for a leak; Vault is the place the
  new value lives.
- An app reads secrets with its own identity (AppRole),
  bound to a policy that allows exactly what it needs.
