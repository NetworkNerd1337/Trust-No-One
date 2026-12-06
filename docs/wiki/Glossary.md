# Glossary

**Access token** — A short-lived token that says what the
bearer may do. The API verifies it on every request.
Lives 300 seconds in this stack.

**AppRole** — Vault's machine identity: a role id plus a
secret id, a machine's username and password. The API
logs in to Vault with one.

**Audience (`aud`)** — Who a token is intended for. A
token meant for one client should not be accepted by
another.

**Authorization code** — A single-use code Keycloak hands
to the browser after login. The portal swaps it for
tokens at the token endpoint.

**Back-channel logout** — Ending the session at the
identity provider, so every refresh token that session
issued stops working.

**Client** — An application that logs in. `gatehouse-web`
is a public client (browser flow, no secret);
`gatehouse-service` is a confidential client (client
credentials, has a secret).

**Client credentials grant** — The machine-to-machine
login: a client id and a client secret, traded for a
token with no human behind it.

**ID token** — A token that says who the user is: the
username, the subject, the issuer. Not used for
authorization.

**Issuer (`iss`)** — Who signed a token. The API only
accepts tokens from its own Keycloak realm.

**JWKS** — The JSON Web Key Set: the public keys Keycloak
publishes, which the API uses to verify token signatures.

**OIDC** — OpenID Connect: the identity layer on top of
OAuth 2.0. Keycloak speaks it; the portal uses it.

**Policy** — A Vault rule that says what a token may do.
The `gatehouse-api` policy allows read only on the
gatehouse secrets.

**Realm** — Keycloak's tenancy boundary: a realm holds its
own users, clients, and roles. Ours is `gatehouse`.

**Refresh token** — A long-lived token that trades for a
new access token. Using it invalidates the old one —
that rotation is what makes a stolen refresh token work
exactly once.

**Revocation list** — The API's own list of access token
ids that have been logged out. Keycloak cannot revoke an
individual access token, so the API checks this list on
every request.

**Role** — What a user is: `employee`, `gatehouse-admin`.
Carried inside the access token, checked by the API.

**Scope** — What a token may do: `openid`, `sync`. Decided
at login, carried in the token, checked by the API.

**State** — A random value the portal invents when it
starts a login, and checks when the browser comes back.
Without it, a login CSRF attack works.

**Token** — A signed statement, in three base64 parts:
header, claims, signature. Anyone can read the claims;
only the identity provider can sign them.

Next: [Contributing](Contributing)
