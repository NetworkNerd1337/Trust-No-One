#!/usr/bin/env python3
"""Check the portal behaves the way Lab 03 needs it to.

Alice must be refused the admin pages. Bob must get in.
No token at all must be refused.

Run from the repo root:

    python labs/03-roles-scopes/verify.py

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
        f"got {resp.status_code} {resp.text[:120]}",
    )
    resp = client.get(
        "/admin/secrets", headers={"Authorization": f"Bearer {alice}"}
    )
    check(
        "alice is refused the secrets page",
        resp.status_code == 403,
        f"got {resp.status_code}",
    )
    resp = client.get(
        "/admin/secrets", headers={"Authorization": f"Bearer {bob}"}
    )
    check(
        "bob gets the secrets page",
        resp.status_code == 200
        and resp.json().get("source") == "vault",
        f"got {resp.status_code} {resp.text[:120]}",
    )
    resp = client.get("/admin")
    check(
        "no token at all is refused the admin dashboard",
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
