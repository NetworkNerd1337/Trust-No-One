# The Portal

How Gatehouse works, from the login click to the Vault
read.

## The request path

A request to Gatehouse goes through four layers:

```mermaid
flowchart LR
    classDef charcoal fill:#1A1A1A,stroke:#C9A86A,color:#F5F1E8
    classDef green fill:#1A1A1A,stroke:#4ADE80,color:#4ADE80
    classDef bronze fill:#1A1A1A,stroke:#C9A86A,color:#C9A86A
    classDef blue fill:#1A1A1A,stroke:#38BDF8,color:#38BDF8
    A[Browser or client]:::green --> B[Gatehouse API]:::blue
    B --> C[Keycloak]:::bronze
    B --> D[Vault]:::bronze
    class A,B,C,D charcoal
```

1. The **browser or client** sends a request with a
   bearer token.
2. The **Gatehouse API** (`gatehouse/api.py`) verifies the
   token, checks its own revocation list, then checks
   roles or scopes.
3. **Keycloak** issued the token and is the source of
   truth for who someone is — the API trusts it, and
   verifies it, on every request.
4. **Vault** holds the database password, which the API
   reads once at startup with its AppRole identity.

## The token flow

Logging in, in the order it happens:

1. `GET /auth/login-url` builds the authorization URL
   with a fresh `state`, and remembers the state.
2. The browser goes to Keycloak, the user logs in, and
   Keycloak sends the browser back to `POST
   /auth/callback` with a code and the same state.
3. The callback checks the state, swaps the code for
   tokens, and hands them back.
4. Every later request carries the access token in an
   `Authorization: Bearer` header. `_require_auth`
   verifies the signature, the issuer, the audience, and
   the expiry — and checks the revocation list.
5. `POST /auth/token` with `grant_type=refresh_token`
   trades a refresh token for a new access token, and
   invalidates the old refresh token.
6. `POST /auth/logout` revokes the refresh token, ends
   the session, and puts the access token's id on the
   revocation list.

## The two clients

| Client | Type | Grant | Token |
| --- | --- | --- | --- |
| `gatehouse-web` | public | authorization code, password, refresh | `sub` is the user, `azp` is the client |
| `gatehouse-service` | confidential | client credentials | `sub` and `azp` are the client, scope `sync` |

A service token has no human behind it — that is how the
API tells a machine from a person.

## The stand-ins

`gatehouse/identity.py` and `gatehouse/vault.py` each hold
two implementations of the same interface:

- `FakeIdP` and `FakeVault` — in-memory stand-ins, used by
  the verify scripts and the tests, so everything runs
  without Docker.
- `RealIdP` and `RealVault` — the real Keycloak and Vault,
  over HTTP, used when the environment variables in
  `run.sh` are set.

The API does not care which one it is talking to. That
is the point: the labs break the portal's checks, not the
identity provider.

Next: [The Topology](The-Topology)
