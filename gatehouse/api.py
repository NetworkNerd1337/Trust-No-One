#!/usr/bin/env python3
"""The Gatehouse staff portal: the app in front of the auth.

`GET /` is public. Everything else needs a token, and the
admin pages need the admin role. The API verifies every
token it is handed — signature, issuer, expiry — and
checks its own revocation list on top, because Keycloak
cannot revoke an access token once it is issued (Lab 06).

The API talks to Keycloak and Vault when the environment
says so, and to the in-memory stand-ins otherwise. With no
environment set it runs on the stand-ins, so the tests and
the lab verify scripts work without Docker.

Errors use one envelope, everywhere:

    {"error": {"code": "invalid_token", "message": "..."}}

`create_app()` takes an optional IdP, Vault, and directory
so the tests and the lab verify scripts can run the API
against the stand-ins without a live Keycloak or Vault.

The `/admin/*` endpoints are lab simulation switches in
one sense only: they are the admin pages the labs protect.
`/admin/secrets` shows the database password the app read
from Vault — the proof Lab 04 asks for.
"""

import os
import secrets as _secrets

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import config, tokens
from .identity import FakeIdP, IdentityError, RealIdP
from .store import Directory
from .vault import FakeVault, RealVault, VaultError

VERSION = config.VERSION


class CallbackBody(BaseModel):
    code: str
    state: str
    redirect_uri: str


class LogoutBody(BaseModel):
    refresh_token: str | None = None


class RevokeBody(BaseModel):
    jti: str


def _envelope(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code, content={"error": {"code": code, "message": message}}
    )


def _make_idp():
    """An identity provider: real Keycloak when asked for,
    else the stand-in."""
    if config.IDP_BACKEND == "keycloak":
        return RealIdP()
    return FakeIdP()


def _make_vault():
    """A secrets store: real Vault when asked for, else the
    stand-in."""
    if config.VAULT_BACKEND == "vault":
        return RealVault()
    return FakeVault()


