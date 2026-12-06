#!/usr/bin/env python3
"""Talking to the identity provider, and a small in-memory
stand-in for it.

The real path is Keycloak over OIDC: the API exchanges codes
and refresh tokens at the token endpoint, verifies access
tokens against the JWKS endpoint, and ends sessions through
the Admin API. `RealIdP` is that client, written with plain
`requests` — no OIDC library — so a learner can read every
request it makes.

The stand-in is `FakeIdP`. It implements the same flows —
authorization code, password grant, client credentials,
refresh with rotation, introspection, revocation — and signs
real JWTs (HS256, demo key), so the API code, the lab verify
scripts, and the test suite can run without Keycloak. A lab
that needs the live stack says so in its README; everything
else runs against the fake.

The fake models the OIDC behaviours the labs teach, and no
others:

- codes: single-use, short-lived, bound to one client and
  one redirect URI. A code used twice, or by the wrong
  client, is rejected.
- refresh rotation: using a refresh token issues a new one
  and invalidates the old one. A stolen refresh token
  works exactly once.
- revocation: a revoked token stays revoked. The fake
  remembers revoked token IDs and revoked refresh tokens,
  and introspection reports them as inactive.
- sessions: every login opens a session. Ending the
  session revokes every token that session issued.
- expiry: access tokens live 300 seconds by default. The
  tests mint already-expired ones by passing a negative
  lifetime.

The fake is a teaching model, not an identity provider. It
does not do PKCE, device flow, federation, or password
policies.
"""

import time
import uuid

import requests

from . import config, tokens


class IdentityError(Exception):
    """The identity provider refused a request."""


def _new_id() -> str:
    return uuid.uuid4().hex


