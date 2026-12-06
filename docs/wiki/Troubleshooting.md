# Troubleshooting

What to do when the stack, the login, or a verify script
misbehaves.

## Keycloak will not come up

Keycloak is slow — a minute or more on a cold start.
Poll, do not guess:

```bash
curl -fsS http://127.0.0.1:8080/health/ready
```

If it is still not ready after five minutes, check the
logs and the RAM: Keycloak plus Vault want about 2 GB
free. `docker compose ps` shows which service is
unhealthy; `docker compose logs keycloak` shows why.

## The API container keeps restarting

The API waits for Keycloak to be healthy and for
`vault-init` to finish before it starts. If either is
stuck, the API waits with them. Check
`docker compose logs api` — a startup failure there is
usually Vault: the API raises if Vault has no database
secret at `secret/data/gatehouse/db`.

## The login returns `invalid_client`

The client id in the token request must match the realm
import: `gatehouse-web` for the browser flow,
`gatehouse-service` for client credentials. A 401 from
the token endpoint with `invalid_client` almost always
means the wrong client id, or the wrong secret for the
confidential client.

## The login returns `invalid_grant`

The code was already used, or the state does not match a
login the portal started. Codes are single-use, and Lab
01 explains why the state matters.

## `/me` returns 401 after a fresh login

Check the token has not expired — access tokens live 300
seconds. Check the issuer: the API expects
`http://127.0.0.1:8080/realms/gatehouse` when it runs in
Docker, and `http://keycloak:8080/realms/gatehouse` when
it runs in Compose. A token from the wrong issuer is
refused.

## The API still shows the old database password

The API reads the password from Vault once, at startup.
Rotate the secret, then restart the API:
`docker compose restart api`. Lab 04 is about exactly
this.

## Vault is empty after a restart

Vault runs in dev mode: it forgets everything on restart.
The seed script re-creates the demo secrets on every
start — check `docker compose logs vault-init`.

## A verify script fails on clean code

Run it from the repo root, with the virtualenv Python:
`.venv/bin/python labs/01-first-login/verify.py`. The
verify scripts run against the in-memory stand-ins, so
they do not need Docker — but they do need the installed
dependencies.

## I broke something I cannot fix

Run the lab's `fix_it.py`, or reset the whole portal:
`python labs/reset-all.py`. To wipe the live stack
completely: `docker compose down` — Keycloak's data and
Vault's memory are gone, and the next start is fresh
from the realm import and the seed script.

Next: [FAQ](FAQ)
