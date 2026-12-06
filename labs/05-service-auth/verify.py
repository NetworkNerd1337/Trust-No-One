#!/usr/bin/env python3
"""Check the portal behaves the way Lab 05 needs it to.

A person's token — Alice's or Bob's — must be refused
the sync endpoint. A service token without the sync scope
must be refused. A service token with it must get through.

Run from the repo root:

    python labs/05-service-auth/verify.py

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
    alice = idp.token_for("alice")
    bob = idp.token_for("bob")
    service_sync = idp.service_token_for(scope="sync")
    service_other = idp.service_token_for(scope="openid")

    resp = client.post(
        "/internal/sync", headers={"Authorization": f"Bearer {alice}"}
    )
    check(
        "alice's token is refused the sync endpoint",
        resp.status_code == 403,
        f"got {resp.status_code}",
    )
    resp = client.post(
        "/internal/sync", headers={"Authorization": f"Bearer {bob}"}
    )
    check(
        "bob's token is refused too — even an admin is a person",
        resp.status_code == 403,
        f"got {resp.status_code}",
    )
    resp = client.post(
        "/internal/sync", headers={"Authorization": f"Bearer {service_other}"}
    )
    check(
        "a service token without the sync scope is refused",
        resp.status_code == 403,
        f"got {resp.status_code}",
    )
    resp = client.post(
        "/internal/sync", headers={"Authorization": f"Bearer {service_sync}"}
    )
    check(
        "a service token with the sync scope gets through",
        resp.status_code == 200
        and resp.json().get("synced") == 6,
        f"got {resp.status_code} {resp.text[:120]}",
    )
    resp = client.post("/internal/sync")
    check(
        "no token at all is refused",
        resp.status_code == 401,
        f"got {resp.status_code}",
    )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
