# Lab 00 — Setup

Get the stack running and prove a login works and a token
flows.

## The stack

Four services, all on `127.0.0.1` only:

| Service | Image | Port | Does |
| --- | --- | --- | --- |
| `keycloak` | `quay.io/keycloak/keycloak:26.8.2` | 8080 | The identity provider |
| `vault` | `hashicorp/vault:2.2.2` | 8200 | The secrets store |
| `vault-init` | `hashicorp/vault:2.2.2` | — | Seeds Vault, then exits |
| `api` | built from `services/Dockerfile` | 8000 | The Gatehouse portal API |

Keycloak is slow to start — a minute or more — so its
healthcheck polls the readiness endpoint with a long start
period, and the API waits for Keycloak before it starts.
Vault runs in dev mode: it starts fast, is already
initialized and unsealed, and forgets everything on
restart. Dev mode is for learning only — the seed script
re-creates the demo secrets on every start.

**The honest limit:** Keycloak plus Vault want about 2 GB
of free RAM on the laptop. This is the heaviest stack of
the series. If the laptop cannot spare it, the verify
scripts and the tests still run — they use the in-memory
stand-ins, no Docker needed.

## The demo accounts

All demo-only, the same values the realm import seeds:

| User | Password | Roles |
| --- | --- | --- |
| `alice` | `alice-demo` | employee |
| `bob` | `bob-demo` | employee, gatehouse-admin |
| `carol` | `carol-demo` | employee |

The Keycloak bootstrap admin is `admin` / `admin-demo`.
The service client is `gatehouse-service`, secret
`service-demo-secret`. The Vault root token is
`root-demo-token`. None of these protect anything real —
they are the lab's throwaway credentials, and Lab 04 is
about exactly that distinction.

## Do it

Create the virtualenv and install the dependencies (the
verify scripts and the tests need them too):

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Start the stack:

```bash
docker compose up -d
```

Wait for Keycloak (poll, do not guess — it takes a minute
or more):

```bash
for _ in $(seq 1 60); do
  if curl -fsS --max-time 3 http://127.0.0.1:8080/health/ready >/dev/null 2>&1; then
    echo "keycloak is up"
    break
  fi
  sleep 5
done
```

Wait for Vault:

```bash
for _ in $(seq 1 30); do
  if curl -fsS --max-time 3 http://127.0.0.1:8200/v1/sys/health >/dev/null 2>&1; then
    echo "vault is up"
    break
  fi
  sleep 2
done
```

Then log in as Alice and prove a token flows. The password
grant is a lab shortcut — the browser flow is Lab 01 — but
it shows the moving parts:

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8080/realms/gatehouse/protocol/openid-connect/token \
  -d 'grant_type=password&client_id=gatehouse-web&username=alice&password=alice-demo' \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
curl -s http://127.0.0.1:8000/me -H "Authorization: Bearer $TOKEN"
```

You should see Alice's name, her employee role, and an
expiry five minutes out. Open the Keycloak admin console
at <http://127.0.0.1:8080/admin> (admin / admin-demo) and
the Vault UI at <http://127.0.0.1:8200/ui> (root token
`root-demo-token`) — both are worth a look before the labs
start breaking things.

## No Docker? No problem — mostly

The API also runs on its own, outside Docker:

```bash
./run.sh
```

With no `GATEHOUSE_IDP` / `GATEHOUSE_VAULT` set it runs on
the in-memory stand-ins, so the endpoints work and the
verify scripts and tests run. The live Keycloak, the live
Vault, and the inspection in the later labs need the real
stack — that is Lab 00's one Docker-only part.

## Check your work

```bash
python labs/00-setup/verify.py
```

This lab has no break-it script — there is nothing to
break yet.
