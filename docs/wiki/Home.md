# Trust No One

Identity, auth, and secrets, learned by breaking them.
One small portal, eight labs, one real thing broken and
fixed in each.

The reference app is **Gatehouse**: a small internal staff
portal. Employees log in through Keycloak, the API checks
roles and scopes, and the app's secrets live in Vault.
Docker Compose, pure Python, runs on any laptop with
about 2 GB of free RAM.

**Every credential in this repo is a demo credential.**
The Keycloak passwords, the service client secret, and the
Vault root token are throwaway values for a lab on a
laptop. They protect nothing real, and Lab 04 is about
exactly that distinction.

## Quick start

```bash
git clone https://github.com/NetworkNerd1337/Trust-No-One.git
cd Trust-No-One
docker compose up -d
```

Wait for Keycloak (poll, do not guess; it takes a minute
or more), then log in as Alice and prove a token flows:

```bash
for _ in $(seq 1 60); do
  if curl -fsS --max-time 3 http://127.0.0.1:8080/health/ready >/dev/null 2>&1; then
    echo "keycloak is up"
    break
  fi
  sleep 5
done
TOKEN=$(curl -s -X POST http://127.0.0.1:8080/realms/gatehouse/protocol/openid-connect/token \
  -d 'grant_type=password&client_id=gatehouse-web&username=alice&password=alice-demo' \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
curl -s http://127.0.0.1:8000/me -H "Authorization: Bearer $TOKEN"
```

Lab 00 walks through all of this in detail.

## The labs

| Lab | Title | What breaks |
| --- | --- | --- |
| 00 | [Setup](Lab-00-Setup) | Nothing (get the stack running) |
| 01 | [First login](Lab-01-First-Login) | The callback stops checking the state, so any login is accepted |
| 02 | [Tokens and expiry](Lab-02-Tokens-Expiry) | The expiry is never verified, so dead tokens still work |
| 03 | [Roles and scopes](Lab-03-Roles-Scopes) | The admin check stops checking the role, so anyone is an admin |
| 04 | [Secrets in Vault](Lab-04-Secrets-Vault) | The password is hardcoded, so rotating it in Vault changes nothing |
| 05 | [Service-to-service auth](Lab-05-Service-Auth) | The service check stops checking, so any user can call a machine endpoint |
| 06 | [Sessions and logout](Lab-06-Sessions-Logout) | Logout revokes nothing, so the old tokens keep working |
| Capstone | [The breach](Capstone-The-Breach) | All five bugs at once, on the morning of the access review |

## How a lab works

1. **Break it**: run the lab's `break_it.py`.
2. **See it fail**: log in, call the endpoint, watch the
   wrong behaviour with your own eyes.
3. **Fix it**: edit the code, following the fix-it steps.
4. **Prove it**: run the lab's `verify.py`. All checks green
   means the lab is done. The verify scripts run against
   small in-memory stand-ins for Keycloak and Vault, so they
   work without Docker.

Stuck? A lab's `fix_it.py` applies the fix for you. To undo
every lab's break at once: `python labs/reset-all.py`.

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

Next: [Lab 00: Setup](Lab-00-Setup)
