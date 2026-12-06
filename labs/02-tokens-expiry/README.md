# Lab 02 — Tokens and expiry

Read a token, watch it die, and learn why an expired
token is a dead token.

## Goal

Prove the portal refuses an expired token — and prove a
token whose signature was tampered with is refused too.

## The concept, in plain language

A token is three base64 parts — header, claims, signature
— and the signature is the whole point. Anyone can read
the claims; only the identity provider can sign them. The
portal verifies every token it is handed, and it checks
four things:

1. **The signature.** Signed by the identity provider's
   key, and no one else's. Change one character of the
   claims and the signature stops matching.
2. **The issuer.** The token came from *this* Keycloak,
   not another one. The `iss` claim names it.
3. **The audience.** The token was issued for *this*
   client. Keycloak's `aud` claim depends on audience
   mappers, so the portal trusts the authorized party
   (`azp`) instead — it always names the client that asked
   for the token.
4. **The expiry.** The `exp` claim is a moment in time.
   Past it, the token is dead — however valid everything
   else about it is.

Access tokens in this stack live 300 seconds. That is
deliberate: short enough that expiry is something you
watch happen, long enough to do a lab step. The refresh
token is what keeps you logged in past that — it trades
for a new access token, and using it invalidates the old
one. That rotation is what makes a stolen refresh token
work exactly once.

Decode a token and look at it:

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8080/realms/gatehouse/protocol/openid-connect/token \
  -d 'grant_type=password&client_id=gatehouse-web&username=alice&password=alice-demo' \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
python3 -c "import jwt,sys; print(jwt.decode(sys.argv[1], options={'verify_signature': False}))" "$TOKEN"
```

The `exp` is a Unix timestamp — five minutes from when
you logged in. The `realm_access.roles` list is what Lab
03 reads.

The verification lives in `gatehouse/tokens.py`, in
`verify_token`. The expiry check is one line.

## Break it

```bash
python labs/02-tokens-expiry/break_it.py
```

The script changes one thing in `gatehouse/tokens.py`:
the expiry is no longer verified. Expired tokens are
accepted as if they were fresh.

Prove it on the live stack. Log in as Alice, wait five
minutes — the realm's access token lifespan — and call
`/me` with the old token:

```bash
sleep 300
curl -s http://127.0.0.1:8000/me -H "Authorization: Bearer $TOKEN"
```

It answers 200, with Alice's name, on a token that died
five minutes ago. Anyone who copied that token out of a
log, a browser history, or a proxy capture can use it
forever — or until the signing key changes. That is what
"the token expired" is supposed to prevent.

## Fix it

Open `gatehouse/tokens.py` and find `verify_token`. Put
the expiry check back:

```python
verify_exp = True
```

The rule: **an expired token is a dead token, however
valid everything else about it is.** Restart the API and
wait out the five minutes again: the old token answers
401, and a fresh login — or a refresh-token grant — works.

## Check your work

```bash
python labs/02-tokens-expiry/verify.py
```

The checks run against the in-memory identity stand-in:
a fresh token answers `/me`, an already-expired token is
refused, a token with a tampered signature is refused,
and a token from another issuer is refused. If you get
stuck, `python labs/02-tokens-expiry/fix_it.py` applies
the fix for you.

## What you learned

- A token's claims are readable by anyone; the signature
  is what makes them trustworthy.
- Verification checks signature, issuer, audience, and
  expiry — skip one and the others do not save you.
- Refresh tokens, with rotation, are how a login
  outlives a five-minute access token.
