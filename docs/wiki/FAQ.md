# FAQ

## Do I need Docker?

Yes, for the live stack: Keycloak and Vault run in
containers. The verify scripts and the tests do not need
it — they run against the in-memory stand-ins in
`gatehouse/identity.py` and `gatehouse/vault.py`.

## Do I need to know Keycloak or Vault already?

No. Lab 00 assumes nothing, and each lab explains the
concept in plain language before it breaks anything.
Some Python helps — the fixes are small edits to a
FastAPI app.

## How long does a lab take?

About 30–45 minutes each. The capstone takes a bit
longer — it is five bugs at once.

## How much RAM do I need?

About 2 GB free, for Keycloak plus Vault. If the laptop
cannot spare it, the verify scripts and tests still run
without Docker.

## Are the credentials real?

No. Every credential in this repo is a demo credential —
the Keycloak passwords, the service client secret, the
Vault root token. They protect nothing real. Lab 04 is
about exactly that distinction: a demo password is fine
in a lab, and a real password is never fine in a repo.

## Can I use this stack for a real app?

The pattern, yes: an identity provider, tokens verified
on every request, secrets in Vault behind a policy, a
revocation list for logout. The configuration, no: Vault
dev mode forgets everything on restart, the passwords
are demo values, and the API reads the secret once at
startup instead of watching it.

## Why does Keycloak take so long to start?

It is a large Java application that imports a realm on
first start. A minute or more is normal. Poll the
readiness endpoint; never guess with a fixed sleep.

## Why is the access token only five minutes?

So expiry is something you watch happen instead of
something you read about. The refresh token is what
keeps you logged in — Lab 02 shows how.

## What if I break something I cannot fix?

Run the lab's `fix_it.py`, or `python labs/reset-all.py`
to restore the whole portal. `docker compose down` wipes
Keycloak's data and Vault's memory and starts fresh.

## Where do I start?

Lab 00, then the labs. The capstone pulls the other labs
together.

Next: [Glossary](Glossary)
