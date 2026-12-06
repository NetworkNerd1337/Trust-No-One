#!/usr/bin/env python3
"""Tokens: minting and verifying the JWTs the portal runs on.

A token is three base64 parts — header, claims, signature —
and the signature is the whole point: anyone can read the
claims, but only the identity provider can sign them. The
API verifies every token it is handed: the signature, the
issuer, the audience, and the expiry. Lab 02 is about what
happens when one of those checks is missing.

The stand-in IdP signs with HS256 and a demo key (see
config.FAKE_SIGNING_KEY). Real Keycloak signs with RS256 and
a key pair; the API fetches the public half from Keycloak's
JWKS endpoint, so it never needs the private key.
"""

import time
import uuid

import jwt

from . import config


class TokenError(Exception):
    """A token was missing, malformed, expired, or revoked."""


class RevocationList:
    """The tokens this API has decided not to trust any more.

    Access tokens cannot be un-issued — once signed, a token
    is valid until it expires. The only way to kill one early
    is for every API to remember its ID (the `jti` claim) and
    refuse it. That list is what logout writes to (Lab 06).
    """

    def __init__(self) -> None:
        self._revoked: set[str] = set()

    def revoke(self, jti: str) -> None:
        self._revoked.add(jti)

    def is_revoked(self, jti: str) -> bool:
        return jti in self._revoked

    def __len__(self) -> int:
        return len(self._revoked)


def mint_token(
    *,
    subject: str,
    username: str | None,
    roles: list[str],
    scope: str,
    client_id: str,
    issuer: str,
    key: str,
    token_type: str = "Bearer",
    expires_in: int = 300,
    session_id: str | None = None,
) -> str:
    """Sign a token. `expires_in` may be negative — the tests
    and Lab 02 use that to mint an already-expired token."""
    now = int(time.time())
    claims = {
        "iss": issuer,
        "sub": subject,
        "aud": client_id,
        "azp": client_id,
        "exp": now + expires_in,
        "iat": now,
        "auth_time": now,
        "typ": token_type,
        "jti": uuid.uuid4().hex,
        "session_state": session_id or uuid.uuid4().hex,
        "realm_access": {"roles": sorted(roles)},
        "scope": scope,
    }
    if username is not None:
        claims["preferred_username"] = username
    return jwt.encode(claims, key, algorithm="HS256")


def decode_unverified(token: str) -> dict:
    """Read the claims without checking anything. Useful for
    showing a learner what is inside a token — never for
    deciding whether to trust it."""
    return jwt.decode(token, options={"verify_signature": False})


def verify_token(
    token: str,
    *,
    key,
    issuer: str,
    audience: str | None = None,
    algorithms: list[str] | None = None,
) -> dict:
    """Verify a token and return its claims.

    Checks the signature, the expiry, the issuer, and — when
    an audience is given — the audience. PyJWT verifies the
    expiry by default; Lab 02 breaks exactly that, by
    passing ``verify_exp: False``.

    PyJWT also refuses a token that carries an `aud` claim
    when no audience is passed to decode, so when the
    caller does not ask for an audience check it is turned
    off explicitly here. The API checks the authorized
    party (`azp`) instead: Keycloak's `aud` claim depends
    on audience mappers, while `azp` always names the
    client that asked for the token.
    """
    options = {}
    kwargs: dict = {"algorithms": algorithms or ["HS256"]}
    if audience is not None:
        kwargs["audience"] = audience
    else:
        options["verify_aud"] = False
    # PyJWT verifies the expiry by default. Do not turn that
    # off: an expired token is a dead token.
    verify_exp = True
    options["verify_exp"] = verify_exp
    try:
        return jwt.decode(
            token, key, issuer=issuer, options=options, **kwargs
        )
    except jwt.ExpiredSignatureError as exc:
        raise TokenError(f"token expired: {exc}") from exc
    except jwt.InvalidTokenError as exc:
        raise TokenError(f"token invalid: {exc}") from exc


def has_role(claims: dict, role: str) -> bool:
    """Does this token carry the realm role?"""
    return role in claims.get("realm_access", {}).get("roles", [])


def has_scope(claims: dict, scope: str) -> bool:
    """Does this token carry the scope? Scopes are a
    space-separated string in the `scope` claim."""
    return scope in claims.get("scope", "").split()


def is_service_token(claims: dict) -> bool:
    """Is this a machine token, not a person's?

    A client-credentials token has no human behind it: the
    subject is the client itself, so `sub` and `azp` are the
    same client id. A person's token has a user as the
    subject and the client as the authorized party.
    """
    return claims.get("sub") == claims.get("azp")


def token_subject(claims: dict) -> str:
    return claims.get("preferred_username") or claims.get("sub", "unknown")
