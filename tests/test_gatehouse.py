"""Baseline tests: the fake identity provider, the fake
vault, the tokens, and the API endpoints — before any lab
breaks anything.
"""

import jwt
import pytest

from gatehouse import config, tokens
from gatehouse.api import create_app
from gatehouse.identity import FakeIdP, IdentityError
from gatehouse.vault import FakeVault, VaultError


# -- the stand-in IdP --------------------------------------------------------


def test_password_grant_returns_tokens(idp):
    token_set = idp.password_grant(
        "alice", "alice-demo", "gatehouse-web"
    )
    assert token_set["token_type"] == "Bearer"
    assert token_set["expires_in"] == 300
    assert token_set["access_token"]
    assert token_set["id_token"]
    assert token_set["refresh_token"]


def test_wrong_password_is_refused(idp):
    with pytest.raises(IdentityError):
        idp.password_grant("alice", "wrong", "gatehouse-web")


def test_code_flow(idp):
    code = idp.issue_code(
        "gatehouse-web", "alice", "http://127.0.0.1:8000/auth/callback"
    )
    token_set = idp.exchange_code(
        code, "gatehouse-web", "http://127.0.0.1:8000/auth/callback"
    )
    assert token_set["access_token"]


def test_code_is_single_use(idp):
    code = idp.issue_code(
        "gatehouse-web", "alice", "http://127.0.0.1:8000/auth/callback"
    )
    idp.exchange_code(
        code, "gatehouse-web", "http://127.0.0.1:8000/auth/callback"
    )
    with pytest.raises(IdentityError):
        idp.exchange_code(
            code, "gatehouse-web", "http://127.0.0.1:8000/auth/callback"
        )


def test_code_is_bound_to_its_client(idp):
    code = idp.issue_code(
        "gatehouse-web", "alice", "http://127.0.0.1:8000/auth/callback"
    )
    with pytest.raises(IdentityError):
        idp.exchange_code(
            code, "other-client", "http://127.0.0.1:8000/auth/callback"
        )


def test_refresh_rotates(idp):
    first = idp.password_grant("alice", "alice-demo", "gatehouse-web")
    second = idp.refresh_grant(first["refresh_token"], "gatehouse-web")
    assert second["refresh_token"] != first["refresh_token"]
    with pytest.raises(IdentityError):
        idp.refresh_grant(first["refresh_token"], "gatehouse-web")


def test_client_credentials_grant(idp):
    token_set = idp.client_credentials_grant(
        "gatehouse-service", "service-demo-secret", "sync"
    )
    claims = idp.verify_token(token_set["access_token"])
    assert claims["sub"] == "gatehouse-service"
    assert claims["azp"] == "gatehouse-service"
    assert "sync" in claims["scope"].split()


def test_bad_service_secret_is_refused(idp):
    with pytest.raises(IdentityError):
        idp.client_credentials_grant(
            "gatehouse-service", "not-the-secret", "sync"
        )


def test_revoked_token_is_inactive(idp):
    token = idp.token_for("alice")
    assert idp.introspect(token)["active"] is True
    idp.revoke_token(token)
    assert idp.introspect(token)["active"] is False


def test_end_session_revokes_refresh_tokens(idp):
    token_set = idp.password_grant("alice", "alice-demo", "gatehouse-web")
    assert idp.end_session("alice") == 1
    with pytest.raises(IdentityError):
        idp.refresh_grant(token_set["refresh_token"], "gatehouse-web")


# -- tokens ------------------------------------------------------------------


def test_token_claims_carry_roles_and_scope(idp):
    token = idp.token_for("bob")
    claims = tokens.decode_unverified(token)
    assert "gatehouse-admin" in claims["realm_access"]["roles"]
    assert claims["iss"] == config.KEYCLOAK_ISSUER
    assert claims["azp"] == "gatehouse-web"


def test_verify_rejects_a_tampered_token(idp):
    token = idp.token_for("alice")
    tampered = token[:-2] + ("aa" if token[-2:] != "aa" else "bb")
    with pytest.raises(tokens.TokenError):
        tokens.verify_token(
            tampered, key=config.FAKE_SIGNING_KEY, issuer=config.KEYCLOAK_ISSUER
        )


def test_verify_rejects_an_expired_token(idp):
    token = idp.token_for("alice", expires_in=-10)
    with pytest.raises(tokens.TokenError):
        tokens.verify_token(
            token, key=config.FAKE_SIGNING_KEY, issuer=config.KEYCLOAK_ISSUER
        )


def test_is_service_token():
    person = {
        "sub": "user-alice",
        "azp": "gatehouse-web",
    }
    machine = {
        "sub": "gatehouse-service",
        "azp": "gatehouse-service",
    }
    assert tokens.is_service_token(person) is False
    assert tokens.is_service_token(machine) is True


# -- the stand-in Vault ------------------------------------------------------


def test_vault_reads_the_seeded_secret(vault):
    token = vault.login_approle(
        config.FAKE_VAULT_ROLE_ID, config.FAKE_VAULT_SECRET_ID
    )
    secret = vault.read_secret(config.VAULT_DB_SECRET_PATH, token)
    assert secret["password"] == "db-demo-password"