class FakeIdP:
    """An in-memory Keycloak that speaks the labs' slice of OIDC."""

    def __init__(self, access_lifetime: int = 300, refresh_lifetime: int = 1800):
        self.issuer = config.KEYCLOAK_ISSUER
        self.key = config.FAKE_SIGNING_KEY
        self.access_lifetime = access_lifetime
        self.refresh_lifetime = refresh_lifetime
        self._codes: dict[str, dict] = {}
        self._refresh_tokens: dict[str, dict] = {}
        self._revoked_jtis: set[str] = set()
        self._sessions: dict[str, dict] = {}

    # -- the directory ------------------------------------------------------

    def users(self) -> dict[str, dict]:
        return config.DEMO_USERS

    def check_password(self, username: str, password: str) -> bool:
        user = config.DEMO_USERS.get(username)
        return user is not None and user["password"] == password

    # -- the authorization code flow -----------------------------------------

    def authorization_url(
        self,
        client_id: str,
        redirect_uri: str,
        state: str,
        scope: str = "openid",
    ) -> str:
        """The URL a browser is sent to to log in."""
        from urllib.parse import urlencode

        params = urlencode(
            {
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "response_type": "code",
                "scope": scope,
                "state": state,
            }
        )
        return f"{self.issuer}/protocol/openid-connect/auth?{params}"

    def login(self, username: str, password: str) -> bool:
        """The user typing their password at the login page."""
        return self.check_password(username, password)

    def issue_code(
        self, client_id: str, username: str, redirect_uri: str, scope: str = "openid"
    ) -> str:
        """The IdP handing a code to the browser after a login.

        In the live stack this happens inside Keycloak after
        the user logs in. Here the labs call it directly to
        drive the flow without a browser.
        """
        if username not in config.DEMO_USERS:
            raise IdentityError(f"unknown user: {username}")
        code = _new_id()
        self._codes[code] = {
            "client_id": client_id,
            "username": username,
            "redirect_uri": redirect_uri,
            "scope": scope,
            "expires_at": time.time() + 60,
        }
        return code

    def exchange_code(
        self, code: str, client_id: str, redirect_uri: str
    ) -> dict:
        """Swap a code for tokens. Single-use, client-bound,
        redirect-bound, short-lived — a code that fails any
        of those is rejected."""
        record = self._codes.pop(code, None)
        if record is None:
            raise IdentityError("invalid_grant: unknown authorization code")
        if record["expires_at"] < time.time():
            raise IdentityError("invalid_grant: authorization code expired")
        if record["client_id"] != client_id:
            raise IdentityError("invalid_grant: code was issued to another client")
        if record["redirect_uri"] != redirect_uri:
            raise IdentityError("invalid_grant: redirect_uri does not match")
        return self._issue_token_set(
            username=record["username"],
            client_id=client_id,
            scope=record["scope"],
        )

    # -- the other grants -------------------------------------------------------

    def password_grant(
        self, username: str, password: str, client_id: str, scope: str = "openid"
    ) -> dict:
        if not self.check_password(username, password):
            raise IdentityError("invalid_grant: bad username or password")
        return self._issue_token_set(
            username=username, client_id=client_id, scope=scope
        )

    def client_credentials_grant(
        self, client_id: str, client_secret: str, scope: str
    ) -> dict:
        """A machine logging in as itself. There is no user
        here: the subject is the client id."""
        if client_id != config.SERVICE_CLIENT_ID:
            raise IdentityError("invalid_client: unknown service client")
        if client_secret != config.SERVICE_CLIENT_SECRET:
            raise IdentityError("invalid_client: bad client secret")
        return self._issue_token_set(
            username=None,
            client_id=client_id,
            scope=scope,
            subject=client_id,
            roles=["service"],
        )

    def refresh_grant(self, refresh_token: str, client_id: str) -> dict:
        """Swap a refresh token for a new token set. The old
        refresh token is invalidated the moment it is used —
        rotation — so a stolen one works exactly once."""
        record = self._refresh_tokens.pop(refresh_token, None)
        if record is None:
            raise IdentityError("invalid_grant: unknown refresh token")
        if record["expires_at"] < time.time():
            raise IdentityError("invalid_grant: refresh token expired")
        if record["client_id"] != client_id:
            raise IdentityError("invalid_grant: refresh token belongs to another client")
        return self._issue_token_set(
            username=record["username"],
            client_id=client_id,
            scope=record["scope"],
            subject=record.get("subject"),
            roles=record.get("roles"),
            session_id=record.get("session_id"),
        )

    # -- issuing ------------------------------------------------------------------

    def _issue_token_set(
        self,
        *,
        username: str | None,
        client_id: str,
        scope: str,
        subject: str | None = None,
        roles: list[str] | None = None,
        session_id: str | None = None,
        access_lifetime: int | None = None,
    ) -> dict:
        if username is not None:
            user = config.DEMO_USERS[username]
            subject = subject or f"user-{username}"
            roles = roles if roles is not None else list(user["roles"])
        session_id = session_id or _new_id()
        self._sessions.setdefault(
            session_id, {"username": username, "client_id": client_id}
        )
        access = tokens.mint_token(
            subject=subject,
            username=username,
            roles=roles or [],
            scope=scope,
            client_id=client_id,
            issuer=self.issuer,
            key=self.key,
            expires_in=(
                self.access_lifetime
                if access_lifetime is None
                else access_lifetime
            ),
            session_id=session_id,
        )
        id_token = tokens.mint_token(
            subject=subject,
            username=username,
            roles=roles or [],
            scope=scope,
            client_id=client_id,
            issuer=self.issuer,
            key=self.key,
            token_type="ID",
            expires_in=(
                self.access_lifetime
                if access_lifetime is None
                else access_lifetime
            ),
            session_id=session_id,
        )
        refresh = _new_id()
        self._refresh_tokens[refresh] = {
            "username": username,
            "client_id": client_id,
            "scope": scope,
            "subject": subject,
            "roles": roles or [],
            "session_id": session_id,
            "expires_at": time.time() + self.refresh_lifetime,
        }
        return {
            "access_token": access,
            "id_token": id_token,
            "refresh_token": refresh,
            "token_type": "Bearer",
            "expires_in": (
                self.access_lifetime
                if access_lifetime is None
                else access_lifetime
            ),
            "scope": scope,
        }

    def token_for(
        self,
        username: str,
        client_id: str = config.WEB_CLIENT_ID,
        scope: str = "openid",
        expires_in: int = 300,
        roles: list[str] | None = None,
    ) -> str:
        """Mint one access token directly. The tests and the
        verify scripts use this to get a token with exact
        properties — an expired one, or one with a role the
        user does not have. It is a test helper, not a flow."""
        user = config.DEMO_USERS.get(username)
        if user is None:
            raise IdentityError(f"unknown user: {username}")
        return tokens.mint_token(
            subject=f"user-{username}",
            username=username,
            roles=roles if roles is not None else list(user["roles"]),
            scope=scope,
            client_id=client_id,
            issuer=self.issuer,
            key=self.key,
            expires_in=expires_in,
        )

    def service_token_for(self, scope: str = "sync") -> str:
        """Mint a service token directly, the way the client
        credentials grant would. Test helper only."""
        return tokens.mint_token(
            subject=config.SERVICE_CLIENT_ID,
            username=None,
            roles=["service"],
            scope=scope,
            client_id=config.SERVICE_CLIENT_ID,
            issuer=self.issuer,
            key=self.key,
            expires_in=self.access_lifetime,
        )

    # -- verifying, introspecting, revoking ------------------------------------------

    def verify_token(self, token: str) -> dict:
        """Verify a token the way the API does: signature,
        issuer, expiry — and not on the revocation list."""
        claims = tokens.verify_token(token, key=self.key, issuer=self.issuer)
        if claims["jti"] in self._revoked_jtis:
            raise tokens.TokenError("token revoked")
        return claims

    def introspect(self, token: str) -> dict:
        """The token introspection answer: active, and the
        claims when active. A revoked or expired token is
        inactive — that is what the API should ask before
        trusting a token it cannot verify itself."""
        try:
            claims = self.verify_token(token)
        except tokens.TokenError:
            return {"active": False}
        return {"active": True, **claims}

    def revoke_token(self, token: str) -> None:
        """Revoke one token: its access token id goes on the
        revocation list, and if it is a refresh token it is
        deleted so it can never be used again."""
        self._refresh_tokens.pop(token, None)
        try:
            claims = tokens.decode_unverified(token)
        except Exception:
            return
        jti = claims.get("jti")
        if jti:
            self._revoked_jtis.add(jti)

    def end_session(self, username: str) -> int:
        """End every session a user has: revoke every refresh
        token that session issued. Access tokens already out
        in the world stay valid until they expire — that is
        the gap Lab 06 closes with the API's own revocation
        list."""
        doomed = [
            token
            for token, record in self._refresh_tokens.items()
            if record["username"] == username
        ]
        for token in doomed:
            del self._refresh_tokens[token]
        return len(doomed)

    def username_for_refresh_token(self, refresh_token: str) -> str | None:
        """Whose refresh token is this, if it is still valid?"""
        record = self._refresh_tokens.get(refresh_token)
        return record["username"] if record else None


