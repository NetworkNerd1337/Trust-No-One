# Verification

How this repo was verified before it was published, and
what was *not* verified.

## What was verified locally

Run in the build environment, before the first push:

- **Tests:** `python -m pytest tests/ -q` — all tests
  pass. The suite covers the fake identity provider and
  the fake vault, the token helpers, the API endpoints,
  every lab's break/fix drill, the capstone drill, and
  the docs checks (19 wiki pages, closed Next chain,
  README lab table, no attribution to any AI assistant, no ordinals or
  fixed series counts).
- **Lab drills:** every lab's `break_it.py` makes its
  `verify.py` fail, and `fix_it.py` makes it pass again.
  The capstone drill fails 7 checks on the broken code
  and passes after the fix. `labs/reset-all.py` restores
  the portal after several labs are broken at once.
- **Smoke test:** the stand-in flow end to end — Alice
  logs in, `/me` answers, the directory lists 6
  employees, Alice gets 403 on `/admin`, Bob gets 200,
  `/admin/secrets` reads the password from Vault, the
  service token reaches `/internal/sync` and Alice's
  token does not, a forged state is refused, an expired
  token is refused, and after logout the old tokens stop
  working.
- **YAML:** every workflow file parses. The Compose file
  parses, and the realm export is valid JSON.
- **Pinned versions:** every pinned version was checked
  to exist before it was written in — Keycloak 26.8.2,
  Vault 2.2.2, and the Python packages in
  `requirements.txt`.

## Pinned versions

| Dependency | Version | Verified |
| --- | --- | --- |
| Keycloak | `quay.io/keycloak/keycloak:26.8.2` | Image tag exists; released 2026-11-05 |
| Vault | `hashicorp/vault:2.2.2` | Image tag exists; released 2026-11-12 |
| Python | 3.12+ | — |
| fastapi | 0.165.2 | PyPI |
| uvicorn | 0.55.0 | PyPI |
| httpx | 0.29.0 | PyPI |
| requests | 2.34.2 | PyPI |
| python-multipart | 0.0.34 | PyPI |
| PyJWT | 2.15.1 | PyPI |
| cryptography | 51.0.1 | PyPI |
| hvac | 2.4.0 | PyPI |
| pytest | 9.2.0 | PyPI |
| PyYAML | 6.0.4 | PyPI |

## What was NOT verified

- **No live Keycloak or Vault run was done.** There is no
  Docker daemon in the build environment, so the Compose
  stack was never started. The Compose file, the realm
  export, the Vault seed script, and the Dockerfile were
  checked for syntax and consistency, not run. The first
  live run should be Lab 00 on a machine with Docker.
- **No live browser login was done.** The OIDC code flow
  was exercised against the in-memory stand-in only.
- **Example outputs in the lab READMEs are examples.**
  They show what a learner should see; the exact text a
  real Keycloak returns may differ slightly.

## Demo credentials

Every credential in this repo is a demo credential,
labelled as such in the README and in the lab READMEs:

- Keycloak bootstrap admin `admin` / `admin-demo`
- Users `alice` / `alice-demo`, `bob` / `bob-demo`,
  `carol` / `carol-demo`
- Service client `gatehouse-service` /
  `service-demo-secret`
- Vault root token `root-demo-token`
- AppRole `gatehouse-api-role` /
  `gatehouse-api-secret-demo`
- Database password `db-demo-password`

None of these protect anything real. They exist so a
learner can run the labs on a laptop.
