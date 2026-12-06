#!/usr/bin/env python3
"""Check the portal behaves the way the capstone needs it
to.

The morning of the access review, five bugs: an expired
token still works, any user is an admin, the database
password is hardcoded, any user can call a machine
endpoint, and logout revokes nothing. Every group of
checks below is one bug.

Run from the repo root:

    python capstone/verify.py

Exit code 0 means every check passed.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    sys.path.insert(0, str(args.root))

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

    # The secret is rotated before the app starts, the way
    # it would be after the leak in the story.
    vault = FakeVault()
    vault.write_secret(
        config.VAULT_DB_SECRET_PATH,
        {"password": "db-rotated-password", "host": "gatehouse-db", "port": "5432"},
        config.FAKE_VAULT_ROOT_TOKEN,
    )
    idp = FakeIdP()
    client = TestClient(create_app(idp=idp, vault=vault))

    # Bug 1 — the expired token in the support ticket.
    expired = idp.token_for("alice", expires_in=-10)
    resp = client.get("/me", headers={"Authorization": f"Bearer {expired}"})
    check(
        "the expired token from the ticket is refused",
        resp.status_code == 401,
        f"got {resp.status_code}",
    )

    # Bug 2 — the admin pages open to anyone.
    alice = idp.token_for("alice")
    bob = idp.token_for("bob")
    resp = client.get("/admin", headers={"Authorization": f"Bearer {alice}"})
    check(
        "alice is refused the admin dashboard",
        resp.status_code == 403,
        f"got {resp.status_code}",
    )
    resp = client.get("/admin", headers={"Authorization": f"Bearer {bob}"})
    check(
        "bob gets the admin dashboard",
        resp.status_code == 200,
        f"got {resp.status_code}",
    )
    resp = client.get(
        "/admin/secrets", headers={"Authorization": f"Bearer {alice}"}
    )
    check(
        "alice is refused the secrets page",
        resp.status_code == 403,
        f"got {resp.status_code}",
    )

    # Bug 3 — the password in git history.
    resp = client.get(
        "/admin/secrets", headers={"Authorization": f"Bearer {bob}"}
    )
    check(
        "the portal shows the rotated password from Vault",
        resp.status_code == 200
        and resp.json().get("db_password") == "db-rotated-password",
        f"got {resp.status_code} {resp.text[:120]}",
    )

    # Bug 4 — the doors open in both directions.
    service_sync = idp.service_token_for(scope="sync")
    resp = client.post(
        "/internal/sync", headers={"Authorization": f"Bearer {alice}"}
    )
    check(
        "alice's token is refused the sync endpoint",
        resp.status_code == 403,
        f"got {resp.status_code}",
    )
    resp = client.post(
        "/internal/sync", headers={"Authorization": f"Bearer {service_sync}"}
    )
    check(
        "the service token gets through the sync endpoint",
        resp.status_code == 200,
        f"got {resp.status_code}",
    )

    # Bug 5 — the logout that does nothing.
    resp = client.post(
        "/auth/token",
        data={
            "grant_type": "password",
            "username": "alice",
            "password": "alice-demo",
            "client_id": "gatehouse-web",
        },
    )
    token_set = resp.json()
    access = token_set["access_token"]
    refresh = token_set["refresh_token"]
    resp = client.post(
        "/auth/logout",
        json={"refresh_token": refresh},
        headers={"Authorization": f"Bearer {access}"},
    )
    check(
        "logout answers logged out",
        resp.status_code == 200 and resp.json().get("logged_out") is True,
        f"got {resp.status_code}",
    )
    resp = client.get("/me", headers={"Authorization": f"Bearer {access}"})
    check(
        "the old access token is refused after logout",
        resp.status_code == 401,
        f"got {resp.status_code}",
    )
    resp = client.post(
        "/auth/token",
        data={
            "grant_type": "refresh_token",
            "refresh_token": refresh,
            "client_id": "gatehouse-web",
        },
    )
    check(
        "the old refresh token is refused after logout",
        resp.status_code == 400,
        f"got {resp.status_code}",
    )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
