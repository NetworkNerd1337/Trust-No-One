# Trust No One

![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![Keycloak](https://img.shields.io/badge/Keycloak-26.8-blue)
![Vault](https://img.shields.io/badge/Vault-2.2-yellow)
![License](https://img.shields.io/badge/License-Apache--2.0-blue)

Identity, auth, and secrets, learned by breaking them.
One small portal, eight labs, one real thing broken and
fixed in each.

The reference app is **Gatehouse**: a small internal staff
portal. Employees log in through Keycloak, the API checks
roles and scopes, and the app's secrets live in Vault.
Docker Compose, pure Python, runs on any laptop with
about 2 GB of free RAM. This is the heaviest stack of
the series, and Lab 00 says so plainly. Each lab breaks
one thing about how identity works (the login, the
expiry, the role, the secret, the service account, the
logout) and you fix it, then prove it with a script.

**Every credential in this repo is a demo credential.**
The Keycloak passwords, the service client secret, and
the Vault root token are throwaway values for a lab on a
laptop. They protect nothing real, and Lab 04 is about
exactly that distinction.

## Quick start

```bash
git clone https://github.com/NetworkNerd1337/Trust-No-One.git
cd Trust-No-One
docker compose up -d
```

Wait for Keycloak (poll, do not guess; it takes a minute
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

Then log in as Alice and prove a token flows:

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8080/realms/gatehouse/protocol/openid-connect/token \
  -d 'grant_type=password&client_id=gatehouse-web&username=alice&password=alice-demo' \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
curl -s http://127.0.0.1:8000/me -H "Authorization: Bearer $TOKEN"
```

Lab 00 walks through all of this in detail.

For the verify scripts and the tests:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## The labs

| Lab | Title | What breaks |
| --- | --- | --- |
| 00-setup | Setup | Nothing (get the stack running) |
| 01-first-login | First login | The callback stops checking the state, so any login is accepted |
| 02-tokens-expiry | Tokens and expiry | The expiry is never verified, so dead tokens still work |
| 03-roles-scopes | Roles and scopes | The admin check stops checking the role, so anyone is an admin |
| 04-secrets-vault | Secrets in Vault | The password is hardcoded, so rotating it in Vault changes nothing |
| 05-service-auth | Service-to-service auth | The service check stops checking, so any user can call a machine endpoint |
| 06-sessions-logout | Sessions and logout | Logout revokes nothing, so the old tokens keep working |
| capstone | The breach | All five bugs at once, on the morning of the access review |

## How a lab works

```mermaid
flowchart LR
    classDef charcoal fill:#1A1A1A,stroke:#C9A86A,color:#F5F1E8
    classDef green fill:#1A1A1A,stroke:#4ADE80,color:#4ADE80
    classDef bronze fill:#1A1A1A,stroke:#C9A86A,color:#C9A86A
    classDef blue fill:#1A1A1A,stroke:#38BDF8,color:#38BDF8
    A[Break it]:::green --> B[See it fail]:::blue
    B --> C[Fix it]:::bronze
    C --> D[Prove it]:::green
    D -->|verify.py green| A
    class A,B,C,D charcoal
```

1. **Break it**: run the lab's `break_it.py`. It changes one
   small piece of the portal, the way a real mistake would.
2. **See it fail**: log in, call the endpoint, watch the
   wrong behaviour with your own eyes. Every lab README
   shows the exact commands.
3. **Fix it**: edit the code, following the fix-it steps.
4. **Prove it**: run the lab's `verify.py`. All checks green
   means the lab is done. The verify scripts run against
   small in-memory stand-ins for Keycloak and Vault
   (`gatehouse/identity.py`, `gatehouse/vault.py`), so they
   work without Docker.

Stuck? A lab's `fix_it.py` applies the fix for you, try it by
hand first. To undo every lab's break at once:
`python labs/reset-all.py`.

## Answers

**Spoiler warning.** Every lab folder has a `fix_it.py` that applies the finished fix for that lab, and `capstone/fix_it.py` fixes every fault in the capstone. They live on the `main` branch, not a separate one, and the repo's CI runs them.

Opening one gives away that lab's answer, and running one skips the exercise. `break_it.py` only sets up the fault, so it is safe to run. Each lab's README walks through its own steps, so reading ahead in a lab can give those away too.

Try each lab on your own first. Using these when you are truly stuck is fine.

## The series

This is one of six labs in the Application Platform Series. Same formula every time: one thing, built up lab by lab, on your laptop, for $0. Pick any of them, start at Lab 00, and go in order inside that repo. You don't need to have done the others first.

- [404 Not Found](https://github.com/NetworkNerd1337/404-Not-Found): APIs and backends with FastAPI (versioning, pagination, rate limits)
- [Lost in Transit](https://github.com/NetworkNerd1337/Lost-in-Transit): message queues with RabbitMQ (dead letters, retries, durability)
- [Cache Money](https://github.com/NetworkNerd1337/Cache-Money): caching with Redis (TTLs, stampedes, stale reads)
- **Trust No One** (this repo): identity, auth and secrets with Keycloak and Vault
- [Hack Yourself](https://github.com/NetworkNerd1337/Hack-Yourself): web app security, attacking and then patching a vulnerable shop
- [Run It Again](https://github.com/NetworkNerd1337/Run-It-Again): configuration management with Ansible (idempotency, drift, roles)

More series live on the [Learning Labs](https://ryanthomashuff.com/learning-labs/) page.

## The portal at a glance

| Thing | Value | Notes |
| --- | --- | --- |
| Realm | `gatehouse` | Imported from `keycloak/realm-export.json` |
| Users | `alice`, `bob`, `carol` | Passwords `alice-demo`, `bob-demo`, `carol-demo` |
| Admin role | `gatehouse-admin` | Bob has it; Alice and Carol do not |
| Web client | `gatehouse-web` | Public, browser flow |
| Service client | `gatehouse-service` | Confidential, client credentials, scope `sync` |
| Access token lifespan | 300s | Short on purpose, expiry is observable |
| Vault secret | `secret/data/gatehouse/db` | The database password the API reads |
| Vault identity | AppRole `gatehouse-api-role` | Read-only on `secret/data/gatehouse/*` |

The identity provider is the source of truth for who
someone is; the token is the proof, and it expires. The
API verifies the proof on every request and checks its
own revocation list on top, because Keycloak cannot
revoke an individual access token. The secrets live in
Vault, behind a policy, and the app reads them with its
own identity.

## FAQ

**Do I need Docker?**
Yes, for the live stack: Keycloak and Vault run in
containers. The verify scripts and the tests do not need
it. They run against the in-memory stand-ins.

**Do I need to know Keycloak or Vault already?**
No. Lab 00 assumes nothing, and each lab explains the concept
in plain language before it breaks anything. Some Python helps.

**How long does a lab take?**
About 30 to 45 minutes each. The capstone takes a bit longer; it
is five bugs at once.

**How much RAM do I need?**
About 2 GB free, for Keycloak plus Vault. If the laptop
cannot spare it, the verify scripts and tests still run
without Docker.

**What if I break something I cannot fix?**
Run the lab's `fix_it.py`, or `python labs/reset-all.py` to
restore the whole portal. `docker compose down` wipes
Keycloak's data and Vault's memory and starts fresh from
the realm import and the seed script.

**Where do I start?**
Lab 00, then the labs. The capstone pulls the other labs
together.

## License

Apache-2.0. See [LICENSE](LICENSE).