def test_vault_wrong_secret_id_is_refused(vault):
    with pytest.raises(VaultError):
        vault.login_approle(config.FAKE_VAULT_ROLE_ID, "not-the-secret-id")


def test_vault_policy_blocks_other_paths(vault):
    token = vault.login_approle(
        config.FAKE_VAULT_ROLE_ID, config.FAKE_VAULT_SECRET_ID
    )
    with pytest.raises(VaultError):
        vault.read_secret("secret/data/other/thing", token)


def test_vault_root_token_reads_everything(vault):
    secret = vault.read_secret(
        "secret/data/gatehouse/api", config.FAKE_VAULT_ROOT_TOKEN
    )
    assert secret["key"] == "api-demo-key"


def test_vault_write_bumps_the_version(vault):
    token = vault.login_approle(
        config.FAKE_VAULT_ROLE_ID, config.FAKE_VAULT_SECRET_ID
    )
    assert vault.secret_version(config.VAULT_DB_SECRET_PATH) == 1
    vault.write_secret(
        config.VAULT_DB_SECRET_PATH,
        {"password": "new-password"},
        config.FAKE_VAULT_ROOT_TOKEN,
    )
    assert vault.secret_version(config.VAULT_DB_SECRET_PATH) == 2
    assert (
        vault.read_secret(config.VAULT_DB_SECRET_PATH, token)["password"]
        == "new-password"
    )


def test_vault_revoked_token_reads_nothing(vault):
    token = vault.login_approle(
        config.FAKE_VAULT_ROLE_ID, config.FAKE_VAULT_SECRET_ID
    )
    vault.revoke_token(token)
    with pytest.raises(VaultError):
        vault.read_secret(config.VAULT_DB_SECRET_PATH, token)


# -- the API -----------------------------------------------------------------


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_root(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Gatehouse Staff Portal"


def test_me(client, alice_token):
    resp = client.get("/me", headers={"Authorization": f"Bearer {alice_token}"})
    assert resp.status_code == 200
    assert resp.json()["username"] == "alice"
    assert resp.json()["roles"] == ["employee"]


def test_directory_needs_a_token(client):
    assert client.get("/directory").status_code == 401


def test_directory_lists_employees(client, alice_token):
    resp = client.get(
        "/directory", headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert resp.status_code == 200
    assert len(resp.json()) == 6
    assert resp.json()[0]["username"] == "alice"


def test_directory_employee(client, alice_token):
    resp = client.get(
        "/directory/E-1002", headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "Bob Baker"
    resp = client.get(
        "/directory/E-9999", headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert resp.status_code == 404


def test_announcements(client, alice_token):
    resp = client.get(
        "/announcements", headers={"Authorization": f"Bearer {alice_token}"}
    )
    assert resp.status_code == 200
    assert len(resp.json()) == 3


def test_admin_dashboard(client, bob_token, alice_token):
    assert (
        client.get("/admin", headers={"Authorization": f"Bearer {bob_token}"}).status_code
        == 200
    )
    assert (
        client.get(
            "/admin", headers={"Authorization": f"Bearer {alice_token}"}
        ).status_code
        == 403
    )


def test_admin_secrets_come_from_vault(client, bob_token):
    resp = client.get(
        "/admin/secrets", headers={"Authorization": f"Bearer {bob_token}"}
    )
    assert resp.status_code == 200
    assert resp.json()["db_password"] == "db-demo-password"
    assert resp.json()["source"] == "vault"


def test_admin_revoke(client, bob_token, alice_token):
    jti = jwt.decode(
        alice_token, options={"verify_signature": False}
    )["jti"]
    resp = client.post(
        "/admin/revoke",
        json={"jti": jti},
        headers={"Authorization": f"Bearer {bob_token}"},
    )
    assert resp.status_code == 200
    assert (
        client.get("/me", headers={"Authorization": f"Bearer {alice_token}"}).status_code
        == 401
    )


def test_internal_sync(client, service_token, alice_token):
    resp = client.post(
        "/internal/sync", headers={"Authorization": f"Bearer {service_token}"}
    )
    assert resp.status_code == 200
    assert resp.json()["synced"] == 6
    assert (
        client.post(
            "/internal/sync", headers={"Authorization": f"Bearer {alice_token}"}
        ).status_code
        == 403
    )


def test_unmatched_route_uses_the_envelope(client):
    resp = client.get("/no-such-route")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "not_found"


def test_token_endpoint_password_grant(client):
    resp = client.post(
        "/auth/token",
        data={
            "grant_type": "password",
            "username": "bob",
            "password": "bob-demo",
            "client_id": "gatehouse-web",
        },
    )
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_token_endpoint_bad_grant(client):
    resp = client.post("/auth/token", data={"grant_type": "magic"})
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "unsupported_grant_type"


def test_create_app_reads_the_vault_secret(idp, vault):
    """The app fails loudly when Vault has no database secret."""
    vault.delete_secret(
        config.VAULT_DB_SECRET_PATH, config.FAKE_VAULT_ROOT_TOKEN
    )
    with pytest.raises(RuntimeError):
        create_app(idp=idp, vault=vault)
