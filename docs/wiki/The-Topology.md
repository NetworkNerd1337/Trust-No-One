# The Topology

What runs where, and how the pieces talk to each other.

## The Compose stack

Four services, all on `127.0.0.1` only:

```mermaid
flowchart LR
    classDef charcoal fill:#1A1A1A,stroke:#C9A86A,color:#F5F1E8
    classDef green fill:#1A1A1A,stroke:#4ADE80,color:#4ADE80
    classDef bronze fill:#1A1A1A,stroke:#C9A86A,color:#C9A86A
    classDef blue fill:#1A1A1A,stroke:#38BDF8,color:#38BDF8
    A[api :8000]:::green --> B[keycloak :8080]:::blue
    A --> C[vault :8200]:::bronze
    D[vault-init]:::bronze --> C
    class A,B,C,D charcoal
```

| Service | Image | Port | Notes |
| --- | --- | --- | --- |
| `keycloak` | `quay.io/keycloak/keycloak:26.8.2` | 8080 | Slow to start — poll the readiness endpoint, never guess. Imports the realm from `keycloak/realm-export.json` on first start. |
| `vault` | `hashicorp/vault:2.2.2` | 8200 | Dev mode: already initialized and unsealed, forgets everything on restart. |
| `vault-init` | `hashicorp/vault:2.2.2` | — | Waits for Vault, writes the policy, enables AppRole, seeds the demo secrets, then exits. |
| `api` | built from `services/Dockerfile` | 8000 | Waits for Keycloak healthy and `vault-init` finished before starting. |

## The realm

The realm is `gatehouse`, imported from
`keycloak/realm-export.json`:

- **Users:** alice, bob, carol — all demo passwords, all
  in the `employee` role. Bob also has `gatehouse-admin`.
- **Clients:** `gatehouse-web` (public, browser flow) and
  `gatehouse-service` (confidential, client credentials,
  scope `sync`).
- **Token lifespan:** access tokens live 300 seconds —
  short on purpose, so expiry is observable.
- **Mappers:** the access token carries `realm_access`
  roles and `azp`; the ID token carries the username.

## The Vault layout

| Path | Contents | Who reads it |
| --- | --- | --- |
| `secret/data/gatehouse/db` | `password`, `host`, `port` | The API, via its AppRole token |
| `secret/data/gatehouse/api` | `key` | The API, via its AppRole token |

The policy `gatehouse-api` allows read only on
`secret/data/gatehouse/*`. The AppRole role id and secret
id are fixed demo values, set by the seed script so the
API can log in without a human.

## The data

The portal's directory is seeded from `data/seed.json`:
six employees and three announcements. It is read at
startup and held in memory — this is a lab, not a
database.

Next: [Troubleshooting](Troubleshooting)
