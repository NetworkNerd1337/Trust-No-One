#!/usr/bin/env python3
"""Check the portal behaves the way Lab 06 needs it to.

After logout the old access token must be refused and
the old refresh token must be refused. A fresh login must
still work.

Run from the repo root:

    python labs/06-sessions-logout/verify.py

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

    from fastapi.testclient import TestClient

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

    idp = FakeIdP()
    client = TestClient(create_app(idp=idp, vault=FakeVault()))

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

    resp = client.get("/me", headers={"Authorization": f"Bearer {access}"})
    check(
        "the token works before logout",
        resp.status_code == 200,
        f"got {resp.status_code}",
    )

    resp = client.post(
        "/auth/logout",
        json={"refresh_token": refresh},
        headers={"Authorization": f"Bearer {access}"},
    )
    check(
        "logout answers logged out",
        resp.status_code == 200 and resp.json().get("logged_out") is True,
        f"got {resp.status_code} {resp.text[:120]}",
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
        "a fresh login still works after logout",
        resp.status_code == 200 and "access_token" in resp.json(),
        f"got {resp.status_code} {resp.text[:120]}",
    )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
