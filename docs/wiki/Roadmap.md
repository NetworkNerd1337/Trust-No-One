# Roadmap

Where Trust No One goes from here. Nothing here is
promised — it is a list of things worth doing, in no
particular order.

## Near term

- **A second identity provider.** The same labs against a
  different IdP, so the lessons are about the protocol,
  not the product.
- **Vault dynamic secrets.** The database password as a
  Vault-issued credential with a lease, instead of a
  static secret — the next step after Lab 04.
- **Token introspection in the API.** The portal
  currently verifies tokens locally with the JWKS; an
  optional introspection path would show the tradeoff
  between the two.

## Longer term

- **mTLS for service-to-service auth.** Client
  certificates instead of client secrets for the machine
  identity in Lab 05.
- **A lab on session fixation.** A login that keeps the
  session id across authentication, and why it matters.
- **A lab on token binding.** Tying a token to the
  client that asked for it, so a stolen token is useless
  elsewhere.
- **A lab on audit.** Logging who did what, and reading
  the log back after the capstone breach.

## Out of scope

- Production hardening guides — this is a lab, not a
  deployment checklist.
- A second reference app — one portal, well understood,
  beats two portals half understood.

Next: [Reading Order](Reading-Order)