def create_app(idp=None, vault=None, directory: Directory | None = None) -> FastAPI:
    idp_client = idp if idp is not None else _make_idp()
    vault_client = vault if vault is not None else _make_vault()
    app = FastAPI(title="Gatehouse Staff Portal")
    app.state.idp = idp_client
    app.state.vault = vault_client
    app.state.directory = directory if directory is not None else Directory()
    app.state.denylist = tokens.RevocationList()
    app.state.login_states: set[str] = set()

    # The app logs in to Vault with its AppRole identity
    # (Lab 05) and gets a token bound to the gatehouse-api
    # policy: read-only on the gatehouse secrets.
    vault_token = vault_client.login_approle(
        config.VAULT_ROLE_ID, config.VAULT_SECRET_ID
    )
    app.state.vault_token = vault_token

    # The database password comes from Vault, never from the
    # code. The app reads the one secret its policy allows
    # (Lab 04).
    db_secret = vault_client.read_secret(
        config.VAULT_DB_SECRET_PATH, token=vault_token
    )
    if db_secret is None:
        raise RuntimeError(
            f"Vault has no secret at {config.VAULT_DB_SECRET_PATH}"
        )
    app.state.db_password = db_secret["password"]

    # Unmatched routes raise Starlette's HTTPException, while
    # routes raise FastAPI's subclass. Register the handler for
    # both, or unmatched paths bypass the envelope.
    @app.exception_handler(HTTPException)
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        code = "not_found" if exc.status_code == 404 else "error"
        return _envelope(exc.status_code, code, str(exc.detail))

    def _require_auth(request: Request) -> dict:
        """Verify the Bearer token, or refuse the request.

        Checks the signature, the issuer, and the expiry —
        and the API's own revocation list on top, because an
        access token cannot be un-issued (Lab 06).
        """
        auth = request.headers.get("authorization")
        if not auth or not auth.startswith("Bearer "):
            raise HTTPException(
                status_code=401, detail="a Bearer token is required"
            )
        try:
            claims = idp_client.verify_token(auth[7:])
        except (tokens.TokenError, IdentityError) as exc:
            raise HTTPException(
                status_code=401, detail=f"invalid token: {exc}"
            ) from exc
        if app.state.denylist.is_revoked(claims["jti"]):
            raise HTTPException(status_code=401, detail="token revoked")
        return claims

    def _require_admin(request: Request) -> dict:
        claims = _require_auth(request)
        if not tokens.has_role(claims, config.ADMIN_ROLE):
            raise HTTPException(
                status_code=403,
                detail="insufficient role: gatehouse-admin required",
            )
        return claims

    def _require_service(request: Request) -> dict:
        claims = _require_auth(request)
        if not tokens.is_service_token(claims):
            raise HTTPException(
                status_code=403,
                detail="a person's token cannot call a machine endpoint",
            )
        if not tokens.has_scope(claims, config.SYNC_SCOPE):
            raise HTTPException(
                status_code=403, detail="insufficient scope: sync required"
            )
        return claims

    @app.get("/")
    def root() -> dict:
        return {"name": "Gatehouse Staff Portal", "docs": "/docs"}

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "version": VERSION,
            "idp": config.IDP_BACKEND,
            "vault": config.VAULT_BACKEND,
        }

    # -- login -------------------------------------------------------------

    @app.get("/auth/login-url")
    def login_url(
        redirect_uri: str,
        state: str,
        scope: str = "openid",
        request: Request = None,  # noqa: ARG001 - FastAPI injects it
    ) -> dict:
        """Start a login: build the authorization URL and
        remember the state, so the callback can prove the
        login is the one this portal started (Lab 01)."""
        app.state.login_states.add(state)
        url = idp_client.authorization_url(
            config.WEB_CLIENT_ID, redirect_uri, state, scope
        )
        return {"authorization_url": url}

    @app.post("/auth/callback")
    def callback(body: CallbackBody, request: Request) -> dict:
        """Finish a login: check the state, then swap the
        code for tokens."""
        if body.state not in request.app.state.login_states:
            return _envelope(
                400,
                "invalid_state",
                "The state does not match a login this portal started",
            )
        request.app.state.login_states.discard(body.state)
        try:
            token_set = idp_client.exchange_code(
                body.code, config.WEB_CLIENT_ID, body.redirect_uri
            )
        except IdentityError as exc:
            return _envelope(400, "invalid_grant", str(exc))
        return token_set

    @app.post("/auth/token")
    async def token_endpoint(request: Request) -> JSONResponse:
        """The token endpoint, proxied to the IdP: password,
        refresh, and client-credentials grants. A real
        deployment would not proxy the password grant — the
        browser flow in Lab 01 is the right way — but a lab
        needs a way to get a token from curl, and this is
        it."""
        form = await request.form()
        grant_type = form.get("grant_type")
        try:
            if grant_type == "password":
                token_set = idp_client.password_grant(
                    str(form.get("username", "")),
                    str(form.get("password", "")),
                    str(form.get("client_id", config.WEB_CLIENT_ID)),
                    str(form.get("scope", "openid")),
                )
            elif grant_type == "refresh_token":
                token_set = idp_client.refresh_grant(
                    str(form.get("refresh_token", "")),
                    str(form.get("client_id", config.WEB_CLIENT_ID)),
                )
            elif grant_type == "client_credentials":
                token_set = idp_client.client_credentials_grant(
                    str(form.get("client_id", "")),
                    str(form.get("client_secret", "")),
                    str(form.get("scope", "")),
                )
            else:
                return _envelope(
                    400,
                    "unsupported_grant_type",
                    f"unknown grant_type: {grant_type}",
                )
        except IdentityError as exc:
            return _envelope(400, "invalid_grant", str(exc))
        return JSONResponse(content=token_set)

    @app.post("/auth/logout")
    def logout(body: LogoutBody, request: Request) -> dict:
        """Log out: revoke everything this login issued.

        The access token in the Authorization header and the
        refresh token in the body are both revoked, and the
        session at the IdP is ended. Any one of those left
        undone leaves a token that still works (Lab 06).
        """
        access_claims = None
        username = None
        auth = request.headers.get("authorization")
        if auth and auth.startswith("Bearer "):
            try:
                access_claims = idp_client.verify_token(auth[7:])
                username = access_claims.get("preferred_username")
            except (tokens.TokenError, IdentityError):
                access_claims = None
        if username is None and body.refresh_token:
            username = idp_client.username_for_refresh_token(body.refresh_token)
        # Logout revokes everything this login issued: the
        # refresh token, the access token's id (on the API's
        # own revocation list), and the session at the IdP.
        # Skip any of those and the old token keeps working.
        if body.refresh_token:
            try:
                idp_client.revoke_token(body.refresh_token)
            except (tokens.TokenError, IdentityError):
                pass
        if access_claims is not None:
            app.state.denylist.revoke(access_claims["jti"])
        if username is not None:
            idp_client.end_session(username)
        return {"logged_out": True}

    # -- who am I, and what can I see ----------------------------------------

    @app.get("/me")
    def me(claims: dict = Depends(_require_auth)) -> dict:
        return {
            "username": tokens.token_subject(claims),
            "subject": claims.get("sub"),
            "roles": claims.get("realm_access", {}).get("roles", []),
            "scope": claims.get("scope", ""),
            "issuer": claims.get("iss"),
            "expires_at": claims.get("exp"),
        }

    @app.get("/directory")
    def list_directory(claims: dict = Depends(_require_auth)) -> list[dict]:
        return app.state.directory.list_employees()

    @app.get("/directory/{employee_id}")
    def get_directory_employee(
        employee_id: str, claims: dict = Depends(_require_auth)
    ) -> dict:
        employee = app.state.directory.get_employee(employee_id)
        if employee is None:
            raise HTTPException(status_code=404, detail="Employee not found")
        return employee

    @app.get("/announcements")
    def list_announcements(claims: dict = Depends(_require_auth)) -> list[dict]:
        return app.state.directory.list_announcements()

    # -- admin ------------------------------------------------------------------

    @app.get("/admin")
    def admin_dashboard(claims: dict = Depends(_require_admin)) -> dict:
        return {
            "message": "Admin dashboard",
            "username": tokens.token_subject(claims),
            "employees": len(app.state.directory.list_employees()),
            "revoked_tokens": len(app.state.denylist),
        }

    @app.get("/admin/secrets")
    def admin_secrets(claims: dict = Depends(_require_admin)) -> dict:
        """The proof Lab 04 asks for: the database password
        the app read from Vault, and where it came from."""
        return {
            "db_password": app.state.db_password,
            "source": "vault",
            "path": config.VAULT_DB_SECRET_PATH,
        }

    @app.post("/admin/revoke")
    def admin_revoke(
        body: RevokeBody, claims: dict = Depends(_require_admin)
    ) -> dict:
        app.state.denylist.revoke(body.jti)
        return {"revoked": body.jti}

    # -- machine-only ------------------------------------------------------------

    @app.post("/internal/sync")
    def internal_sync(claims: dict = Depends(_require_service)) -> dict:
        """A machine-only endpoint: only a service token
        with the sync scope may call it. A person's token —
        even an admin's — is refused (Lab 05)."""
        return {
            "synced": len(app.state.directory.list_employees()),
            "by": tokens.token_subject(claims),
        }

    return app


app = create_app()
