#!/usr/bin/env python3
"""Check the Lab 00 setup works: the stack files parse, the
code imports, the identity provider answers, the vault
answers, and the API answers.

This lab has no break — its verify just proves the setup
works. It runs entirely against the in-memory stand-ins,
so it needs no Docker and no live Keycloak or Vault.

Run from the repo root:

    python labs/00-setup/verify.py

Exit code 0 means every check passed.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    sys.path.insert(0, str(args.root))

    import yaml

    from fastapi.testclient import TestClient

    from gatehouse import config
    from gatehouse.api import create_app
    from gatehouse.identity import FakeIdP
    from gatehouse.vault import FakeVault

    results: list[bool] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append(ok)
        line = f"[{'PASS' if ok else 'FAIL'}] {name}"
        if detail and not ok:
            line += f" — {detail}"
        print(line)

    compose = yaml.safe_load((args.root / "docker-compose.yml").read_text())
    services = compose.get("services", {})
    check(
        "docker-compose.yml declares keycloak, vault, vault-init, and api",
        {"keycloak", "vault", "vault-init", "api"} <= set(services),
        f"services: {sorted(services)}",
    )
    check(
        "the keycloak image is pinned",
        services.get("keycloak", {}).get("image", "")
        == "quay.io/keycloak/keycloak:26.8.2",
        f"image: {services.get('keycloak', {}).get('image')}",
    )
    check(
        "the vault image is pinned",
        services.get("vault", {}).get("image", "") == "hashicorp/vault:2.2.2",
        f"image: {services.get('vault', {}).get('image')}",
    )
    check(
        "every service publishes only on loopback",
        all(
            str(p).startswith("127.0.0.1:")
            for svc in services.values()
            for p in svc.get("ports", [])
        ),
        "a service publishes on a non-loopback address",
    )
    healthcheck = services.get("keycloak", {}).get("healthcheck", {})
    test = " ".join(str(part) for part in healthcheck.get("test", []))
    check(
        "keycloak's healthcheck polls the readiness endpoint",
        "/health/ready" in test,
        f"healthcheck: {test[:120]}",
    )
    check(
        "keycloak's healthcheck allows a slow start",
        int(str(healthcheck.get("start_period", "0")).rstrip("s")) >= 120,
        f"start_period: {healthcheck.get('start_period')}",
    )
    vault_test = " ".join(
        str(part)
        for part in services.get("vault", {}).get("healthcheck", {}).get("test", [])
    )
    check(
        "vault's healthcheck runs vault status",
        "vault" in vault_test and "status" in vault_test,
        f"healthcheck: {vault_test[:120]}",
    )

    idp = FakeIdP()
    check("alice's demo password works", idp.login("alice", "alice-demo"))
    check(
        "a wrong password does not",
        not idp.login("alice", "not-the-password"),
    )

    vault = FakeVault()
    token = vault.login_approle(
        config.FAKE_VAULT_ROLE_ID, config.FAKE_VAULT_SECRET_ID
    )
    secret = vault.read_secret(config.VAULT_DB_SECRET_PATH, token)
    check(
        "the vault answers the database secret",
        secret is not None and secret.get("password") == "db-demo-password",
        f"got {secret}",
    )

    client = TestClient(create_app(idp=idp, vault=vault))
    resp = client.get("/health")
    check(
        "the API answers /health",
        resp.status_code == 200 and resp.json().get("status") == "ok",
        f"got {resp.status_code} {resp.text[:120]}",
    )
    resp = client.get(
        "/auth/login-url",
        params={
            "redirect_uri": "http://127.0.0.1:8000/auth/callback",
            "state": "lab-00-state",
        },
    )
    check(
        "the login URL names the realm and the client",
        resp.status_code == 200
        and "gatehouse" in resp.json().get("authorization_url", "")
        and "gatehouse-web" in resp.json().get("authorization_url", ""),
        f"got {resp.status_code} {resp.text[:120]}",
    )
    resp = client.post(
        "/auth/token",
        data={
            "grant_type": "password",
            "username": "alice",
            "password": "alice-demo",
            "client_id": "gatehouse-web",
        },
    )
    check(
        "a password grant returns tokens",
        resp.status_code == 200 and "access_token" in resp.json(),
        f"got {resp.status_code} {resp.text[:120]}",
    )
    alice = resp.json()["access_token"]
    resp = client.get("/me", headers={"Authorization": f"Bearer {alice}"})
    check(
        "the token answers /me as alice",
        resp.status_code == 200
        and resp.json().get("username") == "alice",
        f"got {resp.status_code} {resp.text[:120]}",
    )
    resp = client.get("/directory", headers={"Authorization": f"Bearer {alice}"})
    check(
        "the directory lists the 6 seed employees",
        resp.status_code == 200 and len(resp.json()) == 6,
        f"got {resp.status_code}",
    )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