class RealIdP:
    """The Keycloak client: plain HTTP against the OIDC
    endpoints, no OIDC library, so every request is visible
    in the code.

    Keycloak is slow to start — the constructor polls the
    discovery document for up to five minutes before giving
    up, the same way Lab 00 teaches the learner to poll.
    """

    def __init__(
        self,
        base_url: str | None = None,
        realm: str | None = None,
        client_id: str | None = None,
        max_wait_seconds: int = 300,
    ):
        self.base_url = (base_url or config.KEYCLOAK_URL).rstrip("/")
        self.realm = realm or config.KEYCLOAK_REALM
        self.client_id = client_id or config.WEB_CLIENT_ID
        self.issuer = f"{self.base_url}/realms/{self.realm}"
        self._discovery: dict | None = None
        self._jwks: dict | None = None
        self._wait_for_keycloak(max_wait_seconds)

    # -- discovery ---------------------------------------------------------

    def _wait_for_keycloak(self, max_wait_seconds: int) -> None:
        """Poll the discovery document until Keycloak answers.
        Keycloak takes a minute or more to start; a fixed
        sleep would either wait too long or not long enough."""
        deadline = time.time() + max_wait_seconds
        url = (
            f"{self.base_url}/realms/{self.realm}"
            "/.well-known/openid-configuration"
        )
        last_error: Exception | None = None
        while time.time() < deadline:
            try:
                resp = requests.get(url, timeout=5)
                if resp.status_code == 200:
                    self._discovery = resp.json()
                    return
                last_error = IdentityError(
                    f"discovery answered {resp.status_code}"
                )
            except requests.RequestException as exc:
                last_error = exc
            time.sleep(5)
        raise IdentityError(
            f"Keycloak did not answer at {url} within "
            f"{max_wait_seconds}s: {last_error}"
        )

    def _discovery_value(self, key: str) -> str:
        if self._discovery is None:
            raise IdentityError("Keycloak discovery not loaded")
        return self._discovery[key]

    def authorization_url(
        self,
        client_id: str,
        redirect_uri: str,
        state: str,
        scope: str = "openid",
    ) -> str:
        from urllib.parse import urlencode

        params = urlencode(
            {
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "response_type": "code",
                "scope": scope,
                "state": state,
            }
        )
        return f"{self._discovery_value('authorization_endpoint')}?{params}"

    # -- token endpoint ---------------------------------------------------------

    def _token_request(self, data: dict) -> dict:
        url = self._discovery_value("token_endpoint")
        resp = requests.post(url, data=data, timeout=10)
        if resp.status_code != 200:
            detail = resp.text[:200]
            raise IdentityError(
                f"token endpoint answered {resp.status_code}: {detail}"
            )
        return resp.json()

    def exchange_code(
        self, code: str, client_id: str, redirect_uri: str
    ) -> dict:
        return self._token_request(
            {
                "grant_type": "authorization_code",
                "code": code,
                "client_id": client_id,
                "redirect_uri": redirect_uri,
            }
        )

    def password_grant(
        self, username: str, password: str, client_id: str, scope: str = "openid"
    ) -> dict:
        return self._token_request(
            {
                "grant_type": "password",
                "username": username,
                "password": password,
                "client_id": client_id,
                "scope": scope,
            }
        )

    def client_credentials_grant(
        self, client_id: str, client_secret: str, scope: str
    ) -> dict:
        return self._token_request(
            {
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
                "scope": scope,
            }
        )

    def refresh_grant(self, refresh_token: str, client_id: str) -> dict:
        return self._token_request(
            {
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": client_id,
            }
        )

    # -- verifying ----------------------------------------------------------

    def _jwks_keys(self) -> dict[str, dict]:
        if self._jwks is None:
            resp = requests.get(
                self._discovery_value("jwks_uri"), timeout=10
            )
            resp.raise_for_status()
            self._jwks = {k["kid"]: k for k in resp.json()["keys"]}
        return self._jwks

    def verify_token(self, token: str) -> dict:
        """Verify a Keycloak token: RS256 signature against
        the JWKS, issuer, expiry. The audience is not
        checked here — Keycloak's `aud` claim depends on
        audience mappers — the authorized party (`azp`) is
        the claim the API trusts for which client asked for
        the token."""
        import jwt as pyjwt

        header = pyjwt.get_unverified_header(token)
        kid = header.get("kid")
        key_data = self._jwks_keys().get(kid)
        if key_data is None:
            raise tokens.TokenError(f"unknown signing key: {kid}")
        key = pyjwt.algorithms.RSAAlgorithm.from_jwk(key_data)
        try:
            return pyjwt.decode(
                token,
                key,
                algorithms=["RS256"],
                issuer=self.issuer,
                options={"verify_aud": False},
            )
        except pyjwt.ExpiredSignatureError as exc:
            raise tokens.TokenError(f"token expired: {exc}") from exc
        except pyjwt.InvalidTokenError as exc:
            raise tokens.TokenError(f"token invalid: {exc}") from exc

    def introspect(self, token: str) -> dict:
        """Ask Keycloak whether a token is active. Uses the
        service client's credentials, the way a resource
        server introspects."""
        url = self._discovery_value("introspection_endpoint")
        resp = requests.post(
            url,
            data={"token": token},
            auth=(config.SERVICE_CLIENT_ID, config.SERVICE_CLIENT_SECRET),
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()

    def revoke_token(self, token: str) -> None:
        """Ask Keycloak to revoke a token. For a refresh
        token this works. For an access token it does not —
        Keycloak has no per-access-token revocation — which
        is exactly why the API keeps its own revocation list
        (Lab 06)."""
        url = self._discovery_value("revocation_endpoint")
        resp = requests.post(
            url,
            data={"token": token, "client_id": self.client_id},
            timeout=10,
        )
        if resp.status_code not in (200, 204):
            raise IdentityError(
                f"revocation endpoint answered {resp.status_code}"
            )

    def end_session(self, username: str) -> int:
        """End a user's Keycloak sessions through the Admin
        API: log in as the bootstrap admin, find the user,
        delete their sessions. Refresh tokens die with the
        session; access tokens still live until they expire.
        Best effort — a failure here is logged, not fatal,
        because the API's own revocation list is the backstop."""
        try:
            admin = self.password_grant(
                "admin", "admin-demo", "admin-cli"
            )
        except IdentityError:
            return 0
        headers = {"Authorization": f"Bearer {admin['access_token']}"}
        base = f"{self.base_url}/admin/realms/{self.realm}"
        resp = requests.get(
            f"{base}/users",
            params={"username": username},
            headers=headers,
            timeout=10,
        )
        if resp.status_code != 200 or not resp.json():
            return 0
        user_id = resp.json()[0]["id"]
        resp = requests.delete(
            f"{base}/users/{user_id}/sessions",
            headers=headers,
            timeout=10,
        )
        return 1 if resp.status_code in (200, 204) else 0

    def username_for_refresh_token(self, refresh_token: str) -> str | None:
        """A refresh token cannot be mapped to a user without
        asking Keycloak, and the logout flow already has the
        username from the access token in the normal case.
        Returns None; the caller skips the session-ending
        step when it has no username."""
        return None
