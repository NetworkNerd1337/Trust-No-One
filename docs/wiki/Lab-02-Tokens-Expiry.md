# Lab 02 — Tokens and expiry

Read a token, watch it die, and learn why an expired
token is a dead token.

## The concept

A token is three base64 parts — header, claims, signature
— and the signature is the whole point. Anyone can read
the claims; only the identity provider can sign them. The
portal verifies every token it is handed, and it checks
four things: the signature, the issuer, the audience, and
the expiry.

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

## Break it

```bash
python labs/02-tokens-expiry/break_it.py
```

The expiry is no longer verified. Log in as Alice, wait
five minutes, and call `/me` with the old token: it
answers 200, on a token that died five minutes ago.

## Fix it

Open `gatehouse/tokens.py` and find `verify_token`. Put
the expiry check back:

```python
verify_exp = True
```

The rule: **an expired token is a dead token, however
valid everything else about it is.**

## Check your work

```bash
python labs/02-tokens-expiry/verify.py
```

A fresh token answers `/me`, an already-expired token is
refused, a token with a tampered signature is refused,
and a token from another issuer is refused. If you get
stuck, `python labs/02-tokens-expiry/fix_it.py` applies
the fix for you.

Next: [Lab 03 — Roles and scopes](Lab-03-Roles-Scopes)
